"""Tests for fixed TOOL_REGISTRY, dual JSON Schema + Pydantic agent contracts, and Lyzr specs."""

from pathlib import Path
import re

from fastapi import HTTPException
import pytest

from backend.schemas.agent_contracts import (
    Agent1Output,
    Agent2Output,
    Agent3Output,
    Agent4Output,
    AgentContractViolationError,
    validate_agent_output,
)
from backend.tool_registry import (
    TOOL_REGISTRY,
    resolve_agent1_invocations,
    resolve_tool_endpoint,
    resolve_tool_endpoint_or_400,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
LYZR_AGENTS_DIR = REPO_ROOT / "lyzr" / "agents"

FORBIDDEN_PROMPT_PATTERN = re.compile(
    r"span_|start_span|end_span|scribd\.com|wikipedia\.org|ideagurusolutions|"
    r"igecorner\.com|yuverse\.ai|visual_element_|audit-proof|zero hallucinations",
    re.IGNORECASE,
)


def _valid_agent1_payload() -> dict:
    return {
        "case_id": "SAVITHA_CASE_01",
        "next_state": "S4",
        "tool_invocations": [
            {"tool_name": "tool_a"},
            {"tool_name": "mock_aa"},
            {"tool_name": "tool_c"},
        ],
        "approval_gate_required": None,
        "cognis_update": {
            "case_stage": "S4_CASHFLOW",
            "informal_debt_detected": True,
            "target_loan_inr": 300000.0,
            "pending_milestones": ["COMPLETE_KFS_REVIEW"],
        },
    }


def _valid_agent2_payload() -> dict:
    return {
        "kannada_response": "ನಮಸ್ಕಾರ ಸವಿತಾ ಅವರೇ, ನಿಮ್ಮ ಬ್ಲೌಸ್ ಟೈಲರಿಂಗ್ ಅಂಗಡಿಗೆ ₹3,00,000 ಮುದ್ರಾ ಕಿಶೋರ್ ಸಾಲಕ್ಕೆ ಒಂದು ಬಾರಿ AA ಬ್ಯಾಂಕ್ ಸ್ಟೇಟ್‌ಮೆಂಟ್ ಅನುಮತಿ ಬೇಕಾಗಿದೆ.",
        "english_summary": "Savitha disclosed ₹3,00,000 rolling hand-loan and ₹16,500 monthly draw; ready to present standalone DPDP Purpose 103 consent notice.",
        "captured_slots": {
            "business_type": "Ladies Tailoring Boutique",
            "district": "Ramanagara",
            "loan_amount_inr": 300000.0,
            "monthly_household_draw_inr": 16500.0,
            "informal_principal_inr": 300000.0,
            "informal_monthly_interest_inr": 2500.0,
        },
        "informal_debt_detected": True,
        "consent_ready": True,
    }


def _valid_agent3_payload() -> dict:
    return {
        "ocr_confidence": 0.91,
        "extracted_gstin": "29AABCS1429B1ZS",
        "extracted_cash_total_inr": 488000.0,
        "recommended_defect_codes": [],
        "kannada_retake_instruction": None,
    }


def _valid_agent4_payload() -> dict:
    return {
        "eligible_explanations": [
            {
                "scheme_id": "CGFMU_POST_NOV2026",
                "plain_kannada": "ನವೆಂಬರ್ 11, 2026ರ ನಂತರ ಸಿಜಿಎಫ್‌ಎಂಯು ಶುಲ್ಕ ಶೇ 0.75ಕ್ಕೆ ಇಳಿಕೆಯಾಗಿದೆ.",
                "plain_english": "CGFMU annual guarantee fee cut to 0.75% p.a. with dual WC/TL basis.",
                "circular_id": "PIB_PRID_2334976",
            }
        ],
        "disqualified_explanations": [
            {
                "scheme_id": "STAND_UP_INDIA_2026",
                "reason_kannada": "ಈಗಾಗಲೇ ಇರುವ ಟೈಲರಿಂಗ್ ಅಂಗಡಿಗೆ ಮತ್ತು ₹3 ಲಕ್ಷ ಸಾಲಕ್ಕೆ ಸ್ಟ್ಯಾಂಡ್-ಅಪ್ ಇಂಡಿಯಾ ಅನ್ವಯವಾಗುವುದಿಲ್ಲ.",
                "reason_english": "Stand-Up India applies only to new greenfield units above Rs 10 lakh.",
                "circular_id": "PIB_PRID_2334978",
            }
        ],
        "claimed_citations": [
            {
                "circular_id": "PIB_PRID_2334976",
                "clause_ref": "Guarantee Fee",
                "verbatim_excerpt": "Guarantee Fee: Decrease in guarantee fee from @1% p.a. to @ 0.75% p.a.",
            },
            {
                "circular_id": "PIB_PRID_2334978",
                "clause_ref": "Salient features - Eligible borrowers",
                "verbatim_excerpt": "Eligible borrowers: Women, SC and ST entrepreneurs for setting up new/green field enterprises",
            },
        ],
        "kfs_kannada_script": "ಪ್ರಧಾನ ಮಂತ್ರಿ ಮುದ್ರಾ ಯೋಜನೆ ಕಿಶೋರ್ ಸಾಲ ₹3,00,000; ಮಾಸಿಕ ಕಂತು ₹9,822; ಅಡಮಾನ ರಹಿತ ಹಕ್ಕು RBI/2025-26/206.",
    }


def test_tool_registry_resolves_canonical_keys_and_rejects_raw_urls() -> None:
    expected = {
        "tool_a": "/api/v1/tools/a/consent/verify",
        "tool_b": "/api/v1/tools/b/policy/verify",
        "tool_c": "/api/v1/tools/c/cashflow",
        "tool_d": "/api/v1/tools/d/bcri",
        "tool_e": "/api/v1/tools/e/dossier",
        "mock_aa": "/api/v1/mock/aa",
        "mock_uli_dic": "/api/v1/mock/uli-dic",
        "mock_cbs": "/api/v1/mock/cbs",
    }
    assert TOOL_REGISTRY == expected
    for key, path in expected.items():
        assert resolve_tool_endpoint(key) == path

    resolved_batch = resolve_agent1_invocations(
        [{"tool_name": "tool_a"}, {"tool_name": "mock_cbs"}]
    )
    assert resolved_batch == ["/api/v1/tools/a/consent/verify", "/api/v1/mock/cbs"]

    bad_inputs = [
        "https://evil.example/steal",
        "http://127.0.0.1:8000/api/v1/tools/a/consent/verify",
        "/api/v1/tools/a/consent/verify",
        "../tool_a",
        "unknown_tool",
        "",
    ]
    for bad in bad_inputs:
        with pytest.raises(ValueError):
            resolve_tool_endpoint(bad)
        with pytest.raises(HTTPException) as exc_info:
            resolve_tool_endpoint_or_400(bad)
        assert exc_info.value.status_code == 400
        assert exc_info.value.detail["error_code"] == "UNKNOWN_TOOL_NAME"


def test_valid_agent_1_to_4_payloads_pass_dual_validation() -> None:
    a1 = validate_agent_output("agent_1", _valid_agent1_payload())
    assert isinstance(a1, Agent1Output)
    assert a1.next_state == "S4"

    a2 = validate_agent_output("agent_2", _valid_agent2_payload())
    assert isinstance(a2, Agent2Output)
    assert a2.captured_slots.district == "Ramanagara"

    a3 = validate_agent_output("agent_3", _valid_agent3_payload())
    assert isinstance(a3, Agent3Output)
    assert a3.ocr_confidence == 0.91

    a4 = validate_agent_output("agent_4", _valid_agent4_payload())
    assert isinstance(a4, Agent4Output)
    assert len(a4.claimed_citations) == 2


def test_agent1_negative_authority_and_schema_violations() -> None:
    bad_url = _valid_agent1_payload()
    bad_url["tool_invocations"] = [{"tool_name": "https://evil.example/steal"}]
    with pytest.raises(AgentContractViolationError):
        validate_agent_output("agent_1", bad_url)

    extra_nested = _valid_agent1_payload()
    extra_nested["tool_invocations"][0]["url"] = "/api/v1/tools/a/consent/verify"
    with pytest.raises(AgentContractViolationError):
        validate_agent_output("agent_1", extra_nested)

    for forbidden_key in ("pan", "phone", "raw_rebit"):
        bad_cognis = _valid_agent1_payload()
        bad_cognis["cognis_update"][forbidden_key] = "SECRET"
        with pytest.raises(AgentContractViolationError):
            validate_agent_output("agent_1", bad_cognis)

    bad_state = _valid_agent1_payload()
    bad_state["next_state"] = "S99_INVALID"
    with pytest.raises(AgentContractViolationError):
        validate_agent_output("agent_1", bad_state)


def test_agent2_negative_authority_and_schema_violations() -> None:
    bad_district = _valid_agent2_payload()
    bad_district["captured_slots"]["district"] = "Mysuru"
    with pytest.raises(AgentContractViolationError):
        validate_agent_output("agent_2", bad_district)

    extra_top = _valid_agent2_payload()
    extra_top["consent_authorized"] = True
    with pytest.raises(AgentContractViolationError):
        validate_agent_output("agent_2", extra_top)

    extra_slot = _valid_agent2_payload()
    extra_slot["captured_slots"]["aadhaar"] = "0000-0000-0000"
    with pytest.raises(AgentContractViolationError):
        validate_agent_output("agent_2", extra_slot)


def test_agent3_negative_authority_and_schema_violations() -> None:
    forbid_status = _valid_agent3_payload()
    forbid_status["status"] = "PASS"
    with pytest.raises(AgentContractViolationError):
        validate_agent_output("agent_3", forbid_status)

    forbid_gstin_bool = _valid_agent3_payload()
    forbid_gstin_bool["gstin_valid"] = True
    with pytest.raises(AgentContractViolationError):
        validate_agent_output("agent_3", forbid_gstin_bool)

    bad_conf = _valid_agent3_payload()
    bad_conf["ocr_confidence"] = 1.5
    with pytest.raises(AgentContractViolationError):
        validate_agent_output("agent_3", bad_conf)

    bad_defect = _valid_agent3_payload()
    bad_defect["recommended_defect_codes"] = ["INVENTED_CODE"]
    with pytest.raises(AgentContractViolationError):
        validate_agent_output("agent_3", bad_defect)


def test_agent4_negative_authority_and_schema_violations() -> None:
    self_attest = _valid_agent4_payload()
    self_attest["claimed_citations"][0]["verbatim_verified"] = True
    with pytest.raises(AgentContractViolationError):
        validate_agent_output("agent_4", self_attest)

    empty_citations = _valid_agent4_payload()
    empty_citations["claimed_citations"] = []
    with pytest.raises(AgentContractViolationError):
        validate_agent_output("agent_4", empty_citations)

    extra_expl = _valid_agent4_payload()
    extra_expl["eligible_explanations"][0]["confidence"] = 0.99
    with pytest.raises(AgentContractViolationError):
        validate_agent_output("agent_4", extra_expl)

    blank_script = _valid_agent4_payload()
    blank_script["kfs_kannada_script"] = ""
    with pytest.raises(AgentContractViolationError):
        validate_agent_output("agent_4", blank_script)


def test_lyzr_agent_prompts_exist_non_empty_and_clean() -> None:
    expected_files = [
        "agent_1_orchestrator.md",
        "agent_2_intake_consent.md",
        "agent_3_document_recovery.md",
        "agent_4_scheme_advisory.md",
    ]
    for fname in expected_files:
        fpath = LYZR_AGENTS_DIR / fname
        assert fpath.is_file(), f"Missing Lyzr prompt file: {fpath}"
        content = fpath.read_text(encoding="utf-8")
        assert len(content) > 500
        assert not FORBIDDEN_PROMPT_PATTERN.search(content), (
            f"Forbidden string matched inside {fname}"
        )
