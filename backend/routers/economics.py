"""Deterministic Tab 2 Amortizing Credit-Cost P&L & Officer Capacity Calculator."""

from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
FAIRNESS_AUDIT_PATH = REPO_ROOT / "data" / "generated" / "fairness_audit_results.json"

GuaranteeModelChoice = Literal[
    "CGTMSE_WOMEN_90", "CGFMU_POST_NOV2026", "CGFMU_PRE_NOV2026"
]

BADGE_MODELED = "MODELED (PENDING FIELD CALIBRATION)"
BADGE_FIELD_CALIBRATED = "FIELD-CALIBRATED (NOV–DEC 2026)"

GUARANTEE_PARAMS: dict[str, tuple[float, float, str]] = {
    "CGTMSE_WOMEN_90": (
        90.0,
        0.333,
        "CGTMSE Revamped CGS-I (90% Women Cover, ~0.333% Base AGF)",
    ),
    "CGFMU_POST_NOV2026": (
        72.75,
        0.75,
        "CGFMU Post-11 Nov 2026 (72.75% Effective Cover, 0.75% Fee, Dual Basis)",
    ),
    "CGFMU_PRE_NOV2026": (
        72.75,
        1.00,
        "CGFMU Pre-11 Nov 2026 (72.75% Effective Cover, 1.00% Legacy Fee)",
    ),
}

BASELINE_ENQUIRIES = 600.0
BASELINE_INCREMENTAL_LOANS = 150.0
BASELINE_HOURLY_RATE_INR = 750.0
BASELINE_LEGACY_HOURS = 5730.0
BASELINE_BHARATCREDIT_HOURS = 745.2
BASELINE_LEGACY_COST_LAKHS = 47.28
BASELINE_BHARATCREDIT_INTERNAL_COST_LAKHS = 6.8238
BASELINE_YEAR1_AVG_BALANCE_LAKHS = 219.0
BASELINE_LIFECYCLE_AVG_BALANCE_LAKHS = 237.0
BASELINE_STEADY_STATE_AVG_BALANCE_LAKHS = 450.0
BASELINE_VARIABLE_COGS_INR = 45960.0
SAAS_FEE_ANNUAL_INR = 180000.0
ORIGINATION_FEE_PER_LOAN_INR = 1200.0
CURING_FEE_PER_GRADUATION_INR = 200.0
FACILITATOR_ORIGINATION_INR = 800.0
FACILITATOR_CURING_INR = 200.0

router = APIRouter(prefix="/api/v1/economics", tags=["economics"])


def _r(value: float, places: int = 2) -> float:
    quant = Decimal("1") if places == 0 else Decimal("1." + "0" * places)
    return float(Decimal(str(value)).quantize(quant, rounding=ROUND_HALF_UP))


class BranchPnlRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    hourly_officer_rate_inr: float = Field(default=750.0, ge=300.0, le=2500.0)
    annual_enquiries: int = Field(default=600, ge=100, le=2000)
    npa_stress_pct: float = Field(default=4.0, ge=0.5, le=12.0)
    nii_spread_pct: float = Field(default=5.5, ge=2.0, le=12.0)
    selected_guarantee: GuaranteeModelChoice = "CGTMSE_WOMEN_90"
    field_calibrated: bool = False
    legacy_clean_hours_per_file: float = Field(default=11.50, gt=0.0)
    legacy_stalled_hours_per_file: float = Field(default=8.25, gt=0.0)
    bharatcredit_hours_per_file: float = Field(default=1.65, gt=0.0)


class FunnelReconciliation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    annual_enquiries: int
    direct_sanctioned: int
    edge_escalated: int
    edge_approved: int
    edge_declined: int
    deferred_coaching: int
    year2_pipeline_graduations: int
    hard_ineligible: int
    incomplete_revoked_dropoff: int
    reconciled_enquiry_sum: int
    total_disbursed_loans: int
    legacy_disbursed_loans: int
    incremental_disbursed_loans: int


class OfficerCapacitySummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    hourly_officer_rate_inr: float
    legacy_hours_per_year: float
    bharatcredit_hours_per_year: float
    hours_freed_per_year: float
    hours_freed_pct: float
    legacy_cost_lakhs: float
    bharatcredit_internal_cost_lakhs: float
    re_paid_platform_and_facilitator_fees_lakhs: float
    net_officer_capacity_freed_lakhs: float
    legacy_unit_cost_inr: float
    bharatcredit_unit_cost_inr: float
    unit_cost_reduction_pct: float


