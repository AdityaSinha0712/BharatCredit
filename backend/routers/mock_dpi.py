"""Consolidated sandbox DPI mock router (/api/v1/mock/aa, /uli-dic, /cbs)."""

import json
from pathlib import Path
from typing import Literal
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from backend.config import Settings, get_settings
from backend.schemas.consent import ConsentVerifyRequest
from backend.schemas.rebit_deposit import ReBITAccount, ReBITDepositPayload
from backend.services.doc_image_audit import audit_uploaded_document_image
from backend.services.gstin_validator import (
    DocumentAuditInput,
    DocumentAuditVerdict,
    GSTINValidationResult,
    audit_document_evidence,
    validate_gstin,
)
from backend.state_store import StateStore
from backend.tools.tool_a_consent import (
    discard_if_revoked,
    get_state_store,
    now_ist,
    verify_consent,
)

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
FIXTURES_DIR = REPO_ROOT / "data" / "fixtures"

NON_SANCTION_DISCLAIMER = (
    "BharatCredit is a hackathon prototype. Completing this workflow or receiving "
    "a sandbox receipt does NOT constitute an actual loan sanction, binding credit "
    "offer, or fund disbursement."
)

router = APIRouter(prefix="/api/v1/mock", tags=["mock-dpi"])
doc_audit_router = APIRouter(prefix="/api/v1/tools", tags=["doc-audit"])


class MockAARequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(..., min_length=1)
    consent_artefact_id: str = Field(..., min_length=1)
    persona_id: Literal["SAVITHA", "REKHA"] = "SAVITHA"
    session_id: str | None = None


class MockAAResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sandbox_badge: Literal["SANDBOX / SIMULATED"]
    provenance_badge: Literal["ILLUSTRATIVE (SYNTHETIC)"]
    case_id: str
    persona_id: Literal["SAVITHA", "REKHA"]
    consent_artefact_id: str
    purpose_code: Literal["103"]
    fi_type: Literal["DEPOSIT"]
    schema_version: Literal["1.1.3"]
    schema_uri: Literal["http://api.rebit.org.in/FISchema/deposit"]
    Account: ReBITAccount
    rebit_deposit: ReBITDepositPayload


class DicJurisdictionContact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    office_name: str
    address: str
    email: str
    phone: str


class MockUliDicRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(..., min_length=1)
    district: Literal["Ramanagara", "Bengaluru Rural"]
    missing_udyam: bool = False
    vendor_gstin: str | None = None


class MockUliDicResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sandbox_badge: Literal["SANDBOX / SIMULATED"]
    provenance_badge: Literal["ILLUSTRATIVE (SYNTHETIC)"]
    case_id: str
    district: Literal["Ramanagara", "Bengaluru Rural"]
    udyam_status: Literal["VERIFIED_MOCK", "MISSING"]
    udyam_registration_number: str | None
    nic_2008_code: Literal["14105"]
    zero_delay_fallback_scheme: Literal["CGFMU"] | None
    dic_routing_id: str | None
    dic_office: DicJurisdictionContact | None
    gstin_validation: GSTINValidationResult | None


class MatchedLenderOffer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lender_id: str
    lender_name: str
    scheme_name: str
    apr_pct: float
    tenure_months: int
    emi_inr: float
    processing_fee_inr: float
    kfs_preview_path: str


