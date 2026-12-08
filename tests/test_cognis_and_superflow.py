"""Tests for consent-gated allowlisted CognisClient, Tool A purge integration, and SuperFlow DAG."""

from datetime import datetime, timedelta
import json
from pathlib import Path

from fastapi import HTTPException
import httpx
import pytest

from backend.schemas.consent import (
    ConsentGrantRequest,
    RevokePurgeRequest,
    SahamatiFlags,
)
from backend.services.cognis_client import COGNIS_NAMESPACE, CognisClient
from backend.state_store import StateStore
from backend.tool_registry import TOOL_REGISTRY
from backend.tools.tool_a_consent import (
    IST,
    grant_consent,
    make_default_cognis_purger,
    revoke_and_purge_consent,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
DAG_PATH = REPO_ROOT / "lyzr" / "superflow_dag.json"


def _grant_consent_for_case(
    store: StateStore,
    *,
    case_id: str,
    owner_id: str,
    session_id: str,
    artefact_id: str,
    expires_delta_hours: float = 2.0,
) -> None:
    grant_consent(
        ConsentGrantRequest(
            case_id=case_id,
            owner_id=owner_id,
            session_id=session_id,
            consent_artefact_id=artefact_id,
            purpose_code="103",
            fetch_type="ONETIME",
            expires_at_ist=(
                datetime.now(IST) + timedelta(hours=expires_delta_hours)
            ).isoformat(),
            sahamati_flags=SahamatiFlags(
                CC016_revocable=True,
                CC017_data_life_separated=True,
                CC032_no_wrapper_consent=True,
            ),
        ),
        store=store,
    )


@pytest.mark.asyncio
async def test_cognis_write_read_rekha_milestones_and_revoke_blocks(
    tmp_path: Path,
) -> None:
    store = StateStore(db_path=tmp_path / "cognis_ok.db")
    case_id = "REKHA_CASE_01"
    owner_id = "OWNER_REKHA_01"
    session_id = "SESS_REKHA_01"
    consent_id = "CONSENT-REKHA-01"

    _grant_consent_for_case(
        store,
        case_id=case_id,
        owner_id=owner_id,
        session_id=session_id,
        artefact_id=consent_id,
    )
    client = CognisClient(store=store, api_url="")

    rekha_update = {
        "case_stage": "S6_COACHING",
        "informal_debt_detected": False,
        "target_loan_inr": 240000.0,
        "pending_milestones": [
            "CLEAR_1800_OVERDUE",
            "IMPROVE_UPI_DISCIPLINE_T3M",
        ],
    }
    written = await client.write_financial_facts(
        owner_id=owner_id,
        case_id=case_id,
        consent_artefact_id=consent_id,
        session_id=session_id,
        update=rekha_update,
    )
    assert written["namespace"] == COGNIS_NAMESPACE
    assert written["facts"]["target_loan_inr"] == 240000.0
    assert written["facts"]["pending_milestones"] == [
        "CLEAR_1800_OVERDUE",
        "IMPROVE_UPI_DISCIPLINE_T3M",
    ]

    read_back = await client.read_financial_facts(
        owner_id=owner_id,
        case_id=case_id,
        session_id=session_id,
    )
    assert read_back is not None
    assert read_back["facts"]["case_stage"] == "S6_COACHING"

    receipt = await revoke_and_purge_consent(
        RevokePurgeRequest(
            consent_artefact_id=consent_id,
            case_id=case_id,
            owner_id=owner_id,
            session_id=session_id,
        ),
        store=store,
        cognis_purger=make_default_cognis_purger(store),
    )
    assert receipt.purge_completion_status == "COMPLETED"
    assert (owner_id, case_id) not in store.cognis_financial_store

    with pytest.raises(HTTPException) as read_exc:
        await client.read_financial_facts(
            owner_id=owner_id,
            case_id=case_id,
            session_id=session_id,
        )
    assert read_exc.value.status_code == 403
    assert read_exc.value.detail["error_code"] == "CONSENT_REVOKED"


@pytest.mark.asyncio
async def test_cognis_rejects_pii_fields_and_fails_closed_on_missing_expired_revoked(
    tmp_path: Path,
) -> None:
    store = StateStore(db_path=tmp_path / "cognis_guards.db")
    client = CognisClient(store=store, api_url="")

    with pytest.raises(HTTPException) as missing_exc:
        await client.write_financial_facts(
            owner_id="OWNER_MISS",
            case_id="CASE_MISS",
            consent_artefact_id="CONSENT-NONE",
            update={"case_stage": "S6"},
        )
    assert missing_exc.value.status_code == 403
    assert missing_exc.value.detail["error_code"] == "CONSENT_NOT_FOUND"

    _grant_consent_for_case(
        store,
        case_id="CASE_EXPIRED",
        owner_id="OWNER_EXP",
        session_id="SESS_EXP",
        artefact_id="CONSENT-EXP",
        expires_delta_hours=0.0001,
    )
    store.update_consent_status(
        "CONSENT-EXP",
        status="EXPIRED",
        updated_at_ist=datetime.now(IST).isoformat(),
    )
    with pytest.raises(HTTPException) as exp_exc:
        await client.write_financial_facts(
            owner_id="OWNER_EXP",
            case_id="CASE_EXPIRED",
            consent_artefact_id="CONSENT-EXP",
            session_id="SESS_EXP",
            update={"case_stage": "S6"},
        )
    assert exp_exc.value.status_code == 403
    assert exp_exc.value.detail["error_code"] == "CONSENT_EXPIRED"

    _grant_consent_for_case(
        store,
        case_id="CASE_PII",
        owner_id="OWNER_PII",
        session_id="SESS_PII",
        artefact_id="CONSENT-PII",
    )
    for forbidden_key in ("pan", "mobile", "raw_rebit", "balance"):
        with pytest.raises(HTTPException) as allowlist_exc:
            await client.write_financial_facts(
                owner_id="OWNER_PII",
                case_id="CASE_PII",
                consent_artefact_id="CONSENT-PII",
                session_id="SESS_PII",
                update={"case_stage": "S6", forbidden_key: "SENSITIVE_VALUE"},
            )
        assert allowlist_exc.value.status_code == 400
        assert allowlist_exc.value.detail["error_code"] == "COGNIS_ALLOWLIST_VIOLATION"
        assert ("OWNER_PII", "CASE_PII") not in store.cognis_financial_store

    store.update_consent_status(
        "CONSENT-PII",
        status="REVOKED",
        updated_at_ist=datetime.now(IST).isoformat(),
    )
    with pytest.raises(HTTPException) as rev_exc:
        await client.write_financial_facts(
            owner_id="OWNER_PII",
            case_id="CASE_PII",
            consent_artefact_id="CONSENT-PII",
            session_id="SESS_PII",
            update={"case_stage": "S6"},
        )
    assert rev_exc.value.status_code == 403
    assert rev_exc.value.detail["error_code"] == "CONSENT_REVOKED"


@pytest.mark.asyncio
async def test_remote_cognis_purge_retry_backoff_and_tool_a_partial_retry_pending(
    tmp_path: Path,
) -> None:
    store = StateStore(db_path=tmp_path / "cognis_remote.db")
    case_id = "SAVITHA_REMOTE_01"
    owner_id = "OWNER_SAVITHA_REMOTE"
    consent_id = "CONSENT-REMOTE-01"
    _grant_consent_for_case(
        store,
        case_id=case_id,
        owner_id=owner_id,
        session_id="SESS_REM_01",
        artefact_id=consent_id,
    )
    store.cognis_financial_store[(owner_id, case_id)] = {
        "target_loan_inr": 300000.0
    }

    fail_calls = 0

    def always_503(request: httpx.Request) -> httpx.Response:
        nonlocal fail_calls
        fail_calls += 1
        return httpx.Response(503, json={"error": "upstream unavailable"})

    failing_client = CognisClient(
        store=store,
        transport=httpx.MockTransport(always_503),
        api_url="https://cognis.mock.local/v1",
        api_key="test-key",
    )
    direct_result = await failing_client.purge_financial_facts(
        owner_id=owner_id,
        case_id=case_id,
        max_retries=3,
        retry_base_delay_sec=0.0,
    )
    assert direct_result is False
    assert fail_calls == 3

    tool_a_calls = 0

    async def tool_a_remote_purger(oid: str, cid: str) -> bool:
        nonlocal tool_a_calls
        tool_a_calls += 1
        return await failing_client.purge_financial_facts(
            owner_id=oid,
            case_id=cid,
            max_retries=1,
            retry_base_delay_sec=0.0,
        )

    with pytest.raises(HTTPException) as exc_info:
        await revoke_and_purge_consent(
            RevokePurgeRequest(
                consent_artefact_id=consent_id,
                case_id=case_id,
                owner_id=owner_id,
                session_id="SESS_REM_01",
            ),
            store=store,
            cognis_purger=tool_a_remote_purger,
            retry_base_delay_sec=0.0,
        )
    assert tool_a_calls == 3
    assert exc_info.value.status_code == 503
    assert exc_info.value.detail["purge_completion_status"] == "PARTIAL_RETRY_PENDING"
    assert "erasure_receipt_id" not in exc_info.value.detail

    recover_calls = 0

    def recover_on_third(request: httpx.Request) -> httpx.Response:
        nonlocal recover_calls
        recover_calls += 1
        if recover_calls < 3:
            return httpx.Response(503, json={"error": "retry"})
        return httpx.Response(200, json={"purged": True})

    recover_client = CognisClient(
        store=store,
        transport=httpx.MockTransport(recover_on_third),
        api_url="https://cognis.mock.local/v1",
        api_key="test-key",
    )
    assert await recover_client.purge_financial_facts(
        owner_id=owner_id,
        case_id=case_id,
        max_retries=3,
        retry_base_delay_sec=0.0,
    ) is True
    assert recover_calls == 3


def test_superflow_dag_json_completeness_tool_registry_and_zero_js_math() -> None:
    dag = json.loads(DAG_PATH.read_text(encoding="utf-8"))

    assert dag["flow_name"] == "BharatCredit_Underwriting_SuperFlow"
    assert dag["max_js_code_node_timeout_sec"] == 10
    assert dag["zero_llm_math_enforced"] is True
    assert dag["cognis_namespace"] == COGNIS_NAMESPACE

    nodes = dag["nodes"]
    node_map = {n["id"]: n for n in nodes}
    expected_states = {
        "S0",
        "S1",
        "GATE_S1",
        "S2",
        "S2b",
        "S3",
        "S4",
        "S5",
        "S6",
        "S_NUDGE",
        "S7",
        "GATE_S8",
        "S9",
        "S_HALT",
    }
    assert expected_states.issubset(set(node_map.keys()))

    expected_resolve = (
        "https://inference.studio.lyzr.ai/api/approvals/{approval_id}/resolve"
    )
    assert node_map["GATE_S1"]["type"] == "WAIT_FOR_APPROVAL"
    assert node_map["GATE_S1"]["resolve_endpoint"] == expected_resolve
    assert node_map["GATE_S8"]["type"] == "WAIT_FOR_APPROVAL"
    assert node_map["GATE_S8"]["resolve_endpoint"] == expected_resolve

    for edge in dag["edges"]:
        assert edge["from"] in node_map
        assert edge["to"] in node_map

    for node in nodes:
        assert "JS_CODE" not in str(node.get("type", "")).upper()
        if "tool_name" in node:
            tname = node["tool_name"]
            assert tname in TOOL_REGISTRY
            assert node["endpoint"] == TOOL_REGISTRY[tname]
        for call in node.get("tool_calls", []):
            tname = call["tool_name"]
            assert tname in TOOL_REGISTRY
            assert call["endpoint"] == TOOL_REGISTRY[tname]
