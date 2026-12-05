# Technical & System Architecture Blueprint: BharatCredit

**Verified Agentic MSME Underwriting & Scheme Eligibility Co-Pilot (v1.3 — Post-Audit Final Freeze)**

| Field | Specification |
| :--- | :--- |
| **Document Role** | Authoritative Engineering Blueprint (`blueprint.md`) bridging `prd.md` to GSD specs, Antigravity code generation, and Stitch UI binding |
| **Target Freeze** | Walking Skeleton: **4 Dec 2026** \| Prelim Freeze: **12 Dec 2026** \| Submission: **13 Dec 2026** \| Finale: **27 Dec 2026** |
| **Orchestration Stack** | Lyzr 5-Layer Platform (Agent Studio Manager Agent, Journaled SuperFlow DAGs, Cognis Memory, Safe & Responsible AI, OpenAPI 3.1 Custom Tools) |
| **Backend & Serving Stack** | Python 3.11 + FastAPI + Pydantic v2 (`extra="forbid"`) + `jsonschema` + Persistent SQLite (`SQLITE_DB_PATH`) + NumPy + NetworkX + WeasyPrint (Pango/HarfBuzz/Noto Sans Kannada) + OpenPyXL + `StaticFiles` serving `frontend/` at `/` (Single Docker container on Railway) |
| **Frontend Stack** | Stitch-designed (`DESIGN.md` + HTML/CSS) Unified 2-Tab Responsive Web Application + Vanilla JS + **Locally Bundled Pinned Chart.js** (`frontend/assets/vendor/chart.umd.min.js`) + Browser Web Speech API fallback |
| **Voice Layer** | Split Client/Server Resilience: Backend `LIVE_BHASHINI` ($3.5\text{s}$ timeout) & `DEMO_CACHED_AUDIO` $\leftrightarrow$ Frontend JS `FALLBACK_ASR_TTS` (Browser Web Speech API `kn-IN`) |
| **Knowledge & Build Flow** | `/citations` Primary PDFs $\rightarrow$ **NotebookLM MCP** $\rightarrow$ **Obsidian LLM Wiki** $\leftrightarrow$ **Antigravity + GSD** + **Stitch** |
| **Compliance Boundary** | Prototype modeled on RBI (Digital Lending) Directions 2025 (`RBI/2025-26/36`), DPDP Rules 2025 (`G.S.R. 846(E)`), Sahamati AA v2.2.0, ReBIT `DEPOSIT` v1.1.3 |

---

## 1. End-to-End System Topology

BharatCredit enforces a strict **Neuro-Symbolic Separation of Concerns**: LLM agents handle adaptive Kannada conversation, OCR text/GSTIN extraction, retake coaching, cross-session memory nudges, and human-friendly narrative drafting, while **all regulated math, GSTIN checksums, final document `PASS`/`FAIL`, consent enforcement, fixed tool-endpoint routing (`TOOL_REGISTRY`), temporal policy traversal, verbatim citation checking, and Indic PDF rendering execute inside zero-token deterministic Python FastAPI services**.

```text
+======================================================================================+
|                    BUILD-TIME GROUNDING & DEVELOPMENT WORKFLOW                       |
|  [/citations PDFs + Field Notes] --> [NotebookLM MCP] --> [Obsidian LLM Wiki]        |
|                                                                ^       |             |
|                                                                |       v             |
|                         [Stitch: DESIGN.md + HTML/CSS] <--> [Antigravity + GSD]      |
+======================================================================================+
                                            |
                                            v (Single-Origin Railway Docker Container)
+======================================================================================+
|       RUNTIME LAYER 1: UNIFIED 2-TAB WEB CLIENT (STITCH, SERVED AT / BY FASTAPI)     |
|  [Header Controls: Role Tabs | Persona Fixture | Missing Udyam | Policy Date | Voice]|
|  [Local Chart.js Vendor Bundle + Browser Web Speech API (kn-IN) Fallback]            |
|  +----------------------------------------+  +------------------------------------+  |
|  | Tab 1: Facilitator & Borrower (Kannada)|  | Tab 2: Branch Manager Co-Pilot     |  |
|  | - Voice Intake & Stepper (Steps 1-8)   |  | - Core DSCR & 1.77x Omission Flag  |  |
|  | - Gate S1 DPDP Notice & Revoke Button  |  | - BCRI (0-100) + Local Chart.js    |  |
|  | - Ledger/Quote Upload & Retake Coach   |  | - Either/Or Guarantee Radio        |  |
|  | - "What You Qualify For & Why" Card    |  | - 2 Downloads + 3 Cards + 15-List  |  |
|  | - Udyam/DIC Hand-Off & Gate S8 KFS OTP |  | - Amortizing Credit-Cost P&L Calc  |  |
|  | - Rekha Tier 3 Coaching & +7d Trigger  |  | - Fairness Chart & Audit Drawer    |  |
|  +--------------------+-------------------+  +-----------------+------------------+  |
+=======================|========================================|=====================+
                        | Same-Origin HTTPS / REST               |
                        v                                        v
+======================================================================================+
|        RUNTIME LAYER 2: LYZR AGENT STUDIO (ORCHESTRATION & CLOUD REASONING)          |
|  +--------------------------------------------------------------------------------+  |
|  | Agent 1: Case_Orchestrator_Agent (Manager Agent + SuperFlow DAG + Cognis Mem)  |  |
|  |   - Emits tool_name only -> Backend resolves via fixed TOOL_REGISTRY           |  |
|  |   - Durable Wait-for-Approval Gates: Gate S1 (AA Consent) & Gate S8 (KFS OTP)  |  |
|  +----------+----------------------------+-----------------------------+----------+  |
|             |                            |                             |             |
|             v                            v                             v             |
|  [Agent 2: Vernacular Intake] [Agent 3: OCR/Retake Coach] [Agent 4: Scheme Advisory] |
|  (Tier 2 LLM + VoiceAdapter)  (Extraction + Retake Only)  (Tier 1 LLM, Tool B Gated) |
+========================================|=============================================+
                                         | OpenAPI 3.1 Custom Tools / HTTP Webhooks
                                         v (API-Key Auth + Retries; <10s Node Cap Safe)
+======================================================================================+
|    RUNTIME LAYER 3: DETERMINISTIC PYTHON FASTAPI BACKEND (DOCKER ON RAILWAY)         |
|  +--------------------------------------------------------------------------------+  |
|  | Tool A: Consent & DPDP Purge Enforcer   | Tool B: Temporal Policy Graph +      |  |
|  | (Persistent SQLite /data, Code 103, 403)| Authoritative Verbatim Checker       |  |
|  +-----------------------------------------+--------------------------------------+  |
|  | Tool C: Cashflow & Nayak Engine         | Tool D: BCRI (0-100) & 3-6M          |  |
|  | (ReBIT DEPOSIT, Cloth Cap, core_dscr_raw)| Counterfactual Recourse Engine      |  |
|  +-----------------------------------------+--------------------------------------+  |
|  | Tool E: Dossier & Checklist Compiler    | Consolidated mock_dpi.py + Python    |  |
|  | (WeasyPrint Kannada KFS PDF + OpenPyXL) | GSTIN/UPI Audit & PASS/FAIL Gate     |  |
|  +-----------------------------------------+--------------------------------------+  |
|  | Backend VoiceAdapter (ULCA/Dhruva Cache)| Offline scripts/fairness_audit.py    |  |
|  | (LIVE_BHASHINI 3.5s / DEMO_CACHED_AUDIO)| (N=2,000, seed=42 -> static JSON)    |  |
|  +-----------------------------------------+--------------------------------------+  |
+======================================================================================+
```

