"""Deterministic Tool C: Cashflow Synthesis, Nayak MPBF & Core DSCR Engine."""

import calendar
from datetime import date, datetime, timedelta
from fastapi import APIRouter, Depends
import numpy as np

from backend.schemas.cashflow import (
    CashflowInput,
    CashflowOutput,
    DenoisingSummary,
    EndUseControl,
    MonthlyReconciliation,
)
from backend.schemas.rebit_deposit import ReBITTransaction
from backend.state_store import StateStore
from backend.tools.tool_a_consent import discard_if_revoked, get_state_store

SELF_TRANSFER_MARKERS = (
    "SELF-TRF",
    "SELF TRANSFER",
    "SELF_TRANSFER",
    "SELF-TRANSFER",
    "OWN-ACCT",
    "OWN_ACCT",
    "SAVINGS-TO-CURRENT",
)
CLOTH_MARKERS = ("CLOTH", "FABRIC", "TEXTILE")
INFORMAL_INTEREST_MARKERS = ("HANDLOAN", "HAND-LOAN", "INFORMAL", "HAND LOAN")
OPEX_MARKERS = (
    "CLOTH",
    "FABRIC",
    "TEXTILE",
    "RENT",
    "WAGE",
    "SALARY",
    "TAILOR",
    "POWER",
    "ELECTRIC",
    "MAINT",
    "UTILITY",
)


def _add_months(anchor: date, months: int) -> date:
    total_months = (anchor.year * 12 + (anchor.month - 1)) + months
    year = total_months // 12
    month = (total_months % 12) + 1
    max_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(anchor.day, max_day))


def _build_monthly_windows(start_str: str) -> list[tuple[date, date]]:
    start = date.fromisoformat(start_str)
    windows: list[tuple[date, date]] = []
    for idx in range(12):
        w_start = _add_months(start, idx)
        w_end = _add_months(start, idx + 1) - timedelta(days=1)
        windows.append((w_start, w_end))
    return windows


def _locate_month_index(value_date_str: str, windows: list[tuple[date, date]]) -> int:
    v_date = date.fromisoformat(value_date_str)
    for idx, (w_start, w_end) in enumerate(windows):
        if w_start <= v_date <= w_end:
            return idx
    raise ValueError(f"Transaction valueDate {value_date_str} outside 12-month window")


def _is_self_transfer(txn: ReBITTransaction) -> bool:
    haystack = f"{txn.narration} {txn.reference}".upper()
    return any(marker in haystack for marker in SELF_TRANSFER_MARKERS)


def _strip_noise_transactions(
    transactions: list[ReBITTransaction],
) -> tuple[list[ReBITTransaction], DenoisingSummary]:
    total_count = len(transactions)
    upi_txns = [t for t in transactions if t.mode == "UPI"]
    non_upi_excluded_count = total_count - len(upi_txns)

    non_self_txns: list[ReBITTransaction] = []
    self_transfer_count = 0
    self_transfer_amount = 0.0
    for txn in upi_txns:
        if _is_self_transfer(txn):
            self_transfer_count += 1
            self_transfer_amount += txn.amount
        else:
            non_self_txns.append(txn)

    indexed = sorted(
        enumerate(non_self_txns),
        key=lambda item: datetime.fromisoformat(item[1].transactionTimestamp),
    )
    credits = [
        (idx, txn, datetime.fromisoformat(txn.transactionTimestamp))
        for idx, txn in indexed
        if txn.type == "CREDIT"
    ]
    debits = [
        (idx, txn, datetime.fromisoformat(txn.transactionTimestamp))
        for idx, txn in indexed
        if txn.type == "DEBIT"
    ]

    matched_indices: set[int] = set()
    used_debits: set[int] = set()
    round_trip_pair_count = 0
    round_trip_credit_excluded = 0.0
    round_trip_debit_excluded = 0.0
    max_delta = timedelta(hours=72)

    for cr_idx, cr_txn, cr_dt in credits:
        best_match: tuple[timedelta, int, ReBITTransaction] | None = None
        for dr_idx, dr_txn, dr_dt in debits:
            if dr_idx in used_debits:
                continue
            dt_diff = abs(cr_dt - dr_dt)
            if dt_diff > max_delta:
                continue
            denom = max(cr_txn.amount, dr_txn.amount)
            if denom <= 0.0:
                continue
            if abs(cr_txn.amount - dr_txn.amount) / denom < 0.05:
                if best_match is None or dt_diff < best_match[0]:
                    best_match = (dt_diff, dr_idx, dr_txn)
        if best_match is not None:
            _, dr_idx, dr_txn = best_match
            matched_indices.add(cr_idx)
            matched_indices.add(dr_idx)
            used_debits.add(dr_idx)
            round_trip_pair_count += 1
            round_trip_credit_excluded += cr_txn.amount
            round_trip_debit_excluded += dr_txn.amount

    clean_txns = [
        txn for idx, txn in enumerate(non_self_txns) if idx not in matched_indices
    ]

    summary = DenoisingSummary(
        total_transactions=total_count,
        upi_transactions=len(upi_txns),
        non_upi_excluded_count=non_upi_excluded_count,
        self_transfer_count=self_transfer_count,
        self_transfer_amount_inr=round(self_transfer_amount, 2),
        round_trip_pair_count=round_trip_pair_count,
        round_trip_credit_excluded_inr=round(round_trip_credit_excluded, 2),
        round_trip_debit_excluded_inr=round(round_trip_debit_excluded, 2),
    )
    return clean_txns, summary


