"""Strict dual validation (Draft202012Validator + Pydantic v2) for Lyzr Agents 1-4."""

from typing import Any, Literal

from jsonschema import Draft202012Validator
from pydantic import BaseModel, ConfigDict, Field, StrictBool, ValidationError

from backend.tool_registry import resolve_agent1_invocations

AgentId = Literal["agent_1", "agent_2", "agent_3", "agent_4"]

AGENT_1_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": [
        "case_id",
        "next_state",
        "tool_invocations",
        "approval_gate_required",
        "cognis_update",
    ],
    "additionalProperties": False,
    "properties": {
        "case_id": {"type": "string", "minLength": 1},
        "next_state": {
            "type": "string",
            "enum": [
                "S1",
                "GATE_S1",
                "S2",
                "S2b",
                "S3",
                "S4",
                "S5",
                "S6",
                "S7",
                "GATE_S8",
                "S9",
                "S_NUDGE",
                "S_HALT",
            ],
        },
        "tool_invocations": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["tool_name"],
                "additionalProperties": False,
                "properties": {
                    "tool_name": {
                        "type": "string",
                        "enum": [
                            "tool_a",
                            "tool_b",
                            "tool_c",
                            "tool_d",
                            "tool_e",
                            "mock_aa",
                            "mock_uli_dic",
                            "mock_cbs",
                        ],
                    }
                },
            },
        },
        "approval_gate_required": {
            "type": ["string", "null"],
            "enum": ["GATE_S1_CONSENT", "GATE_S8_KFS_OTP", None],
        },
        "cognis_update": {
            "type": ["object", "null"],
            "additionalProperties": False,
            "properties": {
                "case_stage": {"type": "string"},
                "informal_debt_detected": {"type": "boolean"},
                "target_loan_inr": {"type": ["number", "null"]},
                "pending_milestones": {
                    "type": "array",
                    "items": {"type": "string"},
                },
            },
        },
    },
}

AGENT_2_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": [
        "kannada_response",
        "english_summary",
        "captured_slots",
        "informal_debt_detected",
        "consent_ready",
    ],
    "additionalProperties": False,
    "properties": {
        "kannada_response": {"type": "string", "minLength": 1},
        "english_summary": {"type": "string", "minLength": 1},
        "captured_slots": {
            "type": "object",
            "required": [
                "business_type",
                "district",
                "loan_amount_inr",
                "monthly_household_draw_inr",
            ],
            "additionalProperties": False,
            "properties": {
                "business_type": {"type": ["string", "null"]},
                "district": {
                    "type": ["string", "null"],
                    "enum": ["Bengaluru Rural", "Ramanagara", None],
                },
                "loan_amount_inr": {"type": ["number", "null"]},
                "monthly_household_draw_inr": {"type": ["number", "null"]},
                "informal_principal_inr": {"type": ["number", "null"]},
                "informal_monthly_interest_inr": {"type": ["number", "null"]},
            },
        },
        "informal_debt_detected": {"type": "boolean"},
        "consent_ready": {"type": "boolean"},
    },
}

AGENT_3_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": [
        "ocr_confidence",
        "extracted_gstin",
        "extracted_cash_total_inr",
        "recommended_defect_codes",
        "kannada_retake_instruction",
    ],
    "additionalProperties": False,
    "properties": {
        "ocr_confidence": {"type": "number", "minimum": 0.0, "maximum": 1.0},
        "extracted_gstin": {"type": ["string", "null"]},
        "extracted_cash_total_inr": {"type": ["number", "null"], "minimum": 0.0},
        "recommended_defect_codes": {
            "type": "array",
            "items": {
                "type": "string",
                "enum": [
                    "LOW_OCR_CONFIDENCE",
                    "CROPPED_DATE_COLUMN",
                    "SUSPECT_GSTIN_FORMAT",
                    "OCR_TIMEOUT",
                ],
            },
        },
        "kannada_retake_instruction": {"type": ["string", "null"]},
    },
}

AGENT_4_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": [
        "eligible_explanations",
        "disqualified_explanations",
        "claimed_citations",
        "kfs_kannada_script",
    ],
    "additionalProperties": False,
    "properties": {
        "eligible_explanations": {
            "type": "array",
            "items": {
                "type": "object",
                "required": [
                    "scheme_id",
                    "plain_kannada",
                    "plain_english",
                    "circular_id",
                ],
                "additionalProperties": False,
                "properties": {
                    "scheme_id": {"type": "string"},
                    "plain_kannada": {"type": "string"},
                    "plain_english": {"type": "string"},
                    "circular_id": {"type": "string"},
                },
            },
        },
        "disqualified_explanations": {
            "type": "array",
            "items": {
                "type": "object",
                "required": [
                    "scheme_id",
                    "reason_kannada",
                    "reason_english",
                    "circular_id",
                ],
                "additionalProperties": False,
                "properties": {
                    "scheme_id": {"type": "string"},
                    "reason_kannada": {"type": "string"},
                    "reason_english": {"type": "string"},
                    "circular_id": {"type": "string"},
                },
            },
        },
        "claimed_citations": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "required": ["circular_id", "clause_ref", "verbatim_excerpt"],
                "additionalProperties": False,
                "properties": {
                    "circular_id": {"type": "string"},
                    "clause_ref": {"type": "string"},
                    "verbatim_excerpt": {"type": "string"},
                },
            },
        },
        "kfs_kannada_script": {"type": "string", "minLength": 1},
    },
}

