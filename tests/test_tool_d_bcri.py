"""Golden BCRI scoring, counterfactual, boundary, and demographic-blindness tests."""

import calendar
import copy
from datetime import date, timedelta
import json
from pathlib import Path
import pytest
from pydantic import ValidationError

from backend.schemas.bcri import BCRIFeatures, BCRIInput
from backend.schemas.cashflow import CashflowInput
from backend.schemas.rebit_deposit import ReBITDepositPayload, ReBITTransaction
from backend.tools.tool_c_cashflow import evaluate_cashflow
from backend.tools.tool_d_bcri import (
    BCRI_DISCLAIMER,
    POPULATION_MEDIAN_FEATURES,
    _classify_tier,
    evaluate_bcri,
    evaluate_counterfactual_milestones,
)

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "data" / "fixtures"


def _shift_upi_credits(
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


def test_population_median_baseline_is_exact() -> None:
    out = evaluate_bcri(BCRIInput(case_id="POP_MEDIAN", features=POPULATION_MEDIAN_FEATURES))
    assert out.bcri == 53.26
    assert out.population_median == 53.26
    assert out.delta_vs_median == 0.00
    assert out.tier == "TIER_3_COACHING"


def test_savitha_golden_bcri_uses_unrounded_dscr_and_margin() -> None:
    profile = json.loads((FIXTURES_DIR / "savitha_profile.json").read_text(encoding="utf-8"))
    rebit_payload = ReBITDepositPayload.model_validate_json(
        (FIXTURES_DIR / "savitha_rebit_deposit.json").read_text(encoding="utf-8")
    )
    inputs = profile["inputs"]
    cf_out = evaluate_cashflow(
        CashflowInput(
            case_id=profile["case_id"],
            rebit_deposit=rebit_payload,
            monthly_ledger_cash=inputs["monthly_ledger_cash"],
            seasonal_indices=inputs["seasonal_indices"],
            lambda_trust=inputs["lambda_trust"],
            owner_household_draw_annual=inputs["owner_household_draw_annual"],
            tax_annual=inputs["tax_annual"],
            loan_amount_inr=profile["business_profile"]["loan_request"]["total_inr"],
            annual_interest_rate=profile["business_profile"]["loan_request"][
                "annual_interest_rate"
            ],
            tenure_months=profile["business_profile"]["loan_request"]["tenure_months"],
        )
    )

    raw_f = profile["bcri_raw_features"]
    bcri_in = BCRIInput(
        case_id=profile["case_id"],
        features=BCRIFeatures(
            x1_seasonality_adj_cv=raw_f["x1_seasonality_adj_cv"],
            x2_active_days_ratio=raw_f["x2_active_days_ratio"],
            x3_net_operating_margin=cf_out.net_operating_margin_raw,
            x4_median_amb_emi_ratio=raw_f["x4_median_amb_emi_ratio"],
            x5_inward_bounces_12m=raw_f["x5_inward_bounces_12m"],
            x6_business_personal_sep=raw_f["x6_business_personal_sep"],
            x7_upi_entropy=raw_f["x7_upi_entropy"],
            x8_repeat_customer_ratio=raw_f["x8_repeat_customer_ratio"],
            x9_ledger_alignment_lambda=cf_out.lambda_trust,
            x10_utility_regularity=raw_f["x10_utility_regularity"],
            x11_core_dscr_raw=cf_out.core_dscr_raw,
            x12_bureau_or_ntc_subscore=raw_f["x12_bureau_or_ntc_subscore"],
        ),
    )
    out = evaluate_bcri(bcri_in)
    expected = profile["expected_tool_d"]
    pts_by_key = {item.feature_key: item.points for item in out.feature_breakdown}

    assert out.bcri == expected["bcri"] == 78.64
    assert out.population_median == expected["population_median"] == 53.26
    assert out.delta_vs_median == expected["delta_vs_median"] == 25.38
    assert out.tier == expected["tier"] == "TIER_1_BANK_READY"
    assert pts_by_key["x3"] == 4.81
    assert pts_by_key["x11"] == 8.27
    assert pts_by_key == expected["feature_points"]
    assert out.disclaimer == BCRI_DISCLAIMER

    rounded_dscr_features = bcri_in.features.model_copy(
        update={"x11_core_dscr_raw": cf_out.core_dscr}
    )
    rounded_out = evaluate_bcri(
        BCRIInput(case_id="SAVITHA_ROUNDED_CHECK", features=rounded_dscr_features)
    )
    rounded_pts = {item.feature_key: item.points for item in rounded_out.feature_breakdown}
    assert rounded_pts["x11"] == 8.32
    assert rounded_pts["x11"] != pts_by_key["x11"]


def test_rekha_counterfactual_progression_t0_to_t6m() -> None:
    profile = json.loads((FIXTURES_DIR / "rekha_profile.json").read_text(encoding="utf-8"))
    rek_rebit_t0 = ReBITDepositPayload.model_validate_json(
        (FIXTURES_DIR / "rekha_rebit_deposit.json").read_text(encoding="utf-8")
    )

    milestone_configs = []
    for label in ("T0", "T+3M", "T+6M"):
        m_cfg = profile["milestones"][label]
        rebit_m = (
            rek_rebit_t0
            if not m_cfg["upi_qr_shifted_months"]
            else _shift_upi_credits(
                rek_rebit_t0,
                m_cfg["upi_qr_shifted_months"],
                m_cfg["upi_qr_delta_per_month"],
            )
        )
        cf_in = CashflowInput(
            case_id=profile["case_id"],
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

    result = evaluate_counterfactual_milestones(
        case_id=profile["case_id"],
        milestone_configs=milestone_configs,
        pending_milestones=profile["cognis_scenario_4"]["pending_milestones"],
    )

    assert result.provenance_badge == "ILLUSTRATIVE (SYNTHETIC)"
    assert result.disclaimer == BCRI_DISCLAIMER
    assert len(result.milestones) == 3

    t0, t3, t6 = result.milestones
    exp_t0 = profile["milestones"]["T0"]["expected"]
    exp_t3 = profile["milestones"]["T+3M"]["expected"]
    exp_t6 = profile["milestones"]["T+6M"]["expected"]

    assert t0.core_cfads == exp_t0["core_cfads"] == 155574.00
    assert t0.core_dscr == exp_t0["core_dscr"] == 1.32
    assert t0.dscr_pass is False
    assert t0.bcri == exp_t0["bcri"] == 46.01
    assert t0.tier == exp_t0["tier"] == "TIER_3_COACHING"

    assert t3.core_cfads == exp_t3["core_cfads"] == 155574.00
    assert t3.core_dscr == exp_t3["core_dscr"] == 1.65
    assert t3.dscr_pass is True
    assert t3.bcri == exp_t3["bcri"] == 60.68
    assert t3.delta_vs_t0 == exp_t3["delta_vs_t0"] == 14.67
    assert t3.tier == exp_t3["tier"] == "TIER_2_MANUAL_REVIEW"

    assert t6.core_cfads == exp_t6["core_cfads"] == 155574.00
    assert t6.core_dscr == exp_t6["core_dscr"] == 1.65
    assert t6.dscr_pass is True
    assert t6.bcri == exp_t6["bcri"] == 69.66
    assert t6.delta_vs_t0 == exp_t6["delta_vs_t0"] == 23.65
    assert t6.tier == exp_t6["tier"] == "TIER_1_BANK_READY"


@pytest.mark.parametrize(
    ("bounces", "expected_pts"),
    [(0, 8.00), (1, 4.40), (2, 1.60), (3, 0.00), (5, 0.00)],
)
def test_x5_inward_bounces_piecewise_discrete(bounces: int, expected_pts: float) -> None:
    feats = POPULATION_MEDIAN_FEATURES.model_copy(
        update={"x5_inward_bounces_12m": bounces}
    )
    out = evaluate_bcri(BCRIInput(case_id=f"X5_{bounces}", features=feats))
    pts = {item.feature_key: item.points for item in out.feature_breakdown}
    assert pts["x5"] == expected_pts


@pytest.mark.parametrize(
    ("bcri_score", "dscr_raw", "expected_tier"),
    [
        (54.99, 1.50, "TIER_3_COACHING"),
        (55.00, 1.50, "TIER_2_MANUAL_REVIEW"),
        (67.99, 1.50, "TIER_2_MANUAL_REVIEW"),
        (68.00, 1.50, "TIER_1_BANK_READY"),
        (85.00, 1.3999, "TIER_3_COACHING"),
        (68.00, 1.4000, "TIER_1_BANK_READY"),
        (55.00, 1.4000, "TIER_2_MANUAL_REVIEW"),
    ],
)
def test_gapless_tier_boundaries(
    bcri_score: float, dscr_raw: float, expected_tier: str
) -> None:
    assert _classify_tier(bcri_score, dscr_raw) == expected_tier


@pytest.mark.parametrize(
    ("protected_field", "protected_value"),
    [
        ("gender", "Female"),
        ("caste", "OBC"),
        ("religion", "Hindu"),
        ("district", "Ramanagara"),
    ],
)
def test_bcri_input_strictly_rejects_protected_attributes(
    protected_field: str, protected_value: str
) -> None:
    payload = {
        "case_id": "BLIND_TEST",
        "features": POPULATION_MEDIAN_FEATURES.model_dump(),
        protected_field: protected_value,
    }
    with pytest.raises(ValidationError):
        BCRIInput.model_validate(payload)

    nested_payload = {
        "case_id": "BLIND_TEST_NESTED",
        "features": {
            **POPULATION_MEDIAN_FEATURES.model_dump(),
            protected_field: protected_value,
        },
    }
    with pytest.raises(ValidationError):
        BCRIInput.model_validate(nested_payload)
