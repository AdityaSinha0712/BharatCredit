# BharatCredit — Verified Agentic MSME Underwriting & Scheme Eligibility Co-Pilot

**TECH4BHARAT: A GAVS Hackathon — Theme 03: MSME Finance & Compliance (Problem Statement 3.2)**

- **Live Hosted Prototype (Railway):** https://bharatcredit-production.up.railway.app/
- **Pilot Geography & Vertical:** Bengaluru Rural & Ramanagara micro ladies' tailoring boutiques (PMMY Kishore composite loans up to ₹3.0L)
- **Provenance & Prototype Disclosures:**
  - `ILLUSTRATIVE (SYNTHETIC) BORROWER DATA` — All borrower profiles, ReBIT `DEPOSIT` v1.1.3 statements, and fairness cohorts are 100% synthetic with zero real PII.
  - `SANDBOX / SIMULATED DPI RAILS` — Account Aggregator, ULI/DIC, and CBS endpoints are deterministic sandbox mocks.
  - `FIELD-CALIBRATED (NOV–DEC 2026)` / `MODELED (PENDING FIELD CALIBRATION)` — Tab 2 branch economics default to the `Banker-03` (SBI Branch Manager, 10 Dec 2026) field-calibrated Derived Metric Q7 preset (`3–5h` clean -> `4.0h` midpoint; `8–12h` incomplete/stalled -> `10.0h` midpoint; `3,814.8 hrs/yr` freed; `₹24.21L/yr` capacity freed; `₹34.65L–₹35.51L/branch/yr` single-cohort value) logged in `wiki/field-evidence/q1_q7_field_ledger.md`, with a live **Calibration Profile** toggle in Tab 2 to compare against the `prd.md` §10 Desk Modeled Baseline (`MODELED (PENDING FIELD CALIBRATION)`, `11.5h / 8.25h`, `₹44.30L–₹45.16L/branch/yr`).
  - `PROTOTYPE — NOT AN ACTUAL LOAN SANCTION` — Completing this workflow or receiving a sandbox receipt does NOT constitute an actual loan sanction, binding credit offer, or fund disbursement.

---

## Architecture Overview

BharatCredit enforces strict **neuro-symbolic separation**: conversational LLMs (Lyzr Agents 1–4) handle Kannada vernacular dialogue, OCR extraction, and narrative drafting, while **all** financial calculations, GSTIN checksums, temporal policy rules, verbatim statutory substring checks, DPDP consent/purge enforcement, and PDF/XLSX generation execute strictly in deterministic Python inside a single container:

- **Backend & Storage:** Single-container **FastAPI** (`backend/main.py`) + persistent WAL-mode **SQLite** (`backend/state_store.py`) + WeasyPrint (`Noto Sans Kannada` bundled TTFs) + OpenPyXL + NetworkX DiGraph.
- **Deterministic Core Tools (A–E):**
  - **Tool A (`/api/v1/tools/a/consent/*`):** Sahamati v2.2.0 `ONETIME` Purpose Code `103` consent, fail-closed HTTP `403 CONSENT_REVOKED`, retry-backed purge (`rebit_raw`, `ocr_images`, `cognis_financial_facts`), and read-only 365-day non-financial RE compliance audit log (`GET /api/v1/tools/a/consent/audit-log`, SHA-256 `case_id_hash` only).
  - **Tool B (`/api/v1/tools/b/policy/verify`):** Temporal policy graph (`data/policy_graph/schemes_temporal_graph.json`, 9 nodes) traversing `[:SUPERSEDES]` (`2026-11-01` vs. `2026-11-15`), reciprocal `[:MUTUALLY_EXCLUSIVE_WITH]` CGTMSE/CGFMU locks, and authoritative verbatim substring matching against 14 local primary statutory texts in `citations/texts/`.
  - **Tool C (`/api/v1/tools/c/cashflow`):** ReBIT `DEPOSIT` v1.1.3 UPI de-noising, cloth-capacity bounding (`C_phys`), Nayak 20% MPBF / 5% WC margin, strict Core DSCR (`>= 1.40x` including informal hand-loan interest), and RBI Para 9 direct vendor NEFT end-use lock.
  - **Tool D (`/api/v1/tools/d/bcri` & `/counterfactuals/{case_id}`):** Demographic-blind 12-feature BCRI (0–100) scorecard (`gender`, `caste`, `religion`, `district` strictly rejected) and counterfactual progression engine (`T0 -> T+3M -> T+6M`).
  - **Tool E (`/api/v1/tools/e/dossier` & strictly 2 live downloads):** Noto Sans Kannada RBI Key Fact Statement PDF (`GET /api/v1/tools/e/download/kfs/{case_id}.pdf`) and 3-sheet CMA / Nayak WC & Guarantee Election Excel Workbook (`GET /api/v1/tools/e/download/cma/{case_id}.xlsx`).
