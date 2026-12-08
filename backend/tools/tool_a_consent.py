"""Deterministic Tool A: Consent Verification & Fail-Closed DPDP Purge Enforcer."""

import asyncio
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta, timezone
import inspect
import logging
import sqlite3
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
import httpx

from backend.config import get_settings
from backend.schemas.consent import (
    ConsentGrantRequest,
    ConsentVerifyRequest,
    ConsentVerifyResponse,
    ErasureReceiptResponse,
    ReComplianceAuditEvent,
    ReComplianceAuditLogResponse,
    RevokePurgeRequest,
)
from backend.state_store import StateStore, StateStoreUnavailableError

logger = logging.getLogger("bharatcredit.tool_a")

IST = timezone(timedelta(hours=5, minutes=30))
RE_AUDIT_RETENTION_DAYS = 365
ERASURE_SCOPE_DISCLAIMER = (
    "Confirms deletion across BharatCredit-controlled stores "
    "(rebit_raw, ocr_images, cognis_financial_facts) and fail-closed backend blocking; "
    "instant erasure from an external LLM provider's transient in-flight context is not claimed."
)

SuperflowCanceller = Callable[[str, str | None], bool | Awaitable[bool]]
CognisPurger = Callable[[str, str], bool | Awaitable[bool]]

router = APIRouter(prefix="/api/v1/tools/a/consent", tags=["tool-a"])

_default_store: StateStore | None = None
_default_store_path: str | None = None


def now_ist() -> datetime:
    return datetime.now(IST)


def _parse_ist_timestamp(raw_ts: str) -> datetime:
    dt = datetime.fromisoformat(raw_ts)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=IST)
    return dt.astimezone(IST)


def _raise_service_unavailable(exc: StateStoreUnavailableError) -> None:
    raise HTTPException(
        status_code=503,
        detail={
            "error_code": "SERVICE_UNAVAILABLE",
            "message": str(exc),
        },
    ) from exc


def get_state_store() -> StateStore:
    global _default_store, _default_store_path
    configured_path = get_settings().SQLITE_DB_PATH
    try:
        if _default_store is None or _default_store_path != configured_path:
            _default_store = StateStore(db_path=configured_path)
            _default_store_path = configured_path
        else:
            _default_store._verify_writable_target()
        return _default_store
    except StateStoreUnavailableError as exc:
        _raise_service_unavailable(exc)
        raise


async def default_superflow_canceller(
    case_id: str, superflow_run_id: str | None
) -> bool:
    settings = get_settings()
    if not settings.LYZR_SUPERFLOW_CANCEL_URL:
        return True
    headers = {}
    if settings.LYZR_API_KEY:
        headers["x-api-key"] = settings.LYZR_API_KEY
    async with httpx.AsyncClient(timeout=3.5) as client:
        response = await client.post(
            settings.LYZR_SUPERFLOW_CANCEL_URL,
            json={"case_id": case_id, "superflow_run_id": superflow_run_id},
            headers=headers,
        )
        return response.status_code < 400


def get_superflow_canceller() -> SuperflowCanceller:
    return default_superflow_canceller


def make_default_cognis_purger(store: StateStore) -> CognisPurger:
    async def _purge(owner_id: str, case_id: str) -> bool:
        from backend.services.cognis_client import CognisClient

        client = CognisClient(store=store)
        return await client.purge_financial_facts(
            owner_id=owner_id,
            case_id=case_id,
            max_retries=1,
        )

    return _purge


def get_cognis_purger(store: StateStore = Depends(get_state_store)) -> CognisPurger:
    return make_default_cognis_purger(store)


async def _invoke_maybe_async(func: Callable[..., bool | Awaitable[bool]], *args: object) -> bool:
    result = func(*args)
    if inspect.isawaitable(result):
        return bool(await result)
    return bool(result)


