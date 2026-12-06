"""Deterministic Tool D: 12-Feature BCRI Scorecard & Counterfactual Engine."""

from typing import Literal
from fastapi import APIRouter, Depends
import numpy as np

from backend.schemas.bcri import (
    BCRIFeatureAttribution,
    BCRIFeatures,
    BCRIInput,
    BCRIOutput,
    CounterfactualMilestone,
    CounterfactualOutput,
)
from backend.schemas.cashflow import CashflowInput
from backend.state_store import StateStore
from backend.tools.tool_a_consent import discard_if_revoked, get_state_store
from backend.tools.tool_c_cashflow import evaluate_cashflow

BCRI_DISCLAIMER = (
    "BCRI (0-100) measures alternative cashflow readiness for branch packaging — "
    "it is NOT a Credit Bureau / CIBIL score or a calibrated probability-of-default model. "
    "Phase 1 uses transparent expert-assigned heuristic priors; protected attributes "
    "(Gender, Caste, Religion, District) are strictly excluded."
)

POPULATION_MEDIAN_FEATURES = BCRIFeatures(
    x1_seasonality_adj_cv=0.30,
    x2_active_days_ratio=0.55,
    x3_net_operating_margin=0.22,
    x4_median_amb_emi_ratio=1.10,
    x5_inward_bounces_12m=0,
    x6_business_personal_sep=0.60,
    x7_upi_entropy=0.55,
    x8_repeat_customer_ratio=0.35,
    x9_ledger_alignment_lambda=0.65,
    x10_utility_regularity=0.80,
    x11_core_dscr_raw=1.35,
    x12_bureau_or_ntc_subscore=0.60,
)

LINEAR_FEATURE_SPECS: list[tuple[str, str, str, int, float, float, bool]] = [
    ("x1", "x1_seasonality_adj_cv", "Seasonality-Adjusted CV", 10, 0.60, 0.10, True),
    ("x2", "x2_active_days_ratio", "Active Transacting Days Ratio", 8, 0.20, 0.85, False),
    ("x3", "x3_net_operating_margin", "Net Operating Margin (after informal int.)", 8, 0.05, 0.40, False),
    ("x4", "x4_median_amb_emi_ratio", "Median AMB / EMI Buffer", 8, 0.25, 2.50, False),
    ("x6", "x6_business_personal_sep", "Business-Personal Separation", 6, 0.30, 0.90, False),
    ("x7", "x7_upi_entropy", "Normalized UPI Entropy", 8, 0.20, 0.85, False),
    ("x8", "x8_repeat_customer_ratio", "Repeat Customer Ratio", 6, 0.10, 0.65, False),
    ("x9", "x9_ledger_alignment_lambda", "Ledger Alignment (lambda_trust)", 8, 0.40, 0.90, False),
    ("x10", "x10_utility_regularity", "Utility Payment Regularity", 6, 0.50, 1.00, False),
    ("x11", "x11_core_dscr_raw", "Strict Core DSCR (core_dscr_raw)", 16, 1.00, 2.00, False),
]


def _score_linear(value: float, low: float, high: float, weight: int, inverted: bool) -> float:
    if inverted:
        scaled = (low - value) / (low - high)
    else:
        scaled = (value - low) / (high - low)
    return round(float(weight) * float(np.clip(scaled, 0.0, 1.0)), 2)


def _score_bounces_x5(bounces: int) -> float:
    if bounces <= 0:
        return 8.00
    if bounces == 1:
        return 4.40
    if bounces == 2:
        return 1.60
    return 0.00


def _score_bureau_x12(subscore: float) -> float:
    return round(8.0 * float(np.clip(subscore, 0.0, 1.0)), 2)


def _compute_feature_points(features: BCRIFeatures) -> dict[str, tuple[str, int, float, float]]:
    results: dict[str, tuple[str, int, float, float]] = {}
    for key, attr_name, desc, weight, bound_a, bound_b, inverted in LINEAR_FEATURE_SPECS:
        raw_val = float(getattr(features, attr_name))
        pts = _score_linear(raw_val, bound_a, bound_b, weight, inverted)
        results[key] = (desc, weight, raw_val, pts)

    bounces_raw = int(features.x5_inward_bounces_12m)
    results["x5"] = ("Inward Bounces (12 Months)", 8, float(bounces_raw), _score_bounces_x5(bounces_raw))

    ntc_raw = float(features.x12_bureau_or_ntc_subscore)
    results["x12"] = ("Bureau / Neutral NTC Sub-Score", 8, ntc_raw, _score_bureau_x12(ntc_raw))
    return results


def _classify_tier(
    total_bcri: float, core_dscr_raw: float
) -> Literal["TIER_1_BANK_READY", "TIER_2_MANUAL_REVIEW", "TIER_3_COACHING"]:
    if total_bcri >= 68.0 and core_dscr_raw >= 1.40:
        return "TIER_1_BANK_READY"
    if total_bcri >= 55.0 and core_dscr_raw >= 1.40:
        return "TIER_2_MANUAL_REVIEW"
    return "TIER_3_COACHING"


def evaluate_bcri(payload: BCRIInput) -> BCRIOutput:
    median_points_map = _compute_feature_points(POPULATION_MEDIAN_FEATURES)
    population_median = round(
        sum(median_points_map[f"x{i}"][3] for i in range(1, 13)), 2
    )

    scored_map = _compute_feature_points(payload.features)
    feature_breakdown: list[BCRIFeatureAttribution] = []
    total_bcri = 0.0

    for i in range(1, 13):
        key = f"x{i}"
        desc, weight, raw_val, pts = scored_map[key]
        med_pts = median_points_map[key][3]
        total_bcri += pts
        feature_breakdown.append(
            BCRIFeatureAttribution(
                feature_key=key,
                description=desc,
                weight=weight,
                raw_value=raw_val,
                points=pts,
                median_points=med_pts,
                delta_vs_median=round(pts - med_pts, 2),
            )
        )

    total_bcri = round(total_bcri, 2)
    core_dscr_raw = float(payload.features.x11_core_dscr_raw)
    tier = _classify_tier(total_bcri, core_dscr_raw)

    return BCRIOutput(
        case_id=payload.case_id,
        provenance_badge="ILLUSTRATIVE (SYNTHETIC)",
        bcri=total_bcri,
        population_median=population_median,
        delta_vs_median=round(total_bcri - population_median, 2),
        core_dscr_raw=core_dscr_raw,
        core_dscr=round(core_dscr_raw, 2),
        tier=tier,
        feature_breakdown=feature_breakdown,
        disclaimer=BCRI_DISCLAIMER,
    )


def evaluate_counterfactual_milestones(
    case_id: str,
    milestone_configs: list[
        tuple[Literal["T0", "T+3M", "T+6M"], CashflowInput, dict[str, float | int], list[str]]
    ],
    pending_milestones: list[str],
) -> CounterfactualOutput:
    evaluated_milestones: list[CounterfactualMilestone] = []
    t0_bcri: float | None = None

    for label, cf_input, non_tool_c_features, actions in milestone_configs:
        cf_out = evaluate_cashflow(cf_input)
        bcri_features = BCRIFeatures(
            x1_seasonality_adj_cv=float(non_tool_c_features["x1_seasonality_adj_cv"]),
            x2_active_days_ratio=float(non_tool_c_features["x2_active_days_ratio"]),
            x3_net_operating_margin=cf_out.net_operating_margin_raw,
            x4_median_amb_emi_ratio=float(non_tool_c_features["x4_median_amb_emi_ratio"]),
            x5_inward_bounces_12m=int(non_tool_c_features["x5_inward_bounces_12m"]),
            x6_business_personal_sep=float(non_tool_c_features["x6_business_personal_sep"]),
            x7_upi_entropy=float(non_tool_c_features["x7_upi_entropy"]),
            x8_repeat_customer_ratio=float(non_tool_c_features["x8_repeat_customer_ratio"]),
            x9_ledger_alignment_lambda=cf_input.lambda_trust,
            x10_utility_regularity=float(non_tool_c_features["x10_utility_regularity"]),
            x11_core_dscr_raw=cf_out.core_dscr_raw,
            x12_bureau_or_ntc_subscore=float(non_tool_c_features["x12_bureau_or_ntc_subscore"]),
        )
        bcri_out = evaluate_bcri(
            BCRIInput(case_id=f"{case_id}_{label}", features=bcri_features)
        )
        if t0_bcri is None:
            t0_bcri = bcri_out.bcri

        evaluated_milestones.append(
            CounterfactualMilestone(
                milestone=label,
                loan_amount_inr=cf_input.loan_amount_inr,
                emi=cf_out.emi,
                core_cfads=cf_out.core_cfads,
                core_dscr_raw=cf_out.core_dscr_raw,
                core_dscr=cf_out.core_dscr,
                dscr_pass=cf_out.dscr_pass,
                bcri=bcri_out.bcri,
                delta_vs_t0=round(bcri_out.bcri - t0_bcri, 2),
                tier=bcri_out.tier,
                bcri_output=bcri_out,
                actions=actions,
            )
        )

    return CounterfactualOutput(
        case_id=case_id,
        provenance_badge="ILLUSTRATIVE (SYNTHETIC)",
        milestones=evaluated_milestones,
        pending_milestones=pending_milestones,
        disclaimer=BCRI_DISCLAIMER,
    )


router = APIRouter(prefix="/api/v1/tools/d", tags=["tool-d"])


@router.post("/bcri", response_model=BCRIOutput)
def bcri_endpoint(
    payload: BCRIInput,
    store: StateStore = Depends(get_state_store),
) -> BCRIOutput:
    discard_if_revoked(case_id=payload.case_id, session_id=None, store=store)
    return evaluate_bcri(payload)
