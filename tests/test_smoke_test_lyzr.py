"""Tests for scripts/smoke_test_lyzr.py (webhook, durable pause, approval resolve, trace)."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import httpx
import pytest

from backend.config import Settings

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "scripts" / "smoke_test_lyzr.py"

spec = importlib.util.spec_from_file_location("smoke_test_lyzr", SCRIPT_PATH)
smoke = importlib.util.module_from_spec(spec)
sys.modules["smoke_test_lyzr"] = smoke
spec.loader.exec_module(smoke)

WEBHOOK_URL = "https://flows.example.test/superflow/hook"
APPROVAL_BASE = "https://inference.studio.lyzr.ai"


def _settings(api_key: str, webhook: str) -> Settings:
    return Settings(
        LYZR_API_KEY=api_key,
        LYZR_SUPERFLOW_WEBHOOK_URL=webhook,
        LYZR_APPROVAL_BASE_URL=APPROVAL_BASE,
    )


def test_live_mode_blocks_with_exit_code_2_when_config_missing(
    capsys: pytest.CaptureFixture[str],
) -> None:
    for api_key, webhook in (("", WEBHOOK_URL), ("secret-key", ""), ("", "")):
        code = smoke.main(
            ["--mode", "live", "--pause-sec", "0"],
            settings=_settings(api_key, webhook),
        )
        assert code == 2
        out = capsys.readouterr().out
        assert out.startswith("BLOCKED: Missing LYZR_API_KEY or LYZR_SUPERFLOW_WEBHOOK_URL")
        assert "PASS" not in out


def test_full_flow_asserts_exact_urls_methods_headers_and_payloads(
    tmp_path: Path,
) -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if str(request.url) == WEBHOOK_URL:
            return httpx.Response(
                200, json={"run_id": "RUN_1", "approval_id": "APR_1"}
            )
        if str(request.url) == f"{APPROVAL_BASE}/api/approvals/APR_1/resolve":
            return httpx.Response(
                200, json={"status": "COMPLETED", "trace_id": "TRACE_1"}
            )
        return httpx.Response(404)

    out_file = tmp_path / "trace.json"
    code = smoke.main(
        [
            "--mode",
            "live",
            "--pause-sec",
            "0",
            "--case-id",
            "SAVITHA_SMOKE_01",
            "--out-trace",
            str(out_file),
        ],
        settings=_settings("test-api-key", WEBHOOK_URL),
        transport=httpx.MockTransport(handler),
    )
    assert code == 0
    assert len(seen) == 2

    trigger, resolve = seen
    assert trigger.method == "POST"
    assert str(trigger.url) == WEBHOOK_URL
    assert trigger.headers["x-api-key"] == "test-api-key"
    trigger_body = json.loads(trigger.content)
    assert set(trigger_body) == {
        "case_id",
        "owner_id",
        "district",
        "policy_as_of_date",
        "voice_mode",
    }
    assert trigger_body["case_id"] == "SAVITHA_SMOKE_01"

    assert resolve.method == "POST"
    assert str(resolve.url) == f"{APPROVAL_BASE}/api/approvals/APR_1/resolve"
    assert resolve.headers["x-api-key"] == "test-api-key"
    assert json.loads(resolve.content) == {
        "decision": "APPROVED",
        "gate_id": "GATE_S1_CONSENT",
        "purpose_code": "103",
    }

    trace = json.loads(out_file.read_text(encoding="utf-8"))
    assert trace["trace_id"] == "TRACE_1"
    assert "test-api-key" not in out_file.read_text(encoding="utf-8")


def test_upstream_500_and_missing_approval_id_fail_explicitly(
    capsys: pytest.CaptureFixture[str],
) -> None:
    def server_error(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": "boom"})

    code_500 = smoke.main(
        ["--mode", "live", "--pause-sec", "0"],
        settings=_settings("k", WEBHOOK_URL),
        transport=httpx.MockTransport(server_error),
    )
    assert code_500 == 1
    assert "SMOKE_TEST_FAIL" in capsys.readouterr().out

    def no_approval(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"run_id": "RUN_X"})

    code_missing = smoke.main(
        ["--mode", "live", "--pause-sec", "0"],
        settings=_settings("k", WEBHOOK_URL),
        transport=httpx.MockTransport(no_approval),
    )
    assert code_missing == 1
    assert "approval_id" in capsys.readouterr().out

    def resolve_fails(request: httpx.Request) -> httpx.Response:
        if str(request.url) == WEBHOOK_URL:
            return httpx.Response(200, json={"run_id": "R", "approval_id": "A"})
        return httpx.Response(500)

    code_resolve = smoke.main(
        ["--mode", "live", "--pause-sec", "0"],
        settings=_settings("k", WEBHOOK_URL),
        transport=httpx.MockTransport(resolve_fails),
    )
    assert code_resolve == 1


def test_sanitize_trace_payload_strips_secrets_and_pii() -> None:
    dirty = {
        "x-api-key": "VAL_APIKEY_1",
        "Authorization": "Bearer VAL_APIKEY_1",
        "access_token": "VAL_TOKEN_2",
        "client_secret": "VAL_SECRET_3",
        "pan": "ABCDE1234F",
        "mobile": "9999999999",
        "phone": "8888888888",
        "trace_id": "TRACE_1",
        "nested": {"headers": {"x-api-key": "VAL_APIKEY_1"}, "status": "OK"},
        "items": [{"token": "VAL_TOKEN_2", "keep": 1}],
        "message": "Upstream rejected LYZR_KEY_RAW_999 in header",
    }
    clean = smoke.sanitize_trace_payload(dirty, known_secrets=["LYZR_KEY_RAW_999"])
    for key in (
        "x-api-key",
        "Authorization",
        "access_token",
        "client_secret",
        "pan",
        "mobile",
        "phone",
    ):
        assert clean[key] == "[REDACTED]"
    assert clean["trace_id"] == "TRACE_1"
    assert clean["nested"]["headers"]["x-api-key"] == "[REDACTED]"
    assert clean["nested"]["status"] == "OK"
    assert clean["items"][0] == {"token": "[REDACTED]", "keep": 1}
    assert clean["message"] == "Upstream rejected [REDACTED] in header"
    serialized = json.dumps(clean)
    for secret in (
        "VAL_APIKEY_1",
        "VAL_TOKEN_2",
        "VAL_SECRET_3",
        "ABCDE1234F",
        "9999999999",
        "8888888888",
        "LYZR_KEY_RAW_999",
    ):
        assert secret not in serialized


def test_cli_dry_run_exits_zero_and_labels_non_live() -> None:
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT_PATH),
            "--mode",
            "dry-run",
            "--pause-sec",
            "0",
        ],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
    )
    assert result.returncode == 0
    assert "DRY_RUN_PASS" in result.stdout
    assert "NOT a live verification" in result.stdout
