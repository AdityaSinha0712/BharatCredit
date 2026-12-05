"""Persistent WAL-mode SQLite store for consent state and RE compliance audit logs."""

import hashlib
import logging
import os
from pathlib import Path
import sqlite3
from typing import Any
import uuid

from backend.config import get_settings

logger = logging.getLogger("bharatcredit.state_store")


class StateStoreUnavailableError(RuntimeError):
    """Raised when persistent SQLite storage is unavailable, read-only, or invalid."""


def hash_case_id(case_id: str) -> str:
    return hashlib.sha256(case_id.encode("utf-8")).hexdigest()


class StateStore:
    def __init__(self, db_path: str | Path | None = None) -> None:
        resolved_raw = str(db_path) if db_path is not None else get_settings().SQLITE_DB_PATH
        stripped = resolved_raw.strip()
        if not stripped or stripped == ":memory:" or "mode=memory" in stripped.lower():
            logger.critical("Ephemeral or empty SQLITE_DB_PATH rejected: %r", resolved_raw)
            raise StateStoreUnavailableError(
                "Persistent disk SQLITE_DB_PATH is required; in-memory fallback is forbidden."
            )

        self.db_path = Path(stripped)
        self.rebit_raw_store: dict[str, Any] = {}
        self.ocr_image_store: dict[str, Any] = {}
        self.cognis_financial_store: dict[tuple[str, str], Any] = {}
        self._ensure_initialized()

    def _verify_writable_target(self) -> None:
        parent = self.db_path.parent
        try:
            if self.db_path.exists() and self.db_path.is_dir():
                raise StateStoreUnavailableError(
                    f"SQLITE_DB_PATH points to a directory: {self.db_path}"
                )
            parent.mkdir(parents=True, exist_ok=True)
        except Exception as exc:
            logger.critical("SQLite parent directory unavailable (%s): %s", parent, exc)
            raise StateStoreUnavailableError(
                f"SQLite storage directory unavailable: {parent}"
            ) from exc

        parent_mode = parent.stat().st_mode
        if not os.access(parent, os.W_OK) or (parent_mode & 0o222) == 0:
            logger.critical("SQLite parent directory is not writable: %s", parent)
            raise StateStoreUnavailableError(
                f"SQLite storage directory is read-only: {parent}"
            )

        if self.db_path.exists():
            db_mode = self.db_path.stat().st_mode
            if not os.access(self.db_path, os.W_OK) or (db_mode & 0o222) == 0:
                logger.critical("SQLite database file is read-only: %s", self.db_path)
                raise StateStoreUnavailableError(
                    f"SQLite database file is read-only: {self.db_path}"
                )

    def _connect(self) -> sqlite3.Connection:
        self._verify_writable_target()
        try:
            conn = sqlite3.connect(str(self.db_path), timeout=5.0)
            conn.row_factory = sqlite3.Row
            journal_mode = conn.execute("PRAGMA journal_mode=WAL;").fetchone()
            if journal_mode is None or str(journal_mode[0]).upper() != "WAL":
                conn.close()
                raise StateStoreUnavailableError(
                    f"Failed to enable WAL mode on SQLite store: {self.db_path}"
                )
            conn.execute("PRAGMA synchronous=NORMAL;")
            conn.execute("PRAGMA foreign_keys=ON;")
            return conn
        except StateStoreUnavailableError:
            raise
        except Exception as exc:
            logger.critical("SQLite connection failed (%s): %s", self.db_path, exc)
            raise StateStoreUnavailableError(
                f"SQLite persistent store unavailable: {self.db_path}"
            ) from exc

    def _ensure_initialized(self) -> None:
        conn = self._connect()
        try:
            with conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS consent_store (
                        consent_artefact_id TEXT PRIMARY KEY,
                        case_id TEXT NOT NULL,
                        owner_id TEXT NOT NULL,
                        session_id TEXT NOT NULL,
                        purpose_code TEXT NOT NULL,
                        fetch_type TEXT NOT NULL,
                        status TEXT NOT NULL,
                        cc016_revocable INTEGER NOT NULL,
                        cc017_data_life_separated INTEGER NOT NULL,
                        cc032_no_wrapper_consent INTEGER NOT NULL,
                        expires_at_ist TEXT NOT NULL,
                        purge_completion_status TEXT,
                        erasure_receipt_id TEXT,
                        superflow_cancel_status TEXT,
                        updated_at_ist TEXT NOT NULL
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_consent_case_session
                    ON consent_store (case_id, session_id, status)
                    """
                )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS re_compliance_audit_log (
                        audit_event_id TEXT PRIMARY KEY,
                        case_id_hash TEXT NOT NULL,
                        consent_artefact_id TEXT NOT NULL,
                        event_type TEXT NOT NULL,
                        timestamp_ist TEXT NOT NULL,
                        erasure_receipt_id TEXT,
                        retention_days INTEGER NOT NULL DEFAULT 365
                    )
                    """
                )
        except Exception as exc:
            logger.critical("SQLite schema initialization failed (%s): %s", self.db_path, exc)
            raise StateStoreUnavailableError(
                f"SQLite schema initialization failed: {self.db_path}"
            ) from exc
        finally:
            conn.close()

    def get_consent(self, consent_artefact_id: str) -> dict[str, Any] | None:
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT * FROM consent_store WHERE consent_artefact_id = ?",
                (consent_artefact_id,),
            ).fetchone()
            return dict(row) if row is not None else None
        except Exception as exc:
            logger.critical("SQLite read failed for %s: %s", consent_artefact_id, exc)
            raise StateStoreUnavailableError("Failed reading consent_store") from exc
        finally:
            conn.close()

    def insert_or_replace_active_consent(
        self,
        *,
        consent_artefact_id: str,
        case_id: str,
        owner_id: str,
        session_id: str,
        purpose_code: str,
        fetch_type: str,
        cc016_revocable: bool,
        cc017_data_life_separated: bool,
        cc032_no_wrapper_consent: bool,
        expires_at_ist: str,
        timestamp_ist: str,
    ) -> None:
        conn = self._connect()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO consent_store (
                        consent_artefact_id, case_id, owner_id, session_id,
                        purpose_code, fetch_type, status,
                        cc016_revocable, cc017_data_life_separated, cc032_no_wrapper_consent,
                        expires_at_ist, purge_completion_status, erasure_receipt_id,
                        superflow_cancel_status, updated_at_ist
                    ) VALUES (?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?, ?, ?, NULL, NULL, NULL, ?)
                    """,
                    (
                        consent_artefact_id,
                        case_id,
                        owner_id,
                        session_id,
                        purpose_code,
                        fetch_type,
                        int(cc016_revocable),
                        int(cc017_data_life_separated),
                        int(cc032_no_wrapper_consent),
                        expires_at_ist,
                        timestamp_ist,
                    ),
                )
        except sqlite3.IntegrityError:
            raise
        except Exception as exc:
            logger.critical("SQLite write failed on consent grant: %s", exc)
            raise StateStoreUnavailableError("Failed writing active consent") from exc
        finally:
            conn.close()

    def update_consent_status(
        self,
        consent_artefact_id: str,
        *,
        status: str,
        updated_at_ist: str,
        purge_completion_status: str | None = None,
        erasure_receipt_id: str | None = None,
        superflow_cancel_status: str | None = None,
    ) -> None:
        conn = self._connect()
        try:
            with conn:
                conn.execute(
                    """
                    UPDATE consent_store
                    SET status = ?,
                        purge_completion_status = COALESCE(?, purge_completion_status),
                        erasure_receipt_id = COALESCE(?, erasure_receipt_id),
                        superflow_cancel_status = COALESCE(?, superflow_cancel_status),
                        updated_at_ist = ?
                    WHERE consent_artefact_id = ?
                    """,
                    (
                        status,
                        purge_completion_status,
                        erasure_receipt_id,
                        superflow_cancel_status,
                        updated_at_ist,
                        consent_artefact_id,
                    ),
                )
        except Exception as exc:
            logger.critical("SQLite status update failed for %s: %s", consent_artefact_id, exc)
            raise StateStoreUnavailableError("Failed updating consent status") from exc
        finally:
            conn.close()

    def append_audit_event(
        self,
        *,
        case_id: str,
        consent_artefact_id: str,
        event_type: str,
        timestamp_ist: str,
        erasure_receipt_id: str | None = None,
        retention_days: int = 365,
    ) -> str:
        event_id = f"AUD-{uuid.uuid4().hex[:16].upper()}"
        case_hash = hash_case_id(case_id)
        conn = self._connect()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO re_compliance_audit_log (
                        audit_event_id, case_id_hash, consent_artefact_id,
                        event_type, timestamp_ist, erasure_receipt_id, retention_days
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        event_id,
                        case_hash,
                        consent_artefact_id,
                        event_type,
                        timestamp_ist,
                        erasure_receipt_id,
                        retention_days,
                    ),
                )
            return event_id
        except Exception as exc:
            logger.critical("SQLite RE audit write failed: %s", exc)
            raise StateStoreUnavailableError("Failed writing RE compliance audit log") from exc
        finally:
            conn.close()

    def list_audit_events(self, consent_artefact_id: str | None = None) -> list[dict[str, Any]]:
        conn = self._connect()
        try:
            if consent_artefact_id is not None:
                rows = conn.execute(
                    "SELECT * FROM re_compliance_audit_log WHERE consent_artefact_id = ? ORDER BY rowid ASC",
                    (consent_artefact_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM re_compliance_audit_log ORDER BY rowid ASC"
                ).fetchall()
            return [dict(r) for r in rows]
        except Exception as exc:
            logger.critical("SQLite RE audit read failed: %s", exc)
            raise StateStoreUnavailableError("Failed reading RE compliance audit log") from exc
        finally:
            conn.close()

    def is_session_or_case_revoked(
        self, case_id: str, session_id: str | None = None
    ) -> bool:
        conn = self._connect()
        try:
            if session_id is not None:
                row = conn.execute(
                    """
                    SELECT 1 FROM consent_store
                    WHERE status = 'REVOKED' AND (case_id = ? OR session_id = ?)
                    LIMIT 1
                    """,
                    (case_id, session_id),
                ).fetchone()
            else:
                row = conn.execute(
                    """
                    SELECT 1 FROM consent_store
                    WHERE status = 'REVOKED' AND case_id = ?
                    LIMIT 1
                    """,
                    (case_id,),
                ).fetchone()
            return row is not None
        except Exception as exc:
            logger.critical("SQLite revocation check failed: %s", exc)
            raise StateStoreUnavailableError("Failed checking revocation state") from exc
        finally:
            conn.close()

    def purge_local_ephemeral(self, case_id: str) -> None:
        self.rebit_raw_store.pop(case_id, None)
        self.ocr_image_store.pop(case_id, None)

    def purge_local_cognis_facts(self, owner_id: str, case_id: str) -> None:
        self.cognis_financial_store.pop((owner_id, case_id), None)
