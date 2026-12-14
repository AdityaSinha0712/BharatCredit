"""Lyzr SuperFlow smoke test: webhook trigger, durable approval pause, resolve, trace check."""

import argparse
import asyncio
import json
from pathlib import Path
import re
import sys
from typing import Any

import httpx

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.config import Settings, get_settings

GATE_ID = "GATE_S1_CONSENT"
PURPOSE_CODE = "103"
DRY_RUN_WEBHOOK_URL = "https://dry-run.invalid/superflow/webhook"
DRY_RUN_APPROVAL_BASE_URL = "https://inference.studio.lyzr.ai"
DRY_RUN_API_KEY = "dry-run-placeholder-key"
REDACTED = "[REDACTED]"
SUBSTRING_SENSITIVE = ("api_key", "authorization", "token", "secret", "password")
EXACT_SENSITIVE = {"pan", "mobile", "phone"}
BLOCKED_MESSAGE = (
    "BLOCKED: Missing LYZR_API_KEY or LYZR_SUPERFLOW_WEBHOOK_URL in .env "
    "\u2014 live Lyzr cloud smoke test not executed."
)


class SmokeTestError(RuntimeError):
    pass


def _is_sensitive_key(key: str) -> bool:
    normalized = re.sub(r"[^a-z0-9]+", "_", str(key).lower()).strip("_")
    if any(part in normalized for part in SUBSTRING_SENSITIVE):
        return True
    return any(token in EXACT_SENSITIVE for token in normalized.split("_"))


def sanitize_trace_payload(payload: Any, known_secrets: list[str] | None = None) -> Any:
    if isinstance(payload, dict):
        return {
            key: (
                REDACTED
                if _is_sensitive_key(key)
                else sanitize_trace_payload(value, known_secrets=known_secrets)
            )
            for key, value in payload.items()
        }
    if isinstance(payload, list):
        return [sanitize_trace_payload(item, known_secrets=known_secrets) for item in payload]
    if isinstance(payload, str) and known_secrets:
        sanitized = payload
        for secret in known_secrets:
            if secret:
                sanitized = sanitized.replace(secret, REDACTED)
        return sanitized
    return payload


DEFAULT_SAVITHA_TRANSCRIPT_KN = (
    "ನಮಸ್ಕಾರ, ನಾನು ಸವಿತಾ, ರಾಮನಗರದಲ್ಲಿ ಬ್ಲೌಸ್ ಸ್ಟಿಚಿಂಗ್ ಅಂಗಡಿ ನಡೆಸುತ್ತಿದ್ದೇನೆ. "
    "₹3 ಲಕ್ಷ ಸಾಲ ಬೇಕು. ಮನೆ ಖರ್ಚು ₹18,000, ₹1 ಲಕ್ಷ ಕೈ ಸಾಲಕ್ಕೆ ತಿಂಗಳಿಗೆ ₹2,500 ಬಡ್ಡಿ."
)


def normalize_approval_base_url(approval_base_url: str) -> str:
    cleaned = approval_base_url.strip().rstrip("/")
    if cleaned.endswith("/api"):
        cleaned = cleaned[:-4]
    return cleaned


def build_webhook_payload(
    case_id: str,
    workflow_id: str = "",
    core_url: str = "",
) -> dict[str, Any]:
    case_inputs: dict[str, Any] = {
        "case_id": case_id,
        "owner_id": f"OWNER_{case_id}",
        "district": "Ramanagara",
        "policy_as_of_date": "2026-11-15",
        "voice_mode": "DEMO_CACHED_AUDIO",
    }
    if not workflow_id.strip():
        return case_inputs
    case_inputs["transcript_kn"] = DEFAULT_SAVITHA_TRANSCRIPT_KN
    if core_url.strip():
        case_inputs["bharatcredit_core_url"] = core_url.strip().rstrip("/")
    return {
        "workflow_id": workflow_id.strip(),
        "input": [case_inputs],
    }


def build_dry_run_transport() -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if request.method == "POST" and url == DRY_RUN_WEBHOOK_URL:
            return httpx.Response(
                200,
                json={
                    "run_id": "DRY_RUN_RUN_01",
                    "approval_id": "DRY_RUN_APPROVAL_01",
                    "status": "WAITING_FOR_APPROVAL",
                },
            )
        if (
            request.method == "POST"
            and url
            == f"{DRY_RUN_APPROVAL_BASE_URL}/api/approvals/DRY_RUN_APPROVAL_01/resolve"
        ):
            return httpx.Response(
                200,
                json={
                    "status": "RESOLVED",
                    "trace_id": "DRY_RUN_TRACE_01",
                    "run_id": "DRY_RUN_RUN_01",
                    "x-api-key": request.headers.get("x-api-key", ""),
                },
            )
        return httpx.Response(404, json={"error": "unexpected request"})

    return httpx.MockTransport(handler)


