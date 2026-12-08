"""Bit-identical reproducibility, DIR guardrail, and static serving tests for T2.2 fairness audit."""

import hashlib
from pathlib import Path
import subprocess
import sys

from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest

from backend.main import app
from backend.routers.economics import (
    FAIRNESS_AUDIT_PATH,
    FairnessAuditResponse,
    load_fairness_audit_results,
)
from scripts.fairness_audit import MANDATORY_DISCLAIMER

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "scripts" / "fairness_audit.py"
client = TestClient(app)


def _sha256_bytes(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_fairness_audit_script_is_bit_identical_and_matches_committed_artifact(
    tmp_path: Path,
) -> None:
    out1 = tmp_path / "run1.json"
    out2 = tmp_path / "run2.json"

    for out_file in (out1, out2):
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPT_PATH),
                "--n",
                "2000",
                "--seed",
                "42",
                "--out",
                str(out_file),
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=True,
        )
        assert "FAIRNESS_AUDIT_WRITTEN:" in proc.stdout

    sha1 = _sha256_bytes(out1)
    sha2 = _sha256_bytes(out2)
    sha_committed = _sha256_bytes(FAIRNESS_AUDIT_PATH)
    assert sha1 == sha2 == sha_committed


def test_fairness_dir_guardrails_and_injected_distortions() -> None:
    resp = client.get("/api/v1/economics/fairness-audit")
    assert resp.status_code == 200
    body = resp.json()

    assert body["provenance_badge"] == "ILLUSTRATIVE (SYNTHETIC)"
    assert body["sample_size"] == 2000
    assert body["seed"] == 42
    assert body["guardrail_dir_threshold"] == 0.80
    assert body["disclaimer"] == MANDATORY_DISCLAIMER

    dist = body["injected_distortions"]
    assert dist["rural_revenue_deflation_pct"] == -35.0
    assert dist["rural_seasonal_variance_inflation_pct"] == 40.0
    assert dist["rural_women_ntc_share_pct"] == 65.0
    assert dist["urban_men_ntc_share_pct"] == 30.0

    for group_key in ("rural_vs_urban", "women_vs_men"):
        g = body["groups"][group_key]
        assert g["baseline_dir"] < 0.80
        assert 0.80 <= g["bcri_dir"] <= 1.25
        assert g["passes_guardrail"] is True


def test_missing_fairness_artifact_fails_cleanly_with_503(tmp_path: Path) -> None:
    missing_path = tmp_path / "does_not_exist.json"
    with pytest.raises(HTTPException) as exc_info:
        load_fairness_audit_results(missing_path)
    assert exc_info.value.status_code == 503
    assert exc_info.value.detail["error_code"] == "FAIRNESS_ARTIFACT_MISSING"


def test_fairness_response_schema_forbids_extra_fields() -> None:
    raw = load_fairness_audit_results().model_dump()
    raw["extra_unexpected"] = 1
    with pytest.raises(ValidationError):
        FairnessAuditResponse.model_validate(raw)
