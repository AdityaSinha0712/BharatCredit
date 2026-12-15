"""FastAPI proxy router for Lyzr SuperFlow webhook trigger, gate approval/halt, and traces."""

import json
from pathlib import Path
import re
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException
import httpx
from pydantic import BaseModel, ConfigDict, Field

from backend.config import Settings, get_settings
from backend.state_store import StateStore
from backend.tools.tool_a_consent import discard_if_revoked, get_state_store

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
FALLBACK_TRACE_PATH = (
    REPO_ROOT / "lyzr" / "sample_traces" / "smoke_trace_full_s9.json"
)

DEFAULT_SAVITHA_TRANSCRIPT_KN = (
    "ನಮಸ್ಕಾರ, ನಾನು ಸವಿತಾ, ರಾಮನಗರದಲ್ಲಿ ಬ್ಲೌಸ್ ಸ್ಟಿಚಿಂಗ್ ಅಂಗಡಿ ನಡೆಸುತ್ತಿದ್ದೇನೆ. "
    "₹3 ಲಕ್ಷ ಸಾಲ ಬೇಕು. ಮನೆ ಖರ್ಚು ₹18,000, ₹1 ಲಕ್ಷ ಕೈ ಸಾಲಕ್ಕೆ ತಿಂಗಳಿಗೆ ₹2,500 ಬಡ್ಡಿ."
)
DEFAULT_REKHA_TRANSCRIPT_KN = (
    "ನಮಸ್ಕಾರ, ನಾನು ರೇಖಾ, ಬೆಂಗಳೂರು ಗ್ರಾಮಾಂತರದಲ್ಲಿ ಟೈಲರಿಂಗ್ ಅಂಗಡಿ ನಡೆಸುತ್ತಿದ್ದೇನೆ. "
    "₹3 ಲಕ್ಷ ಸಾಲ ಬೇಕು, ₹1,800 ಚಿನ್ನದ ಸಾಲ ಬಾಕಿ ಇದೆ."
)

CANONICAL_NODE_ORDER = (
    "Trigger",
    "Health_Check",
    "Agent2_Intake_Consent",
    "Agent1_Orchestrator_S1",
    "GATE_S1_CONSENT",
    "Tool_A_Consent_Grant",
    "Tool_A_Consent_Verify",
    "Mock_AA_Fetch",
    "Mock_ULI_DIC_Check",
    "Agent3_Document_Recovery",
    "Tool_B_Policy_Verify",
    "Tool_C_Cashflow",
    "Tool_D_BCRI",
    "Agent4_Scheme_Advisory",
    "Tool_E_Dossier_Compile",
    "GATE_S8_KFS_OTP",
    "Mock_CBS_Submit",
)

REDACTED = "[REDACTED]"
SUBSTRING_SENSITIVE = ("api_key", "authorization", "token", "secret", "password")
EXACT_SENSITIVE = {"pan", "mobile", "phone"}
SAFE_EXEC_ID_REGEX = re.compile(r"^[A-Za-z0-9_-]{1,128}$")

router = APIRouter(prefix="/api/v1/superflow", tags=["superflow"])


class SuperflowTriggerRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(..., min_length=1)
    owner_id: str | None = None
    persona_id: Literal["SAVITHA", "REKHA"] = "SAVITHA"
    district: str = "Ramanagara"
    policy_as_of_date: str = "2026-11-15"
    voice_mode: str = "DEMO_CACHED_AUDIO"
    transcript_kn: str | None = None
    missing_udyam: bool = False
    selected_guarantee: str = "CGTMSE_WOMEN_90"


class SuperflowApproveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    execution_id: str = Field(..., min_length=1)
    approval_id: str | None = None
    case_id: str = Field(..., min_length=1)
    owner_id: str | None = None
    gate_id: Literal["GATE_S1_CONSENT", "GATE_S8_KFS_OTP"] = "GATE_S1_CONSENT"
    approved: bool = True
    rejection_reason: str | None = None
    otp_code: str | None = None


class SuperflowNodeStatus(BaseModel):
    model_config = ConfigDict(extra="forbid")

    node_name: str
    status: str
    duration_ms: int | None = None


class SuperflowTriggerResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: Literal["LIVE_LYZR", "OFFLINE_FALLBACK"]
    execution_id: str
    workflow_id: str | None = None
    status: str
    current_node: str
    approval_id: str | None = None
    gate_id: str | None = None
    halted: bool = False
    node_progress: list[SuperflowNodeStatus]
    message: str


class SuperflowApproveResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: Literal["LIVE_LYZR", "OFFLINE_FALLBACK"]
    execution_id: str
    case_id: str
    gate_id: Literal["GATE_S1_CONSENT", "GATE_S8_KFS_OTP"]
    approved: bool
    halted: bool
    status: str
    next_state: str
    approval_id: str | None = None
    pending_approval_id: str | None = None
    pending_gate_id: str | None = None
    node_progress: list[SuperflowNodeStatus]
    message: str


class SuperflowTraceResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: Literal["LIVE_LYZR", "OFFLINE_FALLBACK"]
    execution_id: str
    case_id: str | None = None
    status: str
    halted: bool
    pending_gate_id: str | None = None
    pending_approval_id: str | None = None
    node_progress: list[SuperflowNodeStatus]
    trace: dict[str, Any]


def get_superflow_settings() -> Settings:
    return get_settings()


def get_superflow_transport() -> httpx.AsyncBaseTransport | None:
    return None


def _normalize_approval_base_url(approval_base_url: str) -> str:
    cleaned = approval_base_url.strip().rstrip("/")
    if cleaned.endswith("/api"):
        cleaned = cleaned[:-4]
    return cleaned or "https://inference.studio.lyzr.ai"


def _is_sensitive_key(key: str) -> bool:
    normalized = re.sub(r"[^a-z0-9]+", "_", str(key).lower()).strip("_")
    if any(part in normalized for part in SUBSTRING_SENSITIVE):
        return True
    return any(token in EXACT_SENSITIVE for token in normalized.split("_"))


def _sanitize_payload(payload: Any, known_secrets: list[str] | None = None) -> Any:
    if isinstance(payload, dict):
        return {
            key: (
                REDACTED
                if _is_sensitive_key(key)
                else _sanitize_payload(value, known_secrets=known_secrets)
            )
            for key, value in payload.items()
        }
    if isinstance(payload, list):
        return [
            _sanitize_payload(item, known_secrets=known_secrets) for item in payload
        ]
    if isinstance(payload, str) and known_secrets:
        cleaned = payload
        for secret in known_secrets:
            if secret:
                cleaned = cleaned.replace(secret, REDACTED)
        return cleaned
    return payload


def _has_live_credentials(settings: Settings) -> bool:
    return bool(
        settings.LYZR_API_KEY.strip() and settings.LYZR_SUPERFLOW_WEBHOOK_URL.strip()
    )


def _load_fallback_trace() -> dict[str, Any]:
    if not FALLBACK_TRACE_PATH.is_file():
        raise HTTPException(
            status_code=503,
            detail={
                "error_code": "SUPERFLOW_FALLBACK_MISSING",
                "message": "Offline SuperFlow sample trace artifact not found.",
            },
        )
    return json.loads(FALLBACK_TRACE_PATH.read_text(encoding="utf-8"))


def _extract_node_progress(
    execution_data: dict[str, Any],
    *,
    pending_gate: str | None = None,
    halted_gate: str | None = None,
    stop_after_node: str | None = None,
) -> list[SuperflowNodeStatus]:
    exec_obj = execution_data.get("execution_summary") or execution_data
    node_outputs = exec_obj.get("node_outputs") or {}
    node_runs = exec_obj.get("node_runs") or {}
    pending_obj = exec_obj.get("pending_approval") or {}
    effective_pending = pending_gate or pending_obj.get("node")

    seen: set[str] = set()
    ordered_names: list[str] = []
    for name in CANONICAL_NODE_ORDER:
        if name in node_outputs or name in node_runs or name in (
            effective_pending,
            halted_gate,
        ):
            ordered_names.append(name)
            seen.add(name)
    for extra_name in list(node_outputs.keys()) + list(node_runs.keys()):
        if extra_name not in seen:
            ordered_names.append(extra_name)
            seen.add(extra_name)

    progress: list[SuperflowNodeStatus] = []
    for name in ordered_names:
        duration_ms: int | None = None
        run_entries = node_runs.get(name)
        node_error = None
        if isinstance(run_entries, list) and run_entries:
            last_run = run_entries[-1]
            if isinstance(last_run, dict):
                raw_dur = last_run.get("duration_ms")
                if isinstance(raw_dur, int):
                    duration_ms = raw_dur
                node_error = last_run.get("error")

        if halted_gate and name == halted_gate:
            node_status = "S_HALT"
        elif node_error:
            node_status = "failed"
        elif effective_pending and name == effective_pending:
            node_status = "waiting_for_approval"
        elif name in node_outputs:
            node_status = "completed"
        else:
            node_status = "pending"

        progress.append(
            SuperflowNodeStatus(
                node_name=name,
                status=node_status,
                duration_ms=duration_ms,
            )
        )
        if stop_after_node and name == stop_after_node:
            break

    return progress


