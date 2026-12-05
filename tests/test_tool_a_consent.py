"""Comprehensive unit and API contract tests for Tool A Consent & DPDP Purge Enforcer."""

from datetime import datetime, timedelta
from pathlib import Path
import sqlite3
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
import pytest

from backend.schemas.consent import (
    ConsentGrantRequest,
    ConsentVerifyRequest,
    RevokePurgeRequest,
    SahamatiFlags,
)
from backend.state_store import StateStore, StateStoreUnavailableError, hash_case_id
from backend.tools.tool_a_consent import (
    IST,
    discard_if_revoked,
    get_cognis_purger,
    get_state_store,
    get_superflow_canceller,
    grant_consent,
    make_default_cognis_purger,
    revoke_and_purge_consent,
    router,
    verify_consent,
)


def _build_test_app(store: StateStore) -> FastAPI:
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_state_store] = lambda: store
    app.dependency_overrides[get_cognis_purger] = lambda: make_default_cognis_purger(store)
    return app


def _valid_grant_payload(
    *,
    case_id: str = "SAVITHA_CASE_01",
    owner_id: str = "OWNER_SAVITHA_SYNTHETIC",
    session_id: str = "SESSION_SAVITHA_01",
    artefact_id: str = "CONSENT-103-001",
    purpose_code: str = "103",
    fetch_type: str = "ONETIME",
    expires_offset_minutes: int = 60,
    cc016: bool = True,
    cc017: bool = True,
    cc032: bool = True,
) -> dict:
    exp = (datetime.now(IST) + timedelta(minutes=expires_offset_minutes)).isoformat()
    return {
        "case_id": case_id,
        "owner_id": owner_id,
        "session_id": session_id,
        "consent_artefact_id": artefact_id,
        "purpose_code": purpose_code,
        "fetch_type": fetch_type,
        "expires_at_ist": exp,
        "sahamati_flags": {
            "CC016_revocable": cc016,
            "CC017_data_life_separated": cc017,
            "CC032_no_wrapper_consent": cc032,
        },
    }


def test_grant_and_verify_valid_onetime_purpose_103_and_wal_mode(tmp_path: Path) -> None:
    db_file = tmp_path / "bharatcredit.db"
    store = StateStore(db_path=db_file)
    client = TestClient(_build_test_app(store))

    conn = sqlite3.connect(str(db_file))
    try:
        mode = conn.execute("PRAGMA journal_mode;").fetchone()[0]
    finally:
        conn.close()
    assert str(mode).lower() == "wal"

    grant_resp = client.post("/api/v1/tools/a/consent/grant", json=_valid_grant_payload())
    assert grant_resp.status_code == 200
    grant_body = grant_resp.json()
    assert grant_body["verified"] is True
    assert grant_body["status"] == "ACTIVE"
    assert grant_body["purpose_code"] == "103"
    assert grant_body["fetch_type"] == "ONETIME"

    verify_resp = client.post(
        "/api/v1/tools/a/consent/verify",
        json={
            "consent_artefact_id": "CONSENT-103-001",
            "case_id": "SAVITHA_CASE_01",
            "session_id": "SESSION_SAVITHA_01",
        },
    )
    assert verify_resp.status_code == 200
    assert verify_resp.json()["verified"] is True


@pytest.mark.parametrize(
    ("overrides", "expected_error_code"),
    [
        ({"purpose_code": "PC004"}, "INVALID_PURPOSE_CODE"),
        ({"purpose_code": "PC005"}, "INVALID_PURPOSE_CODE"),
        ({"purpose_code": "101"}, "INVALID_PURPOSE_CODE"),
        ({"fetch_type": "PERIODIC"}, "INVALID_FETCH_TYPE"),
        ({"cc016": False}, "SAHAMATI_FLAGS_REQUIRED"),
        ({"cc017": False}, "SAHAMATI_FLAGS_REQUIRED"),
        ({"cc032": False}, "SAHAMATI_FLAGS_REQUIRED"),
        ({"expires_offset_minutes": -5}, "CONSENT_ALREADY_EXPIRED"),
    ],
)
def test_grant_rejects_deprecated_purpose_non_onetime_and_false_sahamati_flags(
    tmp_path: Path, overrides: dict, expected_error_code: str
) -> None:
    store = StateStore(db_path=tmp_path / "rejects.db")
    client = TestClient(_build_test_app(store))
    resp = client.post("/api/v1/tools/a/consent/grant", json=_valid_grant_payload(**overrides))
    assert resp.status_code == 400
    assert resp.json()["detail"]["error_code"] == expected_error_code


