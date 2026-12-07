"""Deterministic Tool E Part 1: WeasyPrint Noto Sans Kannada RBI KFS PDF Generator."""

import json
from pathlib import Path
import re
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from jinja2 import Environment, FileSystemLoader, select_autoescape
from weasyprint import HTML

from backend.routers.mock_dpi import NON_SANCTION_DISCLAIMER
from backend.schemas.cashflow import CashflowInput
from backend.schemas.dossier import KfsRenderRequest, NodalGrievanceOfficer
from backend.schemas.rebit_deposit import ReBITDepositPayload
from backend.state_store import StateStore
from backend.tools.tool_a_consent import discard_if_revoked, get_state_store, now_ist
from backend.tools.tool_c_cashflow import evaluate_cashflow

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
TEMPLATES_DIR = REPO_ROOT / "backend" / "templates"
FONTS_DIR = REPO_ROOT / "backend" / "assets" / "fonts"
FIXTURES_DIR = REPO_ROOT / "data" / "fixtures"

REGULAR_FONT = FONTS_DIR / "NotoSansKannada-Regular.ttf"
BOLD_FONT = FONTS_DIR / "NotoSansKannada-Bold.ttf"
CASE_ID_REGEX = re.compile(r"^[A-Za-z0-9_-]{1,64}$")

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


def build_default_kfs_request(
    case_id: str,
    persona_id: Literal["SAVITHA", "REKHA"] = "SAVITHA",
) -> KfsRenderRequest:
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
        apr_pct = float(loan_cfg["annual_interest_rate"]) * 100.0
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
                annual_interest_rate=float(loan_cfg["annual_interest_rate"]),
                tenure_months=tenure_months,
            )
        )
        guarantee_summary = (
            "Mutually Exclusive Election (CGTMSE OR CGFMU): Eligible for CGTMSE Revamped CGS-I "
            "(90% Women Cover, ~0.333% AGF, Udyam Verified) OR Post-11 Nov 2026 CGFMU "
            "(0.75% fee, Dual Basis: disbursement on ₹1,20,000 WC & outstanding on ₹1,80,000 TL)."
        )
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
        apr_pct = annual_rate * 100.0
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
        indicative_apr_pct=round(apr_pct, 1),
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
            portal_url="https://sachet.rbi.org.in (RBI CMS Sandbox Reference)",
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
