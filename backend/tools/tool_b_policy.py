"""Deterministic Tool B: NetworkX Temporal Policy Graph & Verbatim Citation Checker."""

import json
from pathlib import Path
import re
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
import networkx as nx

from backend.schemas.policy import (
    BlockedExplanationRecord,
    ClaimedCitationInput,
    DisqualifiedExplanationInput,
    EligibleExplanationInput,
    MutualExclusivityCheck,
    PolicyVerifyRequest,
    PolicyVerifyResponse,
    SchemePolicyDecision,
    VerifiedCitationResult,
)
from backend.state_store import StateStore
from backend.tools.tool_a_consent import discard_if_revoked, get_state_store

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
GRAPH_PATH = REPO_ROOT / "data" / "policy_graph" / "schemes_temporal_graph.json"
MANIFEST_PATH = REPO_ROOT / "citations" / "manifest.json"

GUARANTEE_ALIASES: dict[str, str] = {
    "CGTMSE_WOMEN_90": "CGTMSE_CGS1_WOMEN_90",
    "CGTMSE_CGS1_WOMEN_90": "CGTMSE_CGS1_WOMEN_90",
    "CGFMU_POST_NOV2026": "CGFMU_POST_NOV2026",
    "CGFMU_PRE_NOV2026": "CGFMU_PRE_NOV2026",
}

router = APIRouter(prefix="/api/v1/tools/b", tags=["tool-b"])


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def load_temporal_policy_graph(graph_path: Path = GRAPH_PATH) -> nx.DiGraph:
    payload = json.loads(graph_path.read_text(encoding="utf-8"))
    graph = nx.DiGraph(
        schema_version=payload.get("schema_version"),
        graph_name=payload.get("graph_name"),
    )
    for node in payload["nodes"]:
        node_id = node["id"]
        attrs = {k: v for k, v in node.items() if k != "id"}
        graph.add_node(node_id, **attrs)
    for edge in payload["edges"]:
        source = edge["source"]
        target = edge["target"]
        attrs = {k: v for k, v in edge.items() if k not in ("source", "target")}
        graph.add_edge(source, target, **attrs)
    return graph


def load_citations_manifest(
    manifest_path: Path = MANIFEST_PATH,
) -> dict[str, dict[str, object]]:
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def _load_normalized_source_texts(
    manifest: dict[str, dict[str, object]],
) -> dict[str, tuple[str, str]]:
    sources: dict[str, tuple[str, str]] = {}
    for circular_id, meta in manifest.items():
        rel_path = str(meta["extracted_txt"])
        txt_path = REPO_ROOT / rel_path
        if txt_path.is_file():
            raw = txt_path.read_text(encoding="utf-8")
            sources[circular_id] = (rel_path, normalize_text(raw))
    return sources


def _resolve_active_cgfmu(
    graph: nx.DiGraph,
    as_of_date: str,
) -> tuple[Literal["CGFMU_PRE_NOV2026", "CGFMU_POST_NOV2026"], Literal["CGFMU_PRE_NOV2026"] | None]:
    superseded_targets: set[str] = set()
    for src, dst, data in graph.edges(data=True):
        if data.get("relation") == "SUPERSEDES":
            eff = str(data.get("effective_date", "9999-12-31"))
            src_eff = str(graph.nodes[src].get("effective_from", "9999-12-31"))
            if eff <= as_of_date and src_eff <= as_of_date:
                superseded_targets.add(dst)

    if "CGFMU_POST_NOV2026" in graph.nodes:
        post_eff = str(graph.nodes["CGFMU_POST_NOV2026"].get("effective_from", "9999-12-31"))
        if post_eff <= as_of_date and "CGFMU_PRE_NOV2026" in superseded_targets:
            return "CGFMU_POST_NOV2026", "CGFMU_PRE_NOV2026"

    return "CGFMU_PRE_NOV2026", None


