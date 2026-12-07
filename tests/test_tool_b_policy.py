"""Tests for Tool B NetworkX Temporal Policy Graph, Exclusivity, Verbatim & Linkage Gate."""

from datetime import datetime, timedelta
from pathlib import Path

from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest

from backend.main import app
from backend.schemas.policy import (
    ClaimedCitationInput,
    DisqualifiedExplanationInput,
    EligibleExplanationInput,
    PolicyVerifyRequest,
)
from backend.state_store import StateStore
from backend.tools.tool_a_consent import (
    IST,
    get_cognis_purger,
    get_state_store,
    make_default_cognis_purger,
)
from backend.tools.tool_b_policy import (
    load_citations_manifest,
    load_temporal_policy_graph,
    verify_claimed_citation,
    _load_normalized_source_texts,
)

EXPECTED_NODES = {
    "CGFMU_PRE_NOV2026",
    "CGFMU_POST_NOV2026",
    "CGTMSE_CGS1_WOMEN_90",
    "PMMY_KISHORE",
    "RBI_COLLATERAL_FREE_20L",
    "STAND_UP_INDIA_2026",
    "CCME_5L_CARD",
    "PMEGP_2_0_CONDITIONAL",
    "BUDGET_2CR_UNNOTIFIED",
}


@pytest.fixture()
def isolated_client(tmp_path: Path):
    store = StateStore(db_path=tmp_path / "policy_test.db")
    app.dependency_overrides[get_state_store] = lambda: store
    app.dependency_overrides[get_cognis_purger] = lambda: make_default_cognis_purger(store)
    try:
        yield TestClient(app), store
    finally:
        app.dependency_overrides.clear()


def _grant_active_consent(client: TestClient, case_id: str, consent_id: str) -> None:
    expires = (datetime.now(IST) + timedelta(hours=1)).isoformat()
    response = client.post(
        "/api/v1/tools/a/consent/grant",
        json={
            "case_id": case_id,
            "owner_id": "OWNER-SAVITHA-01",
            "session_id": f"SESS-{case_id}",
            "consent_artefact_id": consent_id,
            "purpose_code": "103",
            "fetch_type": "ONETIME",
            "expires_at_ist": expires,
            "sahamati_flags": {
                "CC016_revocable": True,
                "CC017_data_life_separated": True,
                "CC032_no_wrapper_consent": True,
            },
        },
    )
    assert response.status_code == 200


def test_graph_loads_all_nine_nodes_supersedes_and_symmetric_edges() -> None:
    graph = load_temporal_policy_graph()
    assert set(graph.nodes) == EXPECTED_NODES
    assert len(graph.nodes) == 9

    sup_edge = graph.get_edge_data("CGFMU_POST_NOV2026", "CGFMU_PRE_NOV2026")
    assert sup_edge is not None
    assert sup_edge["relation"] == "SUPERSEDES"
    assert sup_edge["effective_date"] == "2026-11-11"
    assert sup_edge["circular_id"] == "PIB_PRID_2334976"

    for cgfmu_node in ("CGFMU_POST_NOV2026", "CGFMU_PRE_NOV2026"):
        fwd = graph.get_edge_data("CGTMSE_CGS1_WOMEN_90", cgfmu_node)
        rev = graph.get_edge_data(cgfmu_node, "CGTMSE_CGS1_WOMEN_90")
        assert fwd is not None and fwd["relation"] == "MUTUALLY_EXCLUSIVE_WITH"
        assert rev is not None and rev["relation"] == "MUTUALLY_EXCLUSIVE_WITH"


def test_all_graph_node_excerpts_match_local_citations_verbatim() -> None:
    graph = load_temporal_policy_graph()
    manifest = load_citations_manifest()
    source_texts = _load_normalized_source_texts(manifest)

    for node_id, attrs in graph.nodes(data=True):
        circular_id = attrs["circular_id"]
        excerpts = attrs["verbatim_excerpts"]
        assert len(excerpts) >= 1, f"{node_id} must declare verbatim_excerpts"
        for idx, excerpt in enumerate(excerpts, start=1):
            result = verify_claimed_citation(
                ClaimedCitationInput(
                    circular_id=circular_id,
                    clause_ref=f"{node_id}_EX_{idx}",
                    verbatim_excerpt=excerpt,
                ),
                source_texts,
            )
            assert result.verbatim_match is True, (
                f"Expected exact verbatim match for {node_id} excerpt #{idx} in {circular_id}"
            )