- **Orchestration & Offline Resilience:** Lyzr Agent Studio Agents 1–4 (`lyzr/agents/*.md`), journaled SuperFlow DAG (`lyzr/superflow_dag.json`), consent-gated Cognis router (`backend/routers/cognis.py`), and 4 sanitized offline replay traces (`lyzr/sample_traces/*.json`).
- **Unified 2-Tab Frontend:** Vanilla HTML5 + CSS3 + ES2020 JS (`frontend/`) served same-origin at `/` with locally vendored **Chart.js v4.4.7** (`frontend/assets/vendor/chart.umd.min.js`) — zero React, zero npm build step, zero external Chart.js CDN dependencies.

---

## 1-Command Docker Quickstart

```bash
docker build -t bharatcredit:t32 .
docker run --rm -p 8000:8000 -e SQLITE_DB_PATH=/tmp/bharatcredit.db bharatcredit:t32
```

Open `http://localhost:8000/` in a browser (`GET /health` returns `{"status":"ok","sqlite_status":"ready","version":"1.3.0"}`).

---

## Verification Commands

Run all automated tests, wiki/citation audits, offline synthetic fairness reproducibility checks, and artifact linters inside Docker or locally:

```bash
docker run --rm -v "${PWD}:/app" bharatcredit:t32 pytest tests/ -v
docker run --rm -v "${PWD}:/app" bharatcredit:t32 python scripts/lint_wiki.py
docker run --rm -v "${PWD}:/app" bharatcredit:t32 python scripts/fairness_audit.py --n 2000 --seed 42 --out data/generated/fairness_audit_results.json
bash scripts/lint_artifacts.sh
```

---

## 4-Scenario Judge Walkthrough

| Flow | Persona / Control | What to Verify in the UI |
| :--- | :--- | :--- |
| **Scenario 1: Document Retake Recovery** | Tab 1 · `SAVITHA` | Approve Purpose Code `103` consent -> click **Load Cropped Ledger + 14-Digit GSTIN** (Python `FAIL`, `61%` OCR, `INVALID_GSTIN_LENGTH`, Kannada retake coaching) -> click **Load Clean Retake + 15-Digit GSTIN** (`PASS`, `94%` OCR, valid 15-char GSTIN). |
| **Scenario 2: DPDP Revoke & Fail-Closed Purge** | Tab 1 · `SAVITHA` | Click red **Revoke Consent & Delete My Data** -> confirms `ER-...` Erasure Receipt (`rebit_raw`, `ocr_images`, `cognis_financial_facts` wiped), immediate HTTP `403 CONSENT_REVOKED` probe on `/api/v1/mock/aa`, and hashed 365-day non-financial RE audit log in Tab 2's audit drawer. |
| **Scenario 3: Temporal Policy Toggle, Dossier & Gate S8** | Tab 1 & Tab 2 · `SAVITHA` | Flip **Policy Date** (`2026-11-01` `1.00%` CGFMU vs. `2026-11-15` `0.75%` CGFMU + Dual Basis), toggle **Missing Udyam** (disables CGTMSE radio + activates Ramanagara DIC hand-off & CGFMU zero-delay fallback), download Kannada KFS `.pdf` & CMA `.xlsx`, inspect RBI Para 6 matched + unmatched lenders, and submit Gate S8 sandbox OTP. |
| **Scenario 4: Tier 3 Coaching & `+7d` Cognis Follow-Up** | Tab 1 · `REKHA` | Switch fixture to `REKHA`, approve Purpose Code `103` consent (persists 3 allowlisted milestones in Cognis), and click **Simulate +7 Days Cognis Follow-Up** to retrieve persisted milestones, Kannada voice nudge, computed `46.01 -> 60.68 -> 69.66` ladder, and mandatory recourse disclaimer. |
| **Tab 2: Branch Economics, Fairness & Audit Drawer** | Tab 2 · Executive View | Switch **Calibration Profile** (`SBI Field-Calibrated (Dec 2026: 4h clean / 10h stalled)` `₹34.65L–₹35.51L/branch/yr` vs. `Desk Modeled Baseline` `₹44.30L–₹45.16L/branch/yr`) and drag P&L sliders (`POST /api/v1/economics/pnl`), inspect offline synthetic Fairness DIR chart (`N=2,000`, `seed=42`, `DIR >= 0.80`), and open **Back-Stage Audit & Citations** drawer for verbatim citations, ReBIT JSON, and live SQLite RE audit events. |

---

## Mandatory Disclaimers

1. **Non-Sanction:** BharatCredit is a hackathon prototype. Completing this workflow or receiving a sandbox receipt does NOT constitute an actual loan sanction, binding credit offer, or fund disbursement.
2. **BCRI (0–100):** Measures alternative cashflow readiness for branch packaging — it is NOT a Credit Bureau / CIBIL score or a calibrated probability-of-default model. Phase 1 uses transparent expert-assigned heuristic priors; protected attributes (`gender`, `caste`, `religion`, `district`) are strictly excluded.
3. **Recourse Coaching:** Reaching Tier 2 (`~60.7` at 3 months) or Tier 1 (`~69.7` at 6 months) qualifies the dossier for lender re-application if sustained; final sanction and credit-bureau adjudication remain strictly the lending institution's independent decision.
4. **Offline Synthetic Fairness Audit:** Generated from an offline synthetic dataset (`N=2,000`, `seed=42`) with injected distortions to validate our normalization and audit pipeline — never presented as empirical proof of real-world lending fairness.
