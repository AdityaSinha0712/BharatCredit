"""Strict allowlisted, consent-gated Cognis memory client with retry-backed purge."""

import asyncio
from typing import Any, Literal

from fastapi import HTTPException
import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from backend.config import get_settings
from backend.schemas.agent_contracts import CognisUpdatePayload
from backend.schemas.consent import ConsentVerifyRequest
from backend.state_store import StateStore
from backend.tools.tool_a_consent import discard_if_revoked, now_ist, verify_consent

COGNIS_NAMESPACE: Literal["bharatcredit_case_financials"] = (
    "bharatcredit_case_financials"
)


class CognisWriteEnvelope(BaseModel):
    model_config = ConfigDict(extra="forbid")

    namespace: Literal["bharatcredit_case_financials"] = COGNIS_NAMESPACE
    owner_id: str = Field(..., min_length=1)
    case_id: str = Field(..., min_length=1)
    facts: CognisUpdatePayload


class CognisClient:
    def __init__(
        self,
        *,
        store: StateStore,
        transport: httpx.AsyncBaseTransport | None = None,
        api_url: str | None = None,
        api_key: str | None = None,
    ) -> None:
        settings = get_settings()
        self.store = store
        self.transport = transport
        self.api_url = api_url if api_url is not None else settings.LYZR_COGNIS_API_URL
        self.api_key = api_key if api_key is not None else settings.LYZR_API_KEY

    def _headers(self) -> dict[str, str]:
        if self.api_key:
            return {"x-api-key": self.api_key}
        return {}

    def _build_async_client(self) -> httpx.AsyncClient:
        if self.transport is not None:
            return httpx.AsyncClient(transport=self.transport, timeout=3.5)
        return httpx.AsyncClient(timeout=3.5)

    async def write_financial_facts(
        self,
        *,
        owner_id: str,
        case_id: str,
        consent_artefact_id: str,
        update: dict[str, Any],
        session_id: str | None = None,
    ) -> dict[str, Any]:
        verify_consent(
            ConsentVerifyRequest(
                consent_artefact_id=consent_artefact_id,
                case_id=case_id,
                session_id=session_id,
            ),
            store=self.store,
        )

        try:
            envelope = CognisWriteEnvelope.model_validate(
                {
                    "namespace": COGNIS_NAMESPACE,
                    "owner_id": owner_id,
                    "case_id": case_id,
                    "facts": update,
                }
            )
        except ValidationError as exc:
            raise HTTPException(
                status_code=400,
                detail={
                    "error_code": "COGNIS_ALLOWLIST_VIOLATION",
                    "message": (
                        "Cognis update rejected by strict allowlist schema "
                        "(only case_stage, informal_debt_detected, target_loan_inr, "
                        "pending_milestones are permitted): "
                        + str(exc)
                    ),
                },
            ) from exc

        record: dict[str, Any] = {
            "namespace": COGNIS_NAMESPACE,
            "owner_id": envelope.owner_id,
            "case_id": envelope.case_id,
            "facts": envelope.facts.model_dump(),
            "updated_at_ist": now_ist().isoformat(),
        }

        if self.api_url:
            async with self._build_async_client() as client:
                try:
                    response = await client.post(
                        f"{self.api_url.rstrip('/')}/facts",
                        json=record,
                        headers=self._headers(),
                    )
                except httpx.HTTPError as exc:
                    raise HTTPException(
                        status_code=503,
                        detail={
                            "error_code": "COGNIS_UNAVAILABLE",
                            "message": f"Remote Cognis write failed: {exc}",
                        },
                    ) from exc
                if response.status_code >= 400:
                    raise HTTPException(
                        status_code=503,
                        detail={
                            "error_code": "COGNIS_UNAVAILABLE",
                            "message": f"Remote Cognis write returned HTTP {response.status_code}",
                        },
                    )

        self.store.cognis_financial_store[(owner_id, case_id)] = record
        return record

    async def read_financial_facts(
        self,
        *,
        owner_id: str,
        case_id: str,
        session_id: str | None = None,
    ) -> dict[str, Any] | None:
        discard_if_revoked(case_id=case_id, session_id=session_id, store=self.store)

        cached = self.store.cognis_financial_store.get((owner_id, case_id))
        if cached is not None:
            return dict(cached)

        if not self.api_url:
            return None

        async with self._build_async_client() as client:
            try:
                response = await client.get(
                    f"{self.api_url.rstrip('/')}/facts",
                    params={
                        "namespace": COGNIS_NAMESPACE,
                        "owner_id": owner_id,
                        "case_id": case_id,
                    },
                    headers=self._headers(),
                )
            except httpx.HTTPError as exc:
                raise HTTPException(
                    status_code=503,
                    detail={
                        "error_code": "COGNIS_UNAVAILABLE",
                        "message": f"Remote Cognis read failed: {exc}",
                    },
                ) from exc
            if response.status_code == 404:
                return None
            if response.status_code >= 400:
                raise HTTPException(
                    status_code=503,
                    detail={
                        "error_code": "COGNIS_UNAVAILABLE",
                        "message": f"Remote Cognis read returned HTTP {response.status_code}",
                    },
                )
            payload = response.json()
            self.store.cognis_financial_store[(owner_id, case_id)] = payload
            return dict(payload)

    async def purge_financial_facts(
        self,
        *,
        owner_id: str,
        case_id: str,
        max_retries: int = 3,
        retry_base_delay_sec: float = 0.05,
    ) -> bool:
        self.store.purge_local_cognis_facts(owner_id, case_id)
        if not self.api_url:
            return True

        attempts = max(1, max_retries)
        for attempt in range(attempts):
            try:
                async with self._build_async_client() as client:
                    response = await client.post(
                        f"{self.api_url.rstrip('/')}/purge",
                        json={
                            "namespace": COGNIS_NAMESPACE,
                            "owner_id": owner_id,
                            "case_id": case_id,
                        },
                        headers=self._headers(),
                    )
                if response.status_code < 400:
                    return True
            except httpx.HTTPError:
                pass
            if attempt < attempts - 1 and retry_base_delay_sec > 0.0:
                await asyncio.sleep(retry_base_delay_sec * (2**attempt))

        return False
