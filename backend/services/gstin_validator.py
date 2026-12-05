"""Deterministic 15-character Indian GSTIN Mod-36 validator and document PASS/FAIL gate."""

import re
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

GSTIN_ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
GSTIN_REGEX = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$")
GSTIN_PREFIX14_REGEX = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z$")
VALID_INDIAN_STATE_CODES = frozenset({f"{code:02d}" for code in range(1, 39)} | {"97"})

CROPPED_KANNADA_RETAKE_GUIDANCE = (
    "ದಾಖಲೆ ಪರಿಶೀಲನೆ ವಿಫಲವಾಗಿದೆ: ನಾಪ್ ಪುಸ್ತಕದ ದಿನಾಂಕ ಕಾಲಮ್ ಕಟ್ ಆಗಿದೆ ಮತ್ತು "
    "ಹೊಲಿಗೆ ಯಂತ್ರದ ಕೊಟೇಶನ್‌ನಲ್ಲಿ ಪೂರೈಕೆದಾರರ GSTIN 15 ಅಕ್ಷರಗಳ ಬದಲಿಗೆ 14 ಅಕ್ಷರಗಳಿವೆ. "
    "ದಯವಿಟ್ಟು ದಿನಾಂಕ ಕಾಲಮ್ ಸ್ಪಷ್ಟವಾಗಿರುವ ಫೋಟೋ ಮತ್ತು ಸರಿಯಾದ 15-ಅಕ್ಷರಗಳ GSTIN ಇರುವ ಕೊಟೇಶನ್ ಮರು-ಅಪ್‌ಲೋಡ್ ಮಾಡಿ."
)

DEFAULT_KANNADA_RETAKE_GUIDANCE = (
    "ದಾಖಲೆ ಪರಿಶೀಲನೆಯಲ್ಲಿ ದೋಷ ಕಂಡುಬಂದಿದೆ. ದಯವಿಟ್ಟು ಸ್ಪಷ್ಟವಾದ ನಾಪ್ ಪುಸ್ತಕದ ಫೋಟೋ "
    "ಮತ್ತು ಮಾನ್ಯವಾದ 15-ಅಕ್ಷರಗಳ GSTIN ಇರುವ ಕೊಟೇಶನ್ ಅನ್ನು ಮರು-ಅಪ್‌ಲೋಡ್ ಮಾಡಿ."
)


class GSTINValidationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    gstin: str
    is_valid: bool
    state_code: str | None = None
    expected_check_digit: str | None = None
    error_code: (
        Literal[
            "MISSING_GSTIN",
            "INVALID_GSTIN_LENGTH",
            "INVALID_GSTIN_STATE_CODE",
            "INVALID_GSTIN_FORMAT",
            "INVALID_GSTIN_CHECKSUM",
        ]
        | None
    ) = None


class DocumentAuditInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(..., min_length=1)
    fixture_id: (
        Literal["CROPPED_LEDGER_14_DIGIT_GSTIN", "CLEAN_RETAKE_SAVITHA"] | None
    ) = None
    ocr_confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    extracted_gstin: str | None = None
    extracted_cash_total_inr: float | None = Field(default=None, ge=0.0)
    reference_cash_or_upi_inr: float = Field(default=488000.0, gt=0.0)
    cropped_date_column: bool = False
    agent3_recommended_defect_codes: list[str] = Field(default_factory=list)
    agent3_kannada_retake_instruction: str | None = None


