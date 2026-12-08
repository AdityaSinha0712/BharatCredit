"""Consent-guarded Scenario 4 Cognis milestone persistence and +7d follow-up nudge router."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from backend.schemas.agent_contracts import CognisUpdatePayload
from backend.schemas.bcri import CounterfactualOutput
from backend.services.cognis_client import COGNIS_NAMESPACE, CognisClient
from backend.state_store import StateStore
from backend.tools.tool_a_consent import get_state_store
from backend.tools.tool_d_bcri import counterfactuals_endpoint

RECOURSE_DISCLAIMER = (
    "Reaching Tier 2 (~60.7 at 3 months) or Tier 1 (~69.7 at 6 months) qualifies "
    "the dossier for lender re-application if sustained; final sanction and "
    "credit-bureau adjudication remain strictly the lending institution's "
    "independent decision."
)

router = APIRouter(prefix="/api/v1/cognis", tags=["cognis"])


class CognisMilestoneSaveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(..., min_length=1)
    owner_id: str = Field(..., min_length=1)
    consent_artefact_id: str = Field(..., min_length=1)
    session_id: str | None = None
    case_stage: str = Field(default="S6_COACHING", min_length=1)
    informal_debt_detected: bool = False
    target_loan_inr: float | None = 240000.0
    pending_milestones: list[str] = Field(..., min_length=1)


class CognisMilestoneSaveResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    namespace: Literal["bharatcredit_case_financials"]
    case_id: str
    owner_id: str
    saved_facts: CognisUpdatePayload
    updated_at_ist: str


class CognisNudgeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(..., min_length=1)
    owner_id: str = Field(..., min_length=1)
    session_id: str | None = None
    persona_id: Literal["REKHA"] = "REKHA"
    simulated_days_elapsed: int = Field(default=7, ge=1, le=30)


class CognisNudgeResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str
    owner_id: str
    namespace: Literal["bharatcredit_case_financials"]
    simulated_days_elapsed: int
    case_stage: str
    target_loan_inr: float | None
    pending_milestones: list[str]
    kannada_nudge_message: str
    english_nudge_summary: str
    counterfactual_progression: CounterfactualOutput
    recourse_disclaimer: str
    provenance_badge: Literal["ILLUSTRATIVE (SYNTHETIC)"]


@router.post("/milestones/save", response_model=CognisMilestoneSaveResponse)
async def save_cognis_milestones_endpoint(
    payload: CognisMilestoneSaveRequest,
    store: StateStore = Depends(get_state_store),
) -> CognisMilestoneSaveResponse:
    client = CognisClient(store=store)
    record = await client.write_financial_facts(
        owner_id=payload.owner_id,
        case_id=payload.case_id,
        consent_artefact_id=payload.consent_artefact_id,
        session_id=payload.session_id,
        update={
            "case_stage": payload.case_stage,
            "informal_debt_detected": payload.informal_debt_detected,
            "target_loan_inr": payload.target_loan_inr,
            "pending_milestones": payload.pending_milestones,
        },
    )
    saved_facts = CognisUpdatePayload.model_validate(record["facts"])
    return CognisMilestoneSaveResponse(
        namespace=COGNIS_NAMESPACE,
        case_id=record["case_id"],
        owner_id=record["owner_id"],
        saved_facts=saved_facts,
        updated_at_ist=record["updated_at_ist"],
    )


@router.post("/nudge-7d", response_model=CognisNudgeResponse)
async def cognis_nudge_7d_endpoint(
    payload: CognisNudgeRequest,
    store: StateStore = Depends(get_state_store),
) -> CognisNudgeResponse:
    client = CognisClient(store=store)
    record = await client.read_financial_facts(
        owner_id=payload.owner_id,
        case_id=payload.case_id,
        session_id=payload.session_id,
    )
    if record is None:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "COGNIS_MILESTONES_NOT_FOUND",
                "message": (
                    "No persisted Cognis coaching milestones found for this case. "
                    "Approve Gate S1 consent and save milestones before triggering a +7d follow-up."
                ),
            },
        )

    facts = CognisUpdatePayload.model_validate(record["facts"])
    milestones = facts.pending_milestones or []
    target_loan_inr = facts.target_loan_inr
    case_stage = facts.case_stage or "S6_COACHING"

    progression = counterfactuals_endpoint(
        case_id=payload.case_id,
        persona_id=payload.persona_id,
        store=store,
    )
    t0, t3, t6 = progression.milestones[0], progression.milestones[1], progression.milestones[2]

    target_loan_label = (
        f"₹{target_loan_inr:,.0f}" if target_loan_inr is not None else "₹2,40,000"
    )
    joined_milestones = "; ".join(milestones)

    kannada_nudge = (
        f"ನಮಸ್ಕಾರ ರೇಖಾ ಅವರೇ (+{payload.simulated_days_elapsed} ದಿನಗಳ Cognis ಅನುಸರಣೆ): "
        f"ನಿಮ್ಮ ₹1,800 ಚಿನ್ನದ ಸಾಲದ ಬಾಕಿ ಪಾವತಿ (RBI/2024-25/60 ಪ್ರಕಾರ 12–27 ದಿನಗಳಲ್ಲಿ CIC ನವೀಕರಣ), "
        f"{target_loan_label} ಗೆ ಸಾಲದ ಮೊತ್ತ ಹೊಂದಾಣಿಕೆ, ಮತ್ತು ಪ್ರತಿ ತಿಂಗಳು +₹18,000 ಯುಪಿಐ ಕ್ಯೂಆರ್ ಬಳಕೆ ಪ್ರಗತಿ ಹೇಗಿದೆ? "
        f"ಈ ಹಂತಗಳನ್ನು ಪಾಲಿಸಿದರೆ ನಿಮ್ಮ BCRI {t0.bcri:.2f} ರಿಂದ 3 ತಿಂಗಳಲ್ಲಿ {t3.bcri:.2f} (Core DSCR {t3.core_dscr:.2f}x) "
        f"ಮತ್ತು 6 ತಿಂಗಳಲ್ಲಿ {t6.bcri:.2f} ಗೆ ಏರಿಕೆಯಾಗಬಹುದು."
    )

    english_summary = (
        f"Day +{payload.simulated_days_elapsed} Cognis follow-up for {payload.case_id} "
        f"(stage {case_stage}, target loan {target_loan_label}): "
        f"Retrieved {len(milestones)} persisted milestones [{joined_milestones}]. "
        f"Computed Tool D trajectory: T0 {t0.bcri:.2f} (Core DSCR {t0.core_dscr:.2f}x) -> "
        f"T+3M {t3.bcri:.2f} ({t3.core_dscr:.2f}x) -> T+6M {t6.bcri:.2f} ({t6.core_dscr:.2f}x)."
    )

    return CognisNudgeResponse(
        case_id=payload.case_id,
        owner_id=payload.owner_id,
        namespace=COGNIS_NAMESPACE,
        simulated_days_elapsed=payload.simulated_days_elapsed,
        case_stage=case_stage,
        target_loan_inr=target_loan_inr,
        pending_milestones=milestones,
        kannada_nudge_message=kannada_nudge,
        english_nudge_summary=english_summary,
        counterfactual_progression=progression,
        recourse_disclaimer=RECOURSE_DISCLAIMER,
        provenance_badge="ILLUSTRATIVE (SYNTHETIC)",
    )