def evaluate_cashflow(payload: CashflowInput) -> CashflowOutput:
    txns_envelope = payload.rebit_deposit.Account.Transactions
    windows = _build_monthly_windows(txns_envelope.startDate)
    clean_txns, denoising_summary = _strip_noise_transactions(txns_envelope.Transaction)

    monthly_upi_credits = [0.0] * 12
    monthly_cloth_debits = [0.0] * 12
    extracted_opex = 0.0
    extracted_informal_interest = 0.0

    for txn in clean_txns:
        m_idx = _locate_month_index(txn.valueDate, windows)
        narration_upper = txn.narration.upper()
        if txn.type == "CREDIT":
            monthly_upi_credits[m_idx] += txn.amount
        else:
            if any(marker in narration_upper for marker in CLOTH_MARKERS):
                monthly_cloth_debits[m_idx] += txn.amount
            if any(marker in narration_upper for marker in OPEX_MARKERS):
                extracted_opex += txn.amount
            if any(marker in narration_upper for marker in INFORMAL_INTEREST_MARKERS):
                extracted_informal_interest += txn.amount

    monthly_cloth = (
        payload.monthly_cloth_spend
        if payload.monthly_cloth_spend is not None
        else monthly_cloth_debits
    )
    opex_annual = (
        payload.opex_annual if payload.opex_annual is not None else extracted_opex
    )
    informal_interest_annual = (
        payload.informal_debt_interest_annual
        if payload.informal_debt_interest_annual is not None
        else extracted_informal_interest
    )

    monthly_breakdown: list[MonthlyReconciliation] = []
    deseasonalized_values: list[float] = []
    total_r_upi = 0.0
    total_ledger_cash = 0.0
    total_cloth = 0.0
    total_c_phys = 0.0
    total_recognized_cash = 0.0
    total_r_synth = 0.0

    for idx in range(12):
        w_start, w_end = windows[idx]
        r_upi_m = monthly_upi_credits[idx]
        ledger_cash_m = payload.monthly_ledger_cash[idx]
        cloth_m = monthly_cloth[idx]
        c_phys_m = cloth_m / 0.40
        recognized_cash_m = min(
            payload.lambda_trust * ledger_cash_m,
            max(0.0, c_phys_m - r_upi_m),
        )
        r_synth_m = r_upi_m + recognized_cash_m
        s_idx_m = payload.seasonal_indices[idx]
        r_deseas_m = r_synth_m / s_idx_m

        total_r_upi += r_upi_m
        total_ledger_cash += ledger_cash_m
        total_cloth += cloth_m
        total_c_phys += c_phys_m
        total_recognized_cash += recognized_cash_m
        total_r_synth += r_synth_m
        deseasonalized_values.append(r_deseas_m)

        monthly_breakdown.append(
            MonthlyReconciliation(
                month_index=idx + 1,
                period_start=w_start.isoformat(),
                period_end=w_end.isoformat(),
                r_upi=round(r_upi_m, 2),
                ledger_cash=round(ledger_cash_m, 2),
                cloth_spend=round(cloth_m, 2),
                c_phys=round(c_phys_m, 2),
                recognized_cash=round(recognized_cash_m, 2),
                r_synth=round(r_synth_m, 2),
                seasonal_index=s_idx_m,
                r_deseas=round(r_deseas_m, 2),
            )
        )

    mean_deseas_h1 = float(np.mean(deseasonalized_values[:6]))
    mean_deseas_h2 = float(np.mean(deseasonalized_values[6:]))
    raw_growth = (mean_deseas_h2 / mean_deseas_h1) ** 2 - 1.0
    g_capped = min(max(0.0, raw_growth), 0.10)

    projected_turnover_raw = total_r_synth * (1.0 + g_capped)
    mpbf_nayak = round(0.20 * projected_turnover_raw, 2)
    borrower_wc_margin = round(0.05 * projected_turnover_raw, 2)

    r_monthly = payload.annual_interest_rate / 12.0
    n_months = payload.tenure_months
    compound = (1.0 + r_monthly) ** n_months
    emi_raw = payload.loan_amount_inr * (r_monthly * compound) / (compound - 1.0)
    annual_debt_service_raw = 12.0 * emi_raw

    operating_ebitda_raw = total_r_synth - opex_annual
    net_business_cashflow_raw = operating_ebitda_raw - informal_interest_annual
    net_operating_margin_raw = net_business_cashflow_raw / total_r_synth
    core_cfads_raw = (
        net_business_cashflow_raw - payload.owner_household_draw_annual - payload.tax_annual
    )
    core_dscr_raw = core_cfads_raw / annual_debt_service_raw

    omitted_interest_false_pass_dscr = round(
        (core_cfads_raw + informal_interest_annual) / annual_debt_service_raw, 2
    )
    double_deducted_sanity_dscr = round(
        (core_cfads_raw - informal_interest_annual) / annual_debt_service_raw, 2
    )
    post_emi_free_surplus_annual = round(core_cfads_raw - annual_debt_service_raw, 2)

    return CashflowOutput(
        case_id=payload.case_id,
        provenance_badge="ILLUSTRATIVE (SYNTHETIC)",
        denoising_summary=denoising_summary,
        monthly_breakdown=monthly_breakdown,
        r_upi=round(total_r_upi, 2),
        raw_ledger_cash=round(total_ledger_cash, 2),
        cloth_spend=round(total_cloth, 2),
        c_phys=round(total_c_phys, 2),
        lambda_trust=payload.lambda_trust,
        recognized_cash=round(total_recognized_cash, 2),
        r_synth=round(total_r_synth, 2),
        g_capped=round(g_capped, 6),
        g_capped_pct=round(g_capped * 100.0, 2),
        projected_annual_turnover=round(projected_turnover_raw, 2),
        mpbf_nayak=mpbf_nayak,
        borrower_wc_margin=borrower_wc_margin,
        opex=round(opex_annual, 2),
        operating_ebitda=round(operating_ebitda_raw, 2),
        informal_debt_interest=round(informal_interest_annual, 2),
        informal_debt_status=payload.informal_debt_status,
        net_business_cashflow=round(net_business_cashflow_raw, 2),
        net_operating_margin_raw=net_operating_margin_raw,
        owner_household_draw=round(payload.owner_household_draw_annual, 2),
        tax=round(payload.tax_annual, 2),
        core_cfads=round(core_cfads_raw, 2),
        emi=round(emi_raw, 2),
        emi_kfs_rounded=int(round(emi_raw)),
        annual_debt_service=round(annual_debt_service_raw, 2),
        core_dscr_raw=core_dscr_raw,
        core_dscr=round(core_dscr_raw, 2),
        dscr_pass=core_dscr_raw >= 1.40,
        omitted_interest_false_pass_dscr=omitted_interest_false_pass_dscr,
        double_deducted_sanity_dscr=double_deducted_sanity_dscr,
        post_emi_free_surplus_annual=post_emi_free_surplus_annual,
        end_use_control=EndUseControl(
            disbursement_mode="DIRECT_NEFT_TO_GSTIN_VENDOR",
            mudra_informal_refinance_blocked=True,
            citation="RBI/2025-26/36 Para 9",
        ),
    )


router = APIRouter(prefix="/api/v1/tools/c", tags=["tool-c"])


@router.post("/cashflow", response_model=CashflowOutput)
def cashflow_endpoint(
    payload: CashflowInput,
    store: StateStore = Depends(get_state_store),
) -> CashflowOutput:
    discard_if_revoked(case_id=payload.case_id, session_id=None, store=store)
    return evaluate_cashflow(payload)
