"""Strict ReBIT Account Aggregator DEPOSIT v1.1.3 Pydantic v2 models."""

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class ReBITHolder(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1)
    dob: str = Field(..., min_length=1)
    mobile: str = Field(..., min_length=1)
    nominee: Literal["REGISTERED", "NOT_REGISTERED"]
    pan: str = Field(..., min_length=1)
    ckycCompliance: bool


class ReBITHolders(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["SINGLE", "JOINT"]
    Holder: list[ReBITHolder] = Field(..., min_length=1)


class ReBITProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    Holders: ReBITHolders


class ReBITSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    currentBalance: float
    currency: Literal["INR"]
    exchgeRate: str
    balanceDateTime: str
    type: Literal["SAVINGS", "CURRENT"]
    branch: str
    facility: str
    ifscCode: str
    micrCode: str
    openingDate: str
    currentODLimit: float = Field(..., ge=0.0)
    drawingLimit: float = Field(..., ge=0.0)
    status: Literal["ACTIVE", "INACTIVE"]


class ReBITTransaction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    txnId: str = Field(..., min_length=1)
    type: Literal["CREDIT", "DEBIT"]
    mode: Literal["UPI", "NEFT", "IMPS", "CASH", "OTHERS"]
    amount: float = Field(..., gt=0.0)
    currentBalance: float
    transactionTimestamp: str = Field(..., min_length=1)
    valueDate: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    narration: str = Field(..., min_length=1)
    reference: str = Field(..., min_length=1)


class ReBITTransactions(BaseModel):
    model_config = ConfigDict(extra="forbid")

    startDate: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    endDate: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    Transaction: list[ReBITTransaction] = Field(..., min_length=1)


class ReBITAccount(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["deposit"]
    maskedAccNumber: str = Field(..., min_length=4)
    linkedAccRef: str = Field(..., min_length=1)
    Profile: ReBITProfile
    Summary: ReBITSummary
    Transactions: ReBITTransactions


class ReBITDepositPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sandbox_badge: Literal["SANDBOX / SIMULATED REBIT DEPOSIT v1.1.3 Schema"]
    provenance_badge: Literal["ILLUSTRATIVE (SYNTHETIC)"]
    consent_artefact_id: str = Field(..., min_length=1)
    purpose_code: Literal["103"]
    fi_type: Literal["DEPOSIT"]
    schema_version: Literal["1.1.3"]
    schema_uri: Literal["http://api.rebit.org.in/FISchema/deposit"]
    Account: ReBITAccount
