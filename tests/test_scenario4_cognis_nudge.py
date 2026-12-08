"""Scenario 4 end-to-end tests: Cognis milestone persistence, +7d nudge, and fail-closed revocation."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from backend.main import app
from backend.routers.cognis import RECOURSE_DISCLAIMER
from backend.state_store import StateStore
from backend.tools.tool_a_consent import get_state_store

IST = timezone(timedelta(hours=5, minutes=30))

REKHA_MILESTONES = [
    "Clear Rs 1,800 gold-loan overdue (RBI/2024-25/60 fortnightly CIC update)",
    "Right-size loan request from Rs 3.0L to Rs 2.4L (Core DSCR 1.65x PASS)",
    "Route +Rs 18,000/month tailoring collections onto UPI QR",
]


def _future_ist(hours: int = 24) -> str:
    return (datetime.now(IST) + timedelta(hours=hours)).isoformat()


@pytest.fixture()
def isolated_client(tmp_path: Path):
    store = StateStore(db_path=tmp_path / "scenario4_cognis.db")
    app.dependency_overrides[get_state_store] = lambda: store
    try:
        with TestClient(app) as client:
            yield client, store
    finally:
        app.dependency_overrides.clear()


def _grant_rekha_consent(
    client: TestClient,
    *,
    case_id: str,
    consent_artefact_id: str,
    owner_id: str = "OWNER_REKHA_SYNTHETIC",
    session_id: str = "SESS_REKHA_S4",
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


def test_scenario_4_full_flow_save_milestones_and_trigger_7d_nudge(
    isolated_client,
) -> None:
    client, store = isolated_client
    case_id = "REKHA_SCEN4_01"
    owner_id = "OWNER_REKHA_SYNTHETIC"
    consent_id = "CONSENT_REKHA_S4_01"
    session_id = "SESS_REKHA_S4_01"

    _grant_rekha_consent(
        client,
        case_id=case_id,
        consent_artefact_id=consent_id,
        owner_id=owner_id,
        session_id=session_id,
    )

    save_resp = client.post(
        "/api/v1/cognis/milestones/save",
        json={
            "case_id": case_id,
            "owner_id": owner_id,
            "consent_artefact_id": consent_id,
            "session_id": session_id,
            "case_stage": "S6_COACHING",
            "informal_debt_detected": False,
            "target_loan_inr": 240000.0,
            "pending_milestones": REKHA_MILESTONES,
        },
    )
    assert save_resp.status_code == 200
    saved = save_resp.json()
    assert saved["namespace"] == "bharatcredit_case_financials"
    assert saved["case_id"] == case_id
    assert saved["owner_id"] == owner_id
    assert saved["saved_facts"]["pending_milestones"] == REKHA_MILESTONES
    assert saved["saved_facts"]["target_loan_inr"] == 240000.0
    assert (owner_id, case_id) in store.cognis_financial_store

    nudge_resp = client.post(
        "/api/v1/cognis/nudge-7d",
        json={
            "case_id": case_id,
            "owner_id": owner_id,
            "session_id": session_id,
            "persona_id": "REKHA",
            "simulated_days_elapsed": 7,
        },
    )
    assert nudge_resp.status_code == 200
    nudge = nudge_resp.json()
    assert nudge["namespace"] == "bharatcredit_case_financials"
    assert nudge["simulated_days_elapsed"] == 7
    assert nudge["pending_milestones"] == REKHA_MILESTONES
    assert nudge["target_loan_inr"] == 240000.0
    assert nudge["provenance_badge"] == "ILLUSTRATIVE (SYNTHETIC)"
    assert nudge["recourse_disclaimer"] == RECOURSE_DISCLAIMER
    assert "₹1,800" in nudge["kannada_nudge_message"]
    assert "RBI/2024-25/60" in nudge["kannada_nudge_message"]
    assert "46.01" in nudge["kannada_nudge_message"]
    assert "60.68" in nudge["kannada_nudge_message"]
    assert "69.66" in nudge["kannada_nudge_message"]

    milestones = nudge["counterfactual_progression"]["milestones"]
    assert [m["bcri"] for m in milestones] == [46.01, 60.68, 69.66]
    assert [m["core_dscr"] for m in milestones] == [1.32, 1.65, 1.65]


def test_nudge_without_saved_milestones_returns_404_honestly(isolated_client) -> None:
    client, _ = isolated_client
    resp = client.post(
        "/api/v1/cognis/nudge-7d",
        json={
            "case_id": "REKHA_UNSAVED_01",
            "owner_id": "OWNER_REKHA_SYNTHETIC",
            "persona_id": "REKHA",
            "simulated_days_elapsed": 7,
        },
    )
    assert resp.status_code == 404
    assert resp.json()["detail"]["error_code"] == "COGNIS_MILESTONES_NOT_FOUND"


def test_save_without_consent_fails_closed_403(isolated_client) -> None:
    client, _ = isolated_client
    resp = client.post(
        "/api/v1/cognis/milestones/save",
        json={
            "case_id": "REKHA_NO_CONSENT",
            "owner_id": "OWNER_REKHA_SYNTHETIC",
            "consent_artefact_id": "MISSING_CONSENT_999",
            "pending_milestones": REKHA_MILESTONES,
        },
    )
    assert resp.status_code == 403
    assert resp.json()["detail"]["error_code"] == "CONSENT_NOT_FOUND"


def test_revoke_purge_wipes_cognis_and_blocks_nudge_and_save_with_403(
    isolated_client,
) -> None:
    client, store = isolated_client
    case_id = "REKHA_REVOKE_S4"
    owner_id = "OWNER_REKHA_SYNTHETIC"
    consent_id = "CONSENT_REKHA_REV_S4"
    session_id = "SESS_REKHA_REV_S4"

    _grant_rekha_consent(
        client,
        case_id=case_id,
        consent_artefact_id=consent_id,
        owner_id=owner_id,
        session_id=session_id,
    )

    save_ok = client.post(
        "/api/v1/cognis/milestones/save",
        json={
            "case_id": case_id,
            "owner_id": owner_id,
            "consent_artefact_id": consent_id,
            "session_id": session_id,
            "pending_milestones": REKHA_MILESTONES,
        },
    )
    assert save_ok.status_code == 200
    assert (owner_id, case_id) in store.cognis_financial_store

    revoke_resp = client.post(
        "/api/v1/tools/a/consent/revoke-purge",
        json={
            "consent_artefact_id": consent_id,
            "case_id": case_id,
            "owner_id": owner_id,
            "session_id": session_id,
        },
    )
    assert revoke_resp.status_code == 200
    assert (owner_id, case_id) not in store.cognis_financial_store

    nudge_blocked = client.post(
        "/api/v1/cognis/nudge-7d",
        json={
            "case_id": case_id,
            "owner_id": owner_id,
            "session_id": session_id,
            "persona_id": "REKHA",
            "simulated_days_elapsed": 7,
        },
    )
    assert nudge_blocked.status_code == 403
    assert nudge_blocked.json()["detail"]["error_code"] == "CONSENT_REVOKED"

    save_blocked = client.post(
        "/api/v1/cognis/milestones/save",
        json={
            "case_id": case_id,
            "owner_id": owner_id,
            "consent_artefact_id": consent_id,
            "session_id": session_id,
            "pending_milestones": REKHA_MILESTONES,
        },
    )
    assert save_blocked.status_code == 403
    assert save_blocked.json()["detail"]["error_code"] == "CONSENT_REVOKED"


def test_cognis_save_and_nudge_forbid_extra_pii_fields(isolated_client) -> None:
    client, _ = isolated_client
    save_pii = client.post(
        "/api/v1/cognis/milestones/save",
        json={
            "case_id": "REKHA_PII_01",
            "owner_id": "OWNER_REKHA_SYNTHETIC",
            "consent_artefact_id": "CONSENT_PII_01",
            "pending_milestones": REKHA_MILESTONES,
            "pan": "MOCK-PAN-00001",
            "mobile": "0000000001",
        },
    )
    assert save_pii.status_code == 422

    nudge_pii = client.post(
        "/api/v1/cognis/nudge-7d",
        json={
            "case_id": "REKHA_PII_01",
            "owner_id": "OWNER_REKHA_SYNTHETIC",
            "mobile": "0000000001",
        },
    )
    assert nudge_pii.status_code == 422