async def _poll_pending_approval(
    client: httpx.AsyncClient,
    *,
    normalized_base: str,
    execution_id: str,
    headers: dict[str, str],
    known_secrets: list[str],
    max_wait_sec: float = 60.0,
    poll_interval_sec: float = 1.5,
) -> dict[str, Any]:
    deadline = asyncio.get_running_loop().time() + max_wait_sec
    approvals_url = f"{normalized_base}/api/approvals"
    exec_url = f"{normalized_base}/api/executions/{execution_id}"

    while True:
        approvals_resp = await client.get(
            approvals_url,
            params={"execution_id": execution_id},
            headers=headers,
        )
        if approvals_resp.status_code < 400:
            items = approvals_resp.json()
            if isinstance(items, list):
                for item in items:
                    if isinstance(item, dict) and item.get("status") == "pending":
                        return item

        exec_resp = await client.get(exec_url, headers=headers)
        if exec_resp.status_code < 400:
            exec_body = exec_resp.json()
            if exec_body.get("status") == "failed":
                sanitized_exec = sanitize_trace_payload(
                    exec_body, known_secrets=known_secrets
                )
                raise SmokeTestError(
                    "SuperFlow execution failed before GATE_S1_CONSENT "
                    f"(errors={json.dumps(sanitized_exec.get('errors'), ensure_ascii=False)})"
                )

        if asyncio.get_running_loop().time() >= deadline:
            raise SmokeTestError(
                f"Timed out waiting for pending GATE_S1_CONSENT approval for execution_id={execution_id}"
            )
        await asyncio.sleep(poll_interval_sec)


async def _poll_execution_completion(
    client: httpx.AsyncClient,
    *,
    normalized_base: str,
    execution_id: str,
    headers: dict[str, str],
    max_wait_sec: float = 30.0,
    poll_interval_sec: float = 1.0,
) -> dict[str, Any]:
    deadline = asyncio.get_running_loop().time() + max_wait_sec
    exec_url = f"{normalized_base}/api/executions/{execution_id}"
    latest: dict[str, Any] = {}
    while True:
        exec_resp = await client.get(exec_url, headers=headers)
        if exec_resp.status_code < 400:
            latest = exec_resp.json()
            if latest.get("status") in ("success", "completed", "failed"):
                return latest
        if asyncio.get_running_loop().time() >= deadline:
            return latest
        await asyncio.sleep(poll_interval_sec)


async def run_smoke_flow(
    *,
    webhook_url: str,
    approval_base_url: str,
    api_key: str,
    case_id: str,
    pause_sec: float,
    workflow_id: str = "",
    webhook_secret: str = "",
    core_url: str = "",
    transport: httpx.AsyncBaseTransport | None = None,
) -> dict[str, Any]:
    known_secrets = [secret for secret in (api_key, webhook_secret) if secret]
    trigger_headers: dict[str, str] = {"x-api-key": api_key}
    if webhook_secret.strip():
        trigger_headers["Authorization"] = f"Bearer {webhook_secret.strip()}"
    api_headers = {"x-api-key": api_key}
    normalized_base = normalize_approval_base_url(approval_base_url)
    client_kwargs: dict[str, Any] = {"timeout": 30.0}
    if transport is not None:
        client_kwargs["transport"] = transport

    async with httpx.AsyncClient(**client_kwargs) as client:
        try:
            trigger = await client.post(
                webhook_url.strip(),
                json=build_webhook_payload(
                    case_id,
                    workflow_id=workflow_id,
                    core_url=core_url,
                ),
                headers=trigger_headers,
            )
        except httpx.HTTPError as exc:
            raise SmokeTestError(f"Webhook trigger request failed: {exc}") from exc
        if trigger.status_code >= 400:
            raise SmokeTestError(
                f"Webhook trigger returned HTTP {trigger.status_code}: {trigger.text[:400]}"
            )
        try:
            trigger_body = trigger.json()
        except ValueError as exc:
            raise SmokeTestError("Webhook trigger returned non-JSON body") from exc

        run_id = trigger_body.get("run_id") or trigger_body.get("execution_id")
        approval_id = trigger_body.get("approval_id")
        execution_id = trigger_body.get("execution_id")
        is_async_execution = False
        approval_record: dict[str, Any] | None = None

        if not approval_id and execution_id:
            is_async_execution = True
            approval_record = await _poll_pending_approval(
                client,
                normalized_base=normalized_base,
                execution_id=str(execution_id),
                headers=api_headers,
                known_secrets=known_secrets,
                poll_interval_sec=0.05 if transport is not None else 1.5,
            )
            approval_id = approval_record.get("id")

        if not approval_id:
            sanitized_keys = sanitize_trace_payload(
                trigger_body, known_secrets=known_secrets
            )
            raise SmokeTestError(
                "Webhook response is missing approval_id for GATE_S1_CONSENT "
                f"(body={json.dumps(sanitized_keys, ensure_ascii=False)[:400]})"
            )

        await asyncio.sleep(pause_sec)

        resolve_url = f"{normalized_base}/api/approvals/{approval_id}/resolve"
        resolve_payload: dict[str, Any] = (
            {"approved": True}
            if is_async_execution
            else {
                "decision": "APPROVED",
                "gate_id": GATE_ID,
                "purpose_code": PURPOSE_CODE,
            }
        )
        try:
            resolved = await client.post(
                resolve_url,
                json=resolve_payload,
                headers=api_headers,
            )
        except httpx.HTTPError as exc:
            raise SmokeTestError(f"Approval resolve request failed: {exc}") from exc
        if resolved.status_code >= 400:
            raise SmokeTestError(
                f"Approval resolve returned HTTP {resolved.status_code}: {resolved.text[:400]}"
            )
        try:
            resolved_body = resolved.json()
        except ValueError as exc:
            raise SmokeTestError("Approval resolve returned non-JSON body") from exc

        execution_summary: dict[str, Any] | None = None
        if is_async_execution and execution_id:
            execution_summary = await _poll_execution_completion(
                client,
                normalized_base=normalized_base,
                execution_id=str(execution_id),
                headers=api_headers,
                poll_interval_sec=0.05 if transport is not None else 1.0,
            )

        trace_id = resolved_body.get("trace_id") or execution_id
        status = (
            (execution_summary or {}).get("status")
            or resolved_body.get("status")
            or ("approved" if resolved_body.get("message") else None)
        )
        if not trace_id and not status:
            raise SmokeTestError(
                "Approval resolve response has neither trace_id nor status"
            )

    return sanitize_trace_payload(
        {
            "case_id": case_id,
            "workflow_id": workflow_id.strip() or None,
            "run_id": run_id,
            "execution_id": execution_id,
            "approval_id": approval_id,
            "awakeable_id": (approval_record or {}).get("awakeable_id"),
            "gate_id": GATE_ID,
            "pause_sec": pause_sec,
            "resolve_url": resolve_url,
            "trace_id": trace_id,
            "status": status,
            "trigger_response": trigger_body,
            "approval_record": approval_record,
            "resolve_response": resolved_body,
            "execution_summary": execution_summary,
        },
        known_secrets=known_secrets,
    )


