"""Strict demographic-blind Pydantic v2 schemas for Tool D BCRI Scorecard."""

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class BCRIFeatures(BaseModel):
    model_config = ConfigDict(extra="forbid")

    x1_seasonality_adj_cv: float = Field(..., ge=0.0)
    x2_active_days_ratio: float = Field(..., ge=0.0, le=1.0)
    x3_net_operating_margin: float
    x4_median_amb_emi_ratio: float = Field(..., ge=0.0)
    x5_inward_bounces_12m: int = Field(..., ge=0)
    x6_business_personal_sep: float = Field(..., ge=0.0, le=1.0)
    x7_upi_entropy: float = Field(..., ge=0.0, le=1.0)
    x8_repeat_customer_ratio: float = Field(..., ge=0.0, le=1.0)
    x9_ledger_alignment_lambda: float = Field(..., ge=0.0, le=1.0)
    x10_utility_regularity: float = Field(..., ge=0.0, le=1.0)
    x11_core_dscr_raw: float = Field(..., ge=0.0)
    x12_bureau_or_ntc_subscore: float = Field(..., ge=0.0, le=1.0)


class BCRIInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(..., min_length=1)
    features: BCRIFeatures


class BCRIFeatureAttribution(BaseModel):
    model_config = ConfigDict(extra="forbid")

    feature_key: str
    description: str
    weight: int
    raw_value: float
    points: float
    median_points: float
    delta_vs_median: float


class BCRIOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str
    provenance_badge: Literal["ILLUSTRATIVE (SYNTHETIC)"]
    bcri: float
    population_median: float
    delta_vs_median: float
    core_dscr_raw: float
    core_dscr: float
    tier: Literal["TIER_1_BANK_READY", "TIER_2_MANUAL_REVIEW", "TIER_3_COACHING"]
    feature_breakdown: list[BCRIFeatureAttribution] = Field(
        ..., min_length=12, max_length=12
    )
    disclaimer: str


class CounterfactualMilestone(BaseModel):
    model_config = ConfigDict(extra="forbid")

    milestone: Literal["T0", "T+3M", "T+6M"]
    loan_amount_inr: float
    emi: float
    core_cfads: float
    core_dscr_raw: float
    core_dscr: float
    dscr_pass: bool
    bcri: float
    delta_vs_t0: float
    tier: Literal["TIER_1_BANK_READY", "TIER_2_MANUAL_REVIEW", "TIER_3_COACHING"]
    bcri_output: BCRIOutput
    actions: list[str]


class CounterfactualOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str
    provenance_badge: Literal["ILLUSTRATIVE (SYNTHETIC)"]
    milestones: list[CounterfactualMilestone] = Field(..., min_length=1)
    pending_milestones: list[str]
    disclaimer: str