---

## 2. Target Repository Directory Layout

The `Dockerfile`, `.dockerignore`, `requirements.txt`, and `requirements.lock` (at freeze) live together at the **repository root** so Railway Docker builds bundle `backend/`, `frontend/`, `data/`, `citations/`, and `lyzr/sample_traces/` into one single-origin HTTPS container with zero CORS friction and full offline replay capability.

```text
bharatcredit/
├── prd.md                                # Locked Product Requirements Document (v1.3)
├── blueprint.md                          # This Technical & System Architecture Blueprint (v1.3)
├── plan.md                               # GSD Sprint Breakdown, Atomic Tasks & Owners (v1.3)
├── AGENTS.md                             # Antigravity + GSD + LLM Wiki Behavioral Schema (UPPERCASE)
├── README.md                             # Clean Public Hackathon Overview & Run Instructions
├── Dockerfile                            # Root python:3.11-slim + Pango/HarfBuzz + NotoSansKannada
├── .dockerignore                         # Standalone root file excluding .env, raw PII, .git, caches
├── .gitignore                            # Strict PII, .env, mcp_config.json & temp exclusions
├── requirements.txt                      # Exact-pinned Python 3.11 FastAPI / WeasyPrint / jsonschema deps
├── requirements.lock                     # Full transitive lockfile generated at 12 Dec Freeze (T4.1)
├── .env.example                          # Non-secret template for LYZR / BHASHINI / SQLITE_DB_PATH
├── mcp_config.example.json               # Sanitized NotebookLM MCP template (mcp_config.json ignored)
│
├── citations/                            # IMMUTABLE PRIMARY STATUTORY PDFs & EXTRACTED TEXTS
│   ├── manifest.json                     # Maps circular_id -> pdf_path, extracted_txt, effective_date
│   ├── pdfs/                             # Part A Primary PDFs (PIB 2334976/78, RBI 206/36/60, DPDP, etc.)
│   └── texts/                            # UTF-8 extracted plain texts used by Tool B Verbatim Checker
│
├── wiki/                                 # OBSIDIAN LLM WIKI (AGENT-MAINTAINED SECOND BRAIN)
│   ├── index.md                          # Content catalog of all wiki pages with 1-line summaries
│   ├── log.md                            # Chronological append-only ingest/query/lint audit log
│   ├── policies/                         # Interlinked pages (CGFMU-Nov11, CGTMSE-CGS1, RBI-DL-2025...)
│   ├── entities/                         # Stakeholders (KaGB, Bengaluru-Rural-DIC, Ramanagara-DIC...)
│   ├── field-evidence/                   # Anonymized Q1-Q6 + derived Q7 syntheses (zero raw PII)
│   └── architecture/                     # Technical decision records (ADRs) & bug postmortems
│
├── backend/                              # FASTAPI DETERMINISTIC CORE
│   ├── __init__.py
│   ├── main.py                           # FastAPI app, /api/v1/*, /health, StaticFiles mount of frontend/ at /
│   ├── config.py                         # Pydantic BaseSettings loading .env & SQLITE_DB_PATH safely
│   ├── state_store.py                    # Persistent sqlite3 store for consent_store & RE audit log
│   ├── tool_registry.py                  # Fixed TOOL_REGISTRY resolving Agent 1 tool_name -> endpoint
│   ├── schemas/                          # Shared Pydantic v2 (extra="forbid") + jsonschema validators
│   │   ├── consent.py
│   │   ├── policy.py
│   │   ├── cashflow.py
│   │   ├── bcri.py
│   │   ├── dossier.py
│   │   ├── agent_contracts.py            # Validates Agents 1-4 JSON against AGENTS.md §4.4 schemas
│   │   └── rebit_deposit.py              # Strict ReBIT DEPOSIT v1.1.3 Pydantic model
│   ├── tools/
│   │   ├── tool_a_consent.py             # Tool A: Purpose Code 103 verify & fail-closed halt+purge
│   │   ├── tool_b_policy.py              # Tool B: NetworkX Temporal Graph + Verbatim Checker
│   │   ├── tool_c_cashflow.py            # Tool C: ReBIT UPI + Naap + Nayak + Core DSCR engine
│   │   ├── tool_d_bcri.py                # Tool D: 12-feature BCRI (0-100) + 3-6M counterfactuals
│   │   └── tool_e_dossier.py             # Tool E: WeasyPrint KFS PDF + OpenPyXL CMA + UI cards
│   ├── routers/
│   │   ├── mock_dpi.py                   # Consolidated SANDBOX router (/api/v1/mock/aa, /uli-dic, /cbs)
│   │   ├── voice.py                      # Backend voice endpoints (/api/v1/voice/asr, /tts, /demo-audio)
│   │   └── economics.py                  # Tab 2 Amortizing P&L & Offline Fairness static JSON route
│   ├── services/
│   │   ├── voice_adapter.py              # LIVE_BHASHINI (3.5s timeout -> fallback directive) & DEMO_CACHED_AUDIO
│   │   ├── gstin_validator.py            # Deterministic 15-char Indian GSTIN checksum + doc PASS/FAIL gate
│   │   └── cognis_client.py              # Lyzr Cognis REST wrapper (allowlisted writes, purge with retries)
│   ├── templates/
│   │   └── kfs_kannada.html              # Jinja2 WeasyPrint template with explicit @font-face
│   └── assets/
│       ├── fonts/                        # NotoSansKannada-Regular.ttf & NotoSansKannada-Bold.ttf
│       └── demo_audio/                   # Pre-rendered Kannada .mp3 clips + transcript manifest.json
│
├── frontend/                             # STITCH-GENERATED UNIFIED 2-TAB WEB APP (SERVED AT /)
│   ├── DESIGN.md                         # Stitch visual design system, typography & badge tokens
│   ├── index.html                        # Unified shell (Tab 1 + Tab 2 + local Chart.js + Disclosure Strip)
│   ├── styles.css                        # Exported Stitch CSS + Noto Sans Kannada webfont rules
│   ├── js/
│   │   ├── state.js                      # Client reactive state (persona, policyDate, voiceMode, gateId)
│   │   ├── api_client.js                 # Fetch wrapper (same-origin / local replay http://localhost:8000)
│   │   ├── voice_client.js               # Frontend voice controller (Bhashini API -> Browser Web Speech -> DEMO)
│   │   ├── tab1_facilitator.js           # Voice stepper, Gate S1/S8, OCR retake, Eligibility Card, Rekha
│   │   └── tab2_branch_mgr.js            # DSCR, Local Chart.js BCRI/Fairness, Guarantee Radio, P&L, Drawer
│   └── assets/
│       ├── vendor/
│       │   └── chart.umd.min.js          # Locally hosted, pinned Chart.js v4.4.7 (zero CDN dependency)
│       └── test_docs/                    # Sample test images (cropped vs clean naap ledger, vendor quotes)
│
├── data/                                 # SYNTHETIC FIXTURES & FIELD LEDGER (SEE data/README.md)
│   ├── README.md                         # Dataset schema, synthetic provenance & PII-free certification
│   ├── fixtures/
│   │   ├── savitha_rebit_deposit.json    # ILLUSTRATIVE (SYNTHETIC) 12-month ReBIT DEPOSIT v1.1.3
│   │   ├── savitha_profile.json          # Savitha baseline inputs + expected golden outputs
│   │   ├── rekha_rebit_deposit.json      # ILLUSTRATIVE (SYNTHETIC) Rekha T0 profile
│   │   └── rekha_profile.json            # Rekha T0/T+3M/T+6M inputs + expected golden outputs
│   ├── policy_graph/
│   │   └── schemes_temporal_graph.json   # Verified schemes + [:SUPERSEDES] & symmetric exclusivity edges
│   └── generated/
│       └── fairness_audit_results.json   # Pre-computed output of scripts/fairness_audit.py (seed=42)
│
├── lyzr/                                 # LYZR AGENT STUDIO & SUPERFLOW DEFINITIONS
│   ├── agents/                           # System prompts & strict JSON Schemas for Agents 1-4
│   ├── superflow_dag.json                # Documented SuperFlow DAG topology & webhook contracts
│   └── sample_traces/                    # Sanitized exported traces (COPIED into Docker for Offline Replay)
│
├── scripts/                              # OFFLINE ANALYTICS, LINTERS & SMOKE TESTS
│   ├── fairness_audit.py                 # Reproducible N=2,000 (seed=42) synthetic fairness pipeline
│   ├── verify_kannada_pdf.py             # Generates test PDF with mandatory ottakshara string
│   ├── smoke_test_lyzr.py                # 2-hour webhook + 60s Wait-for-Approval resolution test
│   └── lint_artifacts.sh                 # Mandatory pre-submission linter (inverted grep exit code)
│
└── tests/                                # PYTEST DETERMINISTIC GOLDEN SUITE
    ├── test_tool_a_consent.py            # Verifies Purpose Code 103, fail-closed halt+purge & HTTP 403
    ├── test_tool_b_policy.py             # Verifies 01 Nov vs 15 Nov toggle, symmetric exclusivity, verbatim
    ├── test_tool_c_cashflow.py           # Locks Savitha 1.52x/1.77x/1.26x & Rekha 1.32x/1.65x exact math
    ├── test_tool_d_bcri.py               # Locks Savitha 78.64 (core_dscr_raw + x3 + rounding) & Rekha ladder
    └── test_tool_e_dossier.py            # Verifies PDF generation, OpenPyXL sheets, DIC routing
```

