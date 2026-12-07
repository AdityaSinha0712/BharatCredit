"""Tests for Tool E Part 2: CMA Excel workbook, internal dossier JSON, DIC routing, and revocation."""

from datetime import datetime, timedelta
from io import BytesIO
from pathlib import Path

from fastapi.testclient import TestClient
from openpyxl import load_workbook
from pydantic import ValidationError
import pytest

from backend.main import app
from backend.routers.mock_dpi import DIC_CONTACTS, NON_SANCTION_DISCLAIMER
from backend.schemas.dossier import DossierCompileRequest
from backend.state_store import StateStore
from backend.tools.tool_a_consent import (
    IST,
    get_cognis_purger,
    get_state_store,
    make_default_cognis_purger,
)
from backend.tools.tool_d_bcri import BCRI_DISCLAIMER

ALLOWED_CHECKLIST_STATUSES = {
    "Verified-Mock",
    "OCR-Checked",
    "DIC-Routed",
    "Pending",
    "N/A",
}


@pytest.fixture()
def isolated_client(tmp_path: Path):
    store = StateStore(db_path=tmp_path / "dossier_test.db")
    app.dependency_overrides[get_state_store] = lambda: store
    app.dependency_overrides[get_cognis_purger] = lambda: make_default_cognis_purger(store)
    try:
        yield TestClient(app), store
    finally:
        app.dependency_overrides.clear()


def _grant_active_consent(client: TestClient, case_id: str, consent_id: str) -> None:
    expires = (datetime.now(IST) + timedelta(hours=1)).isoformat()
    response = client.post(
        "/api/v1/tools/a/consent/grant",
        json={
            "case_id": case_id,
            "owner_id": "OWNER-SAVITHA-01",
            "session_id": f"SESS-{case_id}",
            "consent_artefact_id": consent_id,
            "purpose_code": "103",
            "fetch_type": "ONETIME",
            "expires_at_ist": expires,
            "sahamati_flags": {
                "CC016_revocable": True,
                "CC017_data_life_separated": True,
                "CC032_no_wrapper_consent": True,
            },
        },
    )
    assert response.status_code == 200


def _flatten_sheet_values(worksheet) -> list:
    values = []
    for row in worksheet.iter_rows(values_only=True):
        for cell_value in row:
            if cell_value is not None:
                values.append(cell_value)
    return values


def _assert_numeric_present(values: list, expected: float, tol: float = 1e-4) -> None:
    numeric_values = [float(v) for v in values if isinstance(v, (int, float)) and not isinstance(v, bool)]
    assert any(abs(v - expected) <= tol for v in numeric_values), (
        f"Expected numeric value {expected} not found in sheet numbers {numeric_values[:25]}"
    )