def test_temporal_supersedes_toggle_nov01_vs_nov15(
    isolated_client: tuple[TestClient, StateStore],
) -> None:
    client, _ = isolated_client

    nov01_resp = client.post(
        "/api/v1/tools/b/policy/verify",
        json={"case_id": "SAV_NOV01", "policy_as_of_date": "2026-11-01"},
    )
    assert nov01_resp.status_code == 200
    nov01 = nov01_resp.json()
    assert nov01["active_cgfmu_node"] == "CGFMU_PRE_NOV2026"
    assert nov01["superseded_cgfmu_node"] is None
    assert nov01["cgfmu_fee_pct"] == 1.0
    assert nov01["cgfmu_dual_coverage_basis"] is False

    nov15_resp = client.post(
        "/api/v1/tools/b/policy/verify",
        json={"case_id": "SAV_NOV15", "policy_as_of_date": "2026-11-15"},
    )
    assert nov15_resp.status_code == 200
    nov15 = nov15_resp.json()
    assert nov15["active_cgfmu_node"] == "CGFMU_POST_NOV2026"
    assert nov15["superseded_cgfmu_node"] == "CGFMU_PRE_NOV2026"
    assert nov15["cgfmu_fee_pct"] == 0.75
    assert nov15["cgfmu_dual_coverage_basis"] is True


def test_savitha_eligibility_disqualifications_and_missing_udyam_fallback(
    isolated_client: tuple[TestClient, StateStore],
) -> None:
    client, _ = isolated_client

    sav_ok = client.post(
        "/api/v1/tools/b/policy/verify",
        json={
            "case_id": "SAV_ELIG_OK",
            "policy_as_of_date": "2026-11-15",
            "loan_amount_inr": 300000.0,
            "existing_unit": True,
            "is_woman_owned": True,
            "udyam_registered": True,
        },
    ).json()
    elig_ids = {s["scheme_id"] for s in sav_ok["eligible_schemes"]}
    cond_ids = {s["scheme_id"] for s in sav_ok["conditional_schemes"]}
    disq_ids = {s["scheme_id"] for s in sav_ok["disqualified_schemes"]}

    assert {
        "PMMY_KISHORE",
        "RBI_COLLATERAL_FREE_20L",
        "CGTMSE_CGS1_WOMEN_90",
        "CGFMU_POST_NOV2026",
    }.issubset(elig_ids)
    assert "CCME_5L_CARD" in cond_ids
    assert {
        "STAND_UP_INDIA_2026",
        "PMEGP_2_0_CONDITIONAL",
        "BUDGET_2CR_UNNOTIFIED",
    }.issubset(disq_ids)
    assert sav_ok["rendering_blocked"] is False

    sav_no_udyam = client.post(
        "/api/v1/tools/b/policy/verify",
        json={
            "case_id": "SAV_NO_UDYAM",
            "policy_as_of_date": "2026-11-15",
            "loan_amount_inr": 300000.0,
            "existing_unit": True,
            "is_woman_owned": True,
            "udyam_registered": False,
        },
    ).json()
    no_udyam_elig = {s["scheme_id"] for s in sav_no_udyam["eligible_schemes"]}
    no_udyam_disq = {s["scheme_id"] for s in sav_no_udyam["disqualified_schemes"]}
    assert "CGFMU_POST_NOV2026" in no_udyam_elig
    assert "CGTMSE_CGS1_WOMEN_90" in no_udyam_disq
    assert "CCME_5L_CARD" in no_udyam_disq


@pytest.mark.parametrize(
    "conflicting_pair",
    [
        ["CGTMSE_WOMEN_90", "CGFMU_POST_NOV2026"],
        ["CGFMU_POST_NOV2026", "CGTMSE_WOMEN_90"],
        ["CGTMSE_CGS1_WOMEN_90", "CGFMU_PRE_NOV2026"],
        ["CGFMU_PRE_NOV2026", "CGTMSE_CGS1_WOMEN_90"],
    ],
)
def test_symmetric_mutual_exclusivity_blocks_simultaneous_guarantees(
    isolated_client: tuple[TestClient, StateStore],
    conflicting_pair: list[str],
) -> None:
    client, _ = isolated_client
    resp = client.post(
        "/api/v1/tools/b/policy/verify",
        json={
            "case_id": "SAV_CONFLICT_GUAR",
            "policy_as_of_date": "2026-11-15",
            "requested_guarantees": conflicting_pair,
        },
    )
    assert resp.status_code == 409
    detail = resp.json()["detail"]
    assert detail["error_code"] == "MUTUALLY_EXCLUSIVE_GUARANTEES"
    assert detail["mutual_exclusivity_check"]["mutual_exclusivity_violation"] is True


def test_verbatim_fabrication_and_empty_citations_block_rendering(
    isolated_client: tuple[TestClient, StateStore],
) -> None:
    client, _ = isolated_client

    fabricated_resp = client.post(
        "/api/v1/tools/b/policy/verify",
        json={
            "case_id": "SAV_FABRICATED_QUOTE",
            "policy_as_of_date": "2026-11-15",
            "claimed_citations": [
                {
                    "circular_id": "PIB_PRID_2334976",
                    "clause_ref": "FAKE_CLAUSE",
                    "verbatim_excerpt": "Completely invented 0.20% zero-interest grant forever.",
                }
            ],
            "eligible_explanations": [
                {
                    "scheme_id": "CGFMU_POST_NOV2026",
                    "plain_kannada": "ಸಿಜಿಎಫ್‌ಎಂಯು ಶೇ 0.75 ಶುಲ್ಕ.",
                    "plain_english": "CGFMU charge reduced to 0.75%.",
                    "circular_id": "PIB_PRID_2334976",
                }
            ],
        },
    )
    assert fabricated_resp.status_code == 200
    fab_data = fabricated_resp.json()
    assert fab_data["verified_citations"][0]["verbatim_match"] is False
    assert fab_data["rendering_blocked"] is True
    assert fab_data["approved_eligible_explanations"] == []
    assert len(fab_data["blocked_explanations"]) == 1

    empty_cit_resp = client.post(
        "/api/v1/tools/b/policy/verify",
        json={
            "case_id": "SAV_EMPTY_CITS",
            "claimed_citations": [],
            "disqualified_explanations": [
                {
                    "scheme_id": "STAND_UP_INDIA_2026",
                    "reason_kannada": "ಹೊಸ ಗ್ರೀನ್‌ಫೀಲ್ಡ್ ಉದ್ಯಮಗಳಿಗೆ ಮಾತ್ರ.",
                    "reason_english": "Restricted to greenfield > Rs 10L.",
                    "circular_id": "PIB_PRID_2334978",
                }
            ],
        },
    )
    assert empty_cit_resp.status_code == 200
    empty_data = empty_cit_resp.json()
    assert empty_data["rendering_blocked"] is True
    assert empty_data["approved_disqualified_explanations"] == []
    assert "EMPTY_CLAIMED_CITATIONS" in empty_data["blocked_reasons"][0]

    valid_linked_resp = client.post(
        "/api/v1/tools/b/policy/verify",
        json={
            "case_id": "SAV_VALID_LINKED",
            "claimed_citations": [
                {
                    "circular_id": "PIB_PRID_2334976",
                    "clause_ref": "Guarantee Fee",
                    "verbatim_excerpt": "Guarantee Fee: Decrease in guarantee fee from @1% p.a. to @ 0.75% p.a.",
                }
            ],
            "eligible_explanations": [
                {
                    "scheme_id": "CGFMU_POST_NOV2026",
                    "plain_kannada": "ನವೆಂಬರ್ 11, 2026ರ ನಂತರ ಸಿಜಿಎಫ್‌ಎಂಯು ಶುಲ್ಕ ಶೇ 0.75.",
                    "plain_english": "Post-11 Nov 2026 CGFMU guarantee fee reduced to 0.75% p.a.",
                    "circular_id": "PIB_PRID_2334976",
                }
            ],
        },
    )
    assert valid_linked_resp.status_code == 200
    ok_data = valid_linked_resp.json()
    assert ok_data["verified_citations"][0]["verbatim_match"] is True
    assert ok_data["rendering_blocked"] is False
    assert len(ok_data["approved_eligible_explanations"]) == 1


def test_agent4_cannot_self_attest_verbatim_verified_and_revocation_blocks_403(
    isolated_client: tuple[TestClient, StateStore],
) -> None:
    with pytest.raises(ValidationError):
        ClaimedCitationInput(
            circular_id="PIB_PRID_2334976",
            clause_ref="Fee",
            verbatim_excerpt="Guarantee Fee: Decrease in guarantee fee from @1% p.a. to @ 0.75% p.a.",
            verbatim_verified=True,
        )

    client, _ = isolated_client
    http_422 = client.post(
        "/api/v1/tools/b/policy/verify",
        json={
            "case_id": "SAV_AUTH_LOCK",
            "claimed_citations": [
                {
                    "circular_id": "PIB_PRID_2334976",
                    "clause_ref": "Fee",
                    "verbatim_excerpt": "Guarantee Fee",
                    "verbatim_match": True,
                }
            ],
        },
    )
    assert http_422.status_code == 422

    case_id = "SAV_REVOKED_B"
    consent_id = "CONSENT-SAV-REV-B"
    _grant_active_consent(client, case_id=case_id, consent_id=consent_id)
    revoke_resp = client.post(
        "/api/v1/tools/a/consent/revoke-purge",
        json={
            "consent_artefact_id": consent_id,
            "case_id": case_id,
            "owner_id": "OWNER-SAVITHA-01",
            "session_id": f"SESS-{case_id}",
        },
    )
    assert revoke_resp.status_code == 200

    blocked_resp = client.post(
        "/api/v1/tools/b/policy/verify",
        json={"case_id": case_id, "policy_as_of_date": "2026-11-15"},
    )
    assert blocked_resp.status_code == 403
    assert blocked_resp.json()["detail"]["error_code"] == "CONSENT_REVOKED"
