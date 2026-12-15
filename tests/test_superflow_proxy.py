"""Tests for /api/v1/superflow proxy router and Gate S1/S8 frontend wiring."""

import json
from pathlib import Path

from fastapi.testclient import TestClient
import httpx
import pytest

from backend.config import Settings
from backend.main import app
from backend.routers.superflow import (
    get_superflow_settings,
    get_superflow_transport,
)
from backend.state_store import StateStore
from backend.tools.tool_a_consent import get_state_store

REPO_ROOT = Path(__file__).resolve().parent.parent
WEBHOOK_URL = "https://inference.studio.lyzr.ai/api/workflows/execute"
APPROVAL_BASE = "https://inference.studio.lyzr.ai/api"


def _live_settings() -> Settings:
    return Settings(
        _env_file=None,
        LYZR_API_KEY="lyzr-live-secret-key",
        LYZR_SUPERFLOW_WEBHOOK_URL=WEBHOOK_URL,
        LYZR_APPROVAL_BASE_URL=APPROVAL_BASE,
        LYZR_WORKFLOW_ID="wf-superflow-test-123",
        LYZR_WEBHOOK_SECRET="lyzr-webhook-secret-xyz",
        BHARATCREDIT_CORE_URL="https://bharatcredit-production.up.railway.app",
    )


def _offline_settings() -> Settings:
    return Settings(
        _env_file=None,
        LYZR_API_KEY="",
        LYZR_SUPERFLOW_WEBHOOK_URL="",
        LYZR_APPROVAL_BASE_URL=APPROVAL_BASE,
        LYZR_WORKFLOW_ID="",
        LYZR_WEBHOOK_SECRET="",
    )


@pytest.fixture()
def proxy_client(tmp_path: Path):
    store = StateStore(db_path=tmp_path / "superflow_proxy.db")
    app.dependency_overrides[get_state_store] = lambda: store
    try:
        with TestClient(app) as client:
            yield client, store
    finally:
        app.dependency_overrides.clear()


