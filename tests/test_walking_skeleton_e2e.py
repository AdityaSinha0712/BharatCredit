"""End-to-end Walking Skeleton verification suite (Scenarios 1, 2, 3, static JS, and Rekha counterfactuals)."""

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re

from fastapi.testclient import TestClient
import pytest

from backend.main import app
from backend.routers.mock_dpi import NON_SANCTION_DISCLAIMER
from backend.state_store import StateStore
from backend.tools.tool_a_consent import get_state_store
from backend.tools.tool_d_bcri import POPULATION_MEDIAN_FEATURES

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURES_DIR = REPO_ROOT / "data" / "fixtures"
IST = timezone(timedelta(hours=5, minutes=30))


def _future_ist(hours: int = 24) -> str:
    return (datetime.now(IST) + timedelta(hours=hours)).isoformat()


@pytest.fixture()
def isolated_client(tmp_path: Path):
    store = StateStore(db_path=tmp_path / "walking_skeleton.db")
    app.dependency_overrides[get_state_store] = lambda: store
    try:
        with TestClient(app) as client:
            yield client, store
    finally:
        app.dependency_overrides.clear()


def _grant_consent(
    client: TestClient,
    *,
    case_id: str,
    consent_artefact_id: str,
    owner_id: str = "OWNER_SAVITHA_SYNTHETIC",
    session_id: str = "SESS_E2E_01",
) -> None:
    resp = client.post(
        "/api/v1/tools/a/consent/grant",
        json={
            "case_id": case_id,
            "owner_id": owner_id,
            "session_id": session_id,
            "consent_artefact_id": consent_artefact_id,
            "purpose_code": "103",
            "fetch_type": "ONETIME",
            "expires_at_ist": _future_ist(24),
            "sahamati_flags": {
                "CC016_revocable": True,
                "CC017_data_life_separated": True,
                "CC032_no_wrapper_consent": True,
            },
        },
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "ACTIVE"


def test_all_five_js_modules_serve_200_with_zero_cdn_or_broken_scripts(
    isolated_client,
) -> None:
    client, _ = isolated_client
    index_resp = client.get("/")
    assert index_resp.status_code == 200
    html = index_resp.text

    script_srcs = re.findall(r'<script\s+src="([^"]+)"\s*></script>', html)
    expected_scripts = [
        "/assets/vendor/chart.umd.min.js",
        "/js/state.js",
        "/js/api_client.js",
        "/js/voice_client.js",
        "/js/tab2_branch_mgr.js",
        "/js/tab1_facilitator.js",
    ]
    assert script_srcs == expected_scripts

    for src in expected_scripts:
        asset_resp = client.get(src)
        assert asset_resp.status_code == 200, f"Script asset failed: {src}"
        assert "javascript" in asset_resp.headers["content-type"]
        if src.startswith("/js/"):
            body_lower = asset_resp.text.lower()
            for forbidden in ("cdn.jsdelivr.net", "cdnjs.cloudflare.com", "unpkg.com"):
                assert forbidden not in body_lower


def test_scenario_1_doc_audit_cropped_fail_then_clean_retake_pass(
    isolated_client,
) -> None:
    client, store = isolated_client
    case_id = "SAVITHA_SCEN1_E2E"
    _grant_consent(
        client,
        case_id=case_id,
        consent_artefact_id="CONSENT_SCEN1_01",
    )

    fail_resp = client.post(
        "/api/v1/tools/doc-audit",
        json={
            "case_id": case_id,
            "fixture_id": "CROPPED_LEDGER_14_DIGIT_GSTIN",
        },
    )
    assert fail_resp.status_code == 200
    fail_body = fail_resp.json()
    assert fail_body["status"] == "FAIL"
    assert fail_body["ocr_confidence"] < 0.75
    assert fail_body["gstin_validation"]["is_valid"] is False
    assert fail_body["gstin_validation"]["error_code"] == "INVALID_GSTIN_LENGTH"
    assert "CROPPED_DATE_COLUMN" in fail_body["defect_codes"]
    assert fail_body["kannada_retake_instruction"]
    assert case_id in store.ocr_image_store

    pass_resp = client.post(
        "/api/v1/tools/doc-audit",
        json={
            "case_id": case_id,
            "fixture_id": "CLEAN_RETAKE_SAVITHA",
        },
    )
    assert pass_resp.status_code == 200
    pass_body = pass_resp.json()
    assert pass_body["status"] == "PASS"
    assert pass_body["ocr_confidence"] == 0.94
    assert pass_body["gstin_validation"]["is_valid"] is True
    assert len(pass_body["gstin_validation"]["gstin"]) == 15
    assert pass_body["defect_codes"] == []
    assert pass_body["kannada_retake_instruction"] is None


def test_scenario_2_revoke_purge_and_fail_closed_403_across_all_downstream_routes(
    isolated_client,
) -> None:
    client, store = isolated_client
    case_id = "SAVITHA_SCEN2_E2E"
    consent_id = "CONSENT_SCEN2_01"
    session_id = "SESS_SCEN2_01"
    _grant_consent(
        client,
        case_id=case_id,
        consent_artefact_id=consent_id,
        session_id=session_id,
    )

    aa_ok = client.post(
        "/api/v1/mock/aa",
        json={
            "case_id": case_id,
            "consent_artefact_id": consent_id,
            "persona_id": "SAVITHA",
            "session_id": session_id,
        },
    )
    assert aa_ok.status_code == 200
    assert case_id in store.rebit_raw_store

    doc_ok = client.post(
        "/api/v1/tools/doc-audit",
        json={"case_id": case_id, "fixture_id": "CLEAN_RETAKE_SAVITHA"},
    )
    assert doc_ok.status_code == 200
    assert case_id in store.ocr_image_store

    revoke_resp = client.post(
        "/api/v1/tools/a/consent/revoke-purge",
        json={
            "consent_artefact_id": consent_id,
            "case_id": case_id,
            "owner_id": "OWNER_SAVITHA_SYNTHETIC",
            "session_id": session_id,
        },
    )
    assert revoke_resp.status_code == 200
    receipt = revoke_resp.json()
    assert receipt["purge_completion_status"] == "COMPLETED"
    assert receipt["erasure_receipt_id"].startswith("ER-")
    assert receipt["re_audit_log_retention_days"] == 365
    assert case_id not in store.rebit_raw_store
    assert case_id not in store.ocr_image_store

    savitha_profile = json.loads(
        (FIXTURES_DIR / "savitha_profile.json").read_text(encoding="utf-8")
    )
    savitha_rebit = json.loads(
        (FIXTURES_DIR / "savitha_rebit_deposit.json").read_text(encoding="utf-8")
    )
    inputs = savitha_profile["inputs"]

    blocked_responses = [
        client.post(
            "/api/v1/mock/aa",
            json={
                "case_id": case_id,
                "consent_artefact_id": consent_id,
                "persona_id": "SAVITHA",
                "session_id": session_id,
            },
        ),
        client.post(
            "/api/v1/tools/doc-audit",
            json={"case_id": case_id, "fixture_id": "CLEAN_RETAKE_SAVITHA"},
        ),
        client.post(
            "/api/v1/tools/b/policy/verify",
            json={"case_id": case_id, "policy_as_of_date": "2026-11-15"},
        ),
        client.post(
            "/api/v1/tools/c/cashflow",
            json={
                "case_id": case_id,
                "rebit_deposit": savitha_rebit,
                "monthly_ledger_cash": inputs["monthly_ledger_cash"],
                "seasonal_indices": inputs["seasonal_indices"],
                "lambda_trust": inputs["lambda_trust"],
                "owner_household_draw_annual": inputs["owner_household_draw_annual"],
                "tax_annual": inputs["tax_annual"],
                "loan_amount_inr": 300000.0,
            },
        ),
        client.post(
            "/api/v1/tools/d/bcri",
            json={
                "case_id": case_id,
                "features": POPULATION_MEDIAN_FEATURES.model_dump(),
            },
        ),
        client.post(
            "/api/v1/tools/e/dossier",
            json={"case_id": case_id, "persona_id": "SAVITHA"},
        ),
        client.get(f"/api/v1/tools/e/download/kfs/{case_id}.pdf"),
        client.get(f"/api/v1/tools/e/download/cma/{case_id}.xlsx"),
    ]

    for resp in blocked_responses:
        assert resp.status_code == 403
        assert resp.json()["detail"]["error_code"] == "CONSENT_REVOKED"


def test_scenario_3_policy_toggle_dossier_downloads_and_gate_s8_cbs_submit(
    isolated_client,
) -> None:
    client, _ = isolated_client
    case_id = "SAVITHA_SCEN3_E2E"
    consent_id = "CONSENT_SCEN3_01"
    session_id = "SESS_SCEN3_01"
    _grant_consent(
        client,
        case_id=case_id,
        consent_artefact_id=consent_id,
        session_id=session_id,
    )

    pre_policy = client.post(
        "/api/v1/tools/b/policy/verify",
        json={
            "case_id": case_id,
            "policy_as_of_date": "2026-11-01",
            "loan_amount_inr": 300000.0,
            "existing_unit": True,
            "is_woman_owned": True,
            "udyam_registered": True,
        },
    )
    assert pre_policy.status_code == 200
    pre_body = pre_policy.json()
    assert pre_body["active_cgfmu_node"] == "CGFMU_PRE_NOV2026"
    assert pre_body["cgfmu_fee_pct"] == 1.0
    assert pre_body["cgfmu_dual_coverage_basis"] is False

    post_policy = client.post(
        "/api/v1/tools/b/policy/verify",
        json={
            "case_id": case_id,
            "policy_as_of_date": "2026-11-15",
            "loan_amount_inr": 300000.0,
            "existing_unit": True,
            "is_woman_owned": True,
            "udyam_registered": True,
        },
    )
    assert post_policy.status_code == 200
    post_body = post_policy.json()
    assert post_body["active_cgfmu_node"] == "CGFMU_POST_NOV2026"
    assert post_body["cgfmu_fee_pct"] == 0.75
    assert post_body["cgfmu_dual_coverage_basis"] is True
    disq_ids = {item["scheme_id"] for item in post_body["disqualified_schemes"]}
    assert "STAND_UP_INDIA_2026" in disq_ids
    assert "BUDGET_2CR_UNNOTIFIED" in disq_ids
    assert "PMEGP_2_0_CONDITIONAL" in disq_ids
    assert len(post_body["verified_citations"]) > 0
    assert all(c["verbatim_match"] is True for c in post_body["verified_citations"])

    dossier_resp = client.post(
        "/api/v1/tools/e/dossier",
        json={
            "case_id": case_id,
            "persona_id": "SAVITHA",
            "district": "Ramanagara",
            "missing_udyam": True,
            "selected_guarantee": "CGTMSE_WOMEN_90",
            "policy_as_of_date": "2026-11-15",
        },
    )
    assert dossier_resp.status_code == 200
    dossier = dossier_resp.json()
    assert len(dossier["download_urls"]) == 2
    assert len(dossier["statutory_checklist"]) == 15
    assert dossier["udyam_dic_card"]["udyam_status"] == "MISSING"
    assert dossier["udyam_dic_card"]["dic_office"]["office_name"] == "Ramanagara DIC"
    assert dossier["guarantee_election"]["cgtmse_disabled_due_to_missing_udyam"] is True
    assert dossier["guarantee_election"]["effective_guarantee"] == "CGFMU_POST_NOV2026"
    assert dossier["guarantee_election"]["zero_delay_fallback_banner"]

    kfs_resp = client.get(dossier["download_urls"]["kfs_pdf_url"])
    assert kfs_resp.status_code == 200
    assert kfs_resp.content.startswith(b"%PDF-")

    cma_resp = client.get(dossier["download_urls"]["cma_xlsx_url"])
    assert cma_resp.status_code == 200
    assert cma_resp.content.startswith(b"PK")

    offers_resp = client.post(
        "/api/v1/mock/cbs",
        json={
            "action": "OFFERS",
            "case_id": case_id,
            "loan_amount_inr": 300000.0,
            "session_id": session_id,
        },
    )
    assert offers_resp.status_code == 200
    offers = offers_resp.json()
    assert len(offers["matched_lenders"]) >= 2
    assert len(offers["unmatched_lenders"]) >= 1

    submit_resp = client.post(
        "/api/v1/mock/cbs",
        json={
            "action": "SUBMIT",
            "case_id": case_id,
            "loan_amount_inr": 300000.0,
            "consent_artefact_id": consent_id,
            "session_id": session_id,
            "selected_lender_id": offers["matched_lenders"][0]["lender_id"],
            "gate_s8_otp_verified": True,
        },
    )
    assert submit_resp.status_code == 200
    receipt = submit_resp.json()
    assert receipt["sandbox_badge"] == "SANDBOX / SIMULATED"
    assert receipt["sandbox_submission_id"].startswith("CBS-SANDBOX-")
    assert receipt["non_sanction_disclaimer"] == NON_SANCTION_DISCLAIMER


def test_rekha_counterfactual_endpoint_returns_exact_ladder_and_respects_revocation(
    isolated_client,
) -> None:
    client, _ = isolated_client
    case_id = "REKHA_E2E"
    consent_id = "CONSENT_REKHA_E2E"
    _grant_consent(
        client,
        case_id=case_id,
        consent_artefact_id=consent_id,
        owner_id="OWNER_REKHA_SYNTHETIC",
        session_id="SESS_REKHA_E2E",
    )

    resp = client.get(f"/api/v1/tools/d/counterfactuals/{case_id}?persona_id=REKHA")
    assert resp.status_code == 200
    body = resp.json()
    assert body["case_id"] == case_id
    scores = [m["bcri"] for m in body["milestones"]]
    dscrs = [m["core_dscr"] for m in body["milestones"]]
    assert scores == [46.01, 60.68, 69.66]
    assert dscrs == [1.32, 1.65, 1.65]

    client.post(
        "/api/v1/tools/a/consent/revoke-purge",
        json={
            "consent_artefact_id": consent_id,
            "case_id": case_id,
            "owner_id": "OWNER_REKHA_SYNTHETIC",
            "session_id": "SESS_REKHA_E2E",
        },
    )
    revoked = client.get(f"/api/v1/tools/d/counterfactuals/{case_id}?persona_id=REKHA")
    assert revoked.status_code == 403
    assert revoked.json()["detail"]["error_code"] == "CONSENT_REVOKED"
