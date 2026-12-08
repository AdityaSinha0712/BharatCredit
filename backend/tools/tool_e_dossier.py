"""Deterministic Tool E: Kannada KFS PDF, OpenPyXL 3-Sheet CMA Workbook & Dossier API."""

import io
import json
from pathlib import Path
import re
from typing import Literal
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from jinja2 import Environment, FileSystemLoader, select_autoescape
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from weasyprint import HTML

from backend.routers.mock_dpi import DIC_CONTACTS, NON_SANCTION_DISCLAIMER
from backend.schemas.bcri import BCRIFeatures, BCRIInput, BCRIOutput
from backend.schemas.cashflow import CashflowInput, CashflowOutput
from backend.schemas.dossier import (
    ChecklistItem,
    DistrictChoice,
    DossierCompileRequest,
    DossierCompileResponse,
    DownloadUrls,
    GuaranteeChoice,
    GuaranteeElectionSummary,
    GuaranteeOptionComparison,
    KfsRenderRequest,
    NetWorthCard,
    NodalGrievanceOfficer,
    PolicyDateChoice,
    TevDprCard,
    UdyamDicCard,
)
from backend.schemas.rebit_deposit import ReBITDepositPayload
from backend.state_store import StateStore
from backend.tools.tool_a_consent import discard_if_revoked, get_state_store, now_ist
from backend.tools.tool_c_cashflow import evaluate_cashflow
from backend.tools.tool_d_bcri import BCRI_DISCLAIMER, evaluate_bcri

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
TEMPLATES_DIR = REPO_ROOT / "backend" / "templates"
FONTS_DIR = REPO_ROOT / "backend" / "assets" / "fonts"
FIXTURES_DIR = REPO_ROOT / "data" / "fixtures"

REGULAR_FONT = FONTS_DIR / "NotoSansKannada-Regular.ttf"
BOLD_FONT = FONTS_DIR / "NotoSansKannada-Bold.ttf"
CASE_ID_REGEX = re.compile(r"^[A-Za-z0-9_-]{1,64}$")

XLSX_MEDIA_TYPE = (
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)

router = APIRouter(prefix="/api/v1/tools/e", tags=["tool-e"])

_jinja_env = Environment(
    loader=FileSystemLoader(str(TEMPLATES_DIR)),
    autoescape=select_autoescape(["html", "xml"]),
)


def format_inr(amount: float | int, decimals: int = 0) -> str:
    rounded = round(float(amount), decimals)
    sign = "-" if rounded < 0 else ""
    abs_val = abs(rounded)
    if decimals == 0:
        int_str = str(int(round(abs_val)))
        frac_part = ""
    else:
        formatted = f"{abs_val:.{decimals}f}"
        int_str, frac_str = formatted.split(".")
        frac_part = f".{frac_str}"

    if len(int_str) <= 3:
        grouped = int_str
    else:
        last_three = int_str[-3:]
        rest = int_str[:-3]
        chunks: list[str] = []
        while len(rest) > 2:
            chunks.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            chunks.append(rest)
        grouped = ",".join(reversed(chunks)) + "," + last_three

    return f"{sign}₹{grouped}{frac_part}"


