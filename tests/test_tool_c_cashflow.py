"""Golden math, de-noising, and schema tests for Tool C Cashflow Engine."""

import copy
import json
from pathlib import Path
import pytest
from pydantic import ValidationError

from backend.schemas.cashflow import CashflowInput
from backend.schemas.rebit_deposit import ReBITDepositPayload, ReBITTransaction
from backend.tools.tool_c_cashflow import evaluate_cashflow

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "data" / "fixtures"


def _load_savitha_inputs() -> tuple[dict, ReBITDepositPayload, CashflowInput]:
    profile = json.loads((FIXTURES_DIR / "savitha_profile.json").read_text(encoding="utf-8"))
    rebit_raw = json.loads(
        (FIXTURES_DIR / "savitha_rebit_deposit.json").read_text(encoding="utf-8")
    )
    rebit_payload = ReBITDepositPayload.model_validate(rebit_raw)
    inputs = profile["inputs"]
    cf_input = CashflowInput(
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
        informal_debt_status=inputs["informal_debt_status"],
    )
    return profile, rebit_payload, cf_input


def test_savitha_golden_cashflow_and_nayak_anchors() -> None:
    profile, rebit_payload, cf_input = _load_savitha_inputs()
    expected = profile["expected_tool_c"]

    assert rebit_payload.purpose_code == "103"
    assert rebit_payload.fi_type == "DEPOSIT"
    assert rebit_payload.sandbox_badge == "SANDBOX / SIMULATED REBIT DEPOSIT v1.1.3 Schema"
    holder = rebit_payload.Account.Profile.Holders.Holder[0]
    assert holder.mobile == "0000000001"
    assert holder.pan == "MOCK-PAN-00001"
    assert rebit_payload.Account.Summary.ifscCode == "PKGB0013141"

    out = evaluate_cashflow(cf_input)

    assert out.provenance_badge == "ILLUSTRATIVE (SYNTHETIC)"
    assert out.denoising_summary.self_transfer_count == 2
    assert out.denoising_summary.self_transfer_amount_inr == 30000.00
    assert out.denoising_summary.round_trip_pair_count == 1
    assert out.denoising_summary.round_trip_credit_excluded_inr == 25000.00
    assert out.denoising_summary.round_trip_debit_excluded_inr == 24500.00

    assert out.r_upi == expected["r_upi"] == 1032000.00
    assert out.raw_ledger_cash == expected["raw_ledger_cash"] == 488000.00
    assert out.cloth_spend == expected["cloth_spend"] == 608000.00
    assert out.c_phys == expected["c_phys"] == 1520000.00
    assert out.recognized_cash == expected["recognized_cash"] == 414800.00
    assert out.r_synth == expected["r_synth"] == 1446800.00
    assert out.g_capped == pytest.approx(0.0860, abs=1e-6)
    assert out.projected_annual_turnover == expected["projected_annual_turnover"] == 1571224.80
    assert out.mpbf_nayak == expected["mpbf_nayak"] == 314244.96
    assert out.borrower_wc_margin == expected["borrower_wc_margin"] == 78561.24

    assert out.opex == expected["opex"] == 1040000.00
    assert out.operating_ebitda == expected["operating_ebitda"] == 406800.00
    assert out.informal_debt_interest == expected["informal_debt_interest"] == 30000.00
    assert out.net_business_cashflow == expected["net_business_cashflow"] == 376800.00
    assert out.net_operating_margin_raw == pytest.approx(376800.0 / 1446800.0, abs=1e-9)
    assert out.core_cfads == expected["core_cfads"] == 178800.00

    assert out.emi == expected["emi"] == 9821.62
    assert out.emi_kfs_rounded == expected["emi_kfs_rounded"] == 9822
    assert out.annual_debt_service == expected["annual_debt_service"] == 117859.38
    assert out.core_dscr == expected["core_dscr"] == 1.52
    assert out.core_dscr_raw == pytest.approx(1.5170620916258806, abs=1e-9)
    assert out.dscr_pass is True
    assert out.omitted_interest_false_pass_dscr == 1.77
    assert out.double_deducted_sanity_dscr == 1.26
    assert out.post_emi_free_surplus_annual == 60940.62

    assert out.end_use_control.disbursement_mode == "DIRECT_NEFT_TO_GSTIN_VENDOR"
    assert out.end_use_control.mudra_informal_refinance_blocked is True
    assert out.end_use_control.citation == "RBI/2025-26/36 Para 9"


