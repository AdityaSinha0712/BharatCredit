"""Integration and unit tests for VoiceAdapter, voice router, Tools C/D endpoints, and main.py."""

from datetime import datetime, timedelta
import json
from pathlib import Path

from fastapi.testclient import TestClient
import httpx
import pytest

from backend.config import Settings
from backend.main import app
from backend.routers.voice import get_voice_adapter
from backend.services.voice_adapter import BhashiniVoiceAdapter
from backend.state_store import StateStore
from backend.tools.tool_a_consent import (
    IST,
    get_cognis_purger,
    get_state_store,
    make_default_cognis_purger,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURES_DIR = REPO_ROOT / "data" / "fixtures"


@pytest.fixture()
def isolated_client(tmp_path: Path):
    store = StateStore(db_path=tmp_path / "app_test.db")
    app.dependency_overrides[get_state_store] = lambda: store
    app.dependency_overrides[get_cognis_purger] = lambda: make_default_cognis_purger(store)
    try:
        yield TestClient(app), store
    finally:
        app.dependency_overrides.clear()


def test_health_static_frontend_and_openapi_routes(
    isolated_client: tuple[TestClient, StateStore],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, _ = isolated_client

    health_ok = client.get("/health")
    assert health_ok.status_code == 200
    assert health_ok.json() == {
        "status": "ok",
        "sqlite_status": "ready",
        "version": "1.3.0",
    }

    root_resp = client.get("/")
    assert root_resp.status_code == 200
    assert "text/html" in root_resp.headers["content-type"]
    assert "BharatCredit" in root_resp.text
    assert "PROTOTYPE — NOT AN ACTUAL LOAN SANCTION" in root_resp.text

    openapi_resp = client.get("/openapi.json")
    assert openapi_resp.status_code == 200
    paths = openapi_resp.json()["paths"]
    for required_path in (
        "/api/v1/tools/a/consent/verify",
        "/api/v1/tools/c/cashflow",
        "/api/v1/tools/d/bcri",
        "/api/v1/mock/aa",
        "/api/v1/voice/asr",
        "/api/v1/voice/tts",
    ):
        assert required_path in paths

    app.dependency_overrides.clear()
    blocker = tmp_path / "blocker_regular_file"
    blocker.write_text("x", encoding="utf-8")
    monkeypatch.setenv("SQLITE_DB_PATH", str(blocker / "unwritable.db"))
    unhealthy_resp = TestClient(app).get("/health")
    assert unhealthy_resp.status_code == 503
    assert unhealthy_resp.json()["detail"]["error_code"] == "SERVICE_UNAVAILABLE"


def test_tools_c_and_d_http_endpoints_and_fail_closed_revocation(
    isolated_client: tuple[TestClient, StateStore],
) -> None:
    client, _ = isolated_client
    profile = json.loads(
        (FIXTURES_DIR / "savitha_profile.json").read_text(encoding="utf-8")
    )
    rebit_raw = json.loads(
        (FIXTURES_DIR / "savitha_rebit_deposit.json").read_text(encoding="utf-8")
    )
    inputs = profile["inputs"]
    case_id = profile["case_id"]

    cf_req = {
        "case_id": case_id,
        "rebit_deposit": rebit_raw,
        "monthly_ledger_cash": inputs["monthly_ledger_cash"],
        "seasonal_indices": inputs["seasonal_indices"],
        "lambda_trust": inputs["lambda_trust"],
        "owner_household_draw_annual": inputs["owner_household_draw_annual"],
        "tax_annual": inputs["tax_annual"],
        "loan_amount_inr": profile["business_profile"]["loan_request"]["total_inr"],
    }
    cf_resp = client.post("/api/v1/tools/c/cashflow", json=cf_req)
    assert cf_resp.status_code == 200
    cf_body = cf_resp.json()
    assert cf_body["core_dscr"] == 1.52
    assert cf_body["mpbf_nayak"] == 314244.96

    rf = profile["bcri_raw_features"]
    bcri_req = {
        "case_id": case_id,
        "features": {
            "x1_seasonality_adj_cv": rf["x1_seasonality_adj_cv"],
            "x2_active_days_ratio": rf["x2_active_days_ratio"],
            "x3_net_operating_margin": cf_body["net_operating_margin_raw"],
            "x4_median_amb_emi_ratio": rf["x4_median_amb_emi_ratio"],
            "x5_inward_bounces_12m": rf["x5_inward_bounces_12m"],
            "x6_business_personal_sep": rf["x6_business_personal_sep"],
            "x7_upi_entropy": rf["x7_upi_entropy"],
            "x8_repeat_customer_ratio": rf["x8_repeat_customer_ratio"],
            "x9_ledger_alignment_lambda": cf_body["lambda_trust"],
            "x10_utility_regularity": rf["x10_utility_regularity"],
            "x11_core_dscr_raw": cf_body["core_dscr_raw"],
            "x12_bureau_or_ntc_subscore": rf["x12_bureau_or_ntc_subscore"],
        },
    }
    bcri_resp = client.post("/api/v1/tools/d/bcri", json=bcri_req)
    assert bcri_resp.status_code == 200
    bcri_body = bcri_resp.json()
    assert bcri_body["bcri"] == 78.64
    assert bcri_body["tier"] == "TIER_1_BANK_READY"

    exp = (datetime.now(IST) + timedelta(hours=1)).isoformat()
    grant_resp = client.post(
        "/api/v1/tools/a/consent/grant",
        json={
            "case_id": case_id,
            "owner_id": profile["owner_id"],
            "session_id": "SESS_T14_01",
            "consent_artefact_id": "CONSENT-T14-01",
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
            "consent_artefact_id": "CONSENT-T14-01",
            "case_id": case_id,
            "owner_id": profile["owner_id"],
        },
    )
    assert rev_resp.status_code == 200

    cf_blocked = client.post("/api/v1/tools/c/cashflow", json=cf_req)
    assert cf_blocked.status_code == 403
    assert cf_blocked.json()["detail"]["error_code"] == "CONSENT_REVOKED"

    bcri_blocked = client.post("/api/v1/tools/d/bcri", json=bcri_req)
    assert bcri_blocked.status_code == 403
    assert bcri_blocked.json()["detail"]["error_code"] == "CONSENT_REVOKED"


def test_bhashini_ulca_caching_and_graceful_fallbacks(
    isolated_client: tuple[TestClient, StateStore],
) -> None:
    client, _ = isolated_client

    no_creds_adapter = BhashiniVoiceAdapter(
        settings=Settings(
            BHASHINI_USER_ID="",
            BHASHINI_API_KEY="",
            BHASHINI_ULCA_URL="",
        )
    )
    app.dependency_overrides[get_voice_adapter] = lambda: no_creds_adapter
    missing_creds_resp = client.post(
        "/api/v1/voice/asr",
        json={
            "case_id": "SAVITHA_CASE_01",
            "voice_mode": "LIVE_BHASHINI",
            "audio_base64": "UklGRg==",
        },
    )
    assert missing_creds_resp.status_code == 200
    assert (
        missing_creds_resp.json()["fallback_directive"] == "USE_BROWSER_WEB_SPEECH"
    )
    assert (
        missing_creds_resp.json()["fallback_reason"]
        == "MISSING_BHASHINI_CREDENTIALS"
    )

    live_settings = Settings(
        BHASHINI_USER_ID="mock-user",
        BHASHINI_API_KEY="mock-key",
        BHASHINI_ULCA_URL="https://meity-auth.ulcacontrib.org/ulca/apis/v0/model/getModelsPipeline",
    )

    ulca_hits = 0
    inference_hits = 0

    def caching_handler(request: httpx.Request) -> httpx.Response:
        nonlocal ulca_hits, inference_hits
        if "getModelsPipeline" in str(request.url):
            ulca_hits += 1
            return httpx.Response(
                200,
                json={
                    "pipelineInferenceAPIEndPoint": {
                        "callbackUrl": "https://dhruva-api.bhashini.gov.in/services/inference/pipeline",
                        "inferenceApiKey": {
                            "name": "Authorization",
                            "value": "mock-dhruva-token",
                        },
                    },
                    "pipelineResponseConfig": [
                        {
                            "taskType": "asr",
                            "config": [{"serviceId": "mock/asr-kn"}],
                        },
                        {
                            "taskType": "tts",
                            "config": [{"serviceId": "mock/tts-kn-female"}],
                        },
                    ],
                },
            )
        inference_hits += 1
        req_json = json.loads(request.content.decode("utf-8"))
        task_type = req_json["pipelineTasks"][0]["taskType"]
        if task_type == "asr":
            return httpx.Response(
                200,
                json={
                    "pipelineResponse": [
                        {"output": [{"source": "ನಮಸ್ಕಾರ ನಾನು ಸವಿತಾ"}]}
                    ]
                },
            )
        return httpx.Response(
            200,
            json={
                "pipelineResponse": [
                    {"audio": [{"audioContent": "UklGRg=="}]}
                ]
            },
        )

    cached_adapter = BhashiniVoiceAdapter(
        settings=live_settings,
        transport=httpx.MockTransport(caching_handler),
    )
    app.dependency_overrides[get_voice_adapter] = lambda: cached_adapter

    asr_1 = client.post(
        "/api/v1/voice/asr",
        json={
            "case_id": "SAVITHA_CASE_01",
            "voice_mode": "LIVE_BHASHINI",
            "audio_base64": "UklGRg==",
        },
    )
    assert asr_1.status_code == 200
    assert asr_1.json()["mode_used"] == "LIVE_BHASHINI"
    assert asr_1.json()["transcript_kn"] == "ನಮಸ್ಕಾರ ನಾನು ಸವಿತಾ"

    tts_2 = client.post(
        "/api/v1/voice/tts",
        json={
            "case_id": "SAVITHA_CASE_01",
            "voice_mode": "LIVE_BHASHINI",
            "text_kn": "ನಮಸ್ಕಾರ ಸವಿತಾ ಅವರೇ",
        },
    )
    assert tts_2.status_code == 200
    assert tts_2.json()["mode_used"] == "LIVE_BHASHINI"
    assert tts_2.json()["audio_base64"] == "UklGRg=="
    assert ulca_hits == 1
    assert inference_hits == 2

    def timeout_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("Dhruva exceeded 3.5s SLA", request=request)

    timeout_adapter = BhashiniVoiceAdapter(
        settings=live_settings,
        transport=httpx.MockTransport(timeout_handler),
    )
    app.dependency_overrides[get_voice_adapter] = lambda: timeout_adapter
    t_resp = client.post(
        "/api/v1/voice/tts",
        json={
            "case_id": "SAVITHA_CASE_01",
            "voice_mode": "LIVE_BHASHINI",
            "text_kn": "ಪರೀಕ್ಷೆ",
        },
    )
    assert t_resp.status_code == 200
    assert t_resp.json()["fallback_directive"] == "USE_BROWSER_WEB_SPEECH"
    assert t_resp.json()["fallback_reason"] == "BHASHINI_TIMEOUT_EXCEEDED_3_5S"

    for status_code in (429, 503):

        def status_handler(
            request: httpx.Request, code: int = status_code
        ) -> httpx.Response:
            return httpx.Response(code, json={"error": "rate_or_upstream_limit"})

        err_adapter = BhashiniVoiceAdapter(
            settings=live_settings,
            transport=httpx.MockTransport(status_handler),
        )
        app.dependency_overrides[get_voice_adapter] = lambda: err_adapter
        e_resp = client.post(
            "/api/v1/voice/asr",
            json={
                "case_id": "SAVITHA_CASE_01",
                "voice_mode": "LIVE_BHASHINI",
                "audio_base64": "UklGRg==",
            },
        )
        assert e_resp.status_code == 200
        assert e_resp.json()["fallback_directive"] == "USE_BROWSER_WEB_SPEECH"
        assert e_resp.json()["fallback_reason"] == f"BHASHINI_HTTP_{status_code}"


def test_demo_cached_audio_manifest_streaming_and_traversal_guard(
    isolated_client: tuple[TestClient, StateStore],
) -> None:
    client, _ = isolated_client

    catalog_resp = client.get("/api/v1/voice/demo-audio")
    assert catalog_resp.status_code == 200
    clips = catalog_resp.json()["clips"]
    assert set(clips.keys()) == {
        "turn_01_intake_kn",
        "turn_02_retake_kn",
        "turn_03_kfs_readout_kn",
        "turn_04_rekha_nudge_kn",
    }

    demo_asr = client.post(
        "/api/v1/voice/asr",
        json={
            "case_id": "REKHA_CASE_01",
            "voice_mode": "DEMO_CACHED_AUDIO",
            "clip_id": "turn_01_intake_kn",
        },
    )
    assert demo_asr.status_code == 200
    assert demo_asr.json()["mode_used"] == "DEMO_CACHED_AUDIO"
    assert (
        demo_asr.json()["audio_url"]
        == "/api/v1/voice/demo-audio/turn_01_intake_kn"
    )

    wav_resp = client.get("/api/v1/voice/demo-audio/turn_03_kfs_readout_kn")
    assert wav_resp.status_code == 200
    assert wav_resp.headers["content-type"].startswith("audio/wav")
    assert wav_resp.content[:4] == b"RIFF"

    missing_clip = client.get("/api/v1/voice/demo-audio/nonexistent_clip")
    assert missing_clip.status_code == 404

    traversal_clip = client.get("/api/v1/voice/demo-audio/..%2F..%2FDockerfile")
    assert traversal_clip.status_code == 404


def test_savitha_intake_transcript_and_persona_aware_clip_resolution(
    isolated_client: tuple[TestClient, StateStore],
) -> None:
    client, _ = isolated_client

    savitha_explicit = client.post(
        "/api/v1/voice/asr",
        json={
            "case_id": "SAVITHA_CASE_01",
            "voice_mode": "DEMO_CACHED_AUDIO",
            "clip_id": "turn_01_intake_kn",
        },
    )
    assert savitha_explicit.status_code == 200
    s_body = savitha_explicit.json()
    assert s_body["audio_url"] == "/api/v1/voice/demo-audio/turn_01_intake_kn"
    assert "ಸವಿತಾ" in s_body["transcript_kn"]
    assert "Savitha" in s_body["english_translation"]
    assert "tailoring" in s_body["english_translation"].lower()
    assert "ರೇಖಾ" not in s_body["transcript_kn"]
    assert "1,800" not in s_body["transcript_kn"]
    assert "Rekha" not in s_body["english_translation"]
    assert "gold-loan" not in s_body["english_translation"].lower()

    savitha_default = client.post(
        "/api/v1/voice/asr",
        json={
            "case_id": "SAVITHA_CASE_02",
            "voice_mode": "DEMO_CACHED_AUDIO",
        },
    )
    assert savitha_default.status_code == 200
    assert (
        savitha_default.json()["audio_url"]
        == "/api/v1/voice/demo-audio/turn_01_intake_kn"
    )

    rekha_default = client.post(
        "/api/v1/voice/asr",
        json={
            "case_id": "REKHA_CASE_02",
            "voice_mode": "DEMO_CACHED_AUDIO",
        },
    )
    assert rekha_default.status_code == 200
    r_body = rekha_default.json()
    assert r_body["audio_url"] == "/api/v1/voice/demo-audio/turn_04_rekha_nudge_kn"
    assert "ರೇಖಾ" in r_body["transcript_kn"]
    assert "1,800" in r_body["english_translation"]


def test_favicon_and_rekha_nudge_clip_wiring(
    isolated_client: tuple[TestClient, StateStore],
) -> None:
    client, _ = isolated_client

    favicon_resp = client.get("/favicon.ico")
    assert favicon_resp.status_code in (200, 204)
    assert favicon_resp.status_code != 404

    index_resp = client.get("/")
    assert index_resp.status_code == 200
    assert 'rel="icon" type="image/svg+xml" href="data:image/svg+xml,' in index_resp.text

    tab1_js = (REPO_ROOT / "frontend" / "js" / "tab1_facilitator.js").read_text(
        encoding="utf-8"
    )
    assert 'clipId: "turn_04_rekha_nudge_kn"' in tab1_js
    assert 'BC.state.persona_id === "REKHA"' in tab1_js
    assert 'clipId: intakeClipId' in tab1_js

