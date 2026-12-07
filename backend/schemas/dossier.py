"""Strict Pydantic v2 schemas for Tool E Kannada KFS PDF Dossier."""

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class NodalGrievanceOfficer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    officer_name: str = Field(..., min_length=1)
    designation: str = Field(..., min_length=1)
    email: str = Field(..., min_length=1)
    phone: str = Field(..., min_length=1)
    portal_url: str = Field(..., min_length=1)


class KfsRenderRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(..., min_length=1)
    persona_id: Literal["SAVITHA", "REKHA"] = "SAVITHA"
    provenance_badge: Literal["ILLUSTRATIVE (SYNTHETIC)"] = "ILLUSTRATIVE (SYNTHETIC)"
    prototype_watermark: Literal[
        "ILLUSTRATIVE PROTOTYPE KFS — NOT AN ACTUAL LOAN SANCTION"
    ] = "ILLUSTRATIVE PROTOTYPE KFS — NOT AN ACTUAL LOAN SANCTION"
    borrower_name: str = Field(..., min_length=1)
    district: str = Field(..., min_length=1)
    lender_name: str = Field(..., min_length=1)
    scheme_name: str = Field(..., min_length=1)
    loan_amount_inr: float = Field(..., gt=0.0)
    term_loan_inr: float = Field(..., ge=0.0)
    working_capital_inr: float = Field(..., ge=0.0)
    indicative_apr_pct: float = Field(..., gt=0.0)
    tenure_months: int = Field(..., ge=1)
    monthly_emi_exact: float = Field(..., gt=0.0)
    monthly_emi_kfs_rounded: int = Field(..., ge=1)
    annual_debt_service_inr: float = Field(..., gt=0.0)
    core_dscr: float = Field(..., ge=0.0)
    core_dscr_raw: float = Field(..., ge=0.0)
    dscr_pass: bool
    zero_collateral_citation: str = "RBI/2025-26/206"
    end_use_disbursement_mode: Literal["DIRECT_NEFT_TO_GSTIN_VENDOR"] = (
        "DIRECT_NEFT_TO_GSTIN_VENDOR"
    )
    end_use_citation: str = "RBI/2025-26/36 Para 9"
    cooling_off_days: int = Field(default=3, ge=1)
    cooling_off_citation: str = "RBI/2025-26/36 Para 10"
    borrower_platform_fee_inr: float = Field(default=0.0, ge=0.0)
    borrower_fee_citation: str = "RBI/2025-26/36 Para 9.iv"
    guarantee_summary: str = Field(..., min_length=1)
    nodal_grievance_officer: NodalGrievanceOfficer
    non_sanction_disclaimer: str = Field(..., min_length=1)
    generated_at_ist: str = Field(..., min_length=1)