---

## 3. Agentic Orchestration & SuperFlow State Machine (Lyzr 5-Layer Stack)

### 3.1 Four-Agent Responsibility, Fixed Tool Registry & Verification Authority

**Fixed Backend `TOOL_REGISTRY` (`backend/tool_registry.py`):** Agent 1 **never** emits raw URLs or endpoint strings. It selects only an allowlisted `tool_name`, which the backend resolves deterministically:
```python
TOOL_REGISTRY = {
    "tool_a": "/api/v1/tools/a/consent/verify",
    "tool_b": "/api/v1/tools/b/policy/verify",
    "tool_c": "/api/v1/tools/c/cashflow",
    "tool_d": "/api/v1/tools/d/bcri",
    "tool_e": "/api/v1/tools/e/dossier",
    "mock_aa": "/api/v1/mock/aa",
    "mock_uli_dic": "/api/v1/mock/uli-dic",
    "mock_cbs": "/api/v1/mock/cbs",
}
```

| Agent Identifier | Lyzr Primitive & Model Tier | Permitted Inputs | Strict Authority & Boundaries |
| :--- | :--- | :--- | :--- |
| **`1. Case_Orchestrator_Agent`** | Manager Agent + SuperFlow DAG + Cognis Memory (Tier 1 Reasoning LLM) | Webhook trigger payload, Cognis `owner_id` memory, Tool A–E JSON outputs, Approval resolution events | Manages 8-step state transitions; selects `tool_name` from fixed `TOOL_REGISTRY`; writes only allowlisted `cognis_update` fields (requiring active consent for financial memory); enforces durable `Wait for Approval` at **Gate S1** and **Gate S8**. |
| **`2. Vernacular_Intake_&_Consent_Agent`** | Specialist Agent (Tier 2 Multilingual LLM + `VoiceAdapter`) | Kannada ASR transcripts, structured discovery slots, Tool A DPDP Rule 3 text, `/api/v1/mock/uli-dic` status | Conducts code-mixed Kannada intake; probes rolling hand loans and household draw; delivers standalone DPDP notice. **Boundary:** `consent_ready: true` indicates intake is ready for a consent request only—it **never** authorizes data access (Tool A is sole authority). |
| **`3. Document_Recovery_&_Evidence_Agent`** | Specialist Agent (Tier 3 Vision-OCR LLM + Deterministic Hybrid Fallback) | Uploaded *naap* ledger photo, vendor sewing-machine quotation, optional `fixture_id`, Python audit result | **Extraction & Coaching Only:** Extracts OCR text, GSTIN string, and ledger cash total, and generates Kannada retake instructions. **Deterministic Python (`gstin_validator.py`)** owns GSTIN checksum validation, UPI variance calculation, and final `PASS`/`FAIL`. |
| **`4. Scheme_Advisory_&_Dossier_Agent`** | Specialist Agent (Tier 1 Reasoning LLM — Strictly Tool B Gated) | Borrower profile, Tool C financials, Tool D BCRI, Tool B verified `eligible_schemes[]` & `disqualified_schemes[]` | Drafts Tab 1 **"What You Qualify For & Why"** explanations, TEV-DPR summary, Kannada KFS audio script, and Tab 2 guarantee narrative. **Hard Rule:** Agent 4 emits `claimed_citations[]` only—**Tool B is sole authority** for `verbatim_match` and blocks any explanation lacking a verified citation. |