def _check_mutual_exclusivity(
    graph: nx.DiGraph,
    requested_guarantees: list[str],
) -> MutualExclusivityCheck:
    resolved_nodes: list[str] = []
    for raw_id in requested_guarantees:
        mapped = GUARANTEE_ALIASES.get(raw_id)
        if mapped is None or mapped not in graph.nodes:
            raise HTTPException(
                status_code=400,
                detail={
                    "error_code": "UNKNOWN_GUARANTEE_ID",
                    "message": f"Unsupported guarantee identifier: {raw_id}",
                },
            )
        if mapped not in resolved_nodes:
            resolved_nodes.append(mapped)

    reciprocal_pairs_checked: list[tuple[str, str]] = []
    conflict_clauses: list[str] = []

    for i, node_a in enumerate(resolved_nodes):
        for node_b in resolved_nodes[i + 1 :]:
            reciprocal_pairs_checked.append((node_a, node_b))
            forward = graph.get_edge_data(node_a, node_b)
            backward = graph.get_edge_data(node_b, node_a)
            if (
                forward is not None
                and forward.get("relation") == "MUTUALLY_EXCLUSIVE_WITH"
                and backward is not None
                and backward.get("relation") == "MUTUALLY_EXCLUSIVE_WITH"
            ):
                clause = str(forward.get("clause_ref", "MUTUALLY_EXCLUSIVE_WITH"))
                conflict_clauses.append(
                    f"{node_a} <-> {node_b} violates {clause}"
                )

    if conflict_clauses:
        return MutualExclusivityCheck(
            requested_guarantees=list(requested_guarantees),
            resolved_nodes=resolved_nodes,
            reciprocal_pairs_checked=reciprocal_pairs_checked,
            mutual_exclusivity_violation=True,
            conflict_reason="; ".join(conflict_clauses),
        )

    return MutualExclusivityCheck(
        requested_guarantees=list(requested_guarantees),
        resolved_nodes=resolved_nodes,
        reciprocal_pairs_checked=reciprocal_pairs_checked,
        mutual_exclusivity_violation=False,
        conflict_reason=None,
    )


def _node_decision(
    graph: nx.DiGraph,
    node_id: str,
    status: Literal[
        "ELIGIBLE", "CONDITIONAL_DRAFT", "DISQUALIFIED", "BLOCKED_UNNOTIFIED"
    ],
    reason: str,
) -> SchemePolicyDecision:
    attrs = graph.nodes[node_id]
    return SchemePolicyDecision(
        scheme_id=node_id,
        name=str(attrs["name"]),
        status=status,
        effective_from=str(attrs["effective_from"]),
        fee_pct=attrs.get("fee_pct"),
        cover_pct=attrs.get("cover_pct"),
        dual_coverage_basis=attrs.get("dual_coverage_basis"),
        udyam_required=bool(attrs.get("udyam_required", False)),
        circular_id=str(attrs["circular_id"]),
        reason=reason,
    )


def verify_claimed_citation(
    citation: ClaimedCitationInput,
    source_texts: dict[str, tuple[str, str]],
) -> VerifiedCitationResult:
    norm_excerpt = normalize_text(citation.verbatim_excerpt)
    source_entry = source_texts.get(citation.circular_id)
    if source_entry is None or not norm_excerpt:
        return VerifiedCitationResult(
            circular_id=citation.circular_id,
            clause_ref=citation.clause_ref,
            verbatim_excerpt=citation.verbatim_excerpt,
            source_file=source_entry[0] if source_entry is not None else None,
            verbatim_match=False,
        )

    rel_path, norm_source = source_entry
    return VerifiedCitationResult(
        circular_id=citation.circular_id,
        clause_ref=citation.clause_ref,
        verbatim_excerpt=citation.verbatim_excerpt,
        source_file=rel_path,
        verbatim_match=(norm_excerpt in norm_source),
    )


def _build_default_node_citations(
    graph: nx.DiGraph,
    active_cgfmu_node: str,
) -> list[ClaimedCitationInput]:
    ordered_nodes = [
        "PMMY_KISHORE",
        "RBI_COLLATERAL_FREE_20L",
        "CGTMSE_CGS1_WOMEN_90",
        active_cgfmu_node,
        "STAND_UP_INDIA_2026",
        "PMEGP_2_0_CONDITIONAL",
        "CCME_5L_CARD",
        "BUDGET_2CR_UNNOTIFIED",
    ]
    claims: list[ClaimedCitationInput] = []
    for node_id in ordered_nodes:
        attrs = graph.nodes[node_id]
        circular_id = str(attrs["circular_id"])
        excerpts: list[str] = list(attrs.get("verbatim_excerpts", []))
        if excerpts:
            claims.append(
                ClaimedCitationInput(
                    circular_id=circular_id,
                    clause_ref=f"{node_id}_PRIMARY",
                    verbatim_excerpt=excerpts[0],
                )
            )
    return claims


