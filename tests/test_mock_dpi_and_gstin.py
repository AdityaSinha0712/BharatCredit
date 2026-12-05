"""Unit and API contract tests for GSTIN validator and consolidated sandbox DPI router."""

from datetime import datetime, timedelta
from pathlib import Path
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest

from backend.routers.mock_dpi import (
    MockAARequest,
    MockCbsRequest,
    MockUliDicRequest,
    NON_SANCTION_DISCLAIMER,
    router as mock_dpi_router,
)
from backend.services.gstin_validator import (
    DocumentAuditInput,
    SYNTHETIC_SAVITHA_VENDOR_GSTIN,
    SYNTHETIC_SAVITHA_VENDOR_GSTIN_PREFIX,
    audit_document_evidence,
    compute_gstin_check_digit,
    validate_gstin,
)
from backend.state_store import StateStore
from backend.tools.tool_a_consent import (
    IST,
    get_cognis_purger,
    get_state_store,
    make_default_cognis_purger,
    router as tool_a_router,
)


def _create_app(store: StateStore) -> FastAPI:
    app = FastAPI()
    app.include_router(tool_a_router)
    app.include_router(mock_dpi_router)
    app.dependency_overrides[get_state_store] = lambda: store
    app.dependency_overrides[get_cognis_purger] = lambda: make_default_cognis_purger(store)
    return app


def _grant_active_consent(
    client: TestClient,
    *,
    case_id: str = "SAVITHA_CASE_01",
    owner_id: str = "OWNER_SAVITHA_SYNTHETIC",
    session_id: str = "SESS_DPI_01",
    artefact_id: str = "CONSENT-DPI-103",
) -> None:
    exp = (datetime.now(IST) + timedelta(hours=1)).isoformat()
    resp = client.post(
        "/api/v1/tools/a/consent/grant",
        json={
            "case_id": case_id,
            "owner_id": owner_id,
            "session_id": session_id,
            "consent_artefact_id": artefact_id,
            "purpose_code": "103",
            "fetch_type": "ONETIME",
            "expires_at_ist": exp,
            "sahamati_flags": {
                "CC016_revocable": True,
                "CC017_data_life_separated": True,
                "CC032_no_wrapper_consent": True,
            },
        },
    )
    assert resp.status_code == 200


def test_gstin_mod36_checksum_and_format_validation() -> None:
    check_char = compute_gstin_check_digit(SYNTHETIC_SAVITHA_VENDOR_GSTIN_PREFIX)
    assert len(SYNTHETIC_SAVITHA_VENDOR_GSTIN) == 15
    assert SYNTHETIC_SAVITHA_VENDOR_GSTIN.endswith(check_char)

    valid_res = validate_gstin(SYNTHETIC_SAVITHA_VENDOR_GSTIN)
    assert valid_res.is_valid is True
    assert valid_res.state_code == "29"
    assert valid_res.error_code is None

    short_res = validate_gstin(SYNTHETIC_SAVITHA_VENDOR_GSTIN_PREFIX)
    assert short_res.is_valid is False
    assert short_res.error_code == "INVALID_GSTIN_LENGTH"

    wrong_char = "9" if check_char != "9" else "7"
    corrupted_gstin = SYNTHETIC_SAVITHA_VENDOR_GSTIN_PREFIX + wrong_char
    bad_chk = validate_gstin(corrupted_gstin)
    assert bad_chk.is_valid is False
    assert bad_chk.error_code == "INVALID_GSTIN_CHECKSUM"
    assert bad_chk.expected_check_digit == check_char

    bad_state = validate_gstin("98MOCKS0001Z1Z8")
    assert bad_state.is_valid is False
    assert bad_state.error_code == "INVALID_GSTIN_STATE_CODE"

    missing_res = validate_gstin("")
    assert missing_res.is_valid is False
    assert missing_res.error_code == "MISSING_GSTIN"


