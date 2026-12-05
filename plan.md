# GSD Execution & Sprint Plan: BharatCredit (`plan.md`)

**12-Day Re-Baselined Build-to-Freeze & Grand Finale Plan for TECH4BHARAT: A GAVS Hackathon (Problem Statement 3.2 — v1.3 Final)**

| Field | Specification |
| :--- | :--- |
| **Document Role** | Atomic Sprint & Task Execution Plan (`plan.md`) driving **Antigravity + GSD** (`spec` $\rightarrow$ `plan` $\rightarrow$ atomic commits) |
| **Upstream Contracts** | `prd.md` (v1.3 Locked Requirements) & `blueprint.md` (v1.3 System Topology, API Contracts & Single-Container Root Docker Layout) |
| **Re-Baselined Date** | **1–2 December 2026** (11–12 calendar days to Prototype Freeze; 25–26 days to Grand Finale) |
| **Hard Milestones** | **2 Dec:** Close Phase 0 & Interviews \| **4 Dec:** Walking Skeleton Gate \| **9 Dec:** Scenario 4 & Polish \| **11 Dec:** Usability Proof \| **12 Dec:** 24-Hr Prelim Freeze \| **13 Dec:** HackCulture Submission \| **27 Dec:** Bangalore Main Palace Finale |
| **Scope Guardrail** | Strict vertical slice only (Bengaluru Rural / Ramanagara Tailoring & Boutique ₹3.0L PMMY Kishore). Zero expansion into `prd.md` §3 Cut List. |

---

## 1. Team Ownership Charter (Effort-Balanced) & Priority Tiers

