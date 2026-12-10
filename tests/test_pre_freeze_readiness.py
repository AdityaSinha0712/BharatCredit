"""Pre-freeze readiness tests for T3.2 (RBI CMS URL, demo audio, offline traces, README)."""

import json
from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import app
from backend.tools.tool_e_dossier import build_default_kfs_request
from scripts.lint_wiki import audit_secondary_urls_and_hype
from scripts.smoke_test_lyzr import sanitize_trace_payload

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = REPO_ROOT / "backend" / "assets" / "demo_audio" / "manifest.json"
TRACES_DIR = REPO_ROOT / "lyzr" / "sample_traces"
README_PATH = REPO_ROOT / "README.md"

client = TestClient(app)


def test_kfs_nodal_grievance_portal_uses_rbi_cms_not_sachet() -> None:
    kfs_req = build_default_kfs_request("SAVITHA_CMS_CHECK", persona_id="SAVITHA")
    portal_url = kfs_req.nodal_grievance_officer.portal_url
    assert "https://cms.rbi.org.in" in portal_url
    assert "sachet.rbi.org.in" not in portal_url


def test_all_four_demo_audio_clips_exist_and_stream_wav() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    clips = manifest["clips"]
    expected_ids = (
        "turn_01_intake_kn",
        "turn_02_retake_kn",
        "turn_03_kfs_readout_kn",
        "turn_04_rekha_nudge_kn",
    )
    for clip_id in expected_ids:
        assert clip_id in clips
        resp = client.get(f"/api/v1/voice/demo-audio/{clip_id}")
        assert resp.status_code == 200
        assert resp.headers["content-type"] == "audio/wav"
        assert resp.content.startswith(b"RIFF")
        assert resp.content[8:12] == b"WAVE"
        assert 50_000 <= len(resp.content) <= 5_000_000


def test_all_four_offline_replay_traces_are_valid_and_already_sanitized() -> None:
    expected_files = (
        "scenario_1_savitha_retake_trace.json",
        "scenario_2_revoke_purge_trace.json",
        "scenario_3_policy_toggle_trace.json",
        "scenario_4_rekha_nudge_trace.json",
    )
    for filename in expected_files:
        trace_path = TRACES_DIR / filename
        assert trace_path.is_file(), f"Missing trace file: {filename}"
        parsed = json.loads(trace_path.read_text(encoding="utf-8"))
        assert parsed["trace_origin"] == "OFFLINE_REPLAY_SYNTHETIC"
        assert parsed["provenance_badge"] == "ILLUSTRATIVE (SYNTHETIC)"
        assert sanitize_trace_payload(parsed) == parsed


def test_readme_exists_documents_verification_and_passes_hygiene_lint() -> None:
    assert README_PATH.is_file()
    text = README_PATH.read_text(encoding="utf-8")
    for snippet in (
        "https://bharatcredit-production.up.railway.app/",
        "docker build -t bharatcredit:t32 .",
        "pytest tests/ -v",
        "python scripts/lint_wiki.py",
        "scripts/fairness_audit.py --n 2000 --seed 42 --out data/generated/fairness_audit_results.json",
        "bash scripts/lint_artifacts.sh",
        "MODELED (PENDING FIELD CALIBRATION)",
    ):
        assert snippet in text

    hygiene_errors = audit_secondary_urls_and_hype(REPO_ROOT)
    assert hygiene_errors == []