class UnmatchedLenderDisclosure(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lender_id: str
    lender_name: str
    reason_code: str
    reason: str


class MockCbsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["OFFERS", "SUBMIT"]
    case_id: str = Field(..., min_length=1)
    loan_amount_inr: float = Field(default=300000.0, gt=0.0)
    consent_artefact_id: str | None = None
    session_id: str | None = None
    selected_lender_id: str | None = None
    gate_s8_otp_verified: bool = False


class MockCbsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sandbox_badge: Literal["SANDBOX / SIMULATED"]
    provenance_badge: Literal["ILLUSTRATIVE (SYNTHETIC)"]
    action: Literal["OFFERS", "SUBMIT"]
    case_id: str
    regulatory_citation: Literal["RBI/2025-26/36 Para 6"]
    matched_lenders: list[MatchedLenderOffer] = Field(default_factory=list)
    unmatched_lenders: list[UnmatchedLenderDisclosure] = Field(default_factory=list)
    sandbox_submission_id: str | None = None
    selected_lender: str | None = None
    timestamp_ist: str
    non_sanction_disclaimer: str


DIC_CONTACTS: dict[str, DicJurisdictionContact] = {
    "Bengaluru Rural": DicJurisdictionContact(
        office_name="Bengaluru Rural DIC",
        address="Beerasandra Village, Devanahalli Taluk – 562110",
        email="jd-bang-r@karnatakaindustry.gov.in",
        phone="080-29787458",
    ),
    "Ramanagara": DicJurisdictionContact(
        office_name="Ramanagara DIC",
        address="Industrial Estate, Ramanagara – 571511",
        email="jd-ramanagara@karnatakaindustry.gov.in",
        phone="080-7273008",
    ),
}


def _compute_emi(principal: float, annual_rate: float, tenure_months: int = 36) -> float:
    r_m = annual_rate / 12.0
    comp = (1.0 + r_m) ** tenure_months
    return round(principal * (r_m * comp) / (comp - 1.0), 2)


def _build_lender_matrix(
    case_id: str, loan_amount_inr: float
) -> tuple[list[MatchedLenderOffer], list[UnmatchedLenderDisclosure]]:
    kfs_url = f"/api/v1/tools/e/download/kfs/{case_id}.pdf"
    matched = [
        MatchedLenderOffer(
            lender_id="KAGB_PMMY",
            lender_name="Karnataka Grameena Bank",
            scheme_name="PMMY Kishore Composite",
            apr_pct=11.0,
            tenure_months=36,
            emi_inr=_compute_emi(loan_amount_inr, 0.11, 36),
            processing_fee_inr=0.0,
            kfs_preview_path=kfs_url,
        ),
        MatchedLenderOffer(
            lender_id="UJJIVAN_SFB_MSME",
            lender_name="Ujjivan Small Finance Bank",
            scheme_name="Micro Enterprise Composite Loan",
            apr_pct=12.5,
            tenure_months=36,
            emi_inr=_compute_emi(loan_amount_inr, 0.125, 36),
            processing_fee_inr=0.0,
            kfs_preview_path=kfs_url,
        ),
        MatchedLenderOffer(
            lender_id="JANA_SFB_MSME",
            lender_name="Jana Small Finance Bank",
            scheme_name="MSME Udyam Growth Facility",
            apr_pct=13.0,
            tenure_months=36,
            emi_inr=_compute_emi(loan_amount_inr, 0.13, 36),
            processing_fee_inr=0.0,
            kfs_preview_path=kfs_url,
        ),
    ]
    unmatched = [
        UnmatchedLenderDisclosure(
            lender_id="KINARA_CAPITAL",
            lender_name="Kinara Capital",
            reason_code="TICKET_SECTOR_FILTER",
            reason=(
                "Minimum machinery ticket threshold (> Rs 5,00,000) does not match "
                f"requested Rs {loan_amount_inr:,.0f} micro boutique facility."
            ),
        ),
        UnmatchedLenderDisclosure(
            lender_id="STAND_UP_INDIA_DESK",
            lender_name="Scheduled Commercial Bank — Stand-Up India Desk",
            reason_code="GREENFIELD_10L_FLOOR_UNMET",
            reason=(
                "Statutorily restricted to greenfield enterprises with loans above "
                "Rs 10,00,000 (PIB PRID 2334978)."
            ),
        ),
    ]
    return matched, unmatched


@router.post("/aa", response_model=MockAAResponse)
def mock_aa_fetch(
    payload: MockAARequest,
    store: StateStore = Depends(get_state_store),
) -> MockAAResponse:
    verify_consent(
        ConsentVerifyRequest(
            consent_artefact_id=payload.consent_artefact_id,
            case_id=payload.case_id,
            session_id=payload.session_id,
        ),
        store=store,
    )

    fixture_filename = (
        "savitha_rebit_deposit.json"
        if payload.persona_id == "SAVITHA"
        else "rekha_rebit_deposit.json"
    )
    fixture_path = FIXTURES_DIR / fixture_filename
    raw_dict = json.loads(fixture_path.read_text(encoding="utf-8"))
    raw_dict["consent_artefact_id"] = payload.consent_artefact_id
    rebit_obj = ReBITDepositPayload.model_validate(raw_dict)

    store.rebit_raw_store[payload.case_id] = rebit_obj.model_dump()

    return MockAAResponse(
        sandbox_badge="SANDBOX / SIMULATED",
        provenance_badge="ILLUSTRATIVE (SYNTHETIC)",
        case_id=payload.case_id,
        persona_id=payload.persona_id,
        consent_artefact_id=payload.consent_artefact_id,
        purpose_code=rebit_obj.purpose_code,
        fi_type=rebit_obj.fi_type,
        schema_version=rebit_obj.schema_version,
        schema_uri=rebit_obj.schema_uri,
        Account=rebit_obj.Account,
        rebit_deposit=rebit_obj,
    )


@router.post("/uli-dic", response_model=MockUliDicResponse)
def mock_uli_dic_check(
    payload: MockUliDicRequest,
    store: StateStore = Depends(get_state_store),
) -> MockUliDicResponse:
    discard_if_revoked(case_id=payload.case_id, session_id=None, store=store)
    gstin_res = (
        validate_gstin(payload.vendor_gstin)
        if payload.vendor_gstin is not None
        else None
    )

    if payload.missing_udyam:
        dist_tag = "RMN" if payload.district == "Ramanagara" else "BLR"
        routing_id = f"DIC-SANDBOX-{dist_tag}-{uuid.uuid4().hex[:8].upper()}"
        return MockUliDicResponse(
            sandbox_badge="SANDBOX / SIMULATED",
            provenance_badge="ILLUSTRATIVE (SYNTHETIC)",
            case_id=payload.case_id,
            district=payload.district,
            udyam_status="MISSING",
            udyam_registration_number=None,
            nic_2008_code="14105",
            zero_delay_fallback_scheme="CGFMU",
            dic_routing_id=routing_id,
            dic_office=DIC_CONTACTS[payload.district],
            gstin_validation=gstin_res,
        )

    return MockUliDicResponse(
        sandbox_badge="SANDBOX / SIMULATED",
        provenance_badge="ILLUSTRATIVE (SYNTHETIC)",
        case_id=payload.case_id,
        district=payload.district,
        udyam_status="VERIFIED_MOCK",
        udyam_registration_number="UDYAM-KR-MOCK-0000001",
        nic_2008_code="14105",
        zero_delay_fallback_scheme=None,
        dic_routing_id=None,
        dic_office=None,
        gstin_validation=gstin_res,
    )


@router.post("/cbs", response_model=MockCbsResponse)
def mock_cbs_gateway(
    payload: MockCbsRequest,
    store: StateStore = Depends(get_state_store),
) -> MockCbsResponse:
    matched, unmatched = _build_lender_matrix(payload.case_id, payload.loan_amount_inr)
    ts_ist = now_ist().isoformat()

    if payload.action == "OFFERS":
        discard_if_revoked(
            case_id=payload.case_id, session_id=payload.session_id, store=store
        )
        return MockCbsResponse(
            sandbox_badge="SANDBOX / SIMULATED",
            provenance_badge="ILLUSTRATIVE (SYNTHETIC)",
            action="OFFERS",
            case_id=payload.case_id,
            regulatory_citation="RBI/2025-26/36 Para 6",
            matched_lenders=matched,
            unmatched_lenders=unmatched,
            sandbox_submission_id=None,
            selected_lender=None,
            timestamp_ist=ts_ist,
            non_sanction_disclaimer=NON_SANCTION_DISCLAIMER,
        )

    if not payload.consent_artefact_id:
        raise HTTPException(
            status_code=403,
            detail={
                "error_code": "CONSENT_REQUIRED",
                "message": "Active Tool A consent_artefact_id is required for CBS submission.",
            },
        )

    verify_consent(
        ConsentVerifyRequest(
            consent_artefact_id=payload.consent_artefact_id,
            case_id=payload.case_id,
            session_id=payload.session_id,
        ),
        store=store,
    )

    if not payload.gate_s8_otp_verified:
        raise HTTPException(
            status_code=403,
            detail={
                "error_code": "GATE_S8_OTP_REQUIRED",
                "message": (
                    "Gate S8 Kannada KFS review and explicit borrower OTP approval "
                    "are required before submission."
                ),
            },
        )

    selected_name: str | None = None
    if payload.selected_lender_id is None:
        selected_name = matched[0].lender_name
    else:
        for item in matched:
            if payload.selected_lender_id in (item.lender_id, item.lender_name):
                selected_name = item.lender_name
                break
        if selected_name is None:
            raise HTTPException(
                status_code=400,
                detail={
                    "error_code": "INVALID_LENDER_SELECTION",
                    "message": (
                        f"Selected lender {payload.selected_lender_id!r} is not in "
                        "the matched RBI Para 6 lender list."
                    ),
                },
            )

    submission_id = f"CBS-SANDBOX-{uuid.uuid4().hex[:10].upper()}"
    return MockCbsResponse(
        sandbox_badge="SANDBOX / SIMULATED",
        provenance_badge="ILLUSTRATIVE (SYNTHETIC)",
        action="SUBMIT",
        case_id=payload.case_id,
        regulatory_citation="RBI/2025-26/36 Para 6",
        matched_lenders=matched,
        unmatched_lenders=unmatched,
        sandbox_submission_id=submission_id,
        selected_lender=selected_name,
        timestamp_ist=ts_ist,
        non_sanction_disclaimer=NON_SANCTION_DISCLAIMER,
    )


def get_doc_audit_settings() -> Settings:
    return get_settings()


def get_doc_audit_gemini_transport() -> httpx.BaseTransport | None:
    return None


@doc_audit_router.post("/doc-audit", response_model=DocumentAuditVerdict)
async def document_audit_endpoint(
    request: Request,
    store: StateStore = Depends(get_state_store),
    settings: Settings = Depends(get_doc_audit_settings),
    gemini_transport: httpx.BaseTransport | None = Depends(
        get_doc_audit_gemini_transport
    ),
) -> DocumentAuditVerdict:
    content_type = request.headers.get("content-type", "").lower()

    if "multipart/form-data" in content_type:
        form = await request.form()
        case_id = str(form.get("case_id") or "").strip()
        if not case_id:
            raise HTTPException(
                status_code=422,
                detail={
                    "error_code": "MISSING_CASE_ID",
                    "message": "case_id form field is required.",
                },
            )
        discard_if_revoked(case_id=case_id, session_id=None, store=store)

        upload = form.get("file")
        if upload is None or not hasattr(upload, "read"):
            raise HTTPException(
                status_code=422,
                detail={
                    "error_code": "MISSING_IMAGE_FILE",
                    "message": "Multipart image field 'file' is required.",
                },
            )
        image_bytes = await upload.read()
        document_type = str(form.get("document_type") or "naap_ledger").strip()
        raw_ref = form.get("reference_cash_or_upi_inr")
        try:
            ref_amount = float(raw_ref) if raw_ref is not None else 488000.0
        except ValueError as exc:
            raise HTTPException(
                status_code=422,
                detail={
                    "error_code": "INVALID_REFERENCE_AMOUNT",
                    "message": "reference_cash_or_upi_inr must be numeric.",
                },
            ) from exc

        verdict = audit_uploaded_document_image(
            case_id=case_id,
            image_bytes=image_bytes,
            filename=getattr(upload, "filename", None),
            content_type=getattr(upload, "content_type", None),
            document_type=document_type,
            reference_cash_or_upi_inr=ref_amount,
            settings=settings,
            gemini_transport=gemini_transport,
        )
        store.ocr_image_store[case_id] = {
            "fixture_id": None,
            "document_type": document_type,
            "status": verdict.status,
            "ocr_confidence": verdict.ocr_confidence,
            "timestamp_ist": now_ist().isoformat(),
        }
        return verdict

    try:
        raw_json = await request.json()
        payload = DocumentAuditInput.model_validate(raw_json)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors()) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail={
                "error_code": "INVALID_JSON_PAYLOAD",
                "message": "Invalid JSON body for /api/v1/tools/doc-audit.",
            },
        ) from exc

    discard_if_revoked(case_id=payload.case_id, session_id=None, store=store)
    verdict = audit_document_evidence(payload)
    store.ocr_image_store[payload.case_id] = {
        "fixture_id": payload.fixture_id,
        "status": verdict.status,
        "ocr_confidence": verdict.ocr_confidence,
        "timestamp_ist": now_ist().isoformat(),
    }
    return verdict