def grant_consent(
    payload: ConsentGrantRequest,
    store: StateStore,
    current_time: datetime | None = None,
) -> ConsentVerifyResponse:
    now_dt = current_time or now_ist()
    if payload.purpose_code != "103":
        raise HTTPException(
            status_code=400,
            detail={
                "error_code": "INVALID_PURPOSE_CODE",
                "message": (
                    f"Purpose code {payload.purpose_code!r} rejected; "
                    "Sahamati AA v2.2.0 strictly requires Purpose Code '103' "
                    "(deprecated PC004/PC005 excluded)."
                ),
            },
        )

    if payload.fetch_type != "ONETIME":
        raise HTTPException(
            status_code=400,
            detail={
                "error_code": "INVALID_FETCH_TYPE",
                "message": f"Fetch type {payload.fetch_type!r} rejected; strictly 'ONETIME' required.",
            },
        )

    flags = payload.sahamati_flags
    if not (
        flags.CC016_revocable
        and flags.CC017_data_life_separated
        and flags.CC032_no_wrapper_consent
    ):
        raise HTTPException(
            status_code=400,
            detail={
                "error_code": "SAHAMATI_FLAGS_REQUIRED",
                "message": "All Sahamati v2.2.0 flags (CC016, CC017, CC032) must be True.",
            },
        )

    try:
        expires_dt = _parse_ist_timestamp(payload.expires_at_ist)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={
                "error_code": "INVALID_EXPIRY_TIMESTAMP",
                "message": f"Invalid ISO timestamp for expires_at_ist: {payload.expires_at_ist!r}",
            },
        ) from exc

    if expires_dt <= now_dt:
        raise HTTPException(
            status_code=400,
            detail={
                "error_code": "CONSENT_ALREADY_EXPIRED",
                "message": "Consent artefact expiry must be in the future.",
            },
        )

    ts_ist = now_dt.isoformat()
    try:
        existing = store.get_consent(payload.consent_artefact_id)
        if existing is not None:
            if existing["status"] == "REVOKED":
                raise HTTPException(
                    status_code=403,
                    detail={
                        "error_code": "CONSENT_REVOKED",
                        "message": "Borrower revoked consent; all financial data purged per RBI Para 12.ii/13.i.",
                    },
                )
            raise HTTPException(
                status_code=409,
                detail={
                    "error_code": "CONSENT_ALREADY_EXISTS",
                    "message": "Consent artefact ID already registered.",
                },
            )

        store.insert_or_replace_active_consent(
            consent_artefact_id=payload.consent_artefact_id,
            case_id=payload.case_id,
            owner_id=payload.owner_id,
            session_id=payload.session_id,
            purpose_code=payload.purpose_code,
            fetch_type=payload.fetch_type,
            cc016_revocable=flags.CC016_revocable,
            cc017_data_life_separated=flags.CC017_data_life_separated,
            cc032_no_wrapper_consent=flags.CC032_no_wrapper_consent,
            expires_at_ist=expires_dt.isoformat(),
            timestamp_ist=ts_ist,
        )
        store.append_audit_event(
            case_id=payload.case_id,
            consent_artefact_id=payload.consent_artefact_id,
            event_type="CONSENT_GRANTED",
            timestamp_ist=ts_ist,
            retention_days=RE_AUDIT_RETENTION_DAYS,
        )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(
            status_code=409,
            detail={
                "error_code": "CONSENT_ALREADY_EXISTS",
                "message": "Consent artefact ID already registered.",
            },
        ) from exc
    except StateStoreUnavailableError as exc:
        _raise_service_unavailable(exc)

    return ConsentVerifyResponse(
        consent_artefact_id=payload.consent_artefact_id,
        case_id=payload.case_id,
        status="ACTIVE",
        purpose_code=payload.purpose_code,
        fetch_type=payload.fetch_type,
        expires_at_ist=expires_dt.isoformat(),
        verified=True,
    )


def discard_if_revoked(
    case_id: str, session_id: str | None, store: StateStore
) -> None:
    try:
        revoked = store.is_session_or_case_revoked(case_id=case_id, session_id=session_id)
    except StateStoreUnavailableError as exc:
        _raise_service_unavailable(exc)
        return

    if revoked:
        raise HTTPException(
            status_code=403,
            detail={
                "error_code": "CONSENT_REVOKED",
                "message": "Borrower revoked consent; late or in-flight response discarded per RBI Para 12.ii/13.i.",
            },
        )


def verify_consent(
    payload: ConsentVerifyRequest,
    store: StateStore,
    current_time: datetime | None = None,
) -> ConsentVerifyResponse:
    now_dt = current_time or now_ist()
    try:
        record = store.get_consent(payload.consent_artefact_id)
    except StateStoreUnavailableError as exc:
        _raise_service_unavailable(exc)
        raise

    if record is None:
        raise HTTPException(
            status_code=403,
            detail={
                "error_code": "CONSENT_NOT_FOUND",
                "message": "No active consent artefact found; fail-closed access denied.",
            },
        )

    if record["case_id"] != payload.case_id:
        raise HTTPException(
            status_code=403,
            detail={
                "error_code": "CONSENT_CASE_MISMATCH",
                "message": "Consent artefact does not match requested case_id.",
            },
        )

    if record["status"] == "REVOKED":
        raise HTTPException(
            status_code=403,
            detail={
                "error_code": "CONSENT_REVOKED",
                "message": "Borrower revoked consent; all financial data purged per RBI Para 12.ii/13.i.",
            },
        )

    discard_if_revoked(
        case_id=payload.case_id,
        session_id=payload.session_id,
        store=store,
    )

    if (
        record["purpose_code"] != "103"
        or record["fetch_type"] != "ONETIME"
        or not (
            bool(record["cc016_revocable"])
            and bool(record["cc017_data_life_separated"])
            and bool(record["cc032_no_wrapper_consent"])
        )
    ):
        raise HTTPException(
            status_code=403,
            detail={
                "error_code": "CONSENT_POLICY_VIOLATION",
                "message": "Consent artefact violates Purpose Code 103, ONETIME, or Sahamati v2.2.0 flags.",
            },
        )

    expires_dt = _parse_ist_timestamp(record["expires_at_ist"])
    if record["status"] == "EXPIRED" or expires_dt <= now_dt:
        try:
            store.update_consent_status(
                payload.consent_artefact_id,
                status="EXPIRED",
                updated_at_ist=now_dt.isoformat(),
            )
        except StateStoreUnavailableError as exc:
            _raise_service_unavailable(exc)
        raise HTTPException(
            status_code=403,
            detail={
                "error_code": "CONSENT_EXPIRED",
                "message": "Consent artefact expired.",
            },
        )

    return ConsentVerifyResponse(
        consent_artefact_id=record["consent_artefact_id"],
        case_id=record["case_id"],
        status="ACTIVE",
        purpose_code=record["purpose_code"],
        fetch_type=record["fetch_type"],
        expires_at_ist=record["expires_at_ist"],
        verified=True,
    )


