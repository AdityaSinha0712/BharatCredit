"""Static frontend, vendored Chart.js, test fixtures, and Hard Scope Veto verification tests."""

from pathlib import Path
import re

from fastapi.testclient import TestClient

from backend.main import app

REPO_ROOT = Path(__file__).resolve().parent.parent
INDEX_HTML_PATH = REPO_ROOT / "frontend" / "index.html"
STYLES_CSS_PATH = REPO_ROOT / "frontend" / "styles.css"

client = TestClient(app)


def test_index_html_serves_unified_two_tab_shell_and_mandatory_disclosures() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    html = response.text

    assert 'id="panel-tab1"' in html
    assert 'id="panel-tab2"' in html
    assert 'id="tab-btn-facilitator"' in html
    assert 'id="tab-btn-branch"' in html
    assert 'src="/assets/vendor/chart.umd.min.js"' in html
    assert 'href="/styles.css"' in html

    for forbidden in ("cdn.jsdelivr.net", "cdnjs.cloudflare.com", "unpkg.com"):
        assert forbidden not in html.lower()

    for disclosure in (
        "ILLUSTRATIVE (SYNTHETIC) BORROWER DATA",
        "SANDBOX / SIMULATED DPI RAILS",
        "MODELED ROI (PENDING FIELD CALIBRATION)",
        "PROTOTYPE — NOT AN ACTUAL LOAN SANCTION",
        "does NOT constitute an actual loan sanction",
        "NOT a Credit Bureau / CIBIL score",
        "final sanction and credit-bureau adjudication remain strictly",
        "offline synthetic dataset (N=2,000, seed=42)",
    ):
        assert disclosure in html


def test_index_html_contains_all_required_semantic_ids_and_strictly_two_downloads() -> None:
    html = INDEX_HTML_PATH.read_text(encoding="utf-8")

    required_ids = [
        "tab-btn-facilitator",
        "tab-btn-branch",
        "persona-select",
        "missing-udyam-toggle",
        "policy-date-toggle",
        "voice-mode-select",
        "connectivity-badge",
        "disclosure-strip",
        "roi-calibration-badge",
        "panel-tab1",
        "stepper-steps",
        "btn-mic-toggle",
        "voice-transcript-feed",
        "informal-debt-card",
        "cognis-session-pill",
        "gate-s1-card",
        "btn-approve-consent-103",
        "rebit-summary-preview",
        "btn-revoke-purge",
        "revoked-403-banner",
        "erasure-receipt-modal",
        "doc-upload-input",
        "btn-load-cropped-fixture",
        "btn-load-clean-fixture",
        "doc-preview-img",
        "ocr-confidence-bar",
        "gstin-status-badge",
        "retake-coach-bubble",
        "eligible-schemes-list",
        "disqualified-schemes-list",
        "udyam-dic-card",
        "kfs-audio-player",
        "btn-play-kfs-audio",
        "link-tab1-kfs-pdf",
        "multi-lender-table",
        "gate-s8-otp-input",
        "btn-submit-sandbox-cbs",
        "sandbox-receipt-card",
        "rekha-coaching-panel",
        "rekha-progression-ladder",
        "btn-simulate-7d-nudge",
        "rekha-nudge-output",
        "panel-tab2",
        "tab2-dscr-badge",
        "tab2-omitted-interest-callout",
        "tab2-turnover-breakdown",
        "tab2-free-surplus",
        "tab2-end-use-lock-badge",
        "tab2-bcri-score",
        "tab2-bcri-tier",
        "bcri-attribution-chart",
        "guarantee-radio-cgtmse",
        "guarantee-radio-cgfmu",
        "policy-date-diff-banner",
        "zero-delay-fallback-banner",
        "btn-download-kfs-pdf",
        "btn-download-cma-xlsx",
        "card-tev-dpr",
        "card-net-worth",
        "card-udyam-dic",
        "statutory-checklist-tbody",
        "slider-hourly-rate",
        "slider-annual-enquiries",
        "slider-npa-stress",
        "pnl-hours-freed",
        "pnl-capacity-value",
        "pnl-single-cohort-value",
        "fairness-audit-chart",
        "btn-toggle-audit-drawer",
        "audit-drawer-panel",
        "audit-verbatim-logs",
        "audit-rebit-json",
        "audit-compliance-matrix",
        "audit-trace-meta",
    ]
    for element_id in required_ids:
        assert f'id="{element_id}"' in html, f"Missing required element id={element_id}"

    download_anchors = re.findall(r"<a\b[^>]*\sdownload(?:\s*=|\s*>)", html)
    assert len(download_anchors) == 2
    assert any('id="btn-download-kfs-pdf"' in tag for tag in download_anchors)
    assert any('id="btn-download-cma-xlsx"' in tag for tag in download_anchors)
    download_btn_ids = re.findall(r'id="(btn-download-[^"]+)"', html)
    assert download_btn_ids == ["btn-download-kfs-pdf", "btn-download-cma-xlsx"]


def test_styles_css_served_cleanly_without_external_cdn() -> None:
    response = client.get("/styles.css")
    assert response.status_code == 200
    assert "text/css" in response.headers["content-type"]
    css_text = STYLES_CSS_PATH.read_text(encoding="utf-8")
    assert "Noto Sans Kannada" in css_text
    assert "tabular-nums" in css_text
    for forbidden in ("cdn.jsdelivr.net", "cdnjs.cloudflare.com", "unpkg.com"):
        assert forbidden not in css_text.lower()


def test_vendored_chart_js_served_and_valid_umd_bundle() -> None:
    response = client.get("/assets/vendor/chart.umd.min.js")
    assert response.status_code == 200
    assert len(response.content) > 100_000
    text = response.text
    assert "<html" not in text[:500].lower()
    assert "Chart" in text


def test_synthetic_test_doc_fixtures_served_as_valid_pngs() -> None:
    png_magic = b"\x89PNG\r\n\x1a\n"
    for filename in (
        "cropped_naap_14digit_gstin.png",
        "clean_naap_15digit_gstin.png",
    ):
        response = client.get(f"/assets/test_docs/{filename}")
        assert response.status_code == 200
        assert response.headers["content-type"] == "image/png"
        assert response.content.startswith(png_magic)
        assert len(response.content) > 5_000