def _evaluate_persona_bundle(
    case_id: str,
    persona_id: Literal["SAVITHA", "REKHA"],
) -> dict[str, object]:
    if persona_id == "SAVITHA":
        profile = json.loads(
            (FIXTURES_DIR / "savitha_profile.json").read_text(encoding="utf-8")
        )
        rebit_payload = ReBITDepositPayload.model_validate_json(
            (FIXTURES_DIR / "savitha_rebit_deposit.json").read_text(encoding="utf-8")
        )
        inputs = profile["inputs"]
        loan_cfg = profile["business_profile"]["loan_request"]
        loan_amount_inr = float(loan_cfg["total_inr"])
        term_loan_inr = float(loan_cfg["term_loan_inr"])
        working_capital_inr = float(loan_cfg["working_capital_inr"])
        annual_rate = float(loan_cfg["annual_interest_rate"])
        tenure_months = int(loan_cfg["tenure_months"])
        cf_out = evaluate_cashflow(
            CashflowInput(
                case_id=case_id,
                rebit_deposit=rebit_payload,
                monthly_ledger_cash=inputs["monthly_ledger_cash"],
                seasonal_indices=inputs["seasonal_indices"],
                lambda_trust=inputs["lambda_trust"],
                owner_household_draw_annual=inputs["owner_household_draw_annual"],
                tax_annual=inputs["tax_annual"],
                loan_amount_inr=loan_amount_inr,
                annual_interest_rate=annual_rate,
                tenure_months=tenure_months,
            )
        )
        raw_f = profile["bcri_raw_features"]
        bcri_out = evaluate_bcri(
            BCRIInput(
                case_id=case_id,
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
        )
        informal_principal = float(inputs["informal_debt_principal_inr"])
        indicative_assets = 485000.0
    else:
        profile = json.loads(
            (FIXTURES_DIR / "rekha_profile.json").read_text(encoding="utf-8")
        )
        rebit_payload = ReBITDepositPayload.model_validate_json(
            (FIXTURES_DIR / "rekha_rebit_deposit.json").read_text(encoding="utf-8")
        )
        t0 = profile["milestones"]["T0"]
        loan_amount_inr = float(t0["loan_amount_inr"])
        term_loan_inr = round(loan_amount_inr * 0.60, 2)
        working_capital_inr = round(loan_amount_inr - term_loan_inr, 2)
        annual_rate = float(profile["annual_interest_rate"])
        tenure_months = int(profile["tenure_months"])
        cf_out = evaluate_cashflow(
            CashflowInput(
                case_id=case_id,
                rebit_deposit=rebit_payload,
                monthly_ledger_cash=t0["monthly_ledger_cash"],
                seasonal_indices=profile["seasonal_indices"],
                lambda_trust=t0["lambda_trust"],
                owner_household_draw_annual=profile["owner_household_draw_annual"],
                tax_annual=profile["tax_annual"],
                loan_amount_inr=loan_amount_inr,
                annual_interest_rate=annual_rate,
                tenure_months=tenure_months,
            )
        )
        raw_f = t0["non_tool_c_features"]
        bcri_out = evaluate_bcri(
            BCRIInput(
                case_id=case_id,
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
        )
        informal_principal = 0.0
        indicative_assets = 240000.0

    return {
        "profile": profile,
        "cf_out": cf_out,
        "bcri_out": bcri_out,
        "loan_amount_inr": loan_amount_inr,
        "term_loan_inr": term_loan_inr,
        "working_capital_inr": working_capital_inr,
        "apr_pct": round(annual_rate * 100.0, 1),
        "tenure_months": tenure_months,
        "informal_principal": informal_principal,
        "indicative_assets": indicative_assets,
    }


def _resolve_guarantee_election(
    *,
    loan_amount_inr: float,
    term_loan_inr: float,
    working_capital_inr: float,
    missing_udyam: bool,
    selected_guarantee: GuaranteeChoice,
    policy_as_of_date: PolicyDateChoice,
) -> GuaranteeElectionSummary:
    if policy_as_of_date == "2026-11-15":
        cgfmu_id: GuaranteeChoice = "CGFMU_POST_NOV2026"
        cgfmu_label = "CGFMU (Post-11 Nov 2026 Revision)"
        cgfmu_fee_pct = 0.75
        cgfmu_basis = (
            f"Dual Basis: disbursement amount for {format_inr(working_capital_inr)} WC "
            f"+ outstanding amount for {format_inr(term_loan_inr)} TL (extended through 31.03.2031)"
        )
        cgfmu_citation = "PIB PRID 2334976; NCGTC FAQ Q34 & Q42"
    else:
        cgfmu_id = "CGFMU_PRE_NOV2026"
        cgfmu_label = "CGFMU (Pre-11 Nov 2026 Regime)"
        cgfmu_fee_pct = 1.00
        cgfmu_basis = (
            f"Pre-11 Nov 2026 portfolio basis on {format_inr(loan_amount_inr)} composite sanctioned limit"
        )
        cgfmu_citation = "NCGTC CGFMU Master Scheme (Pre-11 Nov 2026); NCGTC FAQ Q42"

    cgtmse_option = GuaranteeOptionComparison(
        guarantee_id="CGTMSE_WOMEN_90",
        label="CGTMSE Revamped CGS-I (90% Women Cover)",
        eligible=not missing_udyam,
        udyam_required=True,
        guarantee_cover_pct=90.0,
        annual_fee_pct=0.333,
        estimated_year1_fee_inr=round(loan_amount_inr * 0.00333, 2),
        coverage_basis=(
            f"90% Women MSE guarantee coverage on {format_inr(loan_amount_inr)} facility; "
            "0% first-loss threshold; mandatory Udyam/UAC"
        ),
        citation="CGTMSE CGS-I Clause (iii); DCMSME Cir. 251/2024-25; NCGTC FAQ Q42",
    )
    cgfmu_option = GuaranteeOptionComparison(
        guarantee_id=cgfmu_id,
        label=cgfmu_label,
        eligible=True,
        udyam_required=False,
        guarantee_cover_pct=72.75,
        annual_fee_pct=cgfmu_fee_pct,
        estimated_year1_fee_inr=round(loan_amount_inr * (cgfmu_fee_pct / 100.0), 2),
        coverage_basis=cgfmu_basis,
        citation=cgfmu_citation,
    )

    cgtmse_disabled = False
    fallback_banner: str | None = None
    if missing_udyam and selected_guarantee == "CGTMSE_WOMEN_90":
        effective_guarantee: GuaranteeChoice = cgfmu_id
        cgtmse_disabled = True
        fallback_banner = (
            f"Zero-Delay Credit Fallback Active (NCGTC FAQ Q34): Udyam is missing, so CGTMSE is "
            f"disabled and {cgfmu_label} ({cgfmu_fee_pct:.2f}% p.a., Udyam not required) is elected "
            f"for immediate sanction while DIC NIC-14105 Udyam registration runs in parallel."
        )
    elif selected_guarantee == "CGTMSE_WOMEN_90":
        effective_guarantee = "CGTMSE_WOMEN_90"
    else:
        effective_guarantee = cgfmu_id

    return GuaranteeElectionSummary(
        mutually_exclusive=True,
        policy_as_of_date=policy_as_of_date,
        requested_guarantee=selected_guarantee,
        effective_guarantee=effective_guarantee,
        cgtmse_disabled_due_to_missing_udyam=cgtmse_disabled,
        zero_delay_fallback_banner=fallback_banner,
        cgfmu_fee_pct=cgfmu_fee_pct,
        cgfmu_coverage_basis=cgfmu_basis,
        options=[cgtmse_option, cgfmu_option],
    )


def _build_udyam_dic_card(
    *,
    district: DistrictChoice,
    missing_udyam: bool,
    business_name: str,
) -> UdyamDicCard:
    if missing_udyam:
        dist_tag = "RMN" if district == "Ramanagara" else "BLR"
        routing_id = f"DIC-SANDBOX-{dist_tag}-{uuid.uuid4().hex[:8].upper()}"
        office = DIC_CONTACTS[district]
        return UdyamDicCard(
            udyam_status="MISSING",
            udyam_registration_number=None,
            nic_2008_code="14105",
            district=district,
            dic_routing_id=routing_id,
            dic_office=office,
            sidbi_uap_draft_summary=(
                f"Pre-filled Udyam / SIDBI UAP draft for {business_name} (NIC-2008: 14105 — "
                f"Manufacture of wearing apparel) routed to {office.office_name}, {office.address} "
                f"({office.email}, {office.phone}) while CGFMU Zero-Delay fallback proceeds."
            ),
        )
    return UdyamDicCard(
        udyam_status="VERIFIED_MOCK",
        udyam_registration_number="UDYAM-KR-MOCK-0000001",
        nic_2008_code="14105",
        district=district,
        dic_routing_id=None,
        dic_office=None,
        sidbi_uap_draft_summary=(
            f"Verified mock Udyam Registration UDYAM-KR-MOCK-0000001 (NIC-2008: 14105) for "
            f"{business_name} in {district}."
        ),
    )


def _build_statutory_checklist(
    *,
    cf_out: CashflowOutput,
    bcri_out: BCRIOutput,
    guarantee: GuaranteeElectionSummary,
    udyam_card: UdyamDicCard,
    missing_udyam: bool,
    vendor_gstin_verified: bool,
    ocr_audit_passed: bool,
) -> list[ChecklistItem]:
    informal_status: Literal["Verified-Mock", "N/A"] = (
        "Verified-Mock" if cf_out.informal_debt_interest > 0.0 else "N/A"
    )
    udyam_status: Literal["Verified-Mock", "DIC-Routed"] = (
        "DIC-Routed" if missing_udyam else "Verified-Mock"
    )
    dscr_status: Literal["Verified-Mock", "Pending"] = (
        "Verified-Mock" if cf_out.dscr_pass else "Pending"
    )
    ocr_status: Literal["OCR-Checked", "Pending"] = (
        "OCR-Checked" if ocr_audit_passed else "Pending"
    )
    gstin_status: Literal["OCR-Checked", "Pending"] = (
        "OCR-Checked" if vendor_gstin_verified else "Pending"
    )

    return [
        ChecklistItem(
            item_number=1,
            document_name="DPDP Rule 3 Standalone Notice & Purpose Code 103 Consent",
            category="Consent & Privacy",
            status="Verified-Mock",
            evidence_ref="Tool A SQLite ONETIME Purpose 103 + Sahamati CC016/CC017/CC032",
        ),
        ChecklistItem(
            item_number=2,
            document_name="ReBIT AA DEPOSIT v1.1.3 12-Month Bank Statement",
            category="Cashflow Evidence",
            status="Verified-Mock",
            evidence_ref=f"Verified UPI R_UPI = {format_inr(cf_out.r_upi, 2)} after de-noising",
        ),
        ChecklistItem(
            item_number=3,
            document_name="Naap Tailoring Cash Ledger OCR Verification",
            category="Cashflow Evidence",
            status=ocr_status,
            evidence_ref=f"Raw Naap Ledger = {format_inr(cf_out.raw_ledger_cash, 2)}",
        ),
        ChecklistItem(
            item_number=4,
            document_name="Cloth Input Bills & 40% Physical Capacity Ceiling Check",
            category="Cashflow Evidence",
            status="Verified-Mock",
            evidence_ref=f"Cloth {format_inr(cf_out.cloth_spend)} -> C_phys {format_inr(cf_out.c_phys)}",
        ),
        ChecklistItem(
            item_number=5,
            document_name="Vendor Sewing-Machine Quote & 15-Digit GSTIN Mod-36 Audit",
            category="End-Use Control",
            status=gstin_status,
            evidence_ref="Deterministic Mod-36 GSTIN validator (gstin_validator.py)",
        ),
        ChecklistItem(
            item_number=6,
            document_name="Informal Hand-Loan Disclosure & Interest Sensitivity Audit",
            category="Debt Serviceability",
            status=informal_status,
            evidence_ref=f"Informal Interest = {format_inr(cf_out.informal_debt_interest, 2)}/yr",
        ),
        ChecklistItem(
            item_number=7,
            document_name="Owner Household Draw & Sec 44AD Tax Assessment",
            category="Debt Serviceability",
            status="Verified-Mock",
            evidence_ref=f"Draw {format_inr(cf_out.owner_household_draw)}/yr; Tax {format_inr(cf_out.tax)}",
        ),
        ChecklistItem(
            item_number=8,
            document_name="Nayak Committee Working Capital MPBF (20% / 5% Margin)",
            category="Credit Appraisal",
            status="Verified-Mock",
            evidence_ref=f"MPBF {format_inr(cf_out.mpbf_nayak, 2)}; Margin {format_inr(cf_out.borrower_wc_margin, 2)}",
        ),
        ChecklistItem(
            item_number=9,
            document_name="Strict Core DSCR Gate (>= 1.40x on core_dscr_raw)",
            category="Credit Appraisal",
            status=dscr_status,
            evidence_ref=f"Core DSCR = {cf_out.core_dscr:.2f}x (raw {cf_out.core_dscr_raw:.5f})",
        ),
        ChecklistItem(
            item_number=10,
            document_name="BCRI 12-Feature Scorecard & Demographic-Blind Verification",
            category="Alternative Scoring",
            status="Verified-Mock",
            evidence_ref=f"BCRI = {bcri_out.bcri:.2f}/100 ({bcri_out.tier})",
        ),
        ChecklistItem(
            item_number=11,
            document_name="Udyam Registration / NIC-2008 14105 DIC Hand-Off",
            category="Statutory Registration",
            status=udyam_status,
            evidence_ref=(
                udyam_card.dic_routing_id
                if udyam_card.dic_routing_id
                else str(udyam_card.udyam_registration_number)
            ),
        ),
        ChecklistItem(
            item_number=12,
            document_name="Mutually Exclusive Guarantee Election (CGTMSE vs. CGFMU)",
            category="Credit Guarantee",
            status="Verified-Mock",
            evidence_ref=f"Effective {guarantee.effective_guarantee} ({guarantee.policy_as_of_date})",
        ),
        ChecklistItem(
            item_number=13,
            document_name="RBI MSE Zero-Collateral Mandate Disclosure (<= Rs 20L)",
            category="Statutory Compliance",
            status="Verified-Mock",
            evidence_ref="RBI/2025-26/206 (Id=13290)",
        ),
        ChecklistItem(
            item_number=14,
            document_name="Direct Vendor NEFT End-Use Control (No Informal Refinance)",
            category="Statutory Compliance",
            status="Verified-Mock",
            evidence_ref=f"{cf_out.end_use_control.disbursement_mode} ({cf_out.end_use_control.citation})",
        ),
        ChecklistItem(
            item_number=15,
            document_name="Kannada RBI KFS Audio + PDF Review & Gate S8 OTP Sign-Off",
            category="Borrower Disclosure",
            status="Pending",
            evidence_ref="Awaiting Gate S8 Wait-for-Approval OTP confirmation",
        ),
    ]


def build_default_kfs_request(
    case_id: str,
    persona_id: Literal["SAVITHA", "REKHA"] = "SAVITHA",
) -> KfsRenderRequest:
    bundle = _evaluate_persona_bundle(case_id=case_id, persona_id=persona_id)
    profile = bundle["profile"]
    cf_out: CashflowOutput = bundle["cf_out"]
    loan_amount_inr: float = bundle["loan_amount_inr"]
    term_loan_inr: float = bundle["term_loan_inr"]
    working_capital_inr: float = bundle["working_capital_inr"]
    apr_pct: float = bundle["apr_pct"]
    tenure_months: int = bundle["tenure_months"]

    if persona_id == "SAVITHA":
        guarantee_summary = (
            "Mutually Exclusive Election (CGTMSE OR CGFMU): Eligible for CGTMSE Revamped CGS-I "
            "(90% Women Cover, ~0.333% AGF, Udyam Verified) OR Post-11 Nov 2026 CGFMU "
            "(0.75% fee, Dual Basis: disbursement on ₹1,20,000 WC & outstanding on ₹1,80,000 TL)."
        )
    else:
        guarantee_summary = (
            "Tier 3 Coaching Status (Core DSCR 1.32x < 1.40x): Recommended right-sizing to "
            "₹2,40,000 (Core DSCR 1.65x PASS, EMI ₹7,857) + clearing ₹1,800 overdue before "
            "electing mutually exclusive CGTMSE (90% Women) or CGFMU (0.75% fee)."
        )

    bp = profile["business_profile"]
    return KfsRenderRequest(
        case_id=case_id,
        persona_id=persona_id,
        borrower_name=str(bp["name"]),
        district=str(bp["district"]),
        lender_name="Karnataka Grameena Bank (SANDBOX / SIMULATED)",
        scheme_name="ಪ್ರಧಾನ ಮಂತ್ರಿ ಮುದ್ರಾ ಯೋಜನೆ - ಕಿಶೋರ್ ಸಾಲ",
        loan_amount_inr=loan_amount_inr,
        term_loan_inr=term_loan_inr,
        working_capital_inr=working_capital_inr,
        indicative_apr_pct=apr_pct,
        tenure_months=tenure_months,
        monthly_emi_exact=cf_out.emi,
        monthly_emi_kfs_rounded=cf_out.emi_kfs_rounded,
        annual_debt_service_inr=cf_out.annual_debt_service,
        core_dscr=cf_out.core_dscr,
        core_dscr_raw=cf_out.core_dscr_raw,
        dscr_pass=cf_out.dscr_pass,
        end_use_disbursement_mode=cf_out.end_use_control.disbursement_mode,
        end_use_citation=cf_out.end_use_control.citation,
        guarantee_summary=guarantee_summary,
        nodal_grievance_officer=NodalGrievanceOfficer(
            officer_name="Nodal Grievance Redressal Officer (Sandbox)",
            designation="Principal Nodal Officer — MSME & Digital Lending",
            email="grievance-msme-sandbox@bharatcredit.example.in",
            phone="1800-000-0103",
            portal_url="https://cms.rbi.org.in (RBI Complaint Management System — Sandbox Reference)",
        ),
        non_sanction_disclaimer=NON_SANCTION_DISCLAIMER,
        generated_at_ist=now_ist().strftime("%Y-%m-%d %H:%M IST"),
    )


def render_kfs_pdf_bytes(kfs_data: KfsRenderRequest) -> bytes:
    if not REGULAR_FONT.is_file() or not BOLD_FONT.is_file():
        raise RuntimeError("Bundled NotoSansKannada TTF font files are missing.")

    template = _jinja_env.get_template("kfs_kannada.html")
    rendered_html = template.render(
        kfs=kfs_data,
        regular_font_uri=REGULAR_FONT.as_uri(),
        bold_font_uri=BOLD_FONT.as_uri(),
        loan_amount_fmt=format_inr(kfs_data.loan_amount_inr, 0),
        term_loan_fmt=format_inr(kfs_data.term_loan_inr, 0),
        working_capital_fmt=format_inr(kfs_data.working_capital_inr, 0),
        emi_kfs_fmt=format_inr(kfs_data.monthly_emi_kfs_rounded, 0),
        emi_exact_fmt=format_inr(kfs_data.monthly_emi_exact, 2),
        annual_debt_service_fmt=format_inr(kfs_data.annual_debt_service_inr, 2),
        borrower_fee_fmt=format_inr(kfs_data.borrower_platform_fee_inr, 0),
    )
    return HTML(string=rendered_html, base_url=str(REPO_ROOT)).write_pdf()


def compile_dossier_response(payload: DossierCompileRequest) -> DossierCompileResponse:
    bundle = _evaluate_persona_bundle(case_id=payload.case_id, persona_id=payload.persona_id)
    profile = bundle["profile"]
    bp = profile["business_profile"]
    cf_out: CashflowOutput = bundle["cf_out"]
    bcri_out: BCRIOutput = bundle["bcri_out"]
    loan_amount_inr: float = bundle["loan_amount_inr"]
    term_loan_inr: float = bundle["term_loan_inr"]
    working_capital_inr: float = bundle["working_capital_inr"]
    informal_principal: float = bundle["informal_principal"]
    indicative_assets: float = bundle["indicative_assets"]

    resolved_district: DistrictChoice = payload.district or str(bp["district"])
    guarantee = _resolve_guarantee_election(
        loan_amount_inr=loan_amount_inr,
        term_loan_inr=term_loan_inr,
        working_capital_inr=working_capital_inr,
        missing_udyam=payload.missing_udyam,
        selected_guarantee=payload.selected_guarantee,
        policy_as_of_date=payload.policy_as_of_date,
    )
    udyam_card = _build_udyam_dic_card(
        district=resolved_district,
        missing_udyam=payload.missing_udyam,
        business_name=str(bp["name"]),
    )
    checklist = _build_statutory_checklist(
        cf_out=cf_out,
        bcri_out=bcri_out,
        guarantee=guarantee,
        udyam_card=udyam_card,
        missing_udyam=payload.missing_udyam,
        vendor_gstin_verified=payload.vendor_gstin_verified,
        ocr_audit_passed=payload.ocr_audit_passed,
    )

    tev_dpr_card = TevDprCard(
        business_name=str(bp["name"]),
        district=resolved_district,
        loan_amount_inr=loan_amount_inr,
        term_loan_inr=term_loan_inr,
        working_capital_inr=working_capital_inr,
        projected_annual_turnover_inr=cf_out.projected_annual_turnover,
        mpbf_nayak_inr=cf_out.mpbf_nayak,
        borrower_wc_margin_inr=cf_out.borrower_wc_margin,
        core_dscr=cf_out.core_dscr,
        core_dscr_raw=cf_out.core_dscr_raw,
        dscr_pass=cf_out.dscr_pass,
        disbursement_mode=cf_out.end_use_control.disbursement_mode,
        mudra_informal_refinance_blocked=cf_out.end_use_control.mudra_informal_refinance_blocked,
        end_use_citation=cf_out.end_use_control.citation,
        summary=(
            f"Zero-Diversion TEV-DPR: {format_inr(term_loan_inr)} machinery Term Loan locked to "
            f"{cf_out.end_use_control.disbursement_mode} ({cf_out.end_use_control.citation}); "
            f"{format_inr(working_capital_inr)} WC well within Nayak MPBF {format_inr(cf_out.mpbf_nayak, 2)}."
        ),
    )

    net_worth_card = NetWorthCard(
        owner_name=str(bp["name"]),
        indicative_machinery_and_assets_inr=indicative_assets,
        informal_hand_loan_principal_inr=informal_principal,
        informal_debt_interest_annual_inr=cf_out.informal_debt_interest,
        informal_debt_status=cf_out.informal_debt_status,
        indicative_net_worth_inr=round(indicative_assets - informal_principal, 2),
        post_emi_free_surplus_annual_inr=cf_out.post_emi_free_surplus_annual,
        disclosure_note=(
            "ILLUSTRATIVE (SYNTHETIC) Net-Worth summary; post-EMI organic surplus "
            f"({format_inr(cf_out.post_emi_free_surplus_annual, 2)}/yr) supports gradual "
            "voluntary informal hand-loan retirement without diverting MUDRA proceeds."
        ),
    )

    return DossierCompileResponse(
        case_id=payload.case_id,
        persona_id=payload.persona_id,
        provenance_badge="ILLUSTRATIVE (SYNTHETIC)",
        sandbox_badge="SANDBOX / SIMULATED",
        download_urls=DownloadUrls(
            kfs_pdf_url=f"/api/v1/tools/e/download/kfs/{payload.case_id}.pdf?persona_id={payload.persona_id}",
            cma_xlsx_url=(
                f"/api/v1/tools/e/download/cma/{payload.case_id}.xlsx"
                f"?persona_id={payload.persona_id}&missing_udyam={str(payload.missing_udyam).lower()}"
                f"&selected_guarantee={guarantee.effective_guarantee}"
                f"&policy_as_of_date={payload.policy_as_of_date}"
            ),
        ),
        cashflow_summary=cf_out,
        bcri_summary=bcri_out,
        tev_dpr_card=tev_dpr_card,
        net_worth_card=net_worth_card,
        udyam_dic_card=udyam_card,
        guarantee_election=guarantee,
        statutory_checklist=checklist,
        non_sanction_disclaimer=NON_SANCTION_DISCLAIMER,
        generated_at_ist=now_ist().strftime("%Y-%m-%d %H:%M IST"),
    )


def _style_header_row(ws: object, row_idx: int, col_count: int) -> None:
    fill = PatternFill(start_color="0F766E", end_color="0F766E", fill_type="solid")
    font = Font(bold=True, color="FFFFFF")
    for col in range(1, col_count + 1):
        cell = ws.cell(row=row_idx, column=col)
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(vertical="center", wrap_text=True)


def render_cma_xlsx_bytes(dossier: DossierCompileResponse) -> bytes:
    cf = dossier.cashflow_summary
    bcri = dossier.bcri_summary
    tev = dossier.tev_dpr_card
    guarantee = dossier.guarantee_election
    udyam = dossier.udyam_dic_card

    wb = Workbook()

    ws1 = wb.active
    ws1.title = "Cashflow_&_Core_DSCR"
    ws1.append(["ILLUSTRATIVE (SYNTHETIC) — BHARATCREDIT CMA WORKBOOK", dossier.case_id, dossier.persona_id])
    ws1.append(["NON_SANCTION_DISCLAIMER", dossier.non_sanction_disclaimer, ""])
    ws1.append(["Metric", "Computed Value", "Notes & Statutory Reference"])
    _style_header_row(ws1, 3, 3)

    sheet1_rows = [
        ("Verified Commercial UPI Revenue (R_UPI)", cf.r_upi, "Net of self-transfers & 72h round-trips"),
        ("Raw Naap Cash Ledger", cf.raw_ledger_cash, "12-month naap register cash collections"),
        ("Cloth Spend", cf.cloth_spend, "Verified cloth input purchases"),
        ("Physical Capacity Ceiling (C_phys = Cloth / 0.40)", cf.c_phys, "40% cloth-to-revenue physical cap"),
        ("Alignment Trust (lambda_trust)", cf.lambda_trust, "Ledger alignment factor"),
        ("Recognized Cash", cf.recognized_cash, "min(lambda_trust * ledger_cash, max(0, C_phys - R_UPI))"),
        ("Synthesized 12-Month Turnover (R_synth)", cf.r_synth, "R_UPI + Recognized Cash"),
        ("Direct Operating Expenses (OpEx)", cf.opex, "Cloth + Rent + Wages + Power/Maint"),
        ("Operating EBITDA", cf.operating_ebitda, "R_synth - OpEx"),
        ("Informal Debt Interest", cf.informal_debt_interest, cf.informal_debt_status),
        ("Net Business Cashflow (BCRI x3 Numerator)", cf.net_business_cashflow, "Operating EBITDA - Informal Interest"),
        ("Owner Household Draw", cf.owner_household_draw, "Explicit annual household living draw"),
        ("Income Tax", cf.tax, "Sec 44AD / New Regime"),
        ("Core CFADS", cf.core_cfads, "Net Business Cashflow - Household Draw - Tax"),
        ("Composite Loan Principal", tev.loan_amount_inr, "Single 36m amortizing model @ 11.0% p.a."),
        ("Monthly EMI", cf.emi, f"KFS Rounded Readout: {format_inr(cf.emi_kfs_rounded)}"),
        ("Annual Debt Service (12 * EMI)", cf.annual_debt_service, "Computed from unrounded emi_raw"),
        ("Strict Core DSCR (2-Decimal Display)", cf.core_dscr, "PASS >= 1.40x" if cf.dscr_pass else "FAIL < 1.40x"),
        ("Strict Core DSCR (Raw Unrounded Precision)", cf.core_dscr_raw, "Passed directly to Tool D BCRI"),
        ("Sensitivity: Omitted-Interest DSCR", cf.omitted_interest_false_pass_dscr, "False-pass risk if informal debt ignored"),
        ("Sensitivity: Double-Deducted DSCR", cf.double_deducted_sanity_dscr, "Sanity bound"),
        ("Post-EMI Free Surplus (Annual)", cf.post_emi_free_surplus_annual, "Organic surplus for voluntary hand-loan retirement"),
        ("End-Use Control Mode", cf.end_use_control.disbursement_mode, cf.end_use_control.citation),
    ]
    for label, value, note in sheet1_rows:
        ws1.append([label, value, note])
    for r_idx in range(4, 4 + len(sheet1_rows)):
        val_cell = ws1.cell(row=r_idx, column=2)
        if isinstance(val_cell.value, float):
            val_cell.number_format = "0.0000" if r_idx in (8, 22) else "#,##0.00"

    ws2 = wb.create_sheet(title="Nayak_WC_&_BCRI")
    ws2.append(["ILLUSTRATIVE (SYNTHETIC) — NAYAK WORKING CAPITAL & BCRI SCORECARD", dossier.case_id, ""])
    ws2.append(["BCRI_DISCLAIMER", BCRI_DISCLAIMER, ""])
    ws2.append(["Parameter / Feature", "Value / Points", "Details / Benchmark"])
    _style_header_row(ws2, 3, 3)

    nayak_rows = [
        ("Deseasonalized Growth Rate (g_capped)", cf.g_capped, f"{cf.g_capped_pct:.2f}% (floored 0%, capped 10%)"),
        ("Projected Annual Turnover", cf.projected_annual_turnover, "R_synth * (1 + g_capped)"),
        ("Nayak MPBF (20% Projected Turnover)", cf.mpbf_nayak, "0.20 * Projected Annual Turnover"),
        ("Borrower WC Margin (5% Projected Turnover)", cf.borrower_wc_margin, "0.05 * Projected Annual Turnover"),
        ("Requested Working Capital", tev.working_capital_inr, "Within Nayak MPBF ceiling"),
        ("Requested Term Loan (Machinery)", tev.term_loan_inr, tev.disbursement_mode),
        ("Total BCRI Score (0-100)", bcri.bcri, f"Tier: {bcri.tier}"),
        ("Population Median Baseline", bcri.population_median, "Per-feature rounded baseline"),
        ("Delta vs Population Median", bcri.delta_vs_median, "Additive attribution total"),
    ]
    for label, value, detail in nayak_rows:
        ws2.append([label, value, detail])
    for r_idx in range(4, 4 + len(nayak_rows)):
        cell = ws2.cell(row=r_idx, column=2)
        if isinstance(cell.value, float):
            cell.number_format = "0.0000" if r_idx == 4 else "#,##0.00"

    ws2.append([])
    bcri_hdr_row = ws2.max_row + 1
    ws2.append(
        [
            "Feature Key",
            "Description",
            "Weight",
            "Raw Value",
            "Points",
            "Median Points",
            "Delta vs Median",
        ]
    )
    _style_header_row(ws2, bcri_hdr_row, 7)
    for item in bcri.feature_breakdown:
        ws2.append(
            [
                item.feature_key,
                item.description,
                item.weight,
                item.raw_value,
                item.points,
                item.median_points,
                item.delta_vs_median,
            ]
        )

    ws3 = wb.create_sheet(title="Guarantee_&_Checklist")
    ws3.append(["ILLUSTRATIVE (SYNTHETIC) — GUARANTEE ELECTION & 15-ITEM CHECKLIST", dossier.case_id, ""])
    ws3.append(["Policy As-Of Date", guarantee.policy_as_of_date, f"Effective Guarantee: {guarantee.effective_guarantee}"])
    ws3.append(
        [
            "Zero-Delay Fallback Banner",
            guarantee.zero_delay_fallback_banner or "N/A (Udyam Verified — CGTMSE Eligible)",
            f"CGTMSE Disabled: {guarantee.cgtmse_disabled_due_to_missing_udyam}",
        ]
    )
    ws3.append(
        [
            "Guarantee ID",
            "Label",
            "Eligible",
            "Udyam Required",
            "Cover %",
            "Annual Fee %",
            "Est. Year 1 Fee (INR)",
            "Coverage Basis",
            "Citation",
        ]
    )
    _style_header_row(ws3, 4, 9)
    for opt in guarantee.options:
        ws3.append(
            [
                opt.guarantee_id,
                opt.label,
                str(opt.eligible),
                str(opt.udyam_required),
                opt.guarantee_cover_pct,
                opt.annual_fee_pct,
                opt.estimated_year1_fee_inr,
                opt.coverage_basis,
                opt.citation,
            ]
        )

    ws3.append([])
    ws3.append(["Udyam / DIC Status", udyam.udyam_status, f"NIC-2008: {udyam.nic_2008_code} | District: {udyam.district}"])
    if udyam.dic_office is not None:
        ws3.append(
            [
                "DIC Hand-Off Routing",
                udyam.dic_routing_id,
                f"{udyam.dic_office.office_name}, {udyam.dic_office.address} | {udyam.dic_office.email} | {udyam.dic_office.phone}",
            ]
        )
    else:
        ws3.append(["Udyam Registration Number", udyam.udyam_registration_number, udyam.sidbi_uap_draft_summary])

    ws3.append([])
    chk_hdr_row = ws3.max_row + 1
    ws3.append(["Item #", "Document Name", "Category", "Status", "Evidence Reference"])
    _style_header_row(ws3, chk_hdr_row, 5)
    for chk in dossier.statutory_checklist:
        ws3.append(
            [
                chk.item_number,
                chk.document_name,
                chk.category,
                chk.status,
                chk.evidence_ref,
            ]
        )

    for ws in (ws1, ws2, ws3):
        ws.column_dimensions["A"].width = 44
        ws.column_dimensions["B"].width = 24
        ws.column_dimensions["C"].width = 48
        ws.column_dimensions["D"].width = 22
        ws.column_dimensions["E"].width = 36

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


@router.post("/dossier", response_model=DossierCompileResponse)
def compile_dossier_endpoint(
    payload: DossierCompileRequest,
    store: StateStore = Depends(get_state_store),
) -> DossierCompileResponse:
    if not CASE_ID_REGEX.fullmatch(payload.case_id):
        raise HTTPException(
            status_code=400,
            detail={
                "error_code": "INVALID_CASE_ID",
                "message": "case_id must contain only 1-64 alphanumeric, underscore, or hyphen characters.",
            },
        )
    discard_if_revoked(case_id=payload.case_id, session_id=None, store=store)
    return compile_dossier_response(payload)


@router.get("/download/kfs/{case_id}.pdf")
def download_kfs_pdf(
    case_id: str,
    persona_id: Literal["SAVITHA", "REKHA"] = Query(default="SAVITHA"),
    store: StateStore = Depends(get_state_store),
) -> Response:
    if not CASE_ID_REGEX.fullmatch(case_id):
        raise HTTPException(
            status_code=400,
            detail={
                "error_code": "INVALID_CASE_ID",
                "message": "case_id must contain only 1-64 alphanumeric, underscore, or hyphen characters.",
            },
        )

    discard_if_revoked(case_id=case_id, session_id=None, store=store)
    kfs_request = build_default_kfs_request(case_id=case_id, persona_id=persona_id)
    pdf_bytes = render_kfs_pdf_bytes(kfs_request)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="bharatcredit_kfs_{case_id}.pdf"'
        },
    )