def test_cma_xlsx_download_savitha_golden_values_and_three_sheets(
    isolated_client: tuple[TestClient, StateStore],
) -> None:
    client, _ = isolated_client
    case_id = "SAVITHA_CASE_01"
    _grant_active_consent(client, case_id=case_id, consent_id="CONSENT-SAV-XLSX-01")

    response = client.get(
        f"/api/v1/tools/e/download/cma/{case_id}.xlsx",
        params={"persona_id": "SAVITHA", "policy_as_of_date": "2026-11-15"},
    )
    assert response.status_code == 200
    assert (
        response.headers["content-type"]
        == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    assert f'filename="bharatcredit_cma_{case_id}.xlsx"' in response.headers["content-disposition"]
    assert response.content[:2] == b"PK"

    workbook = load_workbook(BytesIO(response.content), data_only=True)
    assert workbook.sheetnames == [
        "Cashflow_&_Core_DSCR",
        "Nayak_WC_&_BCRI",
        "Guarantee_&_Checklist",
    ]

    sheet1_vals = _flatten_sheet_values(workbook["Cashflow_&_Core_DSCR"])
    for expected in (1446800.0, 178800.0, 117859.38, 1.52):
        _assert_numeric_present(sheet1_vals, expected)
    sheet1_strs = [str(v) for v in sheet1_vals]
    assert any(NON_SANCTION_DISCLAIMER in s for s in sheet1_strs)

    sheet2_vals = _flatten_sheet_values(workbook["Nayak_WC_&_BCRI"])
    for expected in (1571224.8, 314244.96, 78561.24, 78.64, 53.26):
        _assert_numeric_present(sheet2_vals, expected)
    sheet2_strs = [str(v) for v in sheet2_vals]
    assert any(BCRI_DISCLAIMER in s for s in sheet2_strs)

    sheet3_vals = _flatten_sheet_values(workbook["Guarantee_&_Checklist"])
    sheet3_strs = [str(v) for v in sheet3_vals]
    assert "2026-11-15" in sheet3_strs
    assert any("CGTMSE_WOMEN_90" in s for s in sheet3_strs)
    assert any("CGFMU" in s for s in sheet3_strs)


def test_cma_xlsx_and_dossier_policy_date_toggle_cgfmu_rates(
    isolated_client: tuple[TestClient, StateStore],
) -> None:
    client, _ = isolated_client

    nov15 = client.post(
        "/api/v1/tools/e/dossier",
        json={
            "case_id": "SAVITHA_CASE_NOV15",
            "persona_id": "SAVITHA",
            "selected_guarantee": "CGFMU_POST_NOV2026",
            "policy_as_of_date": "2026-11-15",
        },
    )
    assert nov15.status_code == 200
    nov15_data = nov15.json()
    assert nov15_data["guarantee_election"]["effective_guarantee"] == "CGFMU_POST_NOV2026"
    assert nov15_data["guarantee_election"]["policy_as_of_date"] == "2026-11-15"

    xlsx_nov15 = client.get(
        "/api/v1/tools/e/download/cma/SAVITHA_CASE_NOV15.xlsx",
        params={
            "persona_id": "SAVITHA",
            "selected_guarantee": "CGFMU_POST_NOV2026",
            "policy_as_of_date": "2026-11-15",
        },
    )
    assert xlsx_nov15.status_code == 200
    wb15 = load_workbook(BytesIO(xlsx_nov15.content), data_only=True)
    vals15 = _flatten_sheet_values(wb15["Guarantee_&_Checklist"])
    _assert_numeric_present(vals15, 0.75)

    nov01 = client.post(
        "/api/v1/tools/e/dossier",
        json={
            "case_id": "SAVITHA_CASE_NOV01",
            "persona_id": "SAVITHA",
            "selected_guarantee": "CGFMU_POST_NOV2026",
            "policy_as_of_date": "2026-11-01",
        },
    )
    assert nov01.status_code == 200
    nov01_data = nov01.json()
    assert nov01_data["guarantee_election"]["effective_guarantee"] == "CGFMU_PRE_NOV2026"
    assert nov01_data["guarantee_election"]["policy_as_of_date"] == "2026-11-01"

    xlsx_nov01 = client.get(
        "/api/v1/tools/e/download/cma/SAVITHA_CASE_NOV01.xlsx",
        params={
            "persona_id": "SAVITHA",
            "selected_guarantee": "CGFMU_POST_NOV2026",
            "policy_as_of_date": "2026-11-01",
        },
    )
    assert xlsx_nov01.status_code == 200
    wb01 = load_workbook(BytesIO(xlsx_nov01.content), data_only=True)
    vals01 = _flatten_sheet_values(wb01["Guarantee_&_Checklist"])
    _assert_numeric_present(vals01, 1.0)


def test_dossier_compile_cards_checklist_and_two_downloads(
    isolated_client: tuple[TestClient, StateStore],
) -> None:
    client, _ = isolated_client
    response = client.post(
        "/api/v1/tools/e/dossier",
        json={"case_id": "SAVITHA_CARDS_01", "persona_id": "SAVITHA"},
    )
    assert response.status_code == 200
    body = response.json()

    assert body["case_id"] == "SAVITHA_CARDS_01"
    assert body["persona_id"] == "SAVITHA"
    assert body["provenance_badge"] == "ILLUSTRATIVE (SYNTHETIC)"
    assert body["non_sanction_disclaimer"] == NON_SANCTION_DISCLAIMER

    download_urls = body["download_urls"]
    assert set(download_urls.keys()) == {"kfs_pdf_url", "cma_xlsx_url"}
    assert download_urls["kfs_pdf_url"].startswith(
        "/api/v1/tools/e/download/kfs/SAVITHA_CARDS_01.pdf"
    )
    assert download_urls["cma_xlsx_url"].startswith(
        "/api/v1/tools/e/download/cma/SAVITHA_CARDS_01.xlsx"
    )

    assert body["tev_dpr_card"] is not None
    assert body["net_worth_card"] is not None
    assert body["udyam_dic_card"] is not None

    checklist = body["statutory_checklist"]
    assert len(checklist) == 15
    for item in checklist:
        assert item["status"] in ALLOWED_CHECKLIST_STATUSES


@pytest.mark.parametrize("district", ["Ramanagara", "Bengaluru Rural"])
def test_missing_udyam_routes_to_jurisdictional_dic_and_cgfmu_fallback(
    isolated_client: tuple[TestClient, StateStore],
    district: str,
) -> None:
    client, _ = isolated_client
    case_id = f"NO_UDYAM_{district.replace(' ', '_').upper()}"
    response = client.post(
        "/api/v1/tools/e/dossier",
        json={
            "case_id": case_id,
            "persona_id": "SAVITHA",
            "district": district,
            "missing_udyam": True,
            "selected_guarantee": "CGTMSE_WOMEN_90",
            "policy_as_of_date": "2026-11-15",
        },
    )
    assert response.status_code == 200
    body = response.json()

    expected_contact = DIC_CONTACTS[district]
    dic_card = body["udyam_dic_card"]
    serialized_dic = str(dic_card)
    assert expected_contact.address in serialized_dic
    assert expected_contact.email in serialized_dic
    assert expected_contact.phone in serialized_dic
    assert dic_card["nic_2008_code"] == "14105"
    assert "14105" in serialized_dic

    checklist = body["statutory_checklist"]
    assert len(checklist) == 15
    assert checklist[10]["status"] == "DIC-Routed"

    election = body["guarantee_election"]
    assert election["cgtmse_disabled_due_to_missing_udyam"] is True
    assert election["effective_guarantee"] == "CGFMU_POST_NOV2026"
    banner = election["zero_delay_fallback_banner"]
    assert banner is not None
    assert "NCGTC FAQ Q34" in banner

    xlsx_resp = client.get(
        f"/api/v1/tools/e/download/cma/{case_id}.xlsx",
        params={
            "persona_id": "SAVITHA",
            "district": district,
            "missing_udyam": "true",
            "selected_guarantee": "CGTMSE_WOMEN_90",
            "policy_as_of_date": "2026-11-15",
        },
    )
    assert xlsx_resp.status_code == 200
    wb = load_workbook(BytesIO(xlsx_resp.content), data_only=True)
    sheet3_strs = [str(v) for v in _flatten_sheet_values(wb["Guarantee_&_Checklist"])]
    assert any(expected_contact.email in s for s in sheet3_strs)
    assert any("14105" in s for s in sheet3_strs)


def test_tool_e_revocation_blocks_both_cma_download_and_dossier_compile(
    isolated_client: tuple[TestClient, StateStore],
) -> None:
    client, _ = isolated_client
    case_id = "SAVITHA_REVOKE_E"
    consent_id = "CONSENT-SAV-REV-E"
    _grant_active_consent(client, case_id=case_id, consent_id=consent_id)

    revoke_resp = client.post(
        "/api/v1/tools/a/consent/revoke-purge",
        json={
            "consent_artefact_id": consent_id,
            "case_id": case_id,
            "owner_id": "OWNER-SAVITHA-01",
            "session_id": f"SESS-{case_id}",
        },
    )
    assert revoke_resp.status_code == 200

    cma_resp = client.get(f"/api/v1/tools/e/download/cma/{case_id}.xlsx")
    assert cma_resp.status_code == 403
    assert cma_resp.json()["detail"]["error_code"] == "CONSENT_REVOKED"

    dossier_resp = client.post(
        "/api/v1/tools/e/dossier",
        json={"case_id": case_id, "persona_id": "SAVITHA"},
    )
    assert dossier_resp.status_code == 403
    assert dossier_resp.json()["detail"]["error_code"] == "CONSENT_REVOKED"


def test_tool_e_exposes_strictly_two_download_routes() -> None:
    tool_e_routes = [
        route for route in app.routes if getattr(route, "path", "").startswith("/api/v1/tools/e/")
    ]
    download_routes = sorted(
        route.path for route in tool_e_routes if "/download/" in route.path
    )
    assert download_routes == [
        "/api/v1/tools/e/download/cma/{case_id}.xlsx",
        "/api/v1/tools/e/download/kfs/{case_id}.pdf",
    ]


def test_dossier_request_forbids_extra_fields_and_rejects_bad_case_id(
    isolated_client: tuple[TestClient, StateStore],
) -> None:
    with pytest.raises(ValidationError):
        DossierCompileRequest(
            case_id="SAVITHA_EXTRA",
            unexpected_field="reject_me",
        )

    client, _ = isolated_client
    bad_post = client.post(
        "/api/v1/tools/e/dossier",
        json={"case_id": "../bad-id!"},
    )
    assert bad_post.status_code in (400, 422)

    bad_get = client.get("/api/v1/tools/e/download/cma/bad$id.xlsx")
    assert bad_get.status_code in (400, 422)