class DocumentAuditVerdict(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str
    status: Literal["PASS", "FAIL"]
    ocr_confidence: float
    gstin_validation: GSTINValidationResult
    extracted_cash_total_inr: float | None
    reference_cash_or_upi_inr: float
    upi_variance_pct: float | None
    defect_codes: list[str]
    kannada_retake_instruction: str | None


def compute_gstin_check_digit(prefix14: str) -> str:
    cleaned = prefix14.strip()
    if len(cleaned) != 14 or not GSTIN_PREFIX14_REGEX.fullmatch(cleaned):
        raise ValueError(f"Invalid 14-character GSTIN prefix: {prefix14!r}")
    if cleaned[:2] not in VALID_INDIAN_STATE_CODES:
        raise ValueError(f"Invalid GSTIN state code: {cleaned[:2]!r}")

    weighted_sum = 0
    for idx, ch in enumerate(cleaned):
        factor = 1 if (idx % 2 == 0) else 2
        product = GSTIN_ALPHABET.index(ch) * factor
        weighted_sum += (product // 36) + (product % 36)

    remainder = (36 - (weighted_sum % 36)) % 36
    return GSTIN_ALPHABET[remainder]


SYNTHETIC_SAVITHA_VENDOR_GSTIN_PREFIX = "29MOCKS0001Z1Z"
SYNTHETIC_SAVITHA_VENDOR_GSTIN = (
    SYNTHETIC_SAVITHA_VENDOR_GSTIN_PREFIX
    + compute_gstin_check_digit(SYNTHETIC_SAVITHA_VENDOR_GSTIN_PREFIX)
)


def validate_gstin(gstin: str | None) -> GSTINValidationResult:
    if gstin is None or not gstin.strip():
        return GSTINValidationResult(
            gstin="" if gstin is None else gstin,
            is_valid=False,
            error_code="MISSING_GSTIN",
        )

    cleaned = gstin.strip()
    if len(cleaned) != 15:
        return GSTINValidationResult(
            gstin=cleaned,
            is_valid=False,
            error_code="INVALID_GSTIN_LENGTH",
        )

    state_code = cleaned[:2]
    if state_code not in VALID_INDIAN_STATE_CODES:
        return GSTINValidationResult(
            gstin=cleaned,
            is_valid=False,
            state_code=state_code,
            error_code="INVALID_GSTIN_STATE_CODE",
        )

    if not GSTIN_REGEX.fullmatch(cleaned):
        return GSTINValidationResult(
            gstin=cleaned,
            is_valid=False,
            state_code=state_code,
            error_code="INVALID_GSTIN_FORMAT",
        )

    expected_digit = compute_gstin_check_digit(cleaned[:14])
    if cleaned[14] != expected_digit:
        return GSTINValidationResult(
            gstin=cleaned,
            is_valid=False,
            state_code=state_code,
            expected_check_digit=expected_digit,
            error_code="INVALID_GSTIN_CHECKSUM",
        )

    return GSTINValidationResult(
        gstin=cleaned,
        is_valid=True,
        state_code=state_code,
        expected_check_digit=expected_digit,
        error_code=None,
    )


def audit_document_evidence(payload: DocumentAuditInput) -> DocumentAuditVerdict:
    if payload.fixture_id == "CROPPED_LEDGER_14_DIGIT_GSTIN":
        ocr_conf = 0.61
        gstin_str = SYNTHETIC_SAVITHA_VENDOR_GSTIN_PREFIX
        cash_total = 488000.0
        ref_amount = payload.reference_cash_or_upi_inr
        cropped = True
        retake_override = CROPPED_KANNADA_RETAKE_GUIDANCE
    elif payload.fixture_id == "CLEAN_RETAKE_SAVITHA":
        ocr_conf = 0.94
        gstin_str = SYNTHETIC_SAVITHA_VENDOR_GSTIN
        cash_total = 488000.0
        ref_amount = 488000.0
        cropped = False
        retake_override = None
    else:
        ocr_conf = payload.ocr_confidence if payload.ocr_confidence is not None else 0.0
        gstin_str = payload.extracted_gstin
        cash_total = payload.extracted_cash_total_inr
        ref_amount = payload.reference_cash_or_upi_inr
        cropped = (
            payload.cropped_date_column
            or "CROPPED_DATE_COLUMN" in payload.agent3_recommended_defect_codes
        )
        retake_override = payload.agent3_kannada_retake_instruction

    defect_codes: list[str] = []
    if ocr_conf < 0.75:
        defect_codes.append("LOW_OCR_CONFIDENCE")

    if cropped:
        defect_codes.append("CROPPED_DATE_COLUMN")

    gstin_res = validate_gstin(gstin_str)
    if not gstin_res.is_valid and gstin_res.error_code is not None:
        defect_codes.append(gstin_res.error_code)

    upi_variance_pct: float | None = None
    if cash_total is None:
        defect_codes.append("MISSING_EXTRACTED_CASH_TOTAL")
    else:
        variance_ratio = abs(cash_total - ref_amount) / ref_amount
        upi_variance_pct = round(variance_ratio * 100.0, 2)
        if variance_ratio > 0.15:
            defect_codes.append("UPI_VARIANCE_EXCEEDS_15_PCT")

    status: Literal["PASS", "FAIL"] = "PASS" if len(defect_codes) == 0 else "FAIL"
    kannada_instruction = (
        None
        if status == "PASS"
        else (retake_override or DEFAULT_KANNADA_RETAKE_GUIDANCE)
    )

    return DocumentAuditVerdict(
        case_id=payload.case_id,
        status=status,
        ocr_confidence=ocr_conf,
        gstin_validation=gstin_res,
        extracted_cash_total_inr=cash_total,
        reference_cash_or_upi_inr=ref_amount,
        upi_variance_pct=upi_variance_pct,
        defect_codes=defect_codes,
        kannada_retake_instruction=kannada_instruction,
    )
