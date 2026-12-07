"""Strict Pydantic v2 schemas for Tool E Kannada KFS PDF, CMA Workbook & Dossier API."""

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

from backend.routers.mock_dpi import DicJurisdictionContact
from backend.schemas.bcri import BCRIOutput
from backend.schemas.cashflow import CashflowOutput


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


GuaranteeChoice = Literal[
    "CGTMSE_WOMEN_90", "CGFMU_POST_NOV2026", "CGFMU_PRE_NOV2026"
]
PolicyDateChoice = Literal["2026-11-01", "2026-11-15"]
DistrictChoice = Literal["Ramanagara", "Bengaluru Rural"]


class DossierCompileRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(..., min_length=1)
    persona_id: Literal["SAVITHA", "REKHA"] = "SAVITHA"
    district: DistrictChoice | None = None
    missing_udyam: bool = False
    selected_guarantee: GuaranteeChoice = "CGTMSE_WOMEN_90"
    policy_as_of_date: PolicyDateChoice = "2026-11-15"
    vendor_gstin_verified: bool = True
    ocr_audit_passed: bool = True


class DownloadUrls(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kfs_pdf_url: str
    cma_xlsx_url: str


class TevDprCard(BaseModel):
    model_config = ConfigDict(extra="forbid")

    business_name: str
    district: DistrictChoice
    loan_amount_inr: float
    term_loan_inr: float
    working_capital_inr: float
    projected_annual_turnover_inr: float
    mpbf_nayak_inr: float
    borrower_wc_margin_inr: float
    core_dscr: float
    core_dscr_raw: float
    dscr_pass: bool
    disbursement_mode: Literal["DIRECT_NEFT_TO_GSTIN_VENDOR"]
    mudra_informal_refinance_blocked: Literal[True]
    end_use_citation: Literal["RBI/2025-26/36 Para 9"]
    summary: str


class NetWorthCard(BaseModel):
    model_config = ConfigDict(extra="forbid")

    owner_name: str
    indicative_machinery_and_assets_inr: float
    informal_hand_loan_principal_inr: float
    informal_debt_interest_annual_inr: float
    informal_debt_status: str
    indicative_net_worth_inr: float
    post_emi_free_surplus_annual_inr: float
    disclosure_note: str


class UdyamDicCard(BaseModel):
    model_config = ConfigDict(extra="forbid")

    udyam_status: Literal["VERIFIED_MOCK", "MISSING"]
    udyam_registration_number: str | None
    nic_2008_code: Literal["14105"]
    district: DistrictChoice
    dic_routing_id: str | None
    dic_office: DicJurisdictionContact | None
    sidbi_uap_draft_summary: str


class ChecklistItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_number: int = Field(..., ge=1, le=15)
    document_name: str = Field(..., min_length=1)
    category: str = Field(..., min_length=1)
    status: Literal[
        "Verified-Mock", "OCR-Checked", "DIC-Routed", "Pending", "N/A"
    ]
    evidence_ref: str = Field(..., min_length=1)


class GuaranteeOptionComparison(BaseModel):
    model_config = ConfigDict(extra="forbid")

    guarantee_id: GuaranteeChoice
    label: str
    eligible: bool
    udyam_required: bool
    guarantee_cover_pct: float
    annual_fee_pct: float
    estimated_year1_fee_inr: float
    coverage_basis: str
    citation: str


class GuaranteeElectionSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mutually_exclusive: Literal[True] = True
    policy_as_of_date: PolicyDateChoice
    requested_guarantee: GuaranteeChoice
    effective_guarantee: GuaranteeChoice
    cgtmse_disabled_due_to_missing_udyam: bool
    zero_delay_fallback_banner: str | None
    cgfmu_fee_pct: float
    cgfmu_coverage_basis: str
    options: list[GuaranteeOptionComparison] = Field(..., min_length=2, max_length=2)


class DossierCompileResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str
    persona_id: Literal["SAVITHA", "REKHA"]
    provenance_badge: Literal["ILLUSTRATIVE (SYNTHETIC)"]
    sandbox_badge: Literal["SANDBOX / SIMULATED"]
    download_urls: DownloadUrls
    cashflow_summary: CashflowOutput
    bcri_summary: BCRIOutput
    tev_dpr_card: TevDprCard
    net_worth_card: NetWorthCard
    udyam_dic_card: UdyamDicCard
    guarantee_election: GuaranteeElectionSummary
    statutory_checklist: list[ChecklistItem] = Field(..., min_length=15, max_length=15)
    non_sanction_disclaimer: str
    generated_at_ist: str