def _offline_execution_id(case_id: str) -> str:
    safe_case = re.sub(r"[^A-Za-z0-9_-]+", "_", case_id).strip("_") or "CASE"
    return f"offline-{safe_case}"


def _build_live_trigger_body(
    payload: SuperflowTriggerRequest, settings: Settings
) -> dict[str, Any]:
    default_transcript = (
        DEFAULT_REKHA_TRANSCRIPT_KN
        if payload.persona_id == "REKHA"
        else DEFAULT_SAVITHA_TRANSCRIPT_KN
    )
    case_inputs: dict[str, Any] = {
        "case_id": payload.case_id,
        "owner_id": payload.owner_id or f"OWNER_{payload.case_id}",
        "district": payload.district,
        "policy_as_of_date": payload.policy_as_of_date,
        "voice_mode": payload.voice_mode,
        "missing_udyam": payload.missing_udyam,
        "selected_guarantee": payload.selected_guarantee,
        "transcript_kn": payload.transcript_kn or default_transcript,
    }
    core_url = settings.BHARATCREDIT_CORE_URL.strip().rstrip("/")
    if core_url:
        case_inputs["bharatcredit_core_url"] = core_url

    workflow_id = settings.LYZR_WORKFLOW_ID.strip()
    if workflow_id:
        return {"workflow_id": workflow_id, "input": [case_inputs]}
    return case_inputs


def _resolve_halt_response(
    *,
    mode: Literal["LIVE_LYZR", "OFFLINE_FALLBACK"],
    payload: SuperflowApproveRequest,
    approval_id: str | None,
    node_progress: list[SuperflowNodeStatus],
    store: StateStore,
) -> SuperflowApproveResponse:
    store.purge_local_ephemeral(payload.case_id)
    if payload.owner_id:
        store.purge_local_cognis_facts(payload.owner_id, payload.case_id)
    reason = payload.rejection_reason or "Borrower or operator rejected gate approval."
    halted_progress = list(node_progress)
    replaced = False
    for idx, node in enumerate(halted_progress):
        if node.node_name == payload.gate_id:
            halted_progress[idx] = SuperflowNodeStatus(
                node_name=payload.gate_id,
                status="S_HALT",
                duration_ms=node.duration_ms,
            )
            replaced = True
            break
    if not replaced:
        halted_progress.append(
            SuperflowNodeStatus(node_name=payload.gate_id, status="S_HALT")
        )
    halted_progress.append(SuperflowNodeStatus(node_name="S_HALT", status="halted"))
    return SuperflowApproveResponse(
        mode=mode,
        execution_id=payload.execution_id,
        case_id=payload.case_id,
        gate_id=payload.gate_id,
        approved=False,
        halted=True,
        status="S_HALT",
        next_state="S_HALT",
        approval_id=approval_id,
        pending_approval_id=None,
        pending_gate_id=None,
        node_progress=halted_progress,
        message=f"Fail-closed S_HALT triggered at {payload.gate_id}: {reason}",
    )