AGENT_1_VALIDATOR = Draft202012Validator(AGENT_1_SCHEMA)
AGENT_2_VALIDATOR = Draft202012Validator(AGENT_2_SCHEMA)
AGENT_3_VALIDATOR = Draft202012Validator(AGENT_3_SCHEMA)
AGENT_4_VALIDATOR = Draft202012Validator(AGENT_4_SCHEMA)

AGENT_VALIDATORS: dict[str, Draft202012Validator] = {
    "agent_1": AGENT_1_VALIDATOR,
    "agent_2": AGENT_2_VALIDATOR,
    "agent_3": AGENT_3_VALIDATOR,
    "agent_4": AGENT_4_VALIDATOR,
}


class ToolInvocationItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tool_name: Literal[
        "tool_a",
        "tool_b",
        "tool_c",
        "tool_d",
        "tool_e",
        "mock_aa",
        "mock_uli_dic",
        "mock_cbs",
    ]


class CognisUpdatePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_stage: str | None = None
    informal_debt_detected: StrictBool | None = None
    target_loan_inr: float | None = None
    pending_milestones: list[str] | None = None


class Agent1Output(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(..., min_length=1)
    next_state: Literal[
        "S1",
        "GATE_S1",
        "S2",
        "S2b",
        "S3",
        "S4",
        "S5",
        "S6",
        "S7",
        "GATE_S8",
        "S9",
        "S_NUDGE",
        "S_HALT",
    ]
    tool_invocations: list[ToolInvocationItem]
    approval_gate_required: Literal[
        "GATE_S1_CONSENT", "GATE_S8_KFS_OTP"
    ] | None
    cognis_update: CognisUpdatePayload | None


class CapturedSlotsPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    business_type: str | None
    district: Literal["Bengaluru Rural", "Ramanagara"] | None
    loan_amount_inr: float | None
    monthly_household_draw_inr: float | None
    informal_principal_inr: float | None = None
    informal_monthly_interest_inr: float | None = None


class Agent2Output(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kannada_response: str = Field(..., min_length=1)
    english_summary: str = Field(..., min_length=1)
    captured_slots: CapturedSlotsPayload
    informal_debt_detected: StrictBool
    consent_ready: StrictBool


class Agent3Output(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ocr_confidence: float = Field(..., ge=0.0, le=1.0)
    extracted_gstin: str | None
    extracted_cash_total_inr: float | None = Field(default=None, ge=0.0)
    recommended_defect_codes: list[
        Literal[
            "LOW_OCR_CONFIDENCE",
            "CROPPED_DATE_COLUMN",
            "SUSPECT_GSTIN_FORMAT",
            "OCR_TIMEOUT",
        ]
    ]
    kannada_retake_instruction: str | None


class Agent4EligibleExplanation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scheme_id: str
    plain_kannada: str
    plain_english: str
    circular_id: str


class Agent4DisqualifiedExplanation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scheme_id: str
    reason_kannada: str
    reason_english: str
    circular_id: str


class Agent4ClaimedCitation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    circular_id: str
    clause_ref: str
    verbatim_excerpt: str


class Agent4Output(BaseModel):
    model_config = ConfigDict(extra="forbid")

    eligible_explanations: list[Agent4EligibleExplanation]
    disqualified_explanations: list[Agent4DisqualifiedExplanation]
    claimed_citations: list[Agent4ClaimedCitation] = Field(..., min_length=1)
    kfs_kannada_script: str = Field(..., min_length=1)


AGENT_PYDANTIC_MODELS: dict[str, type[BaseModel]] = {
    "agent_1": Agent1Output,
    "agent_2": Agent2Output,
    "agent_3": Agent3Output,
    "agent_4": Agent4Output,
}


class AgentContractViolationError(ValueError):
    def __init__(self, agent_id: str, errors: list[str]) -> None:
        self.agent_id = agent_id
        self.errors = errors
        super().__init__(
            f"{agent_id} contract violation: " + "; ".join(errors)
        )


def validate_agent_output(
    agent_id: AgentId,
    raw_payload: dict[str, Any],
) -> Agent1Output | Agent2Output | Agent3Output | Agent4Output:
    validator = AGENT_VALIDATORS.get(agent_id)
    model_cls = AGENT_PYDANTIC_MODELS.get(agent_id)
    if validator is None or model_cls is None:
        raise AgentContractViolationError(
            str(agent_id), [f"Unknown agent_id: {agent_id!r}"]
        )

    schema_errors = sorted(
        validator.iter_errors(raw_payload),
        key=lambda err: (list(err.path), err.message),
    )
    if schema_errors:
        formatted = [
            f"{'.'.join(str(part) for part in err.path) or '<root>'}: {err.message}"
            for err in schema_errors
        ]
        raise AgentContractViolationError(agent_id, formatted)

    try:
        typed_model = model_cls.model_validate(raw_payload)
    except ValidationError as exc:
        raise AgentContractViolationError(agent_id, [str(exc)]) from exc

    if agent_id == "agent_1":
        try:
            resolve_agent1_invocations(raw_payload["tool_invocations"])
        except ValueError as exc:
            raise AgentContractViolationError(agent_id, [str(exc)]) from exc

    return typed_model