def test_mocked_live_trigger_and_gate_s1_s8_approve_flow(
    proxy_client: tuple[TestClient, StateStore],
) -> None:
    client, _ = proxy_client
    seen_requests: list[tuple[str, str]] = []
    stage = {"step": "s1_pending"}

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        seen_requests.append((request.method, url))
        assert request.headers["x-api-key"] == "lyzr-live-secret-key"

        if request.method == "POST" and url == WEBHOOK_URL:
            assert (
                request.headers["authorization"]
                == "Bearer lyzr-webhook-secret-xyz"
            )
            body = json.loads(request.content)
            assert body["workflow_id"] == "wf-superflow-test-123"
            assert isinstance(body["input"], list)
            assert body["input"][0]["case_id"] == "SAVITHA_PROXY_01"
            return httpx.Response(
                202,
                json={"execution_id": "EXEC_LIVE_01", "status": "running"},
            )

        if (
            request.method == "GET"
            and url == "https://inference.studio.lyzr.ai/api/approvals?execution_id=EXEC_LIVE_01"
        ):
            if stage["step"] == "s1_pending":
                return httpx.Response(
                    200,
                    json=[
                        {
                            "id": "APR_S1_01",
                            "execution_id": "EXEC_LIVE_01",
                            "node_name": "GATE_S1_CONSENT",
                            "status": "pending",
                        }
                    ],
                )
            if stage["step"] == "s8_pending":
                return httpx.Response(
                    200,
                    json=[
                        {
                            "id": "APR_S8_01",
                            "execution_id": "EXEC_LIVE_01",
                            "node_name": "GATE_S8_KFS_OTP",
                            "status": "pending",
                        }
                    ],
                )
            return httpx.Response(200, json=[])

        if (
            request.method == "POST"
            and url
            == "https://inference.studio.lyzr.ai/api/approvals/APR_S1_01/resolve"
        ):
            assert json.loads(request.content) == {"approved": True}
            stage["step"] = "s8_pending"
            return httpx.Response(200, json={"message": "approval approved"})

        if (
            request.method == "POST"
            and url
            == "https://inference.studio.lyzr.ai/api/approvals/APR_S8_01/resolve"
        ):
            assert json.loads(request.content) == {"approved": True}
            stage["step"] = "completed"
            return httpx.Response(200, json={"message": "approval approved"})

        if (
            request.method == "GET"
            and url == "https://inference.studio.lyzr.ai/api/executions/EXEC_LIVE_01"
        ):
            if stage["step"] == "s1_pending":
                return httpx.Response(
                    200,
                    json={
                        "execution_id": "EXEC_LIVE_01",
                        "status": "waiting_for_approval",
                        "node_outputs": {
                            "Trigger": {"0": [{}]},
                            "Health_Check": {"0": [{"statusCode": 200}]},
                            "Agent2_Intake_Consent": {"0": [{"statusCode": 200}]},
                            "Agent1_Orchestrator_S1": {"0": [{"statusCode": 200}]},
                        },
                        "pending_approval": {"node": "GATE_S1_CONSENT"},
                    },
                )
            if stage["step"] == "s8_pending":
                return httpx.Response(
                    200,
                    json={
                        "execution_id": "EXEC_LIVE_01",
                        "status": "waiting_for_approval",
                        "node_outputs": {
                            "Trigger": {"0": [{}]},
                            "GATE_S1_CONSENT": {"0": [{"approved": True}]},
                            "Tool_A_Consent_Grant": {"0": [{"statusCode": 200}]},
                            "Tool_E_Dossier_Compile": {"0": [{"statusCode": 200}]},
                        },
                        "pending_approval": {"node": "GATE_S8_KFS_OTP"},
                    },
                )
            return httpx.Response(
                200,
                json={
                    "execution_id": "EXEC_LIVE_01",
                    "status": "success",
                    "echo_secret": "lyzr-webhook-secret-xyz",
                    "node_outputs": {
                        "Trigger": {"0": [{}]},
                        "GATE_S1_CONSENT": {"0": [{"approved": True}]},
                        "Tool_E_Dossier_Compile": {"0": [{"statusCode": 200}]},
                        "GATE_S8_KFS_OTP": {"0": [{"approved": True}]},
                    },
                },
            )

        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    app.dependency_overrides[get_superflow_settings] = _live_settings
    app.dependency_overrides[get_superflow_transport] = lambda: transport

    trig_resp = client.post(
        "/api/v1/superflow/trigger",
        json={"case_id": "SAVITHA_PROXY_01", "persona_id": "SAVITHA"},
    )
    assert trig_resp.status_code == 200
    trig_body = trig_resp.json()
    assert trig_body["mode"] == "LIVE_LYZR"
    assert trig_body["execution_id"] == "EXEC_LIVE_01"
    assert trig_body["approval_id"] == "APR_S1_01"
    assert trig_body["gate_id"] == "GATE_S1_CONSENT"
    assert trig_body["halted"] is False

    s1_resp = client.post(
        "/api/v1/superflow/approve",
        json={
            "execution_id": "EXEC_LIVE_01",
            "approval_id": "APR_S1_01",
            "case_id": "SAVITHA_PROXY_01",
            "gate_id": "GATE_S1_CONSENT",
            "approved": True,
        },
    )
    assert s1_resp.status_code == 200
    s1_body = s1_resp.json()
    assert s1_body["halted"] is False
    assert s1_body["pending_gate_id"] == "GATE_S8_KFS_OTP"
    assert s1_body["pending_approval_id"] == "APR_S8_01"

    s8_resp = client.post(
        "/api/v1/superflow/approve",
        json={
            "execution_id": "EXEC_LIVE_01",
            "approval_id": "APR_S8_01",
            "case_id": "SAVITHA_PROXY_01",
            "gate_id": "GATE_S8_KFS_OTP",
            "approved": True,
            "otp_code": "123456",
        },
    )
    assert s8_resp.status_code == 200
    s8_body = s8_resp.json()
    assert s8_body["halted"] is False
    assert s8_body["status"] == "success"
    assert s8_body["next_state"] == "S9"

    trace_resp = client.get("/api/v1/superflow/trace/EXEC_LIVE_01?case_id=SAVITHA_PROXY_01")
    assert trace_resp.status_code == 200
    trace_text = trace_resp.text
    assert "lyzr-live-secret-key" not in trace_text
    assert "lyzr-webhook-secret-xyz" not in trace_text
    assert trace_resp.json()["status"] == "success"
    assert "/api/api/" not in "".join(u for _, u in seen_requests)