def test_document_audit_evidence_and_fixture_fallbacks() -> None:
    cropped_verdict = audit_document_evidence(
        DocumentAuditInput(
            case_id="SAVITHA_CASE_01",
            fixture_id="CROPPED_LEDGER_14_DIGIT_GSTIN",
        )
    )
    assert cropped_verdict.status == "FAIL"
    assert cropped_verdict.ocr_confidence == 0.61
    assert cropped_verdict.defect_codes == [
        "LOW_OCR_CONFIDENCE",
        "CROPPED_DATE_COLUMN",
        "INVALID_GSTIN_LENGTH",
    ]
    assert cropped_verdict.kannada_retake_instruction is not None
    assert "14" in cropped_verdict.kannada_retake_instruction

    clean_verdict = audit_document_evidence(
        DocumentAuditInput(
            case_id="SAVITHA_CASE_01",
            fixture_id="CLEAN_RETAKE_SAVITHA",
        )
    )
    assert clean_verdict.status == "PASS"
    assert clean_verdict.ocr_confidence == 0.94
    assert clean_verdict.gstin_validation.is_valid is True
    assert clean_verdict.upi_variance_pct == 0.0
    assert clean_verdict.defect_codes == []
    assert clean_verdict.kannada_retake_instruction is None

    variance_fail = audit_document_evidence(
        DocumentAuditInput(
            case_id="SAVITHA_CASE_01",
            ocr_confidence=0.91,
            extracted_gstin=SYNTHETIC_SAVITHA_VENDOR_GSTIN,
            extracted_cash_total_inr=580000.0,
            reference_cash_or_upi_inr=488000.0,
        )
    )
    assert variance_fail.status == "FAIL"
    assert "UPI_VARIANCE_EXCEEDS_15_PCT" in variance_fail.defect_codes

    low_ocr_and_bad_gstin = audit_document_evidence(
        DocumentAuditInput(
            case_id="SAVITHA_CASE_01",
            ocr_confidence=0.70,
            extracted_gstin=SYNTHETIC_SAVITHA_VENDOR_GSTIN_PREFIX + "9",
            extracted_cash_total_inr=488000.0,
            reference_cash_or_upi_inr=488000.0,
        )
    )
    assert low_ocr_and_bad_gstin.status == "FAIL"
    assert "LOW_OCR_CONFIDENCE" in low_ocr_and_bad_gstin.defect_codes
    assert "INVALID_GSTIN_CHECKSUM" in low_ocr_and_bad_gstin.defect_codes


def test_mock_aa_enforces_consent_populates_store_and_fails_closed_after_revoke(
    tmp_path: Path,
) -> None:
    store = StateStore(db_path=tmp_path / "mock_aa.db")
    client = TestClient(_create_app(store))

    denied = client.post(
        "/api/v1/mock/aa",
        json={
            "case_id": "SAVITHA_CASE_01",
            "consent_artefact_id": "MISSING-CONSENT",
            "persona_id": "SAVITHA",
        },
    )
    assert denied.status_code == 403

    _grant_active_consent(client, artefact_id="CONSENT-AA-01")
    ok_resp = client.post(
        "/api/v1/mock/aa",
        json={
            "case_id": "SAVITHA_CASE_01",
            "consent_artefact_id": "CONSENT-AA-01",
            "persona_id": "SAVITHA",
            "session_id": "SESS_DPI_01",
        },
    )
    assert ok_resp.status_code == 200
    body = ok_resp.json()
    assert body["sandbox_badge"] == "SANDBOX / SIMULATED"
    assert body["provenance_badge"] == "ILLUSTRATIVE (SYNTHETIC)"
    assert body["purpose_code"] == "103"
    assert body["fi_type"] == "DEPOSIT"
    assert body["Account"]["Summary"]["ifscCode"] == "PKGB0013141"
    assert "SAVITHA_CASE_01" in store.rebit_raw_store

    rev_resp = client.post(
        "/api/v1/tools/a/consent/revoke-purge",
        json={
            "consent_artefact_id": "CONSENT-AA-01",
            "case_id": "SAVITHA_CASE_01",
            "owner_id": "OWNER_SAVITHA_SYNTHETIC",
        },
    )
    assert rev_resp.status_code == 200
    assert "SAVITHA_CASE_01" not in store.rebit_raw_store

    post_rev_aa = client.post(
        "/api/v1/mock/aa",
        json={
            "case_id": "SAVITHA_CASE_01",
            "consent_artefact_id": "CONSENT-AA-01",
            "persona_id": "SAVITHA",
        },
    )
    assert post_rev_aa.status_code == 403
    assert post_rev_aa.json()["detail"]["error_code"] == "CONSENT_REVOKED"


