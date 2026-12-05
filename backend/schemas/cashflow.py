"""Strict Pydantic v2 schemas for Tool C Cashflow & Nayak Reconciliation."""

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

from backend.schemas.rebit_deposit import ReBITDepositPayload


class CashflowInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(..., min_length=1)
    rebit_deposit: ReBITDepositPayload
    monthly_ledger_cash: list[float] = Field(..., min_length=12, max_length=12)
    monthly_cloth_spend: list[float] | None = Field(
        default=None, min_length=12, max_length=12
    )
    seasonal_indices: list[float] = Field(..., min_length=12, max_length=12)
    lambda_trust: float = Field(..., ge=0.0, le=1.0)
    opex_annual: float | None = Field(default=None, ge=0.0)
    informal_debt_interest_annual: float | None = Field(default=None, ge=0.0)
    owner_household_draw_annual: float = Field(..., ge=0.0)
    tax_annual: float = Field(default=0.0, ge=0.0)
    loan_amount_inr: float = Field(..., gt=0.0)
    annual_interest_rate: float = Field(default=0.11, gt=0.0, le=0.50)
    tenure_months: int = Field(default=36, ge=1, le=120)
    informal_debt_status: str = Field(
        default="ROLLING_INTEREST_ONLY_HAND_LOAN", min_length=1
    )


class DenoisingSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total_transactions: int = Field(..., ge=0)
    upi_transactions: int = Field(..., ge=0)
    non_upi_excluded_count: int = Field(..., ge=0)
    self_transfer_count: int = Field(..., ge=0)
    self_transfer_amount_inr: float = Field(..., ge=0.0)
    round_trip_pair_count: int = Field(..., ge=0)
    round_trip_credit_excluded_inr: float = Field(..., ge=0.0)
    round_trip_debit_excluded_inr: float = Field(..., ge=0.0)


class MonthlyReconciliation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    month_index: int = Field(..., ge=1, le=12)
    period_start: str
    period_end: str
    r_upi: float = Field(..., ge=0.0)
    ledger_cash: float = Field(..., ge=0.0)
    cloth_spend: float = Field(..., ge=0.0)
    c_phys: float = Field(..., ge=0.0)
    recognized_cash: float = Field(..., ge=0.0)
    r_synth: float = Field(..., ge=0.0)
    seasonal_index: float = Field(..., gt=0.0)
    r_deseas: float = Field(..., ge=0.0)


class EndUseControl(BaseModel):
    model_config = ConfigDict(extra="forbid")

    disbursement_mode: Literal["DIRECT_NEFT_TO_GSTIN_VENDOR"]
    mudra_informal_refinance_blocked: Literal[True]
    citation: Literal["RBI/2025-26/36 Para 9"]


class CashflowOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str
    provenance_badge: Literal["ILLUSTRATIVE (SYNTHETIC)"]
    denoising_summary: DenoisingSummary
    monthly_breakdown: list[MonthlyReconciliation] = Field(
        ..., min_length=12, max_length=12
    )
    r_upi: float
    raw_ledger_cash: float
    cloth_spend: float
    c_phys: float
    lambda_trust: float
    recognized_cash: float
    r_synth: float
    g_capped: float
    g_capped_pct: float
    projected_annual_turnover: float
    mpbf_nayak: float
    borrower_wc_margin: float
    opex: float
    operating_ebitda: float
    informal_debt_interest: float
    informal_debt_status: str
    net_business_cashflow: float
    net_operating_margin_raw: float
    owner_household_draw: float
    tax: float
    core_cfads: float
    emi: float
    emi_kfs_rounded: int
    annual_debt_service: float
    core_dscr_raw: float
    core_dscr: float
    dscr_pass: bool
    omitted_interest_false_pass_dscr: float
    double_deducted_sanity_dscr: float
    post_emi_free_surplus_annual: float
    end_use_control: EndUseControl