**Runtime Schema Validation:** Every raw JSON response from Agents 1–4 is validated in `backend/schemas/agent_contracts.py` using `jsonschema` (`Draft202012Validator`) against the strict schemas in `AGENTS.md` §4.4, alongside Pydantic v2 models configured with `ConfigDict(extra="forbid")`.

### 3.2 SuperFlow Journaled DAG State Machine

Because Lyzr SuperFlow JS Code nodes carry a strict **10-second execution cap**, every deterministic calculation, temporal graph query, and WeasyPrint PDF render is executed via FastAPI HTTP Request / OpenAPI 3.1 Custom Tool nodes with API-key authentication and retry policies.

```text
[S0: Webhook Trigger] (case_id, owner_id, district, policy_as_of_date, voice_mode)
        |
        v
[S1: Agent 2 Kannada Discovery + Standalone DPDP Rule 3 Notice]
        |
        v
=== [GATE S1: DURABLE WAIT FOR APPROVAL — AA Purpose Code 103 Consent] ===
        |  (Resumes via POST /api/approvals/{approval_id}/resolve)
        v
[S2: Tool A Verify Consent] --(Revoked/Expired?)--> [S_HALT: Fail-Closed 403 + Cancel Attempt + Purge + Receipt]
        | (ACTIVE)
        v
[S2b: /api/v1/mock/aa (ReBIT DEPOSIT v1.1.3) + /api/v1/mock/uli-dic (Udyam/GSTIN)]
        |
        v
[S3: Agent 3 OCR Extraction -> Python GSTIN/UPI/PASS Gate] <---(Retry Loop: Agent 3 Kannada Retake Coach)---+
        |                                                                                                   |
        +--[Python FAIL: OCR conf < 0.75 OR GSTIN checksum invalid OR UPI var > 15%]------------------------+
        | (Python PASS)
        v
[S4: Tool C Deterministic Cashflow Synthesis, Nayak MPBF & Core DSCR (>= 1.40x)]
        |
        v
[S5: Tool B Temporal Policy Graph (as_of_date) + Agent 4 Draft + Tool B Verbatim & Linkage Gate]
        |
        v
[S6: Tool D BCRI (0-100) Scorer (core_dscr_raw + per-feature rounding) + Counterfactuals]
        |
        +---(Tier 3 Coaching: Rekha)---> [Persist Allowlisted Milestones in Cognis]
        |                                       |
        |                                       +--(Simulated +7d Trigger)--> [S_NUDGE: Scenario 4 Kannada Follow-Up]
        | (Tier 1 / Tier 2 Bank-Ready: Savitha)
        v
[S7: Tool E Compile Dossier (2 Downloads [PDF, XLSX] + 3 UI Cards + 15-Checklist + DIC Hand-Off)]
        |
        v
=== [GATE S8: DURABLE WAIT FOR APPROVAL — Kannada KFS Audio + PDF + OTP Verification] ===
        |  (Resumes via POST /api/approvals/{approval_id}/resolve)
        v
[S9: RBI Para 6 Multi-Lender Selection -> /api/v1/mock/cbs SANDBOX Submission Receipt]
```

### 3.3 Explicit SQLite Persistence Configuration & Cognis Memory Partitioning