@router.post("/trigger", response_model=SuperflowTriggerResponse)
async def trigger_superflow(
    payload: SuperflowTriggerRequest,
    store: StateStore = Depends(get_state_store),
    settings: Settings = Depends(get_superflow_settings),
    transport: httpx.AsyncBaseTransport | None = Depends(get_superflow_transport),
) -> SuperflowTriggerResponse:
    discard_if_revoked(case_id=payload.case_id, session_id=None, store=store)

    if not _has_live_credentials(settings):
        trace = _load_fallback_trace()
        progress = _extract_node_progress(
            trace,
            pending_gate="GATE_S1_CONSENT",
            stop_after_node="GATE_S1_CONSENT",
        )
        return SuperflowTriggerResponse(
            mode="OFFLINE_FALLBACK",
            execution_id=_offline_execution_id(payload.case_id),
            workflow_id=trace.get("workflow_id"),
            status="waiting_for_approval",
            current_node="GATE_S1_CONSENT",
            approval_id=str(trace.get("approval_id") or "offline-gate-s1-approval"),
            gate_id="GATE_S1_CONSENT",
            halted=False,
            node_progress=progress,
            message="Offline replay mode active (smoke_trace_full_s9.json) paused at GATE_S1_CONSENT.",
        )

    api_key = settings.LYZR_API_KEY.strip()
    webhook_secret = settings.LYZR_WEBHOOK_SECRET.strip()
    known_secrets = [s for s in (api_key, webhook_secret) if s]
    trigger_headers: dict[str, str] = {"x-api-key": api_key}
    if webhook_secret:
        trigger_headers["Authorization"] = f"Bearer {webhook_secret}"
    api_headers = {"x-api-key": api_key}
    normalized_base = _normalize_approval_base_url(settings.LYZR_APPROVAL_BASE_URL)
    client_kwargs: dict[str, Any] = {"timeout": 20.0}
    if transport is not None:
        client_kwargs["transport"] = transport

    async with httpx.AsyncClient(**client_kwargs) as client:
        try:
            resp = await client.post(
                settings.LYZR_SUPERFLOW_WEBHOOK_URL.strip(),
                json=_build_live_trigger_body(payload, settings),
                headers=trigger_headers,
            )
        except httpx.HTTPError as exc:
            raise HTTPException(
                status_code=502,
                detail={
                    "error_code": "LYZR_UPSTREAM_UNREACHABLE",
                    "message": f"Lyzr SuperFlow trigger request failed: {exc}",
                },
            ) from exc

        if resp.status_code >= 400:
            raise HTTPException(
                status_code=502,
                detail={
                    "error_code": "LYZR_UPSTREAM_ERROR",
                    "message": f"Lyzr SuperFlow trigger returned HTTP {resp.status_code}",
                },
            )

        body = _sanitize_payload(resp.json(), known_secrets=known_secrets)
        execution_id = str(body.get("execution_id") or body.get("run_id") or "").strip()
        if not execution_id:
            raise HTTPException(
                status_code=502,
                detail={
                    "error_code": "LYZR_INVALID_RESPONSE",
                    "message": "Lyzr SuperFlow trigger response missing execution_id.",
                },
            )

        approval_id = body.get("approval_id")
        gate_id = body.get("gate_id") or "GATE_S1_CONSENT"
        status_str = str(body.get("status") or "running")
        progress: list[SuperflowNodeStatus] = [
            SuperflowNodeStatus(node_name="Trigger", status="completed")
        ]

        try:
            approvals_resp = await client.get(
                f"{normalized_base}/api/approvals",
                params={"execution_id": execution_id},
                headers=api_headers,
            )
            if approvals_resp.status_code < 400:
                items = approvals_resp.json()
                if isinstance(items, list):
                    for item in items:
                        if isinstance(item, dict) and item.get("status") == "pending":
                            approval_id = item.get("id")
                            gate_id = item.get("node_name") or gate_id
                            status_str = "waiting_for_approval"
                            break
        except httpx.HTTPError:
            pass

        try:
            exec_resp = await client.get(
                f"{normalized_base}/api/executions/{execution_id}",
                headers=api_headers,
            )
            if exec_resp.status_code < 400:
                exec_body = _sanitize_payload(
                    exec_resp.json(), known_secrets=known_secrets
                )
                status_str = str(exec_body.get("status") or status_str)
                extracted = _extract_node_progress(exec_body)
                if extracted:
                    progress = extracted
        except httpx.HTTPError:
            pass

        return SuperflowTriggerResponse(
            mode="LIVE_LYZR",
            execution_id=execution_id,
            workflow_id=settings.LYZR_WORKFLOW_ID.strip() or None,
            status=status_str,
            current_node=str(gate_id if approval_id else "Agent2_Intake_Consent"),
            approval_id=str(approval_id) if approval_id else None,
            gate_id=str(gate_id) if approval_id else None,
            halted=status_str == "failed",
            node_progress=progress,
            message=f"Lyzr SuperFlow execution {execution_id} status: {status_str}.",
        )