class CohortCreditEconomics(BaseModel):
    model_config = ConfigDict(extra="forbid")

    horizon_label: str
    avg_incremental_balance_crores: float
    nii_lakhs: float
    net_credit_loss_lakhs: float
    guarantee_fee_lakhs: float
    net_credit_profit_lakhs: float
    total_branch_value_lakhs: float


class SteadyStateReference(BaseModel):
    model_config = ConfigDict(extra="forbid")

    footnote_disclaimer: str
    avg_balance_crores: float
    cgtmse_net_credit_profit_lakhs: float
    cgtmse_total_lakhs: float
    cgfmu_post_nov2026_net_credit_profit_lakhs: float
    cgfmu_post_nov2026_total_lakhs: float
    cgfmu_pre_nov2026_total_lakhs: float


class PlatformMarginSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    saas_fee_lakhs: float
    origination_fee_lakhs: float
    curing_fee_lakhs: float
    gross_billings_lakhs: float
    facilitator_pass_through_lakhs: float
    platform_net_revenue_lakhs: float
    variable_api_llm_cogs_inr: float
    platform_gross_profit_inr: float
    gross_margin_on_gross_billings_pct: float
    gross_margin_on_gross_billings_exact_pct: float
    gross_margin_on_net_revenue_pct: float


class InjectedDistortions(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rural_revenue_deflation_pct: float
    rural_seasonal_variance_inflation_pct: float
    rural_women_ntc_share_pct: float
    urban_men_ntc_share_pct: float


class FairnessGroupMetric(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str
    baseline_selection_rate_unprivileged: float
    baseline_selection_rate_privileged: float
    baseline_dir: float
    bcri_selection_rate_unprivileged: float
    bcri_selection_rate_privileged: float
    bcri_dir: float
    passes_guardrail: bool


class FairnessGroups(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rural_vs_urban: FairnessGroupMetric
    women_vs_men: FairnessGroupMetric


class FairnessSummaryStats(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mean_bcri_score: float
    overall_baseline_pass_rate: float
    overall_bcri_pass_rate: float


class FairnessAuditResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provenance_badge: Literal["ILLUSTRATIVE (SYNTHETIC)"]
    sample_size: int
    seed: int
    guardrail_dir_threshold: float
    injected_distortions: InjectedDistortions
    groups: FairnessGroups
    summary_stats: FairnessSummaryStats
    disclaimer: str


class BranchPnlResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    roi_calibration_badge: Literal[
        "MODELED (PENDING FIELD CALIBRATION)",
        "FIELD-CALIBRATED (NOV–DEC 2026)",
    ]
    field_calibrated: bool
    selected_guarantee: GuaranteeModelChoice
    guarantee_label: str
    guarantee_cover_pct: float
    guarantee_fee_pct: float
    npa_stress_pct: float
    nii_spread_pct: float
    actual_psb_npa_reference_pct: float
    funnel: FunnelReconciliation
    officer_capacity: OfficerCapacitySummary
    single_cohort_year1: CohortCreditEconomics
    single_cohort_lifecycle_36m: CohortCreditEconomics
    headline_single_cohort_range_lakhs: str
    steady_state_reference: SteadyStateReference
    platform_margins: PlatformMarginSummary


def _compute_cohort_slice(
    *,
    horizon_label: str,
    avg_balance_lakhs: float,
    nii_spread_pct: float,
    npa_stress_pct: float,
    cover_pct: float,
    fee_pct: float,
    net_officer_capacity_lakhs: float,
) -> CohortCreditEconomics:
    retention_ratio = (100.0 - cover_pct) / 100.0
    nii_raw = avg_balance_lakhs * (nii_spread_pct / 100.0)
    net_loss_raw = avg_balance_lakhs * (npa_stress_pct / 100.0) * retention_ratio
    fee_raw = avg_balance_lakhs * (fee_pct / 100.0)
    net_profit = _r(nii_raw - net_loss_raw - fee_raw, 2)
    total_val = _r(net_officer_capacity_lakhs + net_profit, 2)
    return CohortCreditEconomics(
        horizon_label=horizon_label,
        avg_incremental_balance_crores=_r(avg_balance_lakhs / 100.0, 2),
        nii_lakhs=_r(nii_raw, 2),
        net_credit_loss_lakhs=_r(net_loss_raw, 2),
        guarantee_fee_lakhs=_r(fee_raw, 2),
        net_credit_profit_lakhs=net_profit,
        total_branch_value_lakhs=total_val,
    )


def compute_branch_pnl(payload: BranchPnlRequest) -> BranchPnlResponse:
    enq = payload.annual_enquiries
    direct_sanctioned = int(_r(enq * 0.60, 0))
    edge_escalated = int(_r(enq * 0.08, 0))
    edge_approved = int(_r(edge_escalated * (30.0 / 48.0), 0))
    edge_declined = edge_escalated - edge_approved
    deferred_coaching = int(_r(enq * 0.20, 0))
    year2_graduations = int(_r(deferred_coaching * 0.50, 0))
    hard_ineligible = int(_r(enq * 0.07, 0))
    incomplete_dropoff = enq - (
        direct_sanctioned + edge_escalated + deferred_coaching + hard_ineligible
    )
    reconciled_sum = (
        direct_sanctioned
        + edge_escalated
        + deferred_coaching
        + hard_ineligible
        + incomplete_dropoff
    )
    if reconciled_sum != enq:
        raise ValueError(f"Funnel reconciliation mismatch: {reconciled_sum} != {enq}")

    total_disbursed = direct_sanctioned + edge_approved
    legacy_disbursed = max(1, int(_r(enq * 0.40, 0)))
    incremental_disbursed = max(0, total_disbursed - legacy_disbursed)

    funnel = FunnelReconciliation(
        annual_enquiries=enq,
        direct_sanctioned=direct_sanctioned,
        edge_escalated=edge_escalated,
        edge_approved=edge_approved,
        edge_declined=edge_declined,
        deferred_coaching=deferred_coaching,
        year2_pipeline_graduations=year2_graduations,
        hard_ineligible=hard_ineligible,
        incomplete_revoked_dropoff=incomplete_dropoff,
        reconciled_enquiry_sum=reconciled_sum,
        total_disbursed_loans=total_disbursed,
        legacy_disbursed_loans=legacy_disbursed,
        incremental_disbursed_loans=incremental_disbursed,
    )

    enq_scale = enq / BASELINE_ENQUIRIES
    rate_scale = payload.hourly_officer_rate_inr / BASELINE_HOURLY_RATE_INR

    legacy_hours = _r(
        legacy_disbursed * payload.legacy_clean_hours_per_file
        + (enq - legacy_disbursed) * payload.legacy_stalled_hours_per_file,
        1,
    )
    bc_hours = _r(
        BASELINE_BHARATCREDIT_HOURS
        * enq_scale
        * (payload.bharatcredit_hours_per_file / 1.65),
        1,
    )
    hours_freed = _r(legacy_hours - bc_hours, 1)
    hours_freed_pct = _r((hours_freed / legacy_hours) * 100.0, 1) if legacy_hours > 0 else 0.0

    legacy_cost_raw = (
        BASELINE_LEGACY_COST_LAKHS
        * (legacy_hours / BASELINE_LEGACY_HOURS)
        * rate_scale
    )
    bc_internal_cost_raw = (
        BASELINE_BHARATCREDIT_INTERNAL_COST_LAKHS
        * (bc_hours / BASELINE_BHARATCREDIT_HOURS)
        * rate_scale
    )
    legacy_cost_lakhs = _r(legacy_cost_raw, 2)
    bc_internal_cost_lakhs = _r(bc_internal_cost_raw, 2)

    origination_fee_inr = ORIGINATION_FEE_PER_LOAN_INR * total_disbursed
    curing_fee_inr = CURING_FEE_PER_GRADUATION_INR * year2_graduations
    gross_billings_inr = SAAS_FEE_ANNUAL_INR + origination_fee_inr + curing_fee_inr
    facilitator_pass_inr = (
        FACILITATOR_ORIGINATION_INR * total_disbursed
        + FACILITATOR_CURING_INR * year2_graduations
    )
    platform_net_rev_inr = gross_billings_inr - facilitator_pass_inr
    variable_cogs_inr = _r(BASELINE_VARIABLE_COGS_INR * enq_scale, 2)
    platform_gross_profit_inr = _r(platform_net_rev_inr - variable_cogs_inr, 2)
    gross_billings_lakhs = _r(gross_billings_inr / 100000.0, 2)

    gross_margin_billings_ratio = (
        platform_gross_profit_inr / gross_billings_inr if gross_billings_inr > 0 else 0.0
    )
    gross_margin_billings_pct = _r(_r(gross_margin_billings_ratio, 2) * 100.0, 1)
    gross_margin_billings_exact_pct = _r(gross_margin_billings_ratio * 100.0, 2)
    gross_margin_net_rev_pct = (
        _r((platform_gross_profit_inr / platform_net_rev_inr) * 100.0, 1)
        if platform_net_rev_inr > 0
        else 0.0
    )

    platform_margins = PlatformMarginSummary(
        saas_fee_lakhs=_r(SAAS_FEE_ANNUAL_INR / 100000.0, 2),
        origination_fee_lakhs=_r(origination_fee_inr / 100000.0, 2),
        curing_fee_lakhs=_r(curing_fee_inr / 100000.0, 2),
        gross_billings_lakhs=gross_billings_lakhs,
        facilitator_pass_through_lakhs=_r(facilitator_pass_inr / 100000.0, 2),
        platform_net_revenue_lakhs=_r(platform_net_rev_inr / 100000.0, 2),
        variable_api_llm_cogs_inr=variable_cogs_inr,
        platform_gross_profit_inr=platform_gross_profit_inr,
        gross_margin_on_gross_billings_pct=gross_margin_billings_pct,
        gross_margin_on_gross_billings_exact_pct=gross_margin_billings_exact_pct,
        gross_margin_on_net_revenue_pct=gross_margin_net_rev_pct,
    )

    net_capacity_lakhs = _r(
        legacy_cost_lakhs - bc_internal_cost_lakhs - gross_billings_lakhs, 2
    )
    legacy_unit_cost_inr = _r((legacy_cost_raw * 100000.0) / legacy_disbursed, 0)
    bc_unit_cost_inr = _r(
        ((bc_internal_cost_raw + (gross_billings_inr / 100000.0)) * 100000.0)
        / max(1, total_disbursed),
        0,
    )
    unit_cost_reduction_pct = (
        _r(((legacy_unit_cost_inr - bc_unit_cost_inr) / legacy_unit_cost_inr) * 100.0, 1)
        if legacy_unit_cost_inr > 0
        else 0.0
    )

    officer_capacity = OfficerCapacitySummary(
        hourly_officer_rate_inr=payload.hourly_officer_rate_inr,
        legacy_hours_per_year=legacy_hours,
        bharatcredit_hours_per_year=bc_hours,
        hours_freed_per_year=hours_freed,
        hours_freed_pct=hours_freed_pct,
        legacy_cost_lakhs=legacy_cost_lakhs,
        bharatcredit_internal_cost_lakhs=bc_internal_cost_lakhs,
        re_paid_platform_and_facilitator_fees_lakhs=gross_billings_lakhs,
        net_officer_capacity_freed_lakhs=net_capacity_lakhs,
        legacy_unit_cost_inr=legacy_unit_cost_inr,
        bharatcredit_unit_cost_inr=bc_unit_cost_inr,
        unit_cost_reduction_pct=unit_cost_reduction_pct,
    )

    cover_pct, fee_pct, guarantee_label = GUARANTEE_PARAMS[payload.selected_guarantee]
    inc_scale = incremental_disbursed / BASELINE_INCREMENTAL_LOANS

    year1 = _compute_cohort_slice(
        horizon_label="Year-1 Amortizing Avg. Balance",
        avg_balance_lakhs=BASELINE_YEAR1_AVG_BALANCE_LAKHS * inc_scale,
        nii_spread_pct=payload.nii_spread_pct,
        npa_stress_pct=payload.npa_stress_pct,
        cover_pct=cover_pct,
        fee_pct=fee_pct,
        net_officer_capacity_lakhs=net_capacity_lakhs,
    )
    lifecycle = _compute_cohort_slice(
        horizon_label="36-Month Lifecycle Avg. Balance",
        avg_balance_lakhs=BASELINE_LIFECYCLE_AVG_BALANCE_LAKHS * inc_scale,
        nii_spread_pct=payload.nii_spread_pct,
        npa_stress_pct=payload.npa_stress_pct,
        cover_pct=cover_pct,
        fee_pct=fee_pct,
        net_officer_capacity_lakhs=net_capacity_lakhs,
    )

    ss_bal_lakhs = BASELINE_STEADY_STATE_AVG_BALANCE_LAKHS * inc_scale
    ss_cgtmse = _compute_cohort_slice(
        horizon_label="Steady-State CGTMSE",
        avg_balance_lakhs=ss_bal_lakhs,
        nii_spread_pct=payload.nii_spread_pct,
        npa_stress_pct=payload.npa_stress_pct,
        cover_pct=GUARANTEE_PARAMS["CGTMSE_WOMEN_90"][0],
        fee_pct=GUARANTEE_PARAMS["CGTMSE_WOMEN_90"][1],
        net_officer_capacity_lakhs=net_capacity_lakhs,
    )
    ss_cgfmu_post = _compute_cohort_slice(
        horizon_label="Steady-State CGFMU Post-Nov 2026",
        avg_balance_lakhs=ss_bal_lakhs,
        nii_spread_pct=payload.nii_spread_pct,
        npa_stress_pct=payload.npa_stress_pct,
        cover_pct=GUARANTEE_PARAMS["CGFMU_POST_NOV2026"][0],
        fee_pct=GUARANTEE_PARAMS["CGFMU_POST_NOV2026"][1],
        net_officer_capacity_lakhs=net_capacity_lakhs,
    )
    ss_cgfmu_pre = _compute_cohort_slice(
        horizon_label="Steady-State CGFMU Pre-Nov 2026",
        avg_balance_lakhs=ss_bal_lakhs,
        nii_spread_pct=payload.nii_spread_pct,
        npa_stress_pct=payload.npa_stress_pct,
        cover_pct=GUARANTEE_PARAMS["CGFMU_PRE_NOV2026"][0],
        fee_pct=GUARANTEE_PARAMS["CGFMU_PRE_NOV2026"][1],
        net_officer_capacity_lakhs=net_capacity_lakhs,
    )

    steady_state = SteadyStateReference(
        footnote_disclaimer=(
            "Secondary steady-state maturity reference only (not Year-1 headline); "
            "assumes full multi-cohort overlapping book at steady-state average balance."
        ),
        avg_balance_crores=_r(ss_bal_lakhs / 100.0, 2),
        cgtmse_net_credit_profit_lakhs=ss_cgtmse.net_credit_profit_lakhs,
        cgtmse_total_lakhs=ss_cgtmse.total_branch_value_lakhs,
        cgfmu_post_nov2026_net_credit_profit_lakhs=ss_cgfmu_post.net_credit_profit_lakhs,
        cgfmu_post_nov2026_total_lakhs=ss_cgfmu_post.total_branch_value_lakhs,
        cgfmu_pre_nov2026_total_lakhs=ss_cgfmu_pre.total_branch_value_lakhs,
    )

    badge: Literal[
        "MODELED (PENDING FIELD CALIBRATION)",
        "FIELD-CALIBRATED (NOV–DEC 2026)",
    ] = BADGE_FIELD_CALIBRATED if payload.field_calibrated else BADGE_MODELED

    return BranchPnlResponse(
        roi_calibration_badge=badge,
        field_calibrated=payload.field_calibrated,
        selected_guarantee=payload.selected_guarantee,
        guarantee_label=guarantee_label,
        guarantee_cover_pct=cover_pct,
        guarantee_fee_pct=fee_pct,
        npa_stress_pct=payload.npa_stress_pct,
        nii_spread_pct=payload.nii_spread_pct,
        actual_psb_npa_reference_pct=2.05,
        funnel=funnel,
        officer_capacity=officer_capacity,
        single_cohort_year1=year1,
        single_cohort_lifecycle_36m=lifecycle,
        headline_single_cohort_range_lakhs=(
            f"₹{year1.total_branch_value_lakhs:.2f}L–₹{lifecycle.total_branch_value_lakhs:.2f}L/branch/yr"
        ),
        steady_state_reference=steady_state,
        platform_margins=platform_margins,
    )


@router.post("/pnl", response_model=BranchPnlResponse)
def branch_pnl_endpoint(payload: BranchPnlRequest) -> BranchPnlResponse:
    return compute_branch_pnl(payload)


def load_fairness_audit_results(
    results_path: Path | None = None,
) -> FairnessAuditResponse:
    target = results_path or FAIRNESS_AUDIT_PATH
    if not target.is_file():
        raise HTTPException(
            status_code=503,
            detail={
                "error_code": "FAIRNESS_ARTIFACT_MISSING",
                "message": (
                    f"Pre-computed offline fairness artifact not found at {target}. "
                    "Run scripts/fairness_audit.py offline to generate it."
                ),
            },
        )
    raw = json.loads(target.read_text(encoding="utf-8"))
    return FairnessAuditResponse.model_validate(raw)


@router.get("/fairness-audit", response_model=FairnessAuditResponse)
def fairness_audit_endpoint() -> FairnessAuditResponse:
    return load_fairness_audit_results()