* **Environment Variable (`backend/config.py`):** Reads `SQLITE_DB_PATH` from `.env`.
  * **Local Dev Default:** `./backend/tmp/bharatcredit.db`
  * **Railway Production:** `SQLITE_DB_PATH=/data/bharatcredit.db` with a **Railway Persistent Volume mounted at `/data`**.
* **Volume Unavailability & Fail-Safe Behavior:** On startup, `state_store.py` verifies that the parent directory of `SQLITE_DB_PATH` is writable and initializes `consent_store` and `re_compliance_audit_log` in `WAL` mode. If `/data` is unavailable or read-only in production, the service logs a `CRITICAL` alert and fails closed (`503 SERVICE_UNAVAILABLE`) on all consent-gated routes rather than silently falling back to ephemeral container storage where consent revocations could vanish on restart.
* **Backup & Recovery:** Before major demos/deploys, run `sqlite3 /data/bharatcredit.db ".backup '/data/bharatcredit.bak'"` (or trigger a Railway volume snapshot). Recovery restores the `.bak` file to `SQLITE_DB_PATH`.

| Store & Namespace | Stored Fields | Retention & Revocation Behavior |
| :--- | :--- | :--- |
| **Cognis Financial & Case Memory** (`namespace: "bharatcredit_case_financials"`, keyed by `owner_id` + `case_id`) | Strictly allowlisted fields only (see `AGENTS.md` §4.4): `case_stage`, `informal_debt_detected`, `pending_milestones[]`, `target_loan_inr`. **Zero raw documents, zero Aadhaar/PAN/mobile PII.** Requires active Tool A consent before financial writes. | Persisted across sessions to power **Scenario 4 (`+7d` nudge)**. **Hard-purged immediately** when Tool A executes `revoke-purge` in **Scenario 2**. |
| **RE Non-Financial Compliance Audit Log** (`re_compliance_audit_log` SQLite table in `state_store.py`) | `audit_event_id`, `case_id_hash`, `consent_artefact_id`, `event_type` (`CONSENT_GRANTED`, `CONSENT_REVOKED`, `PURGE_COMPLETED`), `timestamp_ist`, `erasure_receipt_id`. **Zero PII, zero balances, zero transactions.** | Retained for `365 days` (`re_audit_log_retention_days: 365`) exclusively for the Regulated Entity's statutory audit trail. |

---

## 4. Deterministic Microservices Specification (FastAPI Tools A–E & `mock_dpi.py`)

All services live inside one clean FastAPI application (`backend/main.py`) exposing auto-generated OpenAPI 3.1 specs at `/openapi.json` for zero-friction Lyzr Custom Tool import, and mounting `frontend/` via `StaticFiles(directory="frontend", html=True)` at `/` (registered after all `/api/v1/*` and `/health` routes).

### 4.1 Tool A: `Consent_&_DPDP_Purge_Enforcer` (`backend/tools/tool_a_consent.py`)

* **`POST /api/v1/tools/a/consent/verify`**
  * **Validation Logic:** Confirms `consent_artefact_id` exists in persistent SQLite `consent_store`, `status == "ACTIVE"`, `expires_at > now_ist`, `purpose_code == "103"` (rejects deprecated `PC004`/`PC005`), `fetch_type == "ONETIME"`, and validates Sahamati v2.2.0 flags (`CC016_revocable: true`, `CC017_data_life_separated: true`, `CC032_no_wrapper_consent: true`).
  * **Fail-Closed Guard:** If `status == "REVOKED"` or expired, raises `HTTPException(status_code=403, detail={"error_code": "CONSENT_REVOKED", "message": "Borrower revoked consent; all financial data purged per RBI Para 12.ii/13.i."})`.
* **`POST /api/v1/tools/a/consent/revoke-purge`**
  * **Idempotent, Fail-Closed Execution Sequence:**
    1. **Mark `REVOKED` Immediately:** Update persistent SQLite `consent_store[consent_artefact_id].status = "REVOKED"`. If already `REVOKED` and `purge_completion_status == "COMPLETED"`, return the existing `erasure_receipt_id` idempotently.
    2. **Fail-Closed Backend Boundary & Late-Response Protection:** Reject every subsequent financial tool call against the SQLite consent store with `403 CONSENT_REVOKED`, and discard any late/in-flight webhook or agent responses arriving for the revoked `case_id` / `session_id`.
    3. **Explicit SuperFlow Cancellation Attempt:** Trigger the Lyzr SuperFlow cancellation webhook with explicit failure handling (logging `superflow_cancel_status: "CANCELLED"` or `"CANCEL_FAILED_BLOCKED_AT_BACKEND"`). Because an API cancellation request cannot guarantee instant erasure from an already-running external LLM provider's transient context, BharatCredit does **not** claim external transient-context deletion—the fail-closed backend is the primary security boundary.
    4. **Purge Local Financial Data:** Delete `rebit_raw_store[case_id]` and `ocr_image_store[case_id]` from memory/disk.
    5. **Purge Cognis Financial Memory:** Call `cognis_client.purge_financial_facts(owner_id, case_id)` with exponential backoff (up to 3 retries). If Cognis deletion fails after retries, set `purge_completion_status = "PARTIAL_RETRY_PENDING"`, keep fail-closed blocking active, do **not** issue a final `erasure_receipt_id`, and return HTTP `503` with retry metadata.
    6. **Confirm Completion & Log RE Audit Event:** Once all BharatCredit-controlled deletions confirm, set `purge_completion_status = "COMPLETED"` and write the minimal non-financial record to SQLite `re_compliance_audit_log` (`re_audit_log_retention_days = 365`).
    7. **Issue Erasure Receipt:** Return `{ "purge_completion_status": "COMPLETED", "purged_stores": ["rebit_raw", "ocr_images", "cognis_financial_facts"], "superflow_cancel_status": "...", "erasure_receipt_id": "ER-...", "timestamp_ist": "...", "re_audit_log_retention_days": 365 }`.

### 4.2 Tool B: `Temporal_Graph_&_Verbatim_Citation_Checker` (`backend/tools/tool_b_policy.py`)