def write_trace(
    trace: dict[str, Any],
    out_path: Path,
    known_secrets: list[str] | None = None,
) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(
            sanitize_trace_payload(trace, known_secrets=known_secrets),
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Lyzr SuperFlow smoke test")
    parser.add_argument("--mode", choices=["live", "dry-run"], default="live")
    parser.add_argument("--pause-sec", type=float, default=60.0)
    parser.add_argument("--case-id", default="SAVITHA_SMOKE_01")
    parser.add_argument("--out-trace", default=None)
    return parser


def main(
    argv: list[str] | None = None,
    *,
    settings: Settings | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> int:
    args = build_parser().parse_args(argv)
    if args.pause_sec < 0:
        print("ERROR: --pause-sec must be >= 0.")
        return 2

    if args.mode == "dry-run":
        webhook_url = DRY_RUN_WEBHOOK_URL
        approval_base_url = DRY_RUN_APPROVAL_BASE_URL
        api_key = DRY_RUN_API_KEY
        workflow_id = ""
        webhook_secret = ""
        core_url = ""
        active_transport = transport or build_dry_run_transport()
    else:
        resolved_settings = settings if settings is not None else get_settings()
        if not resolved_settings.LYZR_API_KEY or not resolved_settings.LYZR_SUPERFLOW_WEBHOOK_URL:
            print(BLOCKED_MESSAGE)
            return 2
        webhook_url = resolved_settings.LYZR_SUPERFLOW_WEBHOOK_URL.strip()
        approval_base_url = resolved_settings.LYZR_APPROVAL_BASE_URL.strip()
        api_key = resolved_settings.LYZR_API_KEY.strip()
        workflow_id = resolved_settings.LYZR_WORKFLOW_ID.strip()
        webhook_secret = resolved_settings.LYZR_WEBHOOK_SECRET.strip()
        core_url = resolved_settings.BHARATCREDIT_CORE_URL.strip()
        active_transport = transport

    known_secrets = [secret for secret in (api_key, webhook_secret) if secret]

    try:
        trace = asyncio.run(
            run_smoke_flow(
                webhook_url=webhook_url,
                approval_base_url=approval_base_url,
                api_key=api_key,
                case_id=args.case_id,
                pause_sec=args.pause_sec,
                workflow_id=workflow_id,
                webhook_secret=webhook_secret,
                core_url=core_url,
                transport=active_transport,
            )
        )
    except SmokeTestError as exc:
        print(f"SMOKE_TEST_FAIL: {exc}")
        return 1

    if args.out_trace:
        write_trace(trace, Path(args.out_trace), known_secrets=known_secrets)

    if args.mode == "dry-run":
        print(
            "DRY_RUN_PASS: in-process mock transport only; "
            "no Lyzr cloud call was made (NOT a live verification)."
        )
    else:
        print("LIVE_PASS: Lyzr SuperFlow webhook, approval resolve and trace check succeeded.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