@router.post("/approve", response_model=SuperflowApproveResponse)
async def approve_superflow_gate(
    payload: SuperflowApproveRequest,
    store: StateStore = Depends(get_state_store),
    settings: Settings = Depends(get_superflow_settings),
    transport: httpx.AsyncBaseTransport | None = Depends(get_superflow_transport),
) -> SuperflowApproveResponse:
    if payload.approved:
        discard_if_revoked(case_id=payload.case_id, session_id=None, store=store)

    use_offline = (
        not _has_live_credentials(settings)
        or payload.execution_id.startswith("offline")
    )
    if use_offline:
        trace = _load_fallback_trace()
        exec_summary = trace.get("execution_summary") or {}
        pending_obj = exec_summary.get("pending_approval") or {}
        s8_approval_id = str(
            pending_obj.get("awakeable_id") or "offline-gate-s8-approval"
        )
        s1_approval_id = str(trace.get("approval_id") or "offline-gate-s1-approval")

        if not payload.approved:
            stop_node = (
                "GATE_S1_CONSENT"
                if payload.gate_id == "GATE_S1_CONSENT"
                else "GATE_S8_KFS_OTP"
            )
            progress = _extract_node_progress(
                trace,
                halted_gate=payload.gate_id,
                stop_after_node=stop_node,
            )
            return _resolve_halt_response(
                mode="OFFLINE_FALLBACK",
                payload=payload,
                approval_id=payload.approval_id
                or (s1_approval_id if payload.gate_id == "GATE_S1_CONSENT" else s8_approval_id),
                node_progress=progress,
                store=store,
            )

        if payload.gate_id == "GATE_S1_CONSENT":
            progress = _extract_node_progress(
                trace,
                pending_gate="GATE_S8_KFS_OTP",
            )
            return SuperflowApproveResponse(
                mode="OFFLINE_FALLBACK",
                execution_id=payload.execution_id,
                case_id=payload.case_id,
                gate_id="GATE_S1_CONSENT",
                approved=True,
                halted=False,
                status="waiting_for_approval",
                next_state="GATE_S8_KFS_OTP",
                approval_id=payload.approval_id or s1_approval_id,
                pending_approval_id=s8_approval_id,
                pending_gate_id="GATE_S8_KFS_OTP",
                node_progress=progress,
                message="Gate S1 approved in offline replay; SuperFlow progressed through Tool E and paused at GATE_S8_KFS_OTP.",
            )

        progress = _extract_node_progress(trace, pending_gate=None)
        progress.append(
            SuperflowNodeStatus(node_name="GATE_S8_KFS_OTP", status="completed")
        )
        progress.append(
            SuperflowNodeStatus(node_name="Mock_CBS_Submit", status="completed")
        )
        return SuperflowApproveResponse(
            mode="OFFLINE_FALLBACK",
            execution_id=payload.execution_id,
            case_id=payload.case_id,
            gate_id="GATE_S8_KFS_OTP",
            approved=True,
            halted=False,
            status="success",
            next_state="S9",
            approval_id=payload.approval_id or s8_approval_id,
            pending_approval_id=None,
            pending_gate_id=None,
            node_progress=progress,
            message="Gate S8 KFS OTP approved in offline replay; workflow completed at S9.",
        )

    api_key = settings.LYZR_API_KEY.strip()
    webhook_secret = settings.LYZR_WEBHOOK_SECRET.strip()
    known_secrets = [s for s in (api_key, webhook_secret) if s]
    api_headers = {"x-api-key": api_key}
    normalized_base = _normalize_approval_base_url(settings.LYZR_APPROVAL_BASE_URL)
    client_kwargs: dict[str, Any] = {"timeout": 20.0}
    if transport is not None:
        client_kwargs["transport"] = transport

    async with httpx.AsyncClient(**client_kwargs) as client:
        resolved_approval_id = payload.approval_id
        if not resolved_approval_id:
            try:
                approvals_resp = await client.get(
                    f"{normalized_base}/api/approvals",
                    params={"execution_id": payload.execution_id},
                    headers=api_headers,
                )
                if approvals_resp.status_code < 400:
                    items = approvals_resp.json()
                    if isinstance(items, list):
                        for item in items:
                            if not isinstance(item, dict):
                                continue
                            if item.get("status") == "pending" and (
                                item.get("node_name") == payload.gate_id
                                or not resolved_approval_id
                            ):
                                resolved_approval_id = str(item.get("id") or "")
                                if item.get("node_name") == payload.gate_id:
                                    break
            except httpx.HTTPError as exc:
                raise HTTPException(
                    status_code=502,
                    detail={
                        "error_code": "LYZR_UPSTREAM_UNREACHABLE",
                        "message": f"Failed fetching pending approvals: {exc}",
                    },
                ) from exc

        if not resolved_approval_id:
            if not payload.approved:
                return _resolve_halt_response(
                    mode="LIVE_LYZR",
                    payload=payload,
                    approval_id=None,
                    node_progress=[],
                    store=store,
                )
            raise HTTPException(
                status_code=409,
                detail={
                    "error_code": "APPROVAL_NOT_READY",
                    "message": f"No pending {payload.gate_id} approval found yet for execution_id={payload.execution_id}.",
                },
            )

        resolve_body: dict[str, Any] = {"approved": payload.approved}
        if not payload.approved:
            resolve_body["rejection_reason"] = (
                payload.rejection_reason
                or f"Rejected at {payload.gate_id}; trigger S_HALT."
            )

        try:
            resolve_resp = await client.post(
                f"{normalized_base}/api/approvals/{resolved_approval_id}/resolve",
                json=resolve_body,
                headers=api_headers,
            )
        except httpx.HTTPError as exc:
            raise HTTPException(
                status_code=502,
                detail={
                    "error_code": "LYZR_UPSTREAM_UNREACHABLE",
                    "message": f"Lyzr approval resolve failed: {exc}",
                },
            ) from exc

        if resolve_resp.status_code >= 400:
            raise HTTPException(
                status_code=502,
                detail={
                    "error_code": "LYZR_APPROVAL_RESOLVE_ERROR",
                    "message": f"Lyzr approval resolve returned HTTP {resolve_resp.status_code}",
                },
            )

        node_progress: list[SuperflowNodeStatus] = []
        exec_status = "running"
        pending_approval_id: str | None = None
        pending_gate_id: str | None = None

        try:
            exec_resp = await client.get(
                f"{normalized_base}/api/executions/{payload.execution_id}",
                headers=api_headers,
            )
            if exec_resp.status_code < 400:
                exec_body = _sanitize_payload(
                    exec_resp.json(), known_secrets=known_secrets
                )
                exec_status = str(exec_body.get("status") or exec_status)
                pending_obj = exec_body.get("pending_approval") or {}
                if isinstance(pending_obj, dict) and pending_obj.get("node"):
                    pending_gate_id = str(pending_obj.get("node"))
                node_progress = _extract_node_progress(
                    exec_body,
                    pending_gate=pending_gate_id,
                    halted_gate=payload.gate_id if not payload.approved else None,
                )
        except httpx.HTTPError:
            pass

        if not payload.approved:
            return _resolve_halt_response(
                mode="LIVE_LYZR",
                payload=payload,
                approval_id=resolved_approval_id,
                node_progress=node_progress,
                store=store,
            )

        try:
            next_apv_resp = await client.get(
                f"{normalized_base}/api/approvals",
                params={"execution_id": payload.execution_id},
                headers=api_headers,
            )
            if next_apv_resp.status_code < 400:
                items = next_apv_resp.json()
                if isinstance(items, list):
                    for item in items:
                        if isinstance(item, dict) and item.get("status") == "pending":
                            pending_approval_id = str(item.get("id") or "")
                            pending_gate_id = str(item.get("node_name") or "") or pending_gate_id
                            break
        except httpx.HTTPError:
            pass

        next_state = (
            pending_gate_id
            or ("S9" if exec_status in ("success", "completed") else "S2")
        )
        return SuperflowApproveResponse(
            mode="LIVE_LYZR",
            execution_id=payload.execution_id,
            case_id=payload.case_id,
            gate_id=payload.gate_id,
            approved=True,
            halted=False,
            status=exec_status,
            next_state=next_state,
            approval_id=resolved_approval_id,
            pending_approval_id=pending_approval_id,
            pending_gate_id=pending_gate_id,
            node_progress=node_progress,
            message=f"{payload.gate_id} resolved on Lyzr SuperFlow (status={exec_status}).",
        )