* **Temporal Graph Data Model (`data/policy_graph/schemes_temporal_graph.json` loaded into NetworkX `DiGraph`):**
  * **Node Types:** `CGFMU_PRE_NOV2026`, `CGFMU_POST_NOV2026`, `PMMY_KISHORE`, `RBI_COLLATERAL_FREE_20L`, `CGTMSE_CGS1_WOMEN_90`, `STAND_UP_INDIA_2026`, `CCME_5L_CARD`, `PMEGP_2_0_CONDITIONAL`, `BUDGET_2CR_UNNOTIFIED`.
  * **Directed & Symmetric Edges:**
    * `[:SUPERSEDES {effective_date: "2026-11-11", authority: "PIB_PRID_2334976"}]` connecting `CGFMU_POST_NOV2026` $\rightarrow$ `CGFMU_PRE_NOV2026`.
    * **Symmetric `[:MUTUALLY_EXCLUSIVE_WITH]`:** Represented with **reciprocal directed edges** (`CGTMSE_CGS1_WOMEN_90 -> CGFMU_*` AND `CGFMU_* -> CGTMSE_CGS1_WOMEN_90`, citing `CGTMSE_CGS1_CLAUSE_III_AND_NCGTC_FAQ_Q42`).
* **Two-Stage Verification & Linkage Gate (`POST /api/v1/tools/b/policy/verify`):**
  1. **Stage 1 — Deterministic Eligibility Predicates & Source-Version Resolution:** Resolves active `SchemeVersion` nodes where `effective_from <= policy_as_of_date` and evaluates human-reviewed Python eligibility predicates.
  2. **Stage 2 — Authoritative Verbatim Quote-Presence & Linkage Check:** Normalizes whitespace/line-breaks on each claimed `excerpt` and searches directly inside `citations/texts/{circular_id}.txt`. Tool B is the **sole authority** setting `verbatim_match = (normalize(excerpt) in normalize(source_text))`, and enforces the **Citation-to-Explanation Invariant**: every displayed eligibility or disqualification explanation must link to at least one `claimed_citations[]` entry with `verbatim_match == True`; an empty `claimed_citations[]` array blocks rendering.

### 4.3 Tool C: `Cashflow_&_Nayak_Reconciliation_Engine` (`backend/tools/tool_c_cashflow.py`)

Endpoint: `POST /api/v1/tools/c/cashflow`. Executes purely deterministic NumPy/Python math with zero LLM involvement:

1. **ReBIT `DEPOSIT` Ingestion & De-Noising:** Filters `mode == "UPI"`, strips self-transfers and 72-hour bidirectional round-tripping pairs (`abs(credit - debit) / max(credit, debit) < 0.05`).
2. **Physical Capacity Cap & Cash Synthesis:**
   $$C_m^{\text{phys}} = \frac{\text{Cloth Spend}_m}{0.40}, \quad R_m^{\text{synth}} = R_m^{\text{UPI}} + \min\!\left(\lambda_{\text{trust}} \cdot R_m^{\text{ledger\_cash}},\; \max\!\left(0,\; C_m^{\text{phys}} - R_m^{\text{UPI}}\right)\right)$$
3. **Deseasonalized Growth Cap, Projected Turnover & Nayak Committee Working Capital:**
   $$g_{\text{capped}} = \min\!\left(\max\!\left(0,\; \left(\frac{\bar{R}_{\text{deseas, H2}}}{\bar{R}_{\text{deseas, H1}}}\right)^2 - 1\right),\; 0.10\right)$$
   $$\text{Projected Annual Turnover} = \left(\sum_{m=1}^{12} R_m^{\text{synth}}\right)(1 + g_{\text{capped}})$$
   $$\text{MPBF}_{\text{Nayak}} = 0.20 \times \text{Projected Annual Turnover}, \quad \text{Borrower WC Margin} = 0.05 \times \text{Projected Annual Turnover}$$
   *(For Savitha: `1,446,800.00 * 1.086 = 1,571,224.80` $\rightarrow$ `MPBF_Nayak = 314,244.96`, `Borrower WC Margin = 78,561.24`.)*
4. **Canonical Amortizing EMI & Strict Core DSCR Gate ($\ge 1.40\times$):**
   * **Composite Loan Modeling Rule:** The **entire composite loan** ($P = ₹3,00,000$ for Savitha; $P = ₹2,40,000$ for Rekha right-sized) is modeled as a single **36-month fully amortizing facility** at $11.0\%$ p.a. indicative PSB rate:
   $$\text{EMI} = P \cdot \frac{r(1+r)^n}{(1+r)^n - 1} \quad \left(r = \frac{0.11}{12},\; n = 36\right), \quad \text{Annual Debt Service} = 12 \times \text{EMI} = I_{\text{annual}} + P_{\text{annual}}$$
   $$\text{DSCR}_{\text{core}} = \frac{\sum_{m=1}^{12}\left(R_m^{\text{synth}} - E_m^{\text{opex}}\right) - I_{\text{informal, existing}} - \text{Draw}_{\text{owner}} - \text{Tax}}{12 \times \text{EMI}} \ge 1.40$$
   * **Floating-Point Precision Contract:** Tool C returns both **`core_dscr_raw`** (`1.51706...` for Savitha) and **`core_dscr`** (`1.52`), plus `net_operating_margin_raw = (operating_ebitda - informal_debt_interest) / r_synth` (`0.2604368...` for Savitha). Tool D consumes `core_dscr_raw` and `net_operating_margin_raw`.

### 4.4 Tool D: `BCRI_Scorecard_&_Counterfactual_Engine` (`backend/tools/tool_d_bcri.py`)

Endpoint: `POST /api/v1/tools/d/bcri`.