def test_gate_s1_and_s8_reject_trigger_fail_closed_s_halt(
    proxy_client: tuple[TestClient, StateStore],
) -> None:
    client, store = proxy_client
    case_id = "SAVITHA_HALT_01"
    owner_id = "OWNER_SAVITHA_HALT"
    store.rebit_raw_store[case_id] = {"dummy": "secret_data"}
    store.cognis_financial_store[(owner_id, case_id)] = {"stage": "S1"}

    def reject_handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if request.method == "POST" and url == "https://inference.studio.lyzr.ai/api/approvals/APR_S1_REJ/resolve":
            body = json.loads(request.content)
            assert body["approved"] is False
            assert "Rejected" in body["rejection_reason"]
            return httpx.Response(200, json={"message": "approval rejected"})
        if request.method == "GET" and url == "https://inference.studio.lyzr.ai/api/executions/EXEC_REJ_01":
            return httpx.Response(
                200,
                json={
                    "execution_id": "EXEC_REJ_01",
                    "status": "failed",
                    "node_outputs": {"Trigger": {"0": [{}]}},
                },
            )
        return httpx.Response(404)

    app.dependency_overrides[get_superflow_settings] = _live_settings
    app.dependency_overrides[get_superflow_transport] = lambda: httpx.MockTransport(
        reject_handler
    )

    s1_halt = client.post(
        "/api/v1/superflow/approve",
        json={
            "execution_id": "EXEC_REJ_01",
            "approval_id": "APR_S1_REJ",
            "case_id": case_id,
            "owner_id": owner_id,
            "gate_id": "GATE_S1_CONSENT",
            "approved": False,
            "rejection_reason": "Rejected by borrower at DPDP notice",
        },
    )
    assert s1_halt.status_code == 200
    s1_body = s1_halt.json()
    assert s1_body["approved"] is False
    assert s1_body["halted"] is True
    assert s1_body["status"] == "S_HALT"
    assert s1_body["next_state"] == "S_HALT"
    assert any(
        n["node_name"] == "S_HALT" and n["status"] == "halted"
        for n in s1_body["node_progress"]
    )
    assert case_id not in store.rebit_raw_store
    assert (owner_id, case_id) not in store.cognis_financial_store

    app.dependency_overrides[get_superflow_settings] = _offline_settings
    app.dependency_overrides[get_superflow_transport] = lambda: None

    s8_halt = client.post(
        "/api/v1/superflow/approve",
        json={
            "execution_id": "offline-SAVITHA_HALT_01",
            "case_id": "SAVITHA_HALT_01",
            "gate_id": "GATE_S8_KFS_OTP",
            "approved": False,
            "rejection_reason": "Borrower declined KFS APR",
        },
    )
    assert s8_halt.status_code == 200
    s8_body = s8_halt.json()
    assert s8_body["halted"] is True
    assert s8_body["status"] == "S_HALT"
    assert s8_body["next_state"] == "S_HALT"
    assert s8_body["gate_id"] == "GATE_S8_KFS_OTP"