@router.get("/trace/{execution_id}", response_model=SuperflowTraceResponse)
async def get_superflow_trace(
    execution_id: str,
    case_id: str | None = None,
    settings: Settings = Depends(get_superflow_settings),
    transport: httpx.AsyncBaseTransport | None = Depends(get_superflow_transport),
) -> SuperflowTraceResponse:
    if not SAFE_EXEC_ID_REGEX.fullmatch(execution_id):
        raise HTTPException(
            status_code=400,
            detail={
                "error_code": "INVALID_EXECUTION_ID",
                "message": "Invalid execution_id format.",
            },
        )

    use_offline = (
        not _has_live_credentials(settings)
        or execution_id.startswith("offline")
    )
    if use_offline:
        trace = _sanitize_payload(_load_fallback_trace())
        exec_summary = trace.get("execution_summary") or {}
        pending_obj = exec_summary.get("pending_approval") or {}
        pending_gate = pending_obj.get("node")
        pending_id = pending_obj.get("awakeable_id")
        progress = _extract_node_progress(trace, pending_gate=pending_gate)
        return SuperflowTraceResponse(
            mode="OFFLINE_FALLBACK",
            execution_id=execution_id,
            case_id=case_id or trace.get("case_id"),
            status=str(exec_summary.get("status") or trace.get("status") or "waiting_for_approval"),
            halted=False,
            pending_gate_id=str(pending_gate) if pending_gate else None,
            pending_approval_id=str(pending_id) if pending_id else None,
            node_progress=progress,
            trace=trace,
        )

    api_key = settings.LYZR_API_KEY.strip()
    webhook_secret = settings.LYZR_WEBHOOK_SECRET.strip()
    known_secrets = [s for s in (api_key, webhook_secret) if s]
    api_headers = {"x-api-key": api_key}
    normalized_base = _normalize_approval_base_url(settings.LYZR_APPROVAL_BASE_URL)
    client_kwargs: dict[str, Any] = {"timeout": 20.0}
    if transport is not None:
        client_kwargs["transport"] = transport

    async with httpx.AsyncClient(**client_kwargs) as client:
        try:
            exec_resp = await client.get(
                f"{normalized_base}/api/executions/{execution_id}",
                headers=api_headers,
            )
        except httpx.HTTPError as exc:
            raise HTTPException(
                status_code=502,
                detail={
                    "error_code": "LYZR_UPSTREAM_UNREACHABLE",
                    "message": f"Failed fetching Lyzr execution trace: {exc}",
                },
            ) from exc

        if exec_resp.status_code == 404:
            raise HTTPException(
                status_code=404,
                detail={
                    "error_code": "SUPERFLOW_TRACE_NOT_FOUND",
                    "message": f"Execution trace not found: {execution_id}",
                },
            )
        if exec_resp.status_code >= 400:
            raise HTTPException(
                status_code=502,
                detail={
                    "error_code": "LYZR_UPSTREAM_ERROR",
                    "message": f"Lyzr execution trace returned HTTP {exec_resp.status_code}",
                },
            )

        exec_body = _sanitize_payload(exec_resp.json(), known_secrets=known_secrets)
        pending_approval_id: str | None = None
        pending_gate_id: str | None = None
        pending_obj = exec_body.get("pending_approval") or {}
        if isinstance(pending_obj, dict) and pending_obj.get("node"):
            pending_gate_id = str(pending_obj.get("node"))

        try:
            apv_resp = await client.get(
                f"{normalized_base}/api/approvals",
                params={"execution_id": execution_id},
                headers=api_headers,
            )
            if apv_resp.status_code < 400:
                items = apv_resp.json()
                if isinstance(items, list):
                    for item in items:
                        if isinstance(item, dict) and item.get("status") == "pending":
                            pending_approval_id = str(item.get("id") or "")
                            pending_gate_id = str(item.get("node_name") or "") or pending_gate_id
                            break
        except httpx.HTTPError:
            pass

        exec_status = str(exec_body.get("status") or "unknown")
        progress = _extract_node_progress(exec_body, pending_gate=pending_gate_id)
        return SuperflowTraceResponse(
            mode="LIVE_LYZR",
            execution_id=execution_id,
            case_id=case_id,
            status=exec_status,
            halted=exec_status == "failed",
            pending_gate_id=pending_gate_id,
            pending_approval_id=pending_approval_id,
            node_progress=progress,
            trace=exec_body,
        )