* **Feature Scoring Functions & Exact Rounding Contract:**
  * **Linear Features (`x2, x3, x4, x6, x7, x8, x9, x10, x11`):** $s_i(x_i) = w_i \cdot \text{clip}((x_i - a_i)/(b_i - a_i), 0, 1)$
  * **Inverted Linear Feature (`x1`, $a_1 = 0.60, b_1 = 0.10, w_1 = 10$):** $s_1(x_1) = 10 \cdot \text{clip}((0.60 - x_1)/0.50, 0, 1)$
  * **Locked `x3` Numerator (`Net Operating Margin`, $w_3 = 8$):** `x3 = (operating_ebitda - informal_debt_interest) / r_synth` (`376,800 / 1,446,800 = 0.2604368...` $\rightarrow$ `4.81` pts for Savitha).
  * **Piecewise Discrete Feature (`x5`, $w_5 = 8$):** `0` $\rightarrow$ `8.00`; `1` $\rightarrow$ `4.40`; `2` $\rightarrow$ `1.60`; $\ge 3$ $\rightarrow$ `0.00`.
  * **Bureau / Neutral NTC (`x12`, $w_{12} = 8$):** $s_{12}(x_{12}) = 8 \cdot \text{clip}(x_{12}, 0, 1)$.
  * **Mandatory Per-Feature Rounding Rule:** $\text{BCRI} = \text{round}(\sum_{i=1}^{12} \text{round}(s_i(x_i), 2), 2)$ (locks Savitha at **`78.64`**, Population Median at **`53.26`**, Rekha T0 at **`46.01`**).
* **Hard Demographic Blindness:** Request schema `BCRIInput` (`extra="forbid"`) strictly rejects `gender`, `caste`, `religion`, and `district`.
* **Gapless Tier Decision Gate (Evaluated on Unrounded `core_dscr_raw`):**
  * `TIER_1_BANK_READY`: $\text{BCRI} \ge 68.0$ **AND** `core_dscr_raw` $\ge 1.40$
  * `TIER_2_MANUAL_REVIEW`: $55.0 \le \text{BCRI} < 68.0$ **AND** `core_dscr_raw` $\ge 1.40$
  * `TIER_3_COACHING`: $\text{BCRI} < 55.0$ **OR** `core_dscr_raw` $< 1.40$

### 4.5 Tool E: `Dossier_&_Checklist_Compiler` (`backend/tools/tool_e_dossier.py`)

Endpoint: `POST /api/v1/tools/e/dossier` (internal JSON payload for UI cards, 15-item checklist, and audit drawer) + **strictly 2 live downloadable file endpoints**:
1. **Downloadable File 1:** WeasyPrint Noto Sans Kannada RBI KFS & APR PDF (`GET /api/v1/tools/e/download/kfs/{case_id}.pdf`).
2. **Downloadable File 2:** OpenPyXL 3-sheet CMA / Nayak WC & Guarantee Election Excel Workbook (`GET /api/v1/tools/e/download/cma/{case_id}.xlsx`).
3. **3 Printable UI Card Payloads:** `tev_dpr_card`, `net_worth_card`, `udyam_dic_card`.
4. **15-Item Applicant/Statutory Checklist Table** + **Amortizing Credit-Cost P&L Calculator** (`POST /api/v1/economics/pnl`).

### 4.6 Consolidated Sandbox Mock Router (`backend/routers/mock_dpi.py`)

Every response includes `"sandbox_badge": "SANDBOX / SIMULATED"` at the root level:
* `POST /api/v1/mock/aa` — Verifies Tool A consent first; returns synthetic ReBIT `DEPOSIT` v1.1.3 fixture or HTTP `403 CONSENT_REVOKED`.
* `POST /api/v1/mock/uli-dic` — Runs deterministic 15-char GSTIN checksum (`gstin_validator.py`) and returns Udyam status / simulated DIC routing ID.
* `POST /api/v1/mock/cbs` — Returns RBI Para 6 unbiased multi-lender matrix and accepts Gate S8 OTP-approved sandbox submission (explicitly labeled as a prototype receipt, not an actual loan sanction).

---

## 5. Split Client/Server Kannada Voice Architecture

Browser Web Speech API (`window.SpeechRecognition` / `window.speechSynthesis`) executes strictly in **Frontend JS** (`frontend/js/voice_client.js`), while `backend/services/voice_adapter.py` handles `LIVE_BHASHINI` ($3.5\text{s}$ timeout returning `USE_BROWSER_WEB_SPEECH`) and `DEMO_CACHED_AUDIO` ($<200\text{ ms}$). If Browser Web Speech is unsupported or mic permission is denied, `voice_client.js` degrades cleanly to `DEMO_CACHED_AUDIO` + text input.

---

## 6. Stitch Frontend Architecture & API Binding Contract

Stitch designs `frontend/DESIGN.md` and exports clean, responsive **vanilla HTML/CSS/JS** strictly matching `prd.md` §7. FastAPI mounts `frontend/` at `/` via `StaticFiles(directory="frontend", html=True)` inside the same Railway container so all `/api/v1/*` requests are same-origin. Tab 2's two bar charts (BCRI Attribution and Offline Fairness DIR) use **locally bundled, pinned Chart.js (`frontend/assets/vendor/chart.umd.min.js`)** so offline venue replay works with zero external internet dependency.

### 6.1 Client State Store (`frontend/js/state.js`)

```json
{
  "active_tab": "TAB_1_FACILITATOR",
  "persona_id": "SAVITHA",
  "missing_udyam_toggle": false,
  "policy_as_of_date": "2026-11-15",
  "voice_mode": "LIVE_BHASHINI",
  "consent_status": "PENDING",
  "consent_artefact_id": null,
  "pending_approval_id": null,
  "selected_guarantee": "CGTMSE_WOMEN_90",
  "roi_calibration_badge": "MODELED (PENDING FIELD CALIBRATION)",
  "connectivity_mode": "LIVE_CLOUD",
  "api_base_url": ""
}
```
*(In `LOCAL_REPLAY` mode, `api_base_url` resolves explicitly to `http://localhost:8000`.)*

---

## 7. Offline Reproducible Synthetic Fairness Pipeline (`scripts/fairness_audit.py`)

