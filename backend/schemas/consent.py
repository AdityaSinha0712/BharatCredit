"""Strict Pydantic v2 schemas for Tool A Consent & DPDP Purge Enforcer."""

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class SahamatiFlags(BaseModel):
    model_config = ConfigDict(extra="forbid")

    CC016_revocable: bool
    CC017_data_life_separated: bool
    CC032_no_wrapper_consent: bool


class ConsentGrantRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(..., min_length=1)
    owner_id: str = Field(..., min_length=1)
    session_id: str = Field(..., min_length=1)
    consent_artefact_id: str = Field(..., min_length=1)
    purpose_code: str = Field(..., min_length=1)
    fetch_type: str = Field(..., min_length=1)
    expires_at_ist: str = Field(..., min_length=1)
    sahamati_flags: SahamatiFlags


class ConsentVerifyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    consent_artefact_id: str = Field(..., min_length=1)
    case_id: str = Field(..., min_length=1)
    session_id: str | None = None


class ConsentVerifyResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    consent_artefact_id: str
    case_id: str
    status: Literal["ACTIVE", "REVOKED", "EXPIRED"]
    purpose_code: str
    fetch_type: str
    expires_at_ist: str
    verified: bool


class RevokePurgeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    consent_artefact_id: str = Field(..., min_length=1)
    case_id: str = Field(..., min_length=1)
    owner_id: str = Field(..., min_length=1)
    session_id: str | None = None
    superflow_run_id: str | None = None


class ErasureReceiptResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    purge_completion_status: Literal["COMPLETED"]
    purged_stores: list[str]
    superflow_cancel_status: Literal["CANCELLED", "CANCEL_FAILED_BLOCKED_AT_BACKEND"]
    erasure_receipt_id: str
    timestamp_ist: str
    re_audit_log_retention_days: int
    scope_disclaimer: str


class ReComplianceAuditEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    audit_event_id: str
    case_id_hash: str
    consent_artefact_id: str
    event_type: str
    timestamp_ist: str
    erasure_receipt_id: str | None = None
    retention_days: int


class ReComplianceAuditLogResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dpdp_reconciliation_note: str
    retention_days: int
    total_events: int
    events: list[ReComplianceAuditEvent]