To keep workload realistic during December exams, large tasks (`T1.1`, `T1.3`) are split into atomic 2–4 hour units with explicit dependencies and named reviewers for every P0 task. `T1.1b` (`mock_dpi.py` + `gstin_validator.py`) is assigned to **M4** (reducing M3's Phase 1 load by 3 hrs) so Phase 1 engineering effort is balanced across **M2 (~13 hrs)**, **M3 (~12 hrs)**, and **M4 (~13 hrs)**.

| Member | Primary Ownership Track | Phase 1 Est. | Exam Backup | Core Deliverables |
| :--- | :--- | :---: | :--- | :--- |
| **M1** | Product, Fieldwork (Q1–Q6 + Derived Q7), Economics, Audio Scripts & Demo Packaging | ~10 hrs | **M4** | WhatsApp/AMA booking; 4 Bengaluru Rural / Ramanagara interviews; Q1–Q6 + Q7 ledger & usability quotes; `DEMO_CACHED_AUDIO` scripts; Tab 2 P&L calibration; 3-min video; Judge Brief & Pitch Deck. |
| **M2** | Grounded Citations, Obsidian Wiki, Tool B & Lyzr Orchestration | ~13 hrs | **M3** | `/citations` archival + NotebookLM MCP; `wiki/`; **Tool B** (Temporal Policy Graph + Authoritative Verbatim & Linkage Checker); 4 Lyzr agents + SuperFlow DAG + Cognis allowlist + Gates S1/S8 + `smoke_test_lyzr.py`. |
| **M3** | Deterministic Underwriting Core (Tool A, Tools C, D, Split Tool E), Root Docker & Offline Fairness | ~12 hrs | **M2** | **Tool A** (`state_store.py`, fail-closed halt+purge); **Tool C** (ReBIT + Nayak + Core DSCR); **Tool D** (BCRI 0–100 + counterfactuals); **Tool E** (`T1.3a` PDF + `T1.3b` XLSX/UI cards/DIC); root `Dockerfile` + standalone `.dockerignore`; `scripts/fairness_audit.py`. |
| **M4** | `mock_dpi.py` + `gstin_validator.py`, Unified 2-Tab Web App (Stitch), Voice & Cloud Deploy | ~13 hrs | **M2 / M3** | **`mock_dpi.py` + `gstin_validator.py`** (`T1.1b`); Backend `VoiceAdapter` + Frontend `voice_client.js`; `backend/main.py` (`StaticFiles`) + Railway deploy (`/data` volume); **Stitch** UI + locally bundled Chart.js & JS wiring. |

### Execution Priority Tiers

| Priority | Definition & Target Gate | Covered Tasks |
| :--- | :--- | :--- |
| **P0 (Walking Skeleton Must-Have)** | Blocking foundation required before 4 Dec integration (**2–3 Dec**) | `T1.1a`, `T1.1b`, `T1.4`, `T1.6`, `T1.7` (plus Phase 0 closure `T0.3`, `T0.5`, `T0.6`) |
| **P1 (Required Demo & Submission Core)** | Mandatory for full judge demo & 13 Dec submission; Phase 1 P1 tasks close at **4 Dec Walking Skeleton Gate**, `T2.3` closes **5–7 Dec** | `T1.2`, `T1.3a`, `T1.3b`, `T1.5a`, `T1.5b`, `T1.5c`, `T2.3` |
| **P2 (Polish, Scenario 4 & Finale Hardening)** | High-impact enhancements and internet-disabled venue resilience (**5–12 Dec / 14–27 Dec**) | `T2.1`, `T2.2`, `T2.4`, `T2.5`, `T2.6`, `T6.1`–`T6.3` |

---

## 2. Phase-by-Phase GSD Atomic Task Breakdown

### Phase 0: Tooling Bootstrap, Primary Citations & Urgent Field Closure (Close: 2 Dec)

*(Update Status column to `DONE`, `IN PROGRESS`, or `BLOCKED` with verification evidence on every commit.)*

| Task ID | Status | Est. | Atomic Task Description | Owner (Reviewer) | Target Artifacts | Verification / Done Criteria |
| :--- | :---: | :---: | :--- | :--- | :--- | :--- |
| **`T0.1`** | `[ ]` | 1h | **Hackathon Ops & Exam Calendar:** Confirm all 4 teammates in Tech4Bharat WhatsApp group; book AMA slots; log December exam dates. | M1 (M4) | `wiki/architecture/exam-calendar.md`, `wiki/log.md` | All 4 members confirmed; AMA slots booked; exam dates logged. |
| **`T0.2`** | `[ ]` | 2h | **NotebookLM MCP & Obsidian Wiki Setup:** Install locally (`notebooklm-mcp-server`), save local `mcp_config.json` (git-ignored) + `mcp_config.example.json`; initialize `wiki/` and uppercase `AGENTS.md`. | M2 (M3) | `mcp_config.example.json`, `AGENTS.md`, `wiki/index.md`, `wiki/log.md` | NotebookLM MCP lists citations notebook (or local fallback verified); Obsidian opens `/wiki`. |
| **`T0.3`** | `[ ]` | 1.5h | **Repo Scaffold, Standalone `.dockerignore` & Linter:** Create directory tree from `blueprint.md` §2; commit `.gitignore`, standalone root `.dockerignore`, `.env.example` (incl. `SQLITE_DB_PATH`), `requirements.txt`, `data/README.md`, and `scripts/lint_artifacts.sh` (with inverted `grep` exit code). | M3 (M2) | `.gitignore`, `.dockerignore`, `requirements.txt`, `data/README.md`, `scripts/lint_artifacts.sh` | `bash scripts/lint_artifacts.sh` exits `0` (`LINT PASS`); standalone `.dockerignore` audited. |
| **`T0.4`** | `[ ]` | 3h | **Primary `/citations` Archival & NotebookLM Ingest:** Archive Part A statutory PDFs into `citations/pdfs/`; extract UTF-8 `.txt` into `citations/texts/` + `citations/manifest.json`; generate `wiki/policies/` pages. | M2 (M1) | `citations/pdfs/*`, `citations/texts/*`, `citations/manifest.json`, `wiki/policies/*.md` | Every statutory claim in `prd.md` §8 maps to a local PDF + UTF-8 text file. |
| **`T0.5`** | `[ ]` | 2h | **Root Docker + WeasyPrint Kannada Typography Proof:** Build root `Dockerfile` (including `COPY lyzr/sample_traces/`) + bundled `NotoSansKannada` fonts; run `scripts/verify_kannada_pdf.py`. | M3 (M4) | `Dockerfile`, `backend/assets/fonts/*`, `scripts/verify_kannada_pdf.py` | Root `docker build .` succeeds; generated PDF visually inspected with zero broken *ottaksharas*. |
| **`T0.6`** | `[ ]` | 4h | **Synthetic Golden Fixtures & Local Tools C + D Math Lock:** Author `data/fixtures/*.json` (mock-only sentinels `0000000001`/`MOCK-PAN-00001`); implement `tool_c_cashflow.py` and `tool_d_bcri.py` with golden pytest tests. | M3 (M2) | `data/fixtures/*.json`, `tool_c_cashflow.py`, `tool_d_bcri.py`, `tests/test_tool_c_cashflow.py`, `tests/test_tool_d_bcri.py` | `pytest` asserts exact Savitha (`1.52x`, `1.77x`, `1.26x`, `₹60,940.62`, `MPBF 314,244.96`, `BCRI 78.64`) & Rekha (`1.32x` $\rightarrow$ `1.65x`, `46.01` $\rightarrow$ `60.68` $\rightarrow$ `69.66`). |
| **`T0.7`** | `[ ]` | 4h | **URGENT Field Evidence Wave 1:** Conduct 4 priority interviews (home tailor, boutique owner, Bank Credit Officer for **Derived Metric Q7**, Bank Mitra / BC for **Q3**). Redact PII on-device; log in `wiki/field-evidence/`. | M1 (M4) | `wiki/field-evidence/q1_q7_field_ledger.md` | All 4 interviews closed by **2 Dec**; zero raw PII committed; Q3 & Q7 captured. |

---

### Phase 1: Walking Skeleton Gate — Scenarios 1, 2 & 3 End-to-End (2–4 Dec 2026)

| Task ID | Pri. | Est. | Deps | Atomic Task Description | Owner (Reviewer) | Target Artifacts | Verification / Done Criteria |
| :--- | :---: | :---: | :---: | :--- | :--- | :--- | :--- |
| **`T1.1a`** | **P0** | 3h | `T0.3` | **Tool A (Persistent SQLite Fail-Closed Halt+Purge):** Implement `config.py` (`SQLITE_DB_PATH`), `state_store.py` (WAL mode, fail-closed on volume error), `tool_a_consent.py` (Purpose Code `103`, late-response discard, SuperFlow cancel attempt, purge retries, `403 CONSENT_REVOKED`, 365-day RE audit log). | **M3** (M2) | `backend/config.py`, `backend/state_store.py`, `backend/tools/tool_a_consent.py`, `tests/test_tool_a_consent.py` | `pytest tests/test_tool_a_consent.py` passes; post-revocation calls return HTTP `403 CONSENT_REVOKED`. |
| **`T1.1b`** | **P0** | 3h | `T1.1a` | **Consolidated `mock_dpi.py` & Deterministic GSTIN/Doc Audit Gate:** Implement `gstin_validator.py` (15-char checksum, UPI variance, final Python `PASS`/`FAIL`) and `mock_dpi.py` (`/api/v1/mock/aa`, `/api/v1/mock/uli-dic`, `/api/v1/mock/cbs`). | **M4** (M3) | `backend/services/gstin_validator.py`, `backend/routers/mock_dpi.py` | 14-digit GSTIN fails deterministically in Python; `/api/v1/mock/aa` enforces Tool A consent. |
| **`T1.2`** | **P1** | 4h | `T0.4` | **Tool B Temporal Policy Graph & Verbatim/Linkage Checker:** Build `schemes_temporal_graph.json` (`[:SUPERSEDES]` 2026-11-11 & reciprocal `[:MUTUALLY_EXCLUSIVE_WITH]`) and `tool_b_policy.py` enforcing deterministic predicates, authoritative `verbatim_match`, and citation-to-explanation linkage. | **M2** (M3) | `data/policy_graph/schemes_temporal_graph.json`, `backend/tools/tool_b_policy.py`, `tests/test_tool_b_policy.py` | `pytest tests/test_tool_b_policy.py` verifies `1.00%` $\rightarrow$ `0.75%` flip, symmetric exclusivity, and blocks uncited explanations. |
| **`T1.3a`** | **P1** | 3h | `T0.5`, `T0.6` | **Tool E Part 1 — WeasyPrint Kannada KFS PDF:** Implement `kfs_kannada.html` (with explicit `@font-face` and non-sanction prototype watermark) and PDF download route (`GET /api/v1/tools/e/download/kfs/{case_id}.pdf`). | **M3** (M4) | `backend/templates/kfs_kannada.html`, `backend/tools/tool_e_dossier.py` | Kannada KFS PDF downloads cleanly with zero broken *ottaksharas*. |
| **`T1.3b`** | **P1** | 3h | `T1.3a` | **Tool E Part 2 — OpenPyXL CMA XLSX, UI Cards & DIC Hand-Off:** Implement 3-sheet CMA `.xlsx` download (`GET /api/v1/tools/e/download/cma/{case_id}.xlsx`), internal JSON response (3 printable UI cards + 15-item checklist), and Bengaluru Rural/Ramanagara DIC routing. | **M3** (M2) | `backend/tools/tool_e_dossier.py`, `tests/test_tool_e_dossier.py` | `.xlsx` opens cleanly with 3 sheets; missing Udyam populates exact DIC email/address; `pytest` passes. |
| **`T1.4`** | **P0** | 3h | `T1.1a`, `T0.5` | **Backend `VoiceAdapter`, Single-Container Serving & Railway Deploy:** Implement `voice_adapter.py` ($3.5\text{s}$ timeout $\rightarrow$ `USE_BROWSER_WEB_SPEECH`, `DEMO_CACHED_AUDIO`), `backend/main.py` (`StaticFiles` at `/`), and deploy to **Railway** with persistent volume mounted at `/data` (`SQLITE_DB_PATH=/data/bharatcredit.db`). | **M4** (M3) | `backend/services/voice_adapter.py`, `backend/routers/voice.py`, `backend/main.py` | Live HTTPS `/health` returns `200 OK`; `/` serves frontend; SQLite persists across redeploy. |
| **`T1.5a`** | **P1** | 3h | `T1.2`, `T1.4` | **Lyzr Agents 1–4, Fixed `TOOL_REGISTRY` & Schema Validation:** Configure Agents 1–4 prompts enforcing strict nested JSON Schemas (`AGENTS.md` §4.4); implement `backend/tool_registry.py` and `backend/schemas/agent_contracts.py` (`jsonschema` + Pydantic `extra="forbid"`). | **M2** (M3) | `lyzr/agents/*.md`, `backend/tool_registry.py`, `backend/schemas/agent_contracts.py` | All 4 agents emit schema-valid JSON; Agent 1 uses `tool_name` only; Agent 3 does not decide `PASS`/`FAIL`. |
| **`T1.5b`** | **P1** | 4h | `T1.5a` | **Lyzr SuperFlow DAG, Allowlisted Cognis Memory & Gates S1/S8:** Build SuperFlow DAG (`S0` $\rightarrow$ `S9`) with allowlisted Cognis writes, cancellation webhook for `S_HALT`, and durable `Wait for Approval` at **Gate S1** and **Gate S8**; implement `cognis_client.py`. | **M2** (M3) | `lyzr/superflow_dag.json`, `backend/services/cognis_client.py` | SuperFlow pauses cleanly at Gate S1 and Gate S8; cancellation webhook executes cleanly. |
| **`T1.5c`** | **P1** | 2h | `T1.5b` | **Lyzr Integration Smoke Test:** Execute `scripts/smoke_test_lyzr.py` (webhook trigger $\rightarrow$ 60s durable pause $\rightarrow$ `/api/approvals/{id}/resolve` $\rightarrow$ Trace verification). | **M2** (M3) | `scripts/smoke_test_lyzr.py` | Smoke test passes end-to-end; run visible in Lyzr Traces panel. |
| **`T1.6`** | **P0** | 3h | `T0.3` | **Stitch UI Generation & Local Chart.js Bundle:** Prompt **Stitch** using `prd.md` §7 + `blueprint.md` §6 to generate `frontend/DESIGN.md`, `frontend/index.html`, `frontend/styles.css`; vendor pinned Chart.js at `frontend/assets/vendor/chart.umd.min.js`. | **M4** (M1) | `frontend/DESIGN.md`, `frontend/index.html`, `frontend/styles.css`, `frontend/assets/vendor/chart.umd.min.js` | Responsive 2-tab layout renders at `/` with zero external CDN dependencies for charts. |
| **`T1.7`** | **P0** | 4h | `T1.1b`–`T1.6` | **Walking Skeleton JS Wiring, Browser Web Speech & Gate Verification (4 Dec Hard Gate):** Wire `state.js`, `api_client.js`, `voice_client.js`, `tab1_facilitator.js`, and `tab2_branch_mgr.js` to FastAPI + Lyzr Approval endpoints; run live walkthrough of **Scenarios 1, 2, and 3**. | **M4 + M2** (M3) | `frontend/js/*.js` | **4 DEC EXIT GATE PASSED:** Scenarios 1, 2, and 3 succeed end-to-end with live Lyzr Traces. |

---

### Phase 2: Scenario 4, Tab 2 Analytics, Polish & Exam Buffer (5–9 Dec 2026)

| Task ID | Pri. | Est. | Atomic Task Description | Owner (Reviewer) | Target Artifacts | Verification / Done Criteria |
| :--- | :---: | :---: | :--- | :--- | :--- | :--- |
| **`T2.1`** | **P2** | 3h | **Scenario 4 — Rekha `+7d` Cognis Stalled-Case Follow-Up:** Wire Rekha Tier 3 flow in SuperFlow + Cognis persistence; add `"Simulate +7 Days Cognis Follow-Up"` button on Tab 1. | M2 + M4 (M3) | `frontend/js/tab1_facilitator.js`, `lyzr/superflow_dag.json` | Clicking `+7d` pulls Rekha's persisted milestones from Cognis and renders Kannada nudge + progression. |
| **`T2.2`** | **P2** | 3h | **Offline Reproducible Synthetic Fairness Pipeline:** Build and run `scripts/fairness_audit.py` ($N=2,000$, `seed=42`) outputting `data/generated/fairness_audit_results.json`; serve via `GET /api/v1/economics/fairness-audit` and render 1 local Chart.js bar chart on Tab 2. | M3 (M2) | `scripts/fairness_audit.py`, `data/generated/fairness_audit_results.json`, `backend/routers/economics.py` | Bit-identical JSON on re-run; baseline $\text{DIR} < 0.80$, normalized BCRI $\text{DIR} \ge 0.80$. |
| **`T2.3`** | **P1** | 3h | **Tab 2 Amortizing Credit-Cost P&L & Field Calibration (5–7 Dec):** Implement `POST /api/v1/economics/pnl` & Tab 2 sliders leading with **₹44.30L–₹45.16L/branch/yr** single-cohort value; update badge to `FIELD-CALIBRATED (NOV–DEC 2026)` using Derived Metric Q7. | M3 + M1 (M2) | `backend/routers/economics.py`, `frontend/js/tab2_branch_mgr.js` | Funnel sums to exact 600; sliders recalculate live; field-calibrated default noted. |
| **`T2.4`** | **P2** | 2h | **Tab 2 Back-Stage Audit Drawer & RBI Para 6 View:** Build collapsible `"Back-Stage Audit & Citations"` drawer and verify Tab 1 RBI Para 6 unbiased multi-lender table. | M4 (M2) | `frontend/js/tab2_branch_mgr.js`, `frontend/js/tab1_facilitator.js` | Main UI stays uncluttered; drawer reveals full verifiable compliance proof. |
| **`T2.5`** | **P2** | 3h | **`DEMO_CACHED_AUDIO` Studio Pack & AMA Integration:** Record/synthesize studio-clear Kannada `.mp3` clips + synced transcripts in `backend/assets/demo_audio/manifest.json`; attend AMAs; log feedback in `wiki/architecture/`. | M1 + M4 (M2) | `backend/assets/demo_audio/*`, `wiki/architecture/ama-notes.md` | `DEMO_CACHED_AUDIO` plays every scripted turn in $< 200\text{ ms}$. |
| **`T2.6`** | **P2** | 1h | **Mid-Sprint LLM Wiki `Lint` Pass:** Lint `/wiki` for policy contradictions, orphan pages, or stale desk numbers superseded by Q1–Q6 + Q7 field interviews. | M2 (M1) | `wiki/index.md`, `wiki/log.md` | Zero contradictions across `wiki/` and backend constants; lint entry appended. |

---

### Phase 3, 4 & 5: Usability Proof, Prelim Freeze & HackCulture Submission (10–13 Dec 2026)

| Task ID | Atomic Task Description | Owner | Verification / Done Criteria |
| :--- | :--- | :--- | :--- |
| **`T3.1`** | **Live Field Usability Test (10–11 Dec):** Test deployed app live with 1 local tailor (Kannada voice & KFS PDF) and 1 local credit officer/banker (Tab 2 guarantee radio & amortizing P&L); log anonymized quotes in `wiki/field-evidence/usability_validation_dec10_11.md`. | M1 + M4 | Consented, PII-free usability quotes + 3+ live screenshots captured. |
| **`T3.2`** | **Surgical Usability Polish (11 Dec):** Apply high-impact copy/contrast/Kannada phrasing fixes from `T3.1` without architecture churn. | M4 + M3 | Full `pytest tests/ -v` remains 100% green. |
| **`T4.1`** | **Automated Release Gate, Lockfile Freeze & Linter Sign-Off (12 Dec AM):** Run `pytest tests/ -v`, `verify_kannada_pdf.py`, `smoke_test_lyzr.py`, `bash scripts/lint_artifacts.sh` (exits `0`); generate `pip freeze > requirements.lock` and rebuild Railway Docker with `--build-arg REQ_FILE=requirements.lock`; audit standalone `.dockerignore`. | M3 + M2 | 100% pass; zero forbidden strings; Railway container rebuilt cleanly from `requirements.lock`. |
| **`T4.2`** | **Record 3-Minute Front-Stage Demo Video (12 Dec PM):** Record crisp $\le 180\text{s}$ video covering all 4 scenarios + 5-sec live Lyzr Trace clip + 10–11 Dec usability quotes. | M1 + M4 | Video $\le 180\text{s}$, legible Kannada PDF & UI. |
| **`T4.3`** | **Finalize 3-Page Judge Brief, Pitch Deck & Clean README (12 Dec Eve):** Distill internal docs into judge-facing artifacts; verify zero secondary URLs or internal changelogs. | M1 | Passes `bash scripts/lint_artifacts.sh`; clean Part A citation list. |
| **`T5.1`** | **HackCulture Prototype Submission (13 Dec — $\ge 3$ Hrs Early):** Upload prototype URL, 3-min video, pitch deck/brief, and clean repo URL; verify all links in incognito browser. | M1 + All | Confirmation screenshot archived; all links load cleanly. |

---

### Phase 6: GAVS Summit & Bangalore Main Palace Grand Finale Prep (14–27 Dec 2026)

| Task ID | Atomic Task Description | Owner | Verification / Done Criteria |
| :--- | :--- | :--- | :--- |
| **`T6.1`** | **Two-Tier Venue Failover Hardening (14–20 Dec):** Export sanitized Lyzr traces into `lyzr/sample_traces/`; verify Docker copies `lyzr/sample_traces/` and local Chart.js; test Tier 1 (dual-SIM 5G hotspot) and Tier 2 (`LOCAL_REPLAY` on `http://localhost:8000` with **external internet completely disabled**). | M4 + M2 | Both failover tiers pass end-to-end with external internet disabled for Tier 2. |
| **`T6.2`** | **Three Timed Red-Team Q&A Drills (21–24 Dec):** Rehearse all 8 Judge Probe Defenses until every teammate delivers crisp 1-sentence answers. | All 4 | 3 timed rehearsals logged in `wiki/architecture/red_team_qa_drills.md`. |
| **`T6.3`** | **GAVS Summit & Bangalore Main Palace Finale (25–27 Dec):** Attend GAVS (25–27 Dec) and deliver live Grand Finale pitch on **27 December 2026**. | All 4 | Smooth live pitch & Q&A execution. |