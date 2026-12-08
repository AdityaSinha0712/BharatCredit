"""Deterministic Tool D: 12-Feature BCRI Scorecard & Counterfactual Engine."""

import calendar
import copy
from datetime import date, timedelta
import json
from pathlib import Path
from typing import Literal
from fastapi import APIRouter, Depends, Query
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
from backend.schemas.rebit_deposit import ReBITDepositPayload, ReBITTransaction
from backend.state_store import StateStore
from backend.tools.tool_a_consent import discard_if_revoked, get_state_store
from backend.tools.tool_c_cashflow import evaluate_cashflow

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
FIXTURES_DIR = REPO_ROOT / "data" / "fixtures"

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


def _shift_rekha_upi_credits(
    base_payload: ReBITDepositPayload,
    month_indices: list[int],
    delta_per_month: float,
) -> ReBITDepositPayload:
    cloned = copy.deepcopy(base_payload)
    start = date.fromisoformat(cloned.Account.Transactions.startDate)
    for m_idx in month_indices:
        total_months = start.year * 12 + (start.month - 1) + m_idx
        year = total_months // 12
        month = (total_months % 12) + 1
        max_day = calendar.monthrange(year, month)[1]
        tx_date = date(year, month, min(start.day, max_day)) + timedelta(days=12)
        cloned.Account.Transactions.Transaction.append(
            ReBITTransaction(
                txnId=f"TXN-QR-SHIFT-M{m_idx + 1:02d}",
                type="CREDIT",
                mode="UPI",
                amount=delta_per_month,
                currentBalance=cloned.Account.Summary.currentBalance + delta_per_month,
                transactionTimestamp=f"{tx_date.isoformat()}T16:15:00+05:30",
                valueDate=tx_date.isoformat(),
                narration=f"UPI/CR/TAILORING-QR-ROUTING-M{m_idx + 1:02d}",
                reference=f"REF-QR-M{m_idx + 1:02d}",
            )
        )
    return cloned


@router.get("/counterfactuals/{case_id}", response_model=CounterfactualOutput)
def counterfactuals_endpoint(
    case_id: str,
    persona_id: Literal["REKHA"] = Query(default="REKHA"),
    store: StateStore = Depends(get_state_store),
) -> CounterfactualOutput:
    discard_if_revoked(case_id=case_id, session_id=None, store=store)
    _ = persona_id
    profile = json.loads(
        (FIXTURES_DIR / "rekha_profile.json").read_text(encoding="utf-8")
    )
    rek_rebit_t0 = ReBITDepositPayload.model_validate_json(
        (FIXTURES_DIR / "rekha_rebit_deposit.json").read_text(encoding="utf-8")
    )

    milestone_configs: list[
        tuple[
            Literal["T0", "T+3M", "T+6M"],
            CashflowInput,
            dict[str, float | int],
            list[str],
        ]
    ] = []
    for label in ("T0", "T+3M", "T+6M"):
        m_cfg = profile["milestones"][label]
        rebit_m = (
            rek_rebit_t0
            if not m_cfg["upi_qr_shifted_months"]
            else _shift_rekha_upi_credits(
                rek_rebit_t0,
                m_cfg["upi_qr_shifted_months"],
                m_cfg["upi_qr_delta_per_month"],
            )
        )
        cf_in = CashflowInput(
            case_id=case_id,
            rebit_deposit=rebit_m,
            monthly_ledger_cash=m_cfg["monthly_ledger_cash"],
            seasonal_indices=profile["seasonal_indices"],
            lambda_trust=m_cfg["lambda_trust"],
            owner_household_draw_annual=profile["owner_household_draw_annual"],
            tax_annual=profile["tax_annual"],
            loan_amount_inr=m_cfg["loan_amount_inr"],
            annual_interest_rate=profile["annual_interest_rate"],
            tenure_months=profile["tenure_months"],
        )
        milestone_configs.append(
            (label, cf_in, m_cfg["non_tool_c_features"], m_cfg["actions"])
        )

    return evaluate_counterfactual_milestones(
        case_id=case_id,
        milestone_configs=milestone_configs,
        pending_milestones=profile["cognis_scenario_4"]["pending_milestones"],
    )