def test_consent_schemas_forbid_extra_fields(tmp_path: Path) -> None:
    store = StateStore(db_path=tmp_path / "extra.db")
    client = TestClient(_build_test_app(store))
    bad_payload = _valid_grant_payload()
    bad_payload["unexpected_field"] = "blocked"
    resp = client.post("/api/v1/tools/a/consent/grant", json=bad_payload)
    assert resp.status_code == 422


def test_expired_consent_fails_closed_with_403(tmp_path: Path) -> None:
    store = StateStore(db_path=tmp_path / "expiry.db")
    base_now = datetime(2026, 12, 5, 10, 0, 0, tzinfo=IST)
    grant_req = ConsentGrantRequest(
        case_id="SAVITHA_CASE_01",
        owner_id="OWNER_SAVITHA_SYNTHETIC",
        session_id="SESS_EXP_01",
        consent_artefact_id="CONSENT-EXP-001",
        purpose_code="103",
        fetch_type="ONETIME",
        expires_at_ist=(base_now + timedelta(minutes=15)).isoformat(),
        sahamati_flags=SahamatiFlags(
            CC016_revocable=True,
            CC017_data_life_separated=True,
            CC032_no_wrapper_consent=True,
        ),
    )
    grant_consent(grant_req, store=store, current_time=base_now)

    with pytest.raises(HTTPException) as exc_info:
        verify_consent(
            ConsentVerifyRequest(
                consent_artefact_id="CONSENT-EXP-001",
                case_id="SAVITHA_CASE_01",
                session_id="SESS_EXP_01",
            ),
            store=store,
            current_time=base_now + timedelta(minutes=16),
        )
    assert exc_info.value.status_code == 403
    assert exc_info.value.detail["error_code"] == "CONSENT_EXPIRED"
    assert store.get_consent("CONSENT-EXP-001")["status"] == "EXPIRED"


def test_full_revoke_purge_idempotency_late_discard_and_re_audit_partitioning(
    tmp_path: Path,
) -> None:
    db_file = tmp_path / "purge.db"
    store = StateStore(db_path=db_file)
    app = _build_test_app(store)
    client = TestClient(app)

    raw_case = "SAVITHA_CASE_SECRET_ID"
    raw_owner = "SAVITHA_OWNER_SECRET"
    client.post(
        "/api/v1/tools/a/consent/grant",
        json=_valid_grant_payload(
            case_id=raw_case,
            owner_id=raw_owner,
            session_id="SESS_LIVE_99",
            artefact_id="CONSENT-PURGE-001",
        ),
    )

    store.rebit_raw_store[raw_case] = {"balance": 1032000.00, "pan": "MOCK-PAN-00001"}
    store.ocr_image_store[raw_case] = b"raw-naap-image-bytes"
    store.cognis_financial_store[(raw_owner, raw_case)] = {"target_loan_inr": 300000.0}

    revoke_resp = client.post(
        "/api/v1/tools/a/consent/revoke-purge",
        json={
            "consent_artefact_id": "CONSENT-PURGE-001",
            "case_id": raw_case,
            "owner_id": raw_owner,
            "session_id": "SESS_LIVE_99",
            "superflow_run_id": "RUN-SF-01",
        },
    )
    assert revoke_resp.status_code == 200
    receipt = revoke_resp.json()
    assert receipt["purge_completion_status"] == "COMPLETED"
    assert receipt["purged_stores"] == [
        "rebit_raw",
        "ocr_images",
        "cognis_financial_facts",
    ]
    assert receipt["superflow_cancel_status"] == "CANCELLED"
    assert receipt["erasure_receipt_id"].startswith("ER-")
    assert receipt["re_audit_log_retention_days"] == 365
    assert "transient" in receipt["scope_disclaimer"]

    assert raw_case not in store.rebit_raw_store
    assert raw_case not in store.ocr_image_store
    assert (raw_owner, raw_case) not in store.cognis_financial_store

    repeat_resp = client.post(
        "/api/v1/tools/a/consent/revoke-purge",
        json={
            "consent_artefact_id": "CONSENT-PURGE-001",
            "case_id": raw_case,
            "owner_id": raw_owner,
        },
    )
    assert repeat_resp.status_code == 200
    assert repeat_resp.json()["erasure_receipt_id"] == receipt["erasure_receipt_id"]

    verify_after = client.post(
        "/api/v1/tools/a/consent/verify",
        json={"consent_artefact_id": "CONSENT-PURGE-001", "case_id": raw_case},
    )
    assert verify_after.status_code == 403
    assert verify_after.json()["detail"]["error_code"] == "CONSENT_REVOKED"

    with pytest.raises(HTTPException) as late_case_exc:
        discard_if_revoked(case_id=raw_case, session_id=None, store=store)
    assert late_case_exc.value.status_code == 403
    assert late_case_exc.value.detail["error_code"] == "CONSENT_REVOKED"

    with pytest.raises(HTTPException) as late_sess_exc:
        discard_if_revoked(case_id="OTHER_CASE", session_id="SESS_LIVE_99", store=store)
    assert late_sess_exc.value.status_code == 403
    assert late_sess_exc.value.detail["error_code"] == "CONSENT_REVOKED"

    audit_rows = store.list_audit_events("CONSENT-PURGE-001")
    event_types = [row["event_type"] for row in audit_rows]
    assert event_types == ["CONSENT_GRANTED", "CONSENT_REVOKED", "PURGE_COMPLETED"]
    expected_hash = hash_case_id(raw_case)
    for row in audit_rows:
        serialized = str(row)
        assert row["case_id_hash"] == expected_hash
        assert row["retention_days"] == 365
        assert raw_case not in serialized
        assert raw_owner not in serialized
        assert "1032000" not in serialized
        assert "MOCK-PAN-00001" not in serialized