async def revoke_and_purge_consent(
    payload: RevokePurgeRequest,
    store: StateStore,
    superflow_canceller: SuperflowCanceller | None = None,
    cognis_purger: CognisPurger | None = None,
    retry_base_delay_sec: float = 0.05,
    current_time: datetime | None = None,
) -> ErasureReceiptResponse:
    now_dt = current_time or now_ist()
    ts_ist = now_dt.isoformat()
    canceller = superflow_canceller or default_superflow_canceller
    purger = cognis_purger or make_default_cognis_purger(store)

    try:
        record = store.get_consent(payload.consent_artefact_id)
    except StateStoreUnavailableError as exc:
        _raise_service_unavailable(exc)
        raise

    if record is None:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "CONSENT_NOT_FOUND",
                "message": "Consent artefact not found.",
            },
        )

    if record["case_id"] != payload.case_id or record["owner_id"] != payload.owner_id:
        raise HTTPException(
            status_code=403,
            detail={
                "error_code": "CONSENT_OWNER_MISMATCH",
                "message": "Consent artefact does not match case_id and owner_id.",
            },
        )

    if (
        record["status"] == "REVOKED"
        and record["purge_completion_status"] == "COMPLETED"
        and record["erasure_receipt_id"]
    ):
        saved_cancel = record["superflow_cancel_status"] or "CANCELLED"
        return ErasureReceiptResponse(
            purge_completion_status="COMPLETED",
            purged_stores=["rebit_raw", "ocr_images", "cognis_financial_facts"],
            superflow_cancel_status=saved_cancel,
            erasure_receipt_id=record["erasure_receipt_id"],
            timestamp_ist=record["updated_at_ist"],
            re_audit_log_retention_days=RE_AUDIT_RETENTION_DAYS,
            scope_disclaimer=ERASURE_SCOPE_DISCLAIMER,
        )

    already_revoked = record["status"] == "REVOKED"
    try:
        store.update_consent_status(
            payload.consent_artefact_id,
            status="REVOKED",
            updated_at_ist=ts_ist,
        )
        if not already_revoked:
            store.append_audit_event(
                case_id=payload.case_id,
                consent_artefact_id=payload.consent_artefact_id,
                event_type="CONSENT_REVOKED",
                timestamp_ist=ts_ist,
                retention_days=RE_AUDIT_RETENTION_DAYS,
            )
    except StateStoreUnavailableError as exc:
        _raise_service_unavailable(exc)

    try:
        cancel_ok = await _invoke_maybe_async(
            canceller, payload.case_id, payload.superflow_run_id
        )
        superflow_cancel_status = (
            "CANCELLED" if cancel_ok else "CANCEL_FAILED_BLOCKED_AT_BACKEND"
        )
    except Exception as exc:
        logger.warning("SuperFlow cancellation failed for %s: %s", payload.case_id, exc)
        superflow_cancel_status = "CANCEL_FAILED_BLOCKED_AT_BACKEND"

    store.purge_local_ephemeral(payload.case_id)

    cognis_purged = False
    for attempt in range(3):
        try:
            if await _invoke_maybe_async(purger, payload.owner_id, payload.case_id):
                cognis_purged = True
                break
        except Exception as exc:
            logger.warning(
                "Cognis purge attempt %d/3 failed for %s: %s",
                attempt + 1,
                payload.case_id,
                exc,
            )
        if attempt < 2 and retry_base_delay_sec > 0.0:
            await asyncio.sleep(retry_base_delay_sec * (2**attempt))

    if not cognis_purged:
        try:
            store.update_consent_status(
                payload.consent_artefact_id,
                status="REVOKED",
                purge_completion_status="PARTIAL_RETRY_PENDING",
                superflow_cancel_status=superflow_cancel_status,
                updated_at_ist=ts_ist,
            )
            store.append_audit_event(
                case_id=payload.case_id,
                consent_artefact_id=payload.consent_artefact_id,
                event_type="PURGE_PARTIAL_RETRY_PENDING",
                timestamp_ist=ts_ist,
                erasure_receipt_id=None,
                retention_days=RE_AUDIT_RETENTION_DAYS,
            )
        except StateStoreUnavailableError as exc:
            _raise_service_unavailable(exc)

        raise HTTPException(
            status_code=503,
            detail={
                "error_code": "PURGE_PARTIAL_RETRY_PENDING",
                "purge_completion_status": "PARTIAL_RETRY_PENDING",
                "superflow_cancel_status": superflow_cancel_status,
                "retry_attempts": 3,
                "consent_status": "REVOKED",
                "message": (
                    "Cognis financial memory purge failed after 3 attempts; "
                    "fail-closed 403 CONSENT_REVOKED remains active and erasure receipt is withheld."
                ),
            },
        )

    erasure_receipt_id = f"ER-{uuid.uuid4().hex[:12].upper()}"
    try:
        store.update_consent_status(
            payload.consent_artefact_id,
            status="REVOKED",
            purge_completion_status="COMPLETED",
            erasure_receipt_id=erasure_receipt_id,
            superflow_cancel_status=superflow_cancel_status,
            updated_at_ist=ts_ist,
        )
        store.append_audit_event(
            case_id=payload.case_id,
            consent_artefact_id=payload.consent_artefact_id,
            event_type="PURGE_COMPLETED",
            timestamp_ist=ts_ist,
            erasure_receipt_id=erasure_receipt_id,
            retention_days=RE_AUDIT_RETENTION_DAYS,
        )
    except StateStoreUnavailableError as exc:
        _raise_service_unavailable(exc)

    return ErasureReceiptResponse(
        purge_completion_status="COMPLETED",
        purged_stores=["rebit_raw", "ocr_images", "cognis_financial_facts"],
        superflow_cancel_status=superflow_cancel_status,
        erasure_receipt_id=erasure_receipt_id,
        timestamp_ist=ts_ist,
        re_audit_log_retention_days=RE_AUDIT_RETENTION_DAYS,
        scope_disclaimer=ERASURE_SCOPE_DISCLAIMER,
    )