def test_mock_uli_dic_gstin_and_both_jurisdictional_dic_offices(tmp_path: Path) -> None:
    store = StateStore(db_path=tmp_path / "mock_dic.db")
    client = TestClient(_create_app(store))

    verified = client.post(
        "/api/v1/mock/uli-dic",
        json={
            "case_id": "SAVITHA_CASE_01",
            "district": "Ramanagara",
            "missing_udyam": False,
            "vendor_gstin": SYNTHETIC_SAVITHA_VENDOR_GSTIN,
        },
    )
    assert verified.status_code == 200
    v_body = verified.json()
    assert v_body["sandbox_badge"] == "SANDBOX / SIMULATED"
    assert v_body["udyam_status"] == "VERIFIED_MOCK"
    assert v_body["udyam_registration_number"] == "UDYAM-KR-MOCK-0000001"
    assert v_body["nic_2008_code"] == "14105"
    assert v_body["gstin_validation"]["is_valid"] is True

    rmn_missing = client.post(
        "/api/v1/mock/uli-dic",
        json={
            "case_id": "SAVITHA_CASE_01",
            "district": "Ramanagara",
            "missing_udyam": True,
        },
    )
    assert rmn_missing.status_code == 200
    r_body = rmn_missing.json()
    assert r_body["sandbox_badge"] == "SANDBOX / SIMULATED"
    assert r_body["udyam_status"] == "MISSING"
    assert r_body["nic_2008_code"] == "14105"
    assert r_body["zero_delay_fallback_scheme"] == "CGFMU"
    assert r_body["dic_routing_id"].startswith("DIC-SANDBOX-RMN-")
    assert r_body["dic_office"]["address"] == "Industrial Estate, Ramanagara – 571511"
    assert r_body["dic_office"]["email"] == "jd-ramanagara@karnatakaindustry.gov.in"
    assert r_body["dic_office"]["phone"] == "080-7273008"

    blr_missing = client.post(
        "/api/v1/mock/uli-dic",
        json={
            "case_id": "REKHA_CASE_01",
            "district": "Bengaluru Rural",
            "missing_udyam": True,
        },
    )
    assert blr_missing.status_code == 200
    b_body = blr_missing.json()
    assert b_body["sandbox_badge"] == "SANDBOX / SIMULATED"
    assert b_body["dic_routing_id"].startswith("DIC-SANDBOX-BLR-")
    assert (
        b_body["dic_office"]["address"]
        == "Beerasandra Village, Devanahalli Taluk – 562110"
    )
    assert b_body["dic_office"]["email"] == "jd-bang-r@karnatakaindustry.gov.in"
    assert b_body["dic_office"]["phone"] == "080-29787458"