@router.get("/download/cma/{case_id}.xlsx")
def download_cma_xlsx(
    case_id: str,
    persona_id: Literal["SAVITHA", "REKHA"] = Query(default="SAVITHA"),
    district: DistrictChoice | None = Query(default=None),
    missing_udyam: bool = Query(default=False),
    selected_guarantee: GuaranteeChoice = Query(default="CGTMSE_WOMEN_90"),
    policy_as_of_date: PolicyDateChoice = Query(default="2026-11-15"),
    store: StateStore = Depends(get_state_store),
) -> Response:
    if not CASE_ID_REGEX.fullmatch(case_id):
        raise HTTPException(
            status_code=400,
            detail={
                "error_code": "INVALID_CASE_ID",
                "message": "case_id must contain only 1-64 alphanumeric, underscore, or hyphen characters.",
            },
        )

    discard_if_revoked(case_id=case_id, session_id=None, store=store)
    dossier = compile_dossier_response(
        DossierCompileRequest(
            case_id=case_id,
            persona_id=persona_id,
            district=district,
            missing_udyam=missing_udyam,
            selected_guarantee=selected_guarantee,
            policy_as_of_date=policy_as_of_date,
        )
    )
    xlsx_bytes = render_cma_xlsx_bytes(dossier)
    return Response(
        content=xlsx_bytes,
        media_type=XLSX_MEDIA_TYPE,
        headers={
            "Content-Disposition": f'attachment; filename="bharatcredit_cma_{case_id}.xlsx"'
        },
    )