def test_tool_c_filters_non_upi_and_respects_round_trip_thresholds() -> None:
    _, rebit_payload, cf_input = _load_savitha_inputs()
    modified = copy.deepcopy(rebit_payload)
    txns = modified.Account.Transactions.Transaction

    txns.append(
        ReBITTransaction(
            txnId="TXN-NON-UPI-01",
            type="CREDIT",
            mode="CASH",
            amount=50000.00,
            currentBalance=100000.00,
            transactionTimestamp="2026-06-05T10:00:00+05:30",
            valueDate="2026-06-05",
            narration="CASH/CR/COUNTER-DEPOSIT",
            reference="REF-NON-UPI",
        )
    )
    txns.append(
        ReBITTransaction(
            txnId="TXN-OVER-72H-CR",
            type="CREDIT",
            mode="UPI",
            amount=10000.00,
            currentBalance=110000.00,
            transactionTimestamp="2026-07-01T10:00:00+05:30",
            valueDate="2026-07-01",
            narration="UPI/CR/GENUINE-BULK-ORDER",
            reference="REF-72H-CR",
        )
    )
    txns.append(
        ReBITTransaction(
            txnId="TXN-OVER-72H-DR",
            type="DEBIT",
            mode="UPI",
            amount=9900.00,
            currentBalance=100100.00,
            transactionTimestamp="2026-07-04T11:00:00+05:30",
            valueDate="2026-07-04",
            narration="UPI/DR/UNRELATED-VENDOR-MISC",
            reference="REF-72H-DR",
        )
    )
    txns.append(
        ReBITTransaction(
            txnId="TXN-IMBALANCE-GT5-CR",
            type="CREDIT",
            mode="UPI",
            amount=10000.00,
            currentBalance=110100.00,
            transactionTimestamp="2026-08-01T10:00:00+05:30",
            valueDate="2026-08-01",
            narration="UPI/CR/GENUINE-SAREE-ORDER",
            reference="REF-5PCT-CR",
        )
    )
    txns.append(
        ReBITTransaction(
            txnId="TXN-IMBALANCE-GT5-DR",
            type="DEBIT",
            mode="UPI",
            amount=9000.00,
            currentBalance=101100.00,
            transactionTimestamp="2026-08-02T10:00:00+05:30",
            valueDate="2026-08-02",
            narration="UPI/DR/UNRELATED-REPAIR-MISC",
            reference="REF-5PCT-DR",
        )
    )

    cf_mod = cf_input.model_copy(update={"rebit_deposit": modified})
    out = evaluate_cashflow(cf_mod)
    assert out.denoising_summary.non_upi_excluded_count == 1
    assert out.denoising_summary.round_trip_pair_count == 1
    assert out.r_upi == 1052000.00


def test_tool_c_growth_floor_cap_and_cloth_ceiling() -> None:
    _, _, cf_input = _load_savitha_inputs()

    low_cloth = [10000.0] * 12
    capped_out = evaluate_cashflow(
        cf_input.model_copy(update={"monthly_cloth_spend": low_cloth})
    )
    assert capped_out.c_phys == 300000.00
    assert capped_out.recognized_cash == 0.0
    assert capped_out.r_synth == 1032000.00

    floor_seas = [0.5] * 6 + [2.0] * 6
    floored_out = evaluate_cashflow(
        cf_input.model_copy(update={"seasonal_indices": floor_seas})
    )
    assert floored_out.g_capped == 0.0

    surge_seas = [2.0] * 6 + [0.5] * 6
    surged_out = evaluate_cashflow(
        cf_input.model_copy(update={"seasonal_indices": surge_seas})
    )
    assert surged_out.g_capped == 0.10


def test_rebit_and_cashflow_schemas_forbid_extra_fields() -> None:
    rebit_raw = json.loads(
        (FIXTURES_DIR / "savitha_rebit_deposit.json").read_text(encoding="utf-8")
    )
    rebit_raw["unexpected_key"] = "forbidden"
    with pytest.raises(ValidationError):
        ReBITDepositPayload.model_validate(rebit_raw)
