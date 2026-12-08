"""Verification tests for T2.4 Back-Stage Audit Drawer, RE Audit Log, and RBI Para 6 Multi-Lender Table."""

from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from backend.main import app
from backend.state_store import StateStore, StateStoreUnavailableError
from backend.tools.tool_a_consent import get_state_store

REPO_ROOT = Path(__file__).resolve().parent.parent
IST = timezone(timedelta(hours=5, minutes=30))


def _future_ist(hours: int = 24) -> str:
    return (datetime.now(IST) + timedelta(hours=hours)).isoformat()


@pytest.fixture()
def isolated_client(tmp_path: Path):
    store = StateStore(db_path=tmp_path / "audit_drawer_t24.db")
    app.dependency_overrides[get_state_store] = lambda: store
    try:
        with TestClient(app) as client:
            yield client, store
    finally:
        app.dependency_overrides.clear()


def test_re_compliance_audit_log_returns_hashed_non_financial_events_only(
    isolated_client,
) -> None:
    client, _ = isolated_client
    raw_case_id = "SAVITHA_AUDIT_LOG_CASE_99"
    consent_id = "CONSENT_AUDIT_LOG_99"
    expected_hash = hashlib.sha256(raw_case_id.encode("utf-8")).hexdigest()

    grant_resp = client.post(
        "/api/v1/tools/a/consent/grant",
        json={
            "case_id": raw_case_id,
            "owner_id": "OWNER_SAVITHA_SYNTHETIC",
            "session_id": "SESS_AUDIT_99",
            "consent_artefact_id": consent_id,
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
    assert grant_resp.status_code == 200

    revoke_resp = client.post(
        "/api/v1/tools/a/consent/revoke-purge",
        json={
            "consent_artefact_id": consent_id,
            "case_id": raw_case_id,
            "owner_id": "OWNER_SAVITHA_SYNTHETIC",
            "session_id": "SESS_AUDIT_99",
        },
    )
    assert revoke_resp.status_code == 200
    receipt_id = revoke_resp.json()["erasure_receipt_id"]

    audit_resp = client.get(
        f"/api/v1/tools/a/consent/audit-log?consent_artefact_id={consent_id}"
    )
    assert audit_resp.status_code == 200
    body = audit_resp.json()
    assert body["retention_days"] == 365
    assert body["total_events"] == 3

    event_types = [row["event_type"] for row in body["events"]]
    assert event_types == ["CONSENT_GRANTED", "CONSENT_REVOKED", "PURGE_COMPLETED"]
    for row in body["events"]:
        assert row["case_id_hash"] == expected_hash
        assert row["consent_artefact_id"] == consent_id
        assert row["retention_days"] == 365
    assert body["events"][-1]["erasure_receipt_id"] == receipt_id

    serialized = json.dumps(body)
    for forbidden_secret in (
        raw_case_id,
        "MOCK-PAN-00001",
        "0000000001",
        "currentBalance",
        "1446800",
    ):
        assert forbidden_secret not in serialized


def test_audit_log_fails_closed_with_503_when_sqlite_unavailable(
    isolated_client, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, store = isolated_client

    def _raise_unavailable(*args, **kwargs):
        raise StateStoreUnavailableError("Simulated SQLite read outage")

    monkeypatch.setattr(store, "list_audit_events", _raise_unavailable)
    resp = client.get("/api/v1/tools/a/consent/audit-log")
    assert resp.status_code == 503
    assert resp.json()["detail"]["error_code"] == "SERVICE_UNAVAILABLE"


def test_mock_cbs_offers_enforces_rbi_para6_unbiased_matched_and_unmatched_lenders(
    isolated_client,
) -> None:
    client, _ = isolated_client
    resp = client.post(
        "/api/v1/mock/cbs",
        json={
            "action": "OFFERS",
            "case_id": "SAVITHA_PARA6_CHECK",
            "loan_amount_inr": 300000.0,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["regulatory_citation"] == "RBI/2025-26/36 Para 6"
    assert body["sandbox_badge"] == "SANDBOX / SIMULATED"

    matched = body["matched_lenders"]
    matched_names = {m["lender_name"] for m in matched}
    assert {
        "Karnataka Grameena Bank",
        "Ujjivan Small Finance Bank",
        "Jana Small Finance Bank",
    }.issubset(matched_names)
    for lender in matched:
        assert lender["apr_pct"] > 0.0
        assert lender["emi_inr"] > 0.0
        assert lender["processing_fee_inr"] == 0.0
        assert lender["kfs_preview_path"].endswith(".pdf")

    unmatched = body["unmatched_lenders"]
    assert len(unmatched) >= 2
    unmatched_names = {u["lender_name"] for u in unmatched}
    assert "Kinara Capital" in unmatched_names
    assert any("Stand-Up India" in name for name in unmatched_names)
    for u in unmatched:
        assert u["reason_code"]
        assert u["reason"]


def test_frontend_js_wires_all_four_audit_drawer_panels_and_para6_table() -> None:
    tab2_js = (REPO_ROOT / "frontend" / "js" / "tab2_branch_mgr.js").read_text(
        encoding="utf-8"
    )
    tab1_js = (REPO_ROOT / "frontend" / "js" / "tab1_facilitator.js").read_text(
        encoding="utf-8"
    )
    api_js = (REPO_ROOT / "frontend" / "js" / "api_client.js").read_text(
        encoding="utf-8"
    )

    for panel_id in (
        "audit-verbatim-logs",
        "audit-rebit-json",
        "audit-compliance-matrix",
        "audit-trace-meta",
        "btn-toggle-audit-drawer",
        "audit-drawer-panel",
    ):
        assert panel_id in tab2_js

    assert "getConsentAuditLog" in api_js
    assert "/api/v1/tools/a/consent/audit-log" in api_js
    assert "multi-lender-table" in tab1_js
    assert "RBI/2025-26/36 Para 6" in tab1_js