Runs offline ($N = 2,000$, `seed = 42`) with injected rural revenue deflation ($-35\%$), rural seasonal variance inflation ($+40\%$), and higher rural/women NTC share ($65\%$ vs. $30\%$). Writes `data/generated/fairness_audit_results.json` served via `GET /api/v1/economics/fairness-audit` to render 1 local Chart.js bar chart on Tab 2 with the mandatory synthetic-pipeline disclaimer.

---

## 8. Infrastructure, Containerization, Verification & Venue Failover

### 8.1 Root Dockerized Full-Stack Deployment (`Dockerfile` & Standalone `.dockerignore` at Repo Root)

Placing `Dockerfile` and the standalone `.dockerignore` file at the repository root packages FastAPI (`backend/`), Stitch UI (`frontend/`, including local Chart.js), fixtures (`data/`), primary statutory texts (`citations/`), and sanitized offline trace captures (`lyzr/sample_traces/`) into a single Railway container.

```dockerfile
FROM python:3.11-slim

# Verified Debian Bookworm WeasyPrint + Pango/HarfBuzz + Noto font packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 \
    libffi-dev libjpeg-dev libopenjp2-7-dev fontconfig fonts-noto-core \
    && rm -rf /var/lib/apt/lists/*

# Bundle Google NotoSansKannada-Regular.ttf & Bold.ttf directly inside container
COPY backend/assets/fonts /usr/share/fonts/truetype/noto-kannada
RUN fc-cache -fv

WORKDIR /app

# Use requirements.txt during active dev; build with --build-arg REQ_FILE=requirements.lock at T4.1 Freeze
ARG REQ_FILE=requirements.txt
COPY ${REQ_FILE} ./requirements_install.txt
RUN pip install --no-cache-dir -r requirements_install.txt

COPY backend/ ./backend/
COPY frontend/ ./frontend/
COPY data/ ./data/
COPY citations/ ./citations/
COPY lyzr/sample_traces/ ./lyzr/sample_traces/

EXPOSE 8000
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Standalone Root `.dockerignore` (Commit as an actual file at repo root alongside `Dockerfile`):**
```text
# Git & Secrets
.git/
.gitignore
.env
.env.local
.env.*
*.pem
*.key
*.p12
secrets/
credentials.json
token.json
mcp_config.json
mcp_secrets.json
*notebooklm*auth*
.notebooklm-mcp/

# Raw Field PII, Uploads & Ephemeral Caches
raw_field_interviews/
field_raw/
pii_local/
unredacted/
private_notes/
backend/tmp_uploads/
uploads/
ephemeral_cache/

# Raw Audio (whitelist curated synthetic demo clips)
*.mp3
*.wav
*.m4a
*.ogg
*.aac
!backend/assets/demo_audio/*.mp3
!backend/assets/demo_audio/*.wav

# Runtime, Build, DB & Dev Artifacts
backend/tmp/
tmp/
output/
*.sqlite
*.sqlite3
*.db
*.log
__pycache__/
*.py[cod]
.venv/
venv/
env/
.pytest_cache/
.mypy_cache/
.ruff_cache/
node_modules/
wiki/
submission/
tests/
```

### 8.2 Automated Verification & Release Gate Suite

1. **Golden Unit & Contract Suite (`pytest tests/ -v`):** Locks Tool A (`403 CONSENT_REVOKED`, late-response discard, idempotent receipt), Tool B (`2026-11-01` vs. `2026-11-15`, symmetric exclusivity, authoritative verbatim match & citation-to-explanation linkage), Tool C (`1.52x`/`1.77x`/`1.26x`, `core_dscr_raw`, Nayak `314,244.96` & 5% margin `78,561.24`), Tool D (`78.64`, `53.26`, `46.01 -> 60.68 -> 69.66`, gapless tier boundaries), Tool E (PDF/Excel/DIC), and Agent 1–4 strict JSON Schema validation.
2. **Kannada Typography Check (`python scripts/verify_kannada_pdf.py`):** Verifies clean *ottakshara* shaping.
3. **Lyzr Integration Smoke Test (`python scripts/smoke_test_lyzr.py`):** Verifies webhook + 60s `Wait for Approval` resolution + Traces.
4. **Mandatory Artifact & Secondary-Source Linter (`scripts/lint_artifacts.sh` — Inverted Exit Code):**
   ```bash
   #!/usr/bin/env bash
   set -euo pipefail
   if grep -Ern "span_|start_span|end_span|scribd\.com|wikipedia\.org|ideagurusolutions|igecorner\.com|yuverse\.ai|visual_element_|audit-proof|zero hallucinations" wiki/ backend/templates/ frontend/ data/ README.md; then
     echo "LINT FAIL: Forbidden strings or secondary URLs detected."
     exit 1
   else
     echo "LINT PASS: Zero forbidden strings detected."
     exit 0
   fi
   ```

### 8.3 Honest Venue Failover Architecture (27 December — Bangalore Main Palace)

| Failover Tier | Trigger Condition | Runtime Configuration | Required On-Screen Badge |
| :--- | :--- | :--- | :--- |
| **Tier 1 — Primary Live Plan B (Wi-Fi Congestion)** | Venue Wi-Fi stalls or drops packets | Dedicated dual-SIM **5G mobile hotspot** running live Lyzr SuperFlow + live Traces + Railway FastAPI; flip header Voice Switcher to `DEMO_CACHED_AUDIO` if Bhashini exceeds $3.5\text{s}$. | `SANDBOX / SIMULATED` + `VOICE: DEMO_CACHED_AUDIO` |
| **Tier 2 — Total Signal Blackout Fallback** | Both venue Wi-Fi and cellular 5G fail completely | Switch frontend `connectivity_mode` to `LOCAL_REPLAY` (`http://localhost:8000`): serves local Docker FastAPI deterministic Tools A–E + locally bundled Chart.js + `DEMO_CACHED_AUDIO` + bundled `lyzr/sample_traces/`. Must be tested end-to-end with external internet disabled. | **`RECORDED LYZR TRACE REPLAY (OFFLINE FALLBACK)`** |