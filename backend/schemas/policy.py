"""Strict Pydantic v2 schemas for Tool B Temporal Policy Graph & Verbatim Citation Checker."""

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class ClaimedCitationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    circular_id: str = Field(..., min_length=1)
    clause_ref: str = Field(..., min_length=1)
    verbatim_excerpt: str = Field(..., min_length=1)


class EligibleExplanationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scheme_id: str = Field(..., min_length=1)
    plain_kannada: str = Field(..., min_length=1)
    plain_english: str = Field(..., min_length=1)
    circular_id: str = Field(..., min_length=1)


class DisqualifiedExplanationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scheme_id: str = Field(..., min_length=1)
    reason_kannada: str = Field(..., min_length=1)
    reason_english: str = Field(..., min_length=1)
    circular_id: str = Field(..., min_length=1)


class PolicyVerifyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(..., min_length=1)
    policy_as_of_date: Literal["2026-11-01", "2026-11-15"] = "2026-11-15"
    loan_amount_inr: float = Field(default=300000.0, gt=0.0)
    existing_unit: bool = True
    is_woman_owned: bool = True
    udyam_registered: bool = True
    requested_guarantees: list[str] = Field(default_factory=list)
    claimed_citations: list[ClaimedCitationInput] | None = None
    eligible_explanations: list[EligibleExplanationInput] = Field(default_factory=list)
    disqualified_explanations: list[DisqualifiedExplanationInput] = Field(
        default_factory=list
    )


class VerifiedCitationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    circular_id: str
    clause_ref: str
    verbatim_excerpt: str
    source_file: str | None
    verbatim_match: bool


class SchemePolicyDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scheme_id: str
    name: str
    status: Literal[
        "ELIGIBLE", "CONDITIONAL_DRAFT", "DISQUALIFIED", "BLOCKED_UNNOTIFIED"
    ]
    effective_from: str
    fee_pct: float | None = None
    cover_pct: float | None = None
    dual_coverage_basis: bool | None = None
    udyam_required: bool
    circular_id: str
    reason: str


class MutualExclusivityCheck(BaseModel):
    model_config = ConfigDict(extra="forbid")

    requested_guarantees: list[str]
    resolved_nodes: list[str]
    reciprocal_pairs_checked: list[tuple[str, str]]
    mutual_exclusivity_violation: bool
    conflict_reason: str | None = None


class BlockedExplanationRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scheme_id: str
    circular_id: str
    block_reason: str


class PolicyVerifyResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str
    policy_as_of_date: Literal["2026-11-01", "2026-11-15"]
    active_cgfmu_node: Literal["CGFMU_PRE_NOV2026", "CGFMU_POST_NOV2026"]
    superseded_cgfmu_node: Literal["CGFMU_PRE_NOV2026"] | None
    cgfmu_fee_pct: float
    cgfmu_dual_coverage_basis: bool
    eligible_schemes: list[SchemePolicyDecision]
    conditional_schemes: list[SchemePolicyDecision]
    disqualified_schemes: list[SchemePolicyDecision]
    mutual_exclusivity_check: MutualExclusivityCheck
    verified_citations: list[VerifiedCitationResult]
    rendering_blocked: bool
    blocked_reasons: list[str]
    approved_eligible_explanations: list[EligibleExplanationInput]
    approved_disqualified_explanations: list[DisqualifiedExplanationInput]
    blocked_explanations: list[BlockedExplanationRecord]