def evaluate_policy(
    payload: PolicyVerifyRequest,
    graph: nx.DiGraph | None = None,
    manifest: dict[str, dict[str, object]] | None = None,
    raise_on_exclusivity_conflict: bool = True,
) -> PolicyVerifyResponse:
    policy_graph = graph if graph is not None else load_temporal_policy_graph()
    citations_manifest = manifest if manifest is not None else load_citations_manifest()
    source_texts = _load_normalized_source_texts(citations_manifest)

    exclusivity = _check_mutual_exclusivity(policy_graph, payload.requested_guarantees)
    if exclusivity.mutual_exclusivity_violation and raise_on_exclusivity_conflict:
        raise HTTPException(
            status_code=409,
            detail={
                "error_code": "MUTUALLY_EXCLUSIVE_GUARANTEES",
                "message": (
                    f"Symmetric guarantee conflict detected: {exclusivity.conflict_reason}"
                ),
                "mutual_exclusivity_check": exclusivity.model_dump(),
            },
        )

    active_cgfmu_node, superseded_cgfmu_node = _resolve_active_cgfmu(
        policy_graph, payload.policy_as_of_date
    )
    active_cgfmu_attrs = policy_graph.nodes[active_cgfmu_node]
    cgfmu_fee_pct = float(active_cgfmu_attrs["fee_pct"])
    cgfmu_dual_basis = bool(active_cgfmu_attrs["dual_coverage_basis"])

    eligible_schemes: list[SchemePolicyDecision] = []
    conditional_schemes: list[SchemePolicyDecision] = []
    disqualified_schemes: list[SchemePolicyDecision] = []

    if 50001.0 <= payload.loan_amount_inr <= 500000.0:
        eligible_schemes.append(
            _node_decision(
                policy_graph,
                "PMMY_KISHORE",
                "ELIGIBLE",
                f"Loan request Rs {payload.loan_amount_inr:,.0f} falls within PMMY Kishore band (Rs 50,001 to Rs 5,00,000).",
            )
        )
    else:
        disqualified_schemes.append(
            _node_decision(
                policy_graph,
                "PMMY_KISHORE",
                "DISQUALIFIED",
                f"Loan request Rs {payload.loan_amount_inr:,.0f} lies outside PMMY Kishore Rs 50,001 to Rs 5,00,000 band.",
            )
        )

    if payload.loan_amount_inr <= 2000000.0:
        eligible_schemes.append(
            _node_decision(
                policy_graph,
                "RBI_COLLATERAL_FREE_20L",
                "ELIGIBLE",
                "Mandatory zero-collateral waiver applies up to Rs 20,00,000 w.e.f. 01 Apr 2026 (RBI/2025-26/206).",
            )
        )
    else:
        disqualified_schemes.append(
            _node_decision(
                policy_graph,
                "RBI_COLLATERAL_FREE_20L",
                "DISQUALIFIED",
                "Loan request exceeds mandatory Rs 20,00,000 MSE collateral-free ceiling.",
            )
        )

    if payload.udyam_registered and payload.is_woman_owned and payload.loan_amount_inr <= 100000000.0:
        eligible_schemes.append(
            _node_decision(
                policy_graph,
                "CGTMSE_CGS1_WOMEN_90",
                "ELIGIBLE",
                "Udyam verified and woman-owned MSE: 90% guarantee coverage, 0.333% base AGF (mutually exclusive with CGFMU per SBI Clause iii / NCGTC Q42).",
            )
        )
    else:
        cgtmse_reason = (
            "Udyam Registration Number is mandatory for CGTMSE Guarantee Cover; missing Udyam disqualifies CGTMSE and triggers CGFMU Zero-Delay fallback (NCGTC Q34)."
            if not payload.udyam_registered
            else "Borrower profile does not satisfy women-led CGTMSE CGS-I 90% criteria."
        )
        disqualified_schemes.append(
            _node_decision(
                policy_graph,
                "CGTMSE_CGS1_WOMEN_90",
                "DISQUALIFIED",
                cgtmse_reason,
            )
        )

    if payload.loan_amount_inr <= 2000000.0:
        cgfmu_reason = (
            f"Active Post-11 Nov 2026 CGFMU ({cgfmu_fee_pct:.2f}% fee, dual coverage basis WC disbursement / TL outstanding, valid upto 31.03.2031; Udyam not required per NCGTC FAQ Q34; mutually exclusive with CGTMSE)."
            if active_cgfmu_node == "CGFMU_POST_NOV2026"
            else f"Active Pre-11 Nov 2026 CGFMU ({cgfmu_fee_pct:.2f}% composite fee; Udyam not required per NCGTC FAQ Q34; mutually exclusive with CGTMSE)."
        )
        eligible_schemes.append(
            _node_decision(policy_graph, active_cgfmu_node, "ELIGIBLE", cgfmu_reason)
        )
    else:
        disqualified_schemes.append(
            _node_decision(
                policy_graph,
                active_cgfmu_node,
                "DISQUALIFIED",
                "Loan exceeds CGFMU Rs 20,00,000 PMMY micro-unit ceiling.",
            )
        )

    if (
        not payload.existing_unit
        and payload.is_woman_owned
        and 1000000.0 < payload.loan_amount_inr <= 10000000.0
    ):
        eligible_schemes.append(
            _node_decision(
                policy_graph,
                "STAND_UP_INDIA_2026",
                "ELIGIBLE",
                "New greenfield enterprise above Rs 10,00,000 and up to Rs 1,00,00,000 qualifies under Stand-Up India.",
            )
        )
    else:
        sui_reasons: list[str] = []
        if payload.existing_unit:
            sui_reasons.append("strictly restricted to setting up new/greenfield enterprises")
        if payload.loan_amount_inr <= 1000000.0:
            sui_reasons.append(
                f"requested loan Rs {payload.loan_amount_inr:,.0f} is below >Rs 10.00 lakh minimum threshold"
            )
        disqualified_schemes.append(
            _node_decision(
                policy_graph,
                "STAND_UP_INDIA_2026",
                "DISQUALIFIED",
                "Disqualified: " + " and ".join(sui_reasons) + " (PIB PRID 2334978 & USQ 2243).",
            )
        )

    if payload.udyam_registered and payload.loan_amount_inr <= 500000.0:
        conditional_schemes.append(
            _node_decision(
                policy_graph,
                "CCME_5L_CARD",
                "CONDITIONAL_DRAFT",
                "Conditional / Draft Only: Customised Credit Card up to Rs 5 lakh for Udyam micro enterprises remains 'Not operationalised' in 333rd Parliamentary Standing Committee Report (March 2026).",
            )
        )
    else:
        ccme_reason = (
            "Udyam-registered micro enterprise prerequisite not satisfied and scheme remains Not operationalised."
            if not payload.udyam_registered
            else "Exceeds Rs 5,00,000 CCME limit and scheme remains Not operationalised."
        )
        disqualified_schemes.append(
            _node_decision(
                policy_graph,
                "CCME_5L_CARD",
                "DISQUALIFIED",
                ccme_reason,
            )
        )

    if not payload.existing_unit:
        conditional_schemes.append(
            _node_decision(
                policy_graph,
                "PMEGP_2_0_CONDITIONAL",
                "CONDITIONAL_DRAFT",
                "Margin money subsidy conditional on KVIC/DIC EDP project approval for new non-farm micro enterprise.",
            )
        )
    else:
        disqualified_schemes.append(
            _node_decision(
                policy_graph,
                "PMEGP_2_0_CONDITIONAL",
                "DISQUALIFIED",
                "PMEGP applies only to setting up of new micro enterprises, not expansion of an existing tailoring unit.",
            )
        )

    disqualified_schemes.append(
        _node_decision(
            policy_graph,
            "BUDGET_2CR_UNNOTIFIED",
            "BLOCKED_UNNOTIFIED",
            "HARD DO NOT ROUTE: Budget Rs 2 crore first-time women/SC/ST entrepreneur term-loan scheme remains 'Not operationalised' (EFC memorandum under examination per 333rd Standing Committee Report).",
        )
    )

    claims_to_verify = (
        payload.claimed_citations
        if payload.claimed_citations is not None
        else _build_default_node_citations(policy_graph, active_cgfmu_node)
    )
    verified_citations = [
        verify_claimed_citation(claim, source_texts) for claim in claims_to_verify
    ]

    valid_verified_cids = {
        vc.circular_id for vc in verified_citations if vc.verbatim_match
    }
    has_explanations = bool(
        payload.eligible_explanations or payload.disqualified_explanations
    )

    blocked_reasons: list[str] = []
    blocked_explanations: list[BlockedExplanationRecord] = []
    approved_eligible: list[EligibleExplanationInput] = []
    approved_disqualified: list[DisqualifiedExplanationInput] = []

    for vc in verified_citations:
        if not vc.verbatim_match:
            blocked_reasons.append(
                f"VERBATIM_MISMATCH: circular_id={vc.circular_id} clause_ref={vc.clause_ref}"
            )

    if has_explanations and payload.claimed_citations is not None and len(payload.claimed_citations) == 0:
        blocked_reasons.append(
            "EMPTY_CLAIMED_CITATIONS: Agent 4 explanations cannot render with an empty claimed_citations[] array."
        )
        for exp in payload.eligible_explanations:
            blocked_explanations.append(
                BlockedExplanationRecord(
                    scheme_id=exp.scheme_id,
                    circular_id=exp.circular_id,
                    block_reason="No claimed_citations provided",
                )
            )
        for exp in payload.disqualified_explanations:
            blocked_explanations.append(
                BlockedExplanationRecord(
                    scheme_id=exp.scheme_id,
                    circular_id=exp.circular_id,
                    block_reason="No claimed_citations provided",
                )
            )
    else:
        for exp in payload.eligible_explanations:
            if exp.circular_id in valid_verified_cids:
                approved_eligible.append(exp)
            else:
                reason = f"UNVERIFIED_LINKAGE: eligible explanation {exp.scheme_id} lacks verified verbatim match for {exp.circular_id}"
                blocked_reasons.append(reason)
                blocked_explanations.append(
                    BlockedExplanationRecord(
                        scheme_id=exp.scheme_id,
                        circular_id=exp.circular_id,
                        block_reason=reason,
                    )
                )

        for exp in payload.disqualified_explanations:
            if exp.circular_id in valid_verified_cids:
                approved_disqualified.append(exp)
            else:
                reason = f"UNVERIFIED_LINKAGE: disqualified explanation {exp.scheme_id} lacks verified verbatim match for {exp.circular_id}"
                blocked_reasons.append(reason)
                blocked_explanations.append(
                    BlockedExplanationRecord(
                        scheme_id=exp.scheme_id,
                        circular_id=exp.circular_id,
                        block_reason=reason,
                    )
                )

    rendering_blocked = bool(blocked_reasons)

    return PolicyVerifyResponse(
        case_id=payload.case_id,
        policy_as_of_date=payload.policy_as_of_date,
        active_cgfmu_node=active_cgfmu_node,
        superseded_cgfmu_node=superseded_cgfmu_node,
        cgfmu_fee_pct=cgfmu_fee_pct,
        cgfmu_dual_coverage_basis=cgfmu_dual_basis,
        eligible_schemes=eligible_schemes,
        conditional_schemes=conditional_schemes,
        disqualified_schemes=disqualified_schemes,
        mutual_exclusivity_check=exclusivity,
        verified_citations=verified_citations,
        rendering_blocked=rendering_blocked,
        blocked_reasons=blocked_reasons,
        approved_eligible_explanations=approved_eligible,
        approved_disqualified_explanations=approved_disqualified,
        blocked_explanations=blocked_explanations,
    )


@router.post("/policy/verify", response_model=PolicyVerifyResponse)
def verify_policy_endpoint(
    payload: PolicyVerifyRequest,
    store: StateStore = Depends(get_state_store),
) -> PolicyVerifyResponse:
    discard_if_revoked(case_id=payload.case_id, session_id=None, store=store)
    return evaluate_policy(payload=payload)