@router.post("/grant", response_model=ConsentVerifyResponse)
def grant_consent_endpoint(
    payload: ConsentGrantRequest,
    store: StateStore = Depends(get_state_store),
) -> ConsentVerifyResponse:
    return grant_consent(payload=payload, store=store)


@router.post("/verify", response_model=ConsentVerifyResponse)
def verify_consent_endpoint(
    payload: ConsentVerifyRequest,
    store: StateStore = Depends(get_state_store),
) -> ConsentVerifyResponse:
    return verify_consent(payload=payload, store=store)


@router.post("/revoke-purge", response_model=ErasureReceiptResponse)
async def revoke_purge_endpoint(
    payload: RevokePurgeRequest,
    store: StateStore = Depends(get_state_store),
    superflow_canceller: SuperflowCanceller = Depends(get_superflow_canceller),
    cognis_purger: CognisPurger = Depends(get_cognis_purger),
) -> ErasureReceiptResponse:
    return await revoke_and_purge_consent(
        payload=payload,
        store=store,
        superflow_canceller=superflow_canceller,
        cognis_purger=cognis_purger,
    )


@router.get("/audit-log", response_model=ReComplianceAuditLogResponse)
def list_re_compliance_audit_log(
    consent_artefact_id: str | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=200),
    store: StateStore = Depends(get_state_store),
) -> ReComplianceAuditLogResponse:
    try:
        raw_rows = store.list_audit_events(consent_artefact_id=consent_artefact_id)
    except StateStoreUnavailableError as exc:
        _raise_service_unavailable(exc)
        raise

    selected_rows = raw_rows[-limit:]
    events = [ReComplianceAuditEvent.model_validate(row) for row in selected_rows]
    return ReComplianceAuditLogResponse(
        dpdp_reconciliation_note=(
            "LSP immediately purges raw ReBIT financial payloads, OCR images, and "
            "Cognis financial facts upon revocation (RBI Para 12.ii/13.i), while "
            "the RE retains only non-financial compliance audit metadata (SHA-256 "
            "case_id_hash only) for 365 days per DPDP Rules 6(1)(e) and 8(3)."
        ),
        retention_days=RE_AUDIT_RETENTION_DAYS,
        total_events=len(raw_rows),
        events=events,
    )
