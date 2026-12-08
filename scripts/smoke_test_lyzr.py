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


def build_webhook_payload(case_id: str) -> dict[str, Any]:
    return {
        "case_id": case_id,
        "owner_id": f"OWNER_{case_id}",
        "district": "Ramanagara",
        "policy_as_of_date": "2026-11-15",
        "voice_mode": "DEMO_CACHED_AUDIO",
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


async def run_smoke_flow(
    *,
    webhook_url: str,
    approval_base_url: str,
    api_key: str,
    case_id: str,
    pause_sec: float,
    transport: httpx.AsyncBaseTransport | None = None,
) -> dict[str, Any]:
    headers = {"x-api-key": api_key}
    client_kwargs: dict[str, Any] = {"timeout": 30.0}
    if transport is not None:
        client_kwargs["transport"] = transport

    async with httpx.AsyncClient(**client_kwargs) as client:
        try:
            trigger = await client.post(
                webhook_url,
                json=build_webhook_payload(case_id),
                headers=headers,
            )
        except httpx.HTTPError as exc:
            raise SmokeTestError(f"Webhook trigger request failed: {exc}") from exc
        if trigger.status_code >= 400:
            raise SmokeTestError(
                f"Webhook trigger returned HTTP {trigger.status_code}"
            )
        try:
            trigger_body = trigger.json()
        except ValueError as exc:
            raise SmokeTestError("Webhook trigger returned non-JSON body") from exc

        run_id = trigger_body.get("run_id")
        approval_id = trigger_body.get("approval_id")
        if not approval_id:
            raise SmokeTestError(
                "Webhook response is missing approval_id for GATE_S1_CONSENT"
            )

        await asyncio.sleep(pause_sec)

        resolve_url = (
            f"{approval_base_url.rstrip('/')}/api/approvals/{approval_id}/resolve"
        )
        try:
            resolved = await client.post(
                resolve_url,
                json={
                    "decision": "APPROVED",
                    "gate_id": GATE_ID,
                    "purpose_code": PURPOSE_CODE,
                },
                headers=headers,
            )
        except httpx.HTTPError as exc:
            raise SmokeTestError(f"Approval resolve request failed: {exc}") from exc
        if resolved.status_code >= 400:
            raise SmokeTestError(
                f"Approval resolve returned HTTP {resolved.status_code}"
            )
        try:
            resolved_body = resolved.json()
        except ValueError as exc:
            raise SmokeTestError("Approval resolve returned non-JSON body") from exc

        trace_id = resolved_body.get("trace_id")
        status = resolved_body.get("status")
        if not trace_id and not status:
            raise SmokeTestError(
                "Approval resolve response has neither trace_id nor status"
            )

    return sanitize_trace_payload(
        {
            "case_id": case_id,
            "run_id": run_id,
            "approval_id": approval_id,
            "gate_id": GATE_ID,
            "pause_sec": pause_sec,
            "resolve_url": resolve_url,
            "trace_id": trace_id,
            "status": status,
            "resolve_response": resolved_body,
        },
        known_secrets=[api_key],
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
        active_transport = transport or build_dry_run_transport()
    else:
        resolved_settings = settings if settings is not None else get_settings()
        if not resolved_settings.LYZR_API_KEY or not resolved_settings.LYZR_SUPERFLOW_WEBHOOK_URL:
            print(BLOCKED_MESSAGE)
            return 2
        webhook_url = resolved_settings.LYZR_SUPERFLOW_WEBHOOK_URL
        approval_base_url = resolved_settings.LYZR_APPROVAL_BASE_URL
        api_key = resolved_settings.LYZR_API_KEY
        active_transport = transport

    try:
        trace = asyncio.run(
            run_smoke_flow(
                webhook_url=webhook_url,
                approval_base_url=approval_base_url,
                api_key=api_key,
                case_id=args.case_id,
                pause_sec=args.pause_sec,
                transport=active_transport,
            )
        )
    except SmokeTestError as exc:
        print(f"SMOKE_TEST_FAIL: {exc}")
        return 1

    if args.out_trace:
        write_trace(trace, Path(args.out_trace), known_secrets=[api_key])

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
