"""Unit and API tests for Tool E Part 1 Kannada KFS PDF generator."""

from datetime import datetime, timedelta
import io
from pathlib import Path
from fastapi.testclient import TestClient
from pydantic import ValidationError
from pypdf import PdfReader
import pytest

from backend.main import app
from backend.schemas.dossier import KfsRenderRequest
from backend.state_store import StateStore
from backend.tools.tool_a_consent import (
    IST,
    get_cognis_purger,
    get_state_store,
    make_default_cognis_purger,
)
from backend.tools.tool_e_dossier import build_default_kfs_request

TEST_CASE_SAVITHA = "SAVITHA_CASE_01"
TEST_CASE_REKHA = "REKHA_CASE_01"


@pytest.fixture()
def kfs_client(tmp_path: Path):
    store = StateStore(db_path=tmp_path / "kfs_test.db")
    app.dependency_overrides[get_state_store] = lambda: store
    app.dependency_overrides[get_cognis_purger] = lambda: make_default_cognis_purger(store)
    try:
        yield TestClient(app), store
    finally:
        app.dependency_overrides.clear()


def _extract_pdf_fonts_and_text(pdf_bytes: bytes) -> tuple[int, list[str], str]:
    reader = PdfReader(io.BytesIO(pdf_bytes))
    font_names: list[str] = []
    text_chunks: list[str] = []
    for page in reader.pages:
        resources = page.get("/Resources") or {}
        fonts = resources.get("/Font") or {}
        for font_ref in fonts.values():
            base_font = str(font_ref.get_object().get("/BaseFont", ""))
            font_names.append(base_font)
        text_chunks.append(page.extract_text() or "")
    return len(reader.pages), font_names, "\n".join(text_chunks)


def test_savitha_kfs_pdf_download_fonts_and_statutory_disclosures(
    kfs_client: tuple[TestClient, StateStore],
) -> None:
    client, _ = kfs_client
    resp = client.get(f"/api/v1/tools/e/download/kfs/{TEST_CASE_SAVITHA}.pdf")
    assert resp.status_code == 200
    assert "application/pdf" in resp.headers["content-type"]
    assert f'filename="bharatcredit_kfs_{TEST_CASE_SAVITHA}.pdf"' in resp.headers[
        "content-disposition"
    ]

    pdf_bytes = resp.content
    assert pdf_bytes[:5] == b"%PDF-"
    assert len(pdf_bytes) > 15 * 1024

    page_count, font_names, extracted_text = _extract_pdf_fonts_and_text(pdf_bytes)
    assert page_count >= 1
    kannada_fonts = [name for name in font_names if "NotoSansKannada" in name]
    assert any("Bold" not in name for name in kannada_fonts)
    assert any("Bold" in name for name in kannada_fonts)

    for expected_token in (
        "ILLUSTRATIVE PROTOTYPE KFS",
        "RBI/2025-26/206",
        "RBI/2025-26/36",
        "₹3,00,000",
        "11.0%",
        "₹9,822",
    ):
        assert expected_token in extracted_text


def test_rekha_kfs_pdf_download_renders_computed_coaching_values(
    kfs_client: tuple[TestClient, StateStore],
) -> None:
    client, _ = kfs_client
    resp = client.get(
        f"/api/v1/tools/e/download/kfs/{TEST_CASE_REKHA}.pdf?persona_id=REKHA"
    )
    assert resp.status_code == 200
    assert resp.content[:5] == b"%PDF-"
    assert len(resp.content) > 15 * 1024

    _, _, extracted_text = _extract_pdf_fonts_and_text(resp.content)
    assert "ILLUSTRATIVE PROTOTYPE KFS" in extracted_text
    assert "₹3,00,000" in extracted_text
    assert "₹2,40,000" in extracted_text
    assert "1.32x" in extracted_text


def test_kfs_download_fails_closed_with_403_after_consent_revocation(
    kfs_client: tuple[TestClient, StateStore],
) -> None:
    client, _ = kfs_client
    exp = (datetime.now(IST) + timedelta(hours=1)).isoformat()
    grant_resp = client.post(
        "/api/v1/tools/a/consent/grant",
        json={
            "case_id": TEST_CASE_SAVITHA,
            "owner_id": "OWNER_SAVITHA_SYNTHETIC",
            "session_id": "SESS_KFS_REV",
            "consent_artefact_id": "CONSENT-KFS-REV-103",
            "purpose_code": "103",
            "fetch_type": "ONETIME",
            "expires_at_ist": exp,
            "sahamati_flags": {
                "CC016_revocable": True,
                "CC017_data_life_separated": True,
                "CC032_no_wrapper_consent": True,
            },
        },
    )
    assert grant_resp.status_code == 200

    rev_resp = client.post(
        "/api/v1/tools/a/consent/revoke-purge",
        json={
            "consent_artefact_id": "CONSENT-KFS-REV-103",
            "case_id": TEST_CASE_SAVITHA,
            "owner_id": "OWNER_SAVITHA_SYNTHETIC",
        },
    )
    assert rev_resp.status_code == 200

    blocked = client.get(f"/api/v1/tools/e/download/kfs/{TEST_CASE_SAVITHA}.pdf")
    assert blocked.status_code == 403
    assert blocked.json()["detail"]["error_code"] == "CONSENT_REVOKED"


@pytest.mark.parametrize("bad_case_id", ["bad;id", "bad id", "a" * 65])
def test_kfs_download_rejects_malformed_case_id(
    kfs_client: tuple[TestClient, StateStore], bad_case_id: str
) -> None:
    client, _ = kfs_client
    resp = client.get(f"/api/v1/tools/e/download/kfs/{bad_case_id}.pdf")
    assert resp.status_code in (400, 422)


def test_kfs_schema_forbids_extra_fields() -> None:
    valid_dict = build_default_kfs_request("SAVITHA_CASE_01", "SAVITHA").model_dump()
    valid_dict["unexpected_extra"] = "forbidden"
    with pytest.raises(ValidationError):
        KfsRenderRequest.model_validate(valid_dict)