def test_offline_fallback_uses_smoke_trace_full_s9_and_validates_exec_id(
    proxy_client: tuple[TestClient, StateStore],
) -> None:
    client, _ = proxy_client
    app.dependency_overrides[get_superflow_settings] = _offline_settings
    app.dependency_overrides[get_superflow_transport] = lambda: None

    trig = client.post(
        "/api/v1/superflow/trigger",
        json={"case_id": "SAVITHA_OFFLINE_01", "persona_id": "SAVITHA"},
    )
    assert trig.status_code == 200
    t_body = trig.json()
    assert t_body["mode"] == "OFFLINE_FALLBACK"
    assert t_body["execution_id"] == "offline-SAVITHA_OFFLINE_01"
    assert t_body["gate_id"] == "GATE_S1_CONSENT"
    assert t_body["halted"] is False
    assert len(t_body["node_progress"]) >= 4

    s1_ok = client.post(
        "/api/v1/superflow/approve",
        json={
            "execution_id": t_body["execution_id"],
            "approval_id": t_body["approval_id"],
            "case_id": "SAVITHA_OFFLINE_01",
            "gate_id": "GATE_S1_CONSENT",
            "approved": True,
        },
    )
    assert s1_ok.status_code == 200
    assert s1_ok.json()["pending_gate_id"] == "GATE_S8_KFS_OTP"
    assert s1_ok.json()["next_state"] == "GATE_S8_KFS_OTP"

    s8_ok = client.post(
        "/api/v1/superflow/approve",
        json={
            "execution_id": t_body["execution_id"],
            "approval_id": s1_ok.json()["pending_approval_id"],
            "case_id": "SAVITHA_OFFLINE_01",
            "gate_id": "GATE_S8_KFS_OTP",
            "approved": True,
            "otp_code": "123456",
        },
    )
    assert s8_ok.status_code == 200
    assert s8_ok.json()["status"] == "success"
    assert s8_ok.json()["next_state"] == "S9"

    trace = client.get(
        f"/api/v1/superflow/trace/{t_body['execution_id']}?case_id=SAVITHA_OFFLINE_01"
    )
    assert trace.status_code == 200
    tr_body = trace.json()
    assert tr_body["mode"] == "OFFLINE_FALLBACK"
    assert tr_body["pending_gate_id"] == "GATE_S8_KFS_OTP"
    node_names = [n["node_name"] for n in tr_body["node_progress"]]
    assert "Tool_E_Dossier_Compile" in node_names
    assert "GATE_S1_CONSENT" in node_names

    bad_trace = client.get("/api/v1/superflow/trace/bad;exec;id")
    assert bad_trace.status_code == 400


def test_frontend_wires_superflow_endpoints_and_s_halt_controls() -> None:
    api_js = (REPO_ROOT / "frontend" / "js" / "api_client.js").read_text(
        encoding="utf-8"
    )
    tab1_js = (REPO_ROOT / "frontend" / "js" / "tab1_facilitator.js").read_text(
        encoding="utf-8"
    )
    tab2_js = (REPO_ROOT / "frontend" / "js" / "tab2_branch_mgr.js").read_text(
        encoding="utf-8"
    )
    index_html = (REPO_ROOT / "frontend" / "index.html").read_text(
        encoding="utf-8"
    )

    assert "/api/v1/superflow/trigger" in api_js
    assert "/api/v1/superflow/approve" in api_js
    assert "/api/v1/superflow/trace/" in api_js
    assert "syncSuperflowGateS1" in tab1_js
    assert "syncSuperflowGateS8" in tab1_js
    assert "handleRejectSuperflowGate" in tab1_js
    assert "S_HALT" in tab1_js
    assert "syncSuperflowTrace" in tab2_js
    assert "superflow_live_execution" in tab2_js
    assert "btn-reject-consent-s1" in index_html
    assert "btn-reject-gate-s8" in index_html
    assert "superflow-node-progress" in index_html