def test_mock_cbs_rbi_para6_offers_and_gate_s8_otp_consent_enforcement(
    tmp_path: Path,
) -> None:
    store = StateStore(db_path=tmp_path / "mock_cbs.db")
    client = TestClient(_create_app(store))

    offers_resp = client.post(
        "/api/v1/mock/cbs",
        json={
            "action": "OFFERS",
            "case_id": "SAVITHA_CASE_01",
            "loan_amount_inr": 300000.0,
        },
    )
    assert offers_resp.status_code == 200
    o_body = offers_resp.json()
    assert o_body["sandbox_badge"] == "SANDBOX / SIMULATED"
    assert o_body["regulatory_citation"] == "RBI/2025-26/36 Para 6"
    assert len(o_body["matched_lenders"]) >= 3
    assert len(o_body["unmatched_lenders"]) >= 2
    assert o_body["matched_lenders"][0]["emi_inr"] == 9821.62
    assert o_body["non_sanction_disclaimer"] == NON_SANCTION_DISCLAIMER

    _grant_active_consent(client, artefact_id="CONSENT-CBS-01")

    no_otp = client.post(
        "/api/v1/mock/cbs",
        json={
            "action": "SUBMIT",
            "case_id": "SAVITHA_CASE_01",
            "consent_artefact_id": "CONSENT-CBS-01",
            "selected_lender_id": "KAGB_PMMY",
            "gate_s8_otp_verified": False,
        },
    )
    assert no_otp.status_code == 403
    assert no_otp.json()["detail"]["error_code"] == "GATE_S8_OTP_REQUIRED"

    bad_lender = client.post(
        "/api/v1/mock/cbs",
        json={
            "action": "SUBMIT",
            "case_id": "SAVITHA_CASE_01",
            "consent_artefact_id": "CONSENT-CBS-01",
            "selected_lender_id": "KINARA_CAPITAL",
            "gate_s8_otp_verified": True,
        },
    )
    assert bad_lender.status_code == 400
    assert bad_lender.json()["detail"]["error_code"] == "INVALID_LENDER_SELECTION"

    submit_ok = client.post(
        "/api/v1/mock/cbs",
        json={
            "action": "SUBMIT",
            "case_id": "SAVITHA_CASE_01",
            "consent_artefact_id": "CONSENT-CBS-01",
            "selected_lender_id": "KAGB_PMMY",
            "gate_s8_otp_verified": True,
        },
    )
    assert submit_ok.status_code == 200
    s_body = submit_ok.json()
    assert s_body["sandbox_badge"] == "SANDBOX / SIMULATED"
    assert s_body["sandbox_submission_id"].startswith("CBS-SANDBOX-")
    assert s_body["selected_lender"] == "Karnataka Grameena Bank"
    assert s_body["non_sanction_disclaimer"] == NON_SANCTION_DISCLAIMER

    client.post(
        "/api/v1/tools/a/consent/revoke-purge",
        json={
            "consent_artefact_id": "CONSENT-CBS-01",
            "case_id": "SAVITHA_CASE_01",
            "owner_id": "OWNER_SAVITHA_SYNTHETIC",
        },
    )
    submit_revoked = client.post(
        "/api/v1/mock/cbs",
        json={
            "action": "SUBMIT",
            "case_id": "SAVITHA_CASE_01",
            "consent_artefact_id": "CONSENT-CBS-01",
            "selected_lender_id": "KAGB_PMMY",
            "gate_s8_otp_verified": True,
        },
    )
    assert submit_revoked.status_code == 403
    assert submit_revoked.json()["detail"]["error_code"] == "CONSENT_REVOKED"


def test_mock_dpi_and_audit_schemas_forbid_extra_fields() -> None:
    with pytest.raises(ValidationError):
        DocumentAuditInput.model_validate(
            {"case_id": "C1", "unexpected": "forbidden"}
        )
    with pytest.raises(ValidationError):
        MockAARequest.model_validate(
            {
                "case_id": "C1",
                "consent_artefact_id": "CA1",
                "unexpected": "forbidden",
            }
        )
    with pytest.raises(ValidationError):
        MockUliDicRequest.model_validate(
            {
                "case_id": "C1",
                "district": "Ramanagara",
                "unexpected": "forbidden",
            }
        )
    with pytest.raises(ValidationError):
        MockCbsRequest.model_validate(
            {
                "action": "OFFERS",
                "case_id": "C1",
                "unexpected": "forbidden",
            }
        )