def test_superflow_cancel_failure_still_completes_fail_closed_purge(tmp_path: Path) -> None:
    store = StateStore(db_path=tmp_path / "sf_fail.db")
    app = _build_test_app(store)

    def failing_canceller(case_id: str, run_id: str | None) -> bool:
        raise RuntimeError("SuperFlow webhook unreachable")

    app.dependency_overrides[get_superflow_canceller] = lambda: failing_canceller
    client = TestClient(app)

    client.post(
        "/api/v1/tools/a/consent/grant",
        json=_valid_grant_payload(artefact_id="CONSENT-SF-FAIL"),
    )
    store.rebit_raw_store["SAVITHA_CASE_01"] = {"txns": [1, 2, 3]}

    resp = client.post(
        "/api/v1/tools/a/consent/revoke-purge",
        json={
            "consent_artefact_id": "CONSENT-SF-FAIL",
            "case_id": "SAVITHA_CASE_01",
            "owner_id": "OWNER_SAVITHA_SYNTHETIC",
            "superflow_run_id": "RUN-TIMEOUT",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["purge_completion_status"] == "COMPLETED"
    assert body["superflow_cancel_status"] == "CANCEL_FAILED_BLOCKED_AT_BACKEND"
    assert body["erasure_receipt_id"].startswith("ER-")
    assert "SAVITHA_CASE_01" not in store.rebit_raw_store


@pytest.mark.asyncio
async def test_cognis_purge_retries_and_partial_retry_pending_withholds_receipt(
    tmp_path: Path,
) -> None:
    store = StateStore(db_path=tmp_path / "cognis_retry.db")
    grant_consent(
        ConsentGrantRequest.model_validate(_valid_grant_payload(artefact_id="CONSENT-COG-FAIL")),
        store=store,
    )

    attempts = 0

    def always_failing_cognis(owner_id: str, case_id: str) -> bool:
        nonlocal attempts
        attempts += 1
        raise ConnectionError("Cognis endpoint 503")

    with pytest.raises(HTTPException) as exc_info:
        await revoke_and_purge_consent(
            RevokePurgeRequest(
                consent_artefact_id="CONSENT-COG-FAIL",
                case_id="SAVITHA_CASE_01",
                owner_id="OWNER_SAVITHA_SYNTHETIC",
            ),
            store=store,
            cognis_purger=always_failing_cognis,
            retry_base_delay_sec=0.0,
        )

    assert attempts == 3
    assert exc_info.value.status_code == 503
    detail = exc_info.value.detail
    assert detail["purge_completion_status"] == "PARTIAL_RETRY_PENDING"
    assert "erasure_receipt_id" not in detail

    saved = store.get_consent("CONSENT-COG-FAIL")
    assert saved["status"] == "REVOKED"
    assert saved["purge_completion_status"] == "PARTIAL_RETRY_PENDING"
    assert saved["erasure_receipt_id"] is None

    with pytest.raises(HTTPException) as verify_exc:
        verify_consent(
            ConsentVerifyRequest(
                consent_artefact_id="CONSENT-COG-FAIL",
                case_id="SAVITHA_CASE_01",
            ),
            store=store,
        )
    assert verify_exc.value.status_code == 403
    assert verify_exc.value.detail["error_code"] == "CONSENT_REVOKED"

    flaky_calls = 0

    def recovers_on_third_try(owner_id: str, case_id: str) -> bool:
        nonlocal flaky_calls
        flaky_calls += 1
        return flaky_calls >= 3

    recovered_receipt = await revoke_and_purge_consent(
        RevokePurgeRequest(
            consent_artefact_id="CONSENT-COG-FAIL",
            case_id="SAVITHA_CASE_01",
            owner_id="OWNER_SAVITHA_SYNTHETIC",
        ),
        store=store,
        cognis_purger=recovers_on_third_try,
        retry_base_delay_sec=0.0,
    )
    assert flaky_calls == 3
    assert recovered_receipt.purge_completion_status == "COMPLETED"
    assert recovered_receipt.erasure_receipt_id.startswith("ER-")


def test_restart_persistence_across_fresh_sqlite_instances(tmp_path: Path) -> None:
    db_file = tmp_path / "restart.db"
    store_1 = StateStore(db_path=db_file)
    client_1 = TestClient(_build_test_app(store_1))

    client_1.post(
        "/api/v1/tools/a/consent/grant",
        json=_valid_grant_payload(artefact_id="CONSENT-RESTART-01"),
    )
    rev_1 = client_1.post(
        "/api/v1/tools/a/consent/revoke-purge",
        json={
            "consent_artefact_id": "CONSENT-RESTART-01",
            "case_id": "SAVITHA_CASE_01",
            "owner_id": "OWNER_SAVITHA_SYNTHETIC",
        },
    )
    receipt_id = rev_1.json()["erasure_receipt_id"]
    del client_1
    del store_1

    store_2 = StateStore(db_path=db_file)
    client_2 = TestClient(_build_test_app(store_2))

    verify_2 = client_2.post(
        "/api/v1/tools/a/consent/verify",
        json={
            "consent_artefact_id": "CONSENT-RESTART-01",
            "case_id": "SAVITHA_CASE_01",
        },
    )
    assert verify_2.status_code == 403
    assert verify_2.json()["detail"]["error_code"] == "CONSENT_REVOKED"

    rev_2 = client_2.post(
        "/api/v1/tools/a/consent/revoke-purge",
        json={
            "consent_artefact_id": "CONSENT-RESTART-01",
            "case_id": "SAVITHA_CASE_01",
            "owner_id": "OWNER_SAVITHA_SYNTHETIC",
        },
    )
    assert rev_2.status_code == 200
    assert rev_2.json()["erasure_receipt_id"] == receipt_id


def test_unwritable_or_memory_sqlite_path_fails_closed_with_503(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(StateStoreUnavailableError):
        StateStore(db_path=":memory:")

    blocker_file = tmp_path / "blocker_file"
    blocker_file.write_text("not-a-directory", encoding="utf-8")
    unwritable_db_path = blocker_file / "bharatcredit.db"

    monkeypatch.setenv("SQLITE_DB_PATH", str(unwritable_db_path))
    app = FastAPI()
    app.include_router(router)
    client = TestClient(app)

    grant_resp = client.post("/api/v1/tools/a/consent/grant", json=_valid_grant_payload())
    assert grant_resp.status_code == 503
    assert grant_resp.json()["detail"]["error_code"] == "SERVICE_UNAVAILABLE"

    verify_resp = client.post(
        "/api/v1/tools/a/consent/verify",
        json={"consent_artefact_id": "CONSENT-103-001", "case_id": "SAVITHA_CASE_01"},
    )
    assert verify_resp.status_code == 503
    assert verify_resp.json()["detail"]["error_code"] == "SERVICE_UNAVAILABLE"
