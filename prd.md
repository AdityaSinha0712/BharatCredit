# Product Requirements Document (PRD): BharatCredit

**Verified Agentic MSME Underwriting & Scheme Eligibility Co-Pilot**

| Field | Specification |
| :--- | :--- |
| **Product Name** | BharatCredit |
| **Event & Track** | TECH4BHARAT: A GAVS Hackathon — Theme 03: MSME Finance & Compliance |
| **Problem Statement** | 3.2: *"Viable small businesses cannot reach formal credit or the schemes meant for them"* (Agentic AI) |
| **Target Vertical Slice** | Peri-urban Tailoring & Boutique micro-enterprises in Bengaluru Rural & Ramanagara seeking a ₹3.0 lakh PMMY Kishore composite loan (₹1.80L Term Loan + ₹1.20L Working Capital) |
| **Regulatory Role** | Hackathon prototype **modeled on** an RBI-Compliant Lending Service Provider (LSP) architecture operating under Regulated Entity (RE) oversight *(not a live authorized or contracted lending operation; a completed prototype workflow does **not** constitute an actual loan sanction or credit disbursement)* |
| **Build Milestones** | Walking Skeleton Gate: **4 Dec 2026** \| Prelim Freeze: **12 Dec 2026** \| Submission: **13 Dec 2026** \| Grand Finale: **27 Dec 2026** (Bangalore Main Palace) |
| **Workflow Integration** | Grounded via **NotebookLM MCP** (`/citations`) $\rightarrow$ synthesized in **Obsidian LLM Wiki** $\rightarrow$ decomposed & built via **Antigravity + GSD** $\rightarrow$ UI generated via **Stitch** (`DESIGN.md` + HTML/CSS) |
| **Document Status** | Locked Final Baseline for 13 December Prototyping Freeze (v1.3 — Post-Audit Hardened) |

---

## 1. Executive Summary & Problem Statement

Viable Indian micro-enterprises—such as peri-urban tailors, fabricators, dairy units, and SHG-run businesses—generate steady digital (UPI) and cash turnover yet miss **70% to 80%** of central and state credit schemes they legally qualify for (PMMY/MUDRA, CGTMSE, Stand-Up India, PMEGP, CCME). Formal loan applications require **15 to 20 documents** and months of branch follow-up. Informal middlemen extract **10% to 15%** cuts for boilerplate paperwork, and without ITRs or audited financials, viable entrepreneurs fall back on informal moneylenders charging **24% to 36% p.a.** Simultaneously, bank branches lose thousands of officer hours annually chasing incomplete, unverified files.

**BharatCredit** solves both sides of this failure through a verified, consent-first agentic underwriting workflow:
1. **For Borrowers & Facilitators (Tab 1):** A Kannada-first voice intake and document-recovery co-pilot that captures UPI cashflows (via consented ReBIT Account Aggregator payloads) and handwritten *naap* ledgers, transparently explains **"What You Qualify For & Why"** with verbatim primary-source citations (including why certain schemes are disqualified), routes missing Udyam registrations to jurisdictional District Industries Centres (DICs), reads out an RBI-compliant Kannada Key Fact Statement (KFS), and requires explicit borrower OTP approval before any sandbox submission.
2. **For Bank Branches & NBFCs (Tab 2):** A deterministic underwriting and portfolio co-pilot that delivers bank-ready dossiers (strict Core DSCR net of informal interest and household draw, transparent 0–100 BCRI scorecard, mutually exclusive CGTMSE vs. CGFMU guarantee election incorporating the 11 November 2026 CGFMU revision, downloadable Kannada KFS PDF + CMA/Guarantee Excel, and an amortizing credit-cost P&L / officer-capacity calculator).

### 1.1 Institutional Stakeholders Addressed (Problem 3.2 Closure)

| Stakeholder | Pain Point Today | How BharatCredit Closes the Loop |
| :--- | :--- | :--- |
| **1. Bank Branches & NBFCs** | High processing cost on incomplete files; fear of cash diversion, unverified cash turnover, and policy misapplication. | **Tab 2 Branch Manager Co-Pilot:** Pre-validated dossiers cut modeled officer hours from $11.50\text{ hrs}$ (clean) / $8.25\text{ hrs}$ (stalled) to $1.65\text{ hrs}$, freeing **4,984.8 hrs/yr** per hub branch. |
| **2. District Industries Centres (DICs) & Scheme Agencies** | Informal micro-enterprises lack Udyam registration needed for CGTMSE 90% women cover and CCME cards. | **Active DIC Hand-Off Trigger:** Missing Udyam auto-generates a pre-filled Udyam (NIC-2008 `14105`) or SIDBI UAP draft routed to Bengaluru Rural (Devanahalli) or Ramanagara DIC, paired with a Zero-Delay CGFMU fallback banner. |
| **3. Business Correspondents (BCs) & JanAI Facilitators** | Informal brokers charge borrowers 10–15%; formal BCs lack tools to package cashflow files profitably. | **Tab 1 Guided Workflow & Formal RE Payout:** Zero borrower fee (RBI Para 9.iv); RE pays formal facilitator origination (₹800/file) and curing milestones (₹200/graduation), supporting ₹11,100–₹29,500/month livelihoods. |
| **4. SHG Federations** | Village women lack trusted digital intermediaries and formal graduation paths. | **Phase 1–2 Distribution & Trust Channel:** Trained Karnataka Stree Shakti / NRLM SHG Bank Sakhis operate Tab 1; SHG ₹10L–₹20L CGFMU group loans are mapped to the Phase 2 RBIH ULI MoRD NRLM roadmap. |

### 1.2 Mandatory Ground-Truth Field Validation Requirement

Before the 13 December submission, the product must replace desk baselines for Problem Statement 3.2's **six official field questions (Q1–Q6)** plus the separately requested lender cost investigation (**derived validation metric Q7**: *"Every incomplete file costs a lender time. Find out how much."*) with anonymized, consent-redacted quotes and metrics from four local Bengaluru Rural / Ramanagara interviews (1 home-based woman tailor, 1 boutique owner, 1 bank credit officer / AMA banking mentor, and 1 BC/CSC facilitator), specifically calibrating:
* **Primary Metric #1 (Q3):** Local informal agent fee (rupees and percentage cut) and actual work performed.
* **Primary Metric #2 (Derived Q7):** Credit officer hours spent on a stalled vs. clean ₹3.0 lakh PMMY Kishore file (updating Tab 2's ROI sliders from `MODELED (PENDING FIELD CALIBRATION)` to `FIELD-CALIBRATED (NOV–DEC 2026)`).

---

## 2. Product Goals, Journey Definitions & Success Criteria

### 2.1 Definition of Journey Success
* **Successful Borrower Journey (Tab 1):** The borrower completes Kannada voice discovery, grants explicit Purpose Code `103` consent (and can revoke/purge it at any moment), resolves any document defect via guided Kannada retake, understands eligible and disqualified schemes with plain-language citations, receives a readable Noto Sans Kannada KFS PDF + audio summary, and either submits a sandbox application via Gate S8 OTP approval (Tier 1/2) or receives a concrete 3–6 month counterfactual coaching plan (Tier 3).
* **Successful Lender Journey (Tab 2):** The credit officer receives a reconciled, zero-diversion underwriting dossier with strict Core DSCR ($\ge 1.40\times$ on `core_dscr_raw`), additive BCRI explainability, verbatim-verified policy citations, a mutually exclusive CGTMSE/CGFMU guarantee election, 2 downloadable artifacts (KFS PDF + CMA Excel), and an interactive amortizing branch P&L view—cutting file-review time without bypassing statutory controls.
* **Non-Sanction Boundary:** Completing the prototype workflow, generating a Kannada KFS preview, or receiving a sandbox submission receipt **never** represents an actual bank loan sanction, binding credit offer, or live fund disbursement. This distinction must be displayed clearly across the UI, KFS PDF header/footer, and submission receipt.

### 2.2 Measurable Success Targets (13 December Prototype Freeze)

| Dimension | Measurable Success Target |
| :--- | :--- |
| **Agentic Autonomy & Safety** | All **4 Lyzr agents** + **5 deterministic FastAPI tools (Tools A–E)** + **1 consolidated `mock_dpi.py` router** execute end-to-end across all **4 stress-test scenarios** with live Lyzr Agent Studio Traces and durable `Wait for Approval` gates (S1 & S8). |
| **Citation Integrity** | **100%** of displayed eligibility claims and disqualifications link to at least one verified primary-source citation passing Tool B's deterministic eligibility predicates and **Verbatim Substring Checker** against archived primary statutory PDFs in `/citations`. Zero secondary-source URLs. |
| **Consent & Privacy Enforcement** | One-tap revocation marks consent `REVOKED` (fail-closed), issues an explicit SuperFlow cancellation attempt (`S_HALT`), discards any late responses from the revoked session, purges raw ReBIT payloads, OCR images, and Cognis financial memories, returns HTTP `403 CONSENT_REVOKED` on retry, and issues a timestamped Erasure Receipt only after deletion completes. |
| **Underwriting Defensibility** | Tool C enforces strict Core DSCR ($\ge 1.40\times$ on `core_dscr_raw`) net of informal interest and household draw, flags omitted-interest false-pass inflation ($1.77\times$ vs. $1.52\times$), and mandates 100% direct-to-vendor NEFT for Term Loan end-use. |
| **Vernacular Accessibility** | Kannada voice intake/readout functions via backend `LIVE_BHASHINI` / `DEMO_CACHED_AUDIO` + frontend Browser Web Speech API fallback (auto-failover at $> 3.5\text{s}$), and Tool E exports a WeasyPrint PDF with uncorrupted Noto Sans Kannada *ottakshara* conjunct rendering. |
| **Lender Economic Credibility** | Tab 2 leads with conservative single-cohort amortizing branch value (**₹44.30L–₹45.16L/branch/yr** combining ₹33.86L/yr officer capacity freed + ₹10.44L–₹11.30L net credit profit at 4.00% NPA stress) and enforces mutually exclusive Either/Or CGTMSE vs. CGFMU selection. |
| **Transparency & Honesty** | 100% of synthetic profiles, mocked DPI routes, and uncalibrated assumptions carry visible disclosure badges (`ILLUSTRATIVE (SYNTHETIC)`, `SANDBOX / SIMULATED`, `MODELED`, `PROTOTYPE — NOT AN ACTUAL LOAN SANCTION`). |

---

## 3. Scope Definition & Hard Cut List (13 Dec Build Freeze)

To guarantee a production-shaped vertical slice built by four students during December exams, scope is strictly partitioned. **Antigravity and GSD must never expand into the Cut / Deferred column.**

| Layer | Mandatory In-Scope Build (Hard Freeze: 12 Dec 2026) | Explicitly Out-of-Scope (Deferred to Post-Hackathon Roadmap) |
| :--- | :--- | :--- |
| **Vertical & Personas** | Peri-urban Tailoring & Boutique units (Bengaluru Rural / Ramanagara); 2 synthetic test fixtures: **Savitha** (Tier 1) and **Rekha** (Tier 3 Coaching). | KMF/Nandini dairy units, metal fabricators, live SHG/LokOS group-loan API integration. |
| **Frontend (Stitch)** | **1 unified responsive web app** (vanilla HTML/CSS/JS + locally bundled pinned Chart.js, served by FastAPI `StaticFiles` at `/`) with a Role Switcher between **Tab 1** and **Tab 2**. | Separate standalone Branch Manager app, React/JSX bundler overhead, CDN-only chart dependencies, native WhatsApp Business API bot, offline SQLite PWA sync. |
| **Voice Stack** | Kannada-primary voice intake, retake coaching, and KFS audio via backend `LIVE_BHASHINI` & `DEMO_CACHED_AUDIO` paired with frontend **Browser Web Speech API** (`FALLBACK_ASR_TTS`) auto-failover. | Local Whisper-small / PyTorch runtimes; Hindi and remaining 20 Bhashini scheduled languages. |
| **Dossier & Documents** | **Strictly 2 live downloadable files** from Tool E: (1) WeasyPrint Noto Sans Kannada RBI KFS & APR `.pdf`, (2) OpenPyXL 3-sheet CMA / Nayak WC & Guarantee Election `.xlsx`; plus **3 printable UI cards** (Zero-Diversion TEV-DPR summary, Net-Worth summary, Udyam/DIC draft) and **15-item statutory checklist table** driven by Tool E's internal JSON API response. | >2 downloadable file pipelines; exporting raw JSON as a 3rd downloadable file; generating fake templates for 15 government-issued IDs/certificates (Aadhaar, PAN, caste/rural certificates). |
| **Agents, Policy & Scoring** | 4 Lyzr agents (Agent Studio + SuperFlow + Cognis + Safe/Responsible AI) + 5 deterministic FastAPI tools (A–E); Temporal Policy Graph (`2026-11-01` vs. `2026-11-15` CGFMU revision + Stand-Up India cited disqualification); 12-feature BCRI (0–100 heuristic priors) + Rekha 3–6M counterfactuals; offline `scripts/fairness_audit.py` ($N=2,000$, `seed=42`) serving static JSON + 1 chart. | Runtime fairness microservice; Phase 2 empirical ML PD model (MC-LightGBM + Venn-Abers calibration — strictly deferred until partner lenders accrue $\ge 5,000$ live loans with 12-month 90+ DPD outcomes). |
| **DPI Integrations** | **1 consolidated FastAPI mock router (`mock_dpi.py`)** visibly badged `SANDBOX / SIMULATED` with 3 routes: `/api/v1/mock/aa` (ReBIT `DEPOSIT` v1.1.3), `/api/v1/mock/uli-dic`, `/api/v1/mock/cbs`. | Separate standalone mock microservices; live RBIH ULI OAuth2/mTLS, live Sahamati FIU onboarding, live JanSamarth BRE APIs. |

---

## 4. User Personas & Canonical Synthetic Test Fixtures

### 4.1 Primary User Roles
1. **Micro-Enterprise Borrower (Kannada-First):** Semi-urban woman tailor with steady UPI QR inflows and handwritten *naap* measurement/order ledgers, no ITR/GSTIN, and low literacy in English banking jargon.
2. **JanAI Facilitator / BC / SHG Bank Sakhi (Tab 1 Operator):** Assisted-mode local operator guiding borrowers through voice intake, document capture, consent comprehension, and DIC/Udyam hand-off.
3. **Branch Manager / MSME Credit Officer (Tab 2 Operator):** Bank/SFB/NBFC credit officer who needs clean cashflow reconciliation, Core DSCR validation, mutually exclusive guarantee selection, compliance citations, and fast sanction-ready packaging.

### 4.2 Canonical Test Profiles (`ILLUSTRATIVE (SYNTHETIC)`)

All synthetic borrower data must display an unmistakable **`ILLUSTRATIVE (SYNTHETIC)`** badge across UI cards, PDFs, and JSON responses.

#### Persona A (Hero Case): Savitha — 3-Machine Tailoring Boutique (Ramanagara)
* **Loan Request & Canonical Amortization Model:** ₹3,00,000 PMMY Kishore composite loan (**₹1,80,000 Term Loan** for two computerized sewing/embroidery machines + **₹1,20,000 Working Capital**). For conservative Phase 1 underwriting, the **entire ₹3,00,000 composite facility is modeled as a single 36-month fully amortizing loan** at $11.0\%$ p.a. indicative PSB rate (Monthly EMI = **₹9,821.62** / ₹9,822 KFS readout; Annual Debt Service = $12 \times \text{EMI} = \mathbf{₹1,17,859.38}$).
* **Cashflow & Debt Profile:**
  * Verified UPI Commercial Revenue ($R_{\text{UPI}}$): **₹10,32,000/yr** ($71.3\%$ of recognized turnover).
  * Raw *Naap* Cash Ledger: ₹4,88,000/yr; Cloth Spend: ₹6,08,000/yr ($C_{\text{phys}} = ₹15,20,000$); Alignment Trust ($\lambda_{\text{trust}} = 0.85$) $\rightarrow$ Recognized Cash = **₹4,14,800/yr**.
  * Synthesized 12-Month Turnover ($R_{\text{synth}}$): **₹14,46,800/yr**.
  * Direct Operating Expenses: **₹10,40,000/yr** (Cloth ₹6.08L + Rent ₹1.20L + 2 Tailors ₹2.64L + Power/Maint ₹0.48L) $\rightarrow$ Operating EBITDA = **₹4,06,800** ($28.1\%$).
  * Existing Informal Debt: **₹1,00,000** rolling interest-only hand loan at $30\%$ p.a. (**₹2,500/mo = ₹30,000/yr** interest) $\rightarrow$ Net Business Cashflow = **₹3,76,800** ($26.04\%$, used for BCRI `x3`).
  * Explicit Owner Household Draw: **₹1,98,000/yr** (₹16,500/mo); Tax: ₹0 (Sec 44AD / New Regime).
  * **Core CFADS:** **₹1,78,800/yr** $\rightarrow$ **Strict Core DSCR = $1.52\times$ (unrounded `core_dscr_raw = 1.51706...`, PASS $\ge 1.40\times$)**.
  * **Sensitivity Proof:** Omitting informal interest falsely inflates Core CFADS to ₹2,08,800 and DSCR to **$1.77\times$** (false-pass risk); double-deducting yields **$1.26\times$**.
  * **Post-EMI Organic Free Surplus:** **₹60,940.62/yr** (backing gradual voluntary hand-loan retirement without touching MUDRA proceeds).
  * **Nayak Working Capital:** Intra-year deseasonalized growth = $8.60\%$ ($\le 10\%$ cap) $\rightarrow$ Projected Annual Turnover = **₹15,71,224.80** (displayed ₹15,71,225) $\rightarrow$ Nayak MPBF ($20\%$) = **₹3,14,244.96**; Borrower WC Margin ($5\%$) = **₹78,561.24**.
* **BCRI & Scheme Outcome:** **BCRI = 78.64 / 100** (`+25.38` vs. population median `53.26`, **Tier 1 Bank-Ready**). Eligible for **PMMY Kishore (₹3.0L)** and **RBI ₹20L Collateral-Free Mandate** (`RBI/2025-26/206`). **Cited Disqualification** for **Stand-Up India** (existing unit + ₹3L below $>$₹10L greenfield floor) and **Budget ₹2 Cr Scheme** (not notified). Optional missing-Udyam toggle demonstrates automated Ramanagara DIC hand-off + Zero-Delay CGFMU fallback.

#### Persona B (Coaching & Stalled-Case Recovery): Rekha — 2-Machine Tailor (Bengaluru Rural)
* **Initial State (T0):** Requests ₹3,00,000 composite loan (36m @ $11.0\%$, EMI ₹9,821.62, Annual Debt Service ₹1,17,859.38); Core CFADS = **₹1,55,574/yr** $\rightarrow$ **Core DSCR = $1.32\times$ (FAIL $< 1.40\times$)**; active **₹1,800 gold-loan overdue**; cash-heavy collections; **BCRI = 46.01 / 100 (Tier 3 Coaching)**.
* **Counterfactual Recourse Path (Tool D):**
  1. Right-size request from ₹3.0L to **₹2.4L** (36m @ $11.0\%$, Monthly EMI = ₹7,857.29, Annual Debt Service = ₹94,287.50 $\rightarrow$ lifts Core DSCR from $1.32\times$ to **$1.65\times$**).
  2. Clear ₹1,800 gold-loan overdue (RBI Circular `RBI/2024-25/60` fortnightly CIC reporting updates status to "Current/Closed" in 12–27 days, while CIBIL retains 36 months of DPD history).
  3. Route **+₹18,000/month** of cash stitching collections onto UPI QR.
* **Realistic Progression:**
  * **T+3 Months:** **BCRI = 60.68 / 100** (`+14.67 pts`, **Tier 2 Manual Review**).
  * **T+6 Months:** **BCRI = 69.66 / 100** (`+23.65 pts`, **Tier 1 Bank-Ready** $\ge 68.0$, keeping bureau sub-score conservatively discounted at `0.65` vs. `1.00`).

---

## 5. Core User Journeys & 4 Scripted Agentic Stress-Test Scenarios

### 5.1 End-to-End 8-Step Orchestrated Journey

1. **Step 1 — Kannada Voice Discovery (Tab 1 / Agent 2):** Adaptive code-mixed Kannada intake captures business profile, machine count, monthly household draw, and explicitly probes hidden informal moneylender debt.
2. **Step 2 — Gate S1: Standalone DPDP Notice & ReBIT AA Consent (Tool A + SuperFlow `Wait for Approval`):** Borrower receives a standalone Kannada DPDP Rule 3 notice and approves `ONETIME` Purpose Code `103` ReBIT `DEPOSIT` v1.1.3 fetch via `/api/v1/mock/aa` (with persistent one-tap Revoke & Delete control).
3. **Step 3 — Document Upload & Autonomous Retake Recovery (Agent 3 + Deterministic Python Audit):** Facilitator uploads *naap* ledger and vendor sewing-machine quotation; Agent 3 extracts OCR text/GSTIN and drafts Kannada retake coaching, while deterministic Python validates 15-digit GSTIN checksum, UPI variance, and final `PASS`/`FAIL`.
4. **Step 4 — Deterministic Cashflow & Core DSCR Underwriting (Tool C):** Strips self-transfers/72-hour round-trips, caps cash via cloth-input capacity, computes Nayak MPBF & 5% WC margin, evaluates Core DSCR ($\ge 1.40\times$ on `core_dscr_raw`), and locks 100% direct-to-vendor NEFT end-use control.
5. **Step 5 — Temporal Policy Verification & Borrower Eligibility Card (Tool B + Agent 4):** Evaluates eligible and disqualified schemes as of selected policy date (`2026-11-01` vs. `2026-11-15`), verifies verbatim primary citations via Tool B (enforcing citation-to-explanation linkage), and renders Tab 1's **"What You Qualify For & Why"** card (plus Udyam/DIC hand-off if Udyam is missing).
6. **Step 6 — BCRI Scoring & Counterfactual Recourse (Tool D):** Computes 0–100 BCRI score (using per-feature 2-decimal rounding and `core_dscr_raw`), population median attribution deltas, and (for Tier 3 cases like Rekha) realistic 3-to-6-month counterfactual milestones.
7. **Step 7 — Dossier Compilation & Branch Manager Co-Pilot Review (Tool E + Tab 2):** Compiles 2 downloadable files (PDF + Excel) + 3 printable UI cards + 15-item checklist; Branch Manager elects mutually exclusive guarantee (CGTMSE vs. CGFMU) and inspects amortizing Credit-Cost P&L and fairness chart.
8. **Step 8 — Gate S8: Vernacular Kannada KFS Readout, OTP Approval & Mock Submission (SuperFlow `Wait for Approval` + `mock_dpi.py`):** SuperFlow halts until borrower hears Kannada KFS summary, previews the Noto Sans Kannada PDF, and provides explicit OTP approval, triggering `SANDBOX / SIMULATED` submission to `/api/v1/mock/cbs` (clearly labeled as a prototype submission receipt, not an actual loan sanction).

### 5.2 Four Mandatory Stress-Test Scenarios (Acceptance Tests)

| Scenario | Priority & Gate | Trigger | Required Verifiable System Behavior |
| :--- | :--- | :--- | :--- |
| **Scenario 1: Failed Document Check & Autonomous Kannada Recovery** | Core Mandatory (Walking Skeleton — 4 Dec) | Upload cropped *naap* ledger photo + sewing-machine quote with malformed 14-digit GSTIN (or click quick-load test fixture). | Deterministic Python flags OCR confidence $< 0.75$ and GSTIN checksum failure (`PASS = false`); Agent 3 pauses SuperFlow without losing Cognis case state, speaks specific Kannada retake guidance (*"date column cropped; supplier GSTIN has 14 digits instead of 15"*), accepts clear retakes, reconciles cash vs. UPI, and resumes. |
| **Scenario 2: Mid-Workflow Consent Revocation, Halt & Data Purge** | Core Mandatory (Walking Skeleton — 4 Dec) | Click **"Revoke Consent & Delete My Data"** after Savitha's ReBIT `DEPOSIT` JSON loads. | Tool A immediately marks consent `REVOKED` (fail-closed), issues an explicit SuperFlow cancellation attempt (`S_HALT`), discards any late responses from the revoked session, purges raw ReBIT JSON, OCR ledger images, and Cognis financial facts, returns HTTP `403 CONSENT_REVOKED` on any downstream retry, displays timestamped Erasure Receipt only after deletion confirms, and logs only the minimal 1-year non-financial compliance event for the RE. |
| **Scenario 3: Cited Eligibility Card + Gate S8 Kannada KFS + Live 11 Nov CGFMU Policy Toggle** | Core Mandatory (Walking Skeleton — 4 Dec) | View Tab 1 Eligibility Card & Gate S8 KFS; then flip Tab 2 Policy Date Toggle from `2026-11-01` to `2026-11-15`. | Tab 1 displays green checks (PMMY Kishore, RBI ₹20L Zero-Collateral) and red-X cited disqualifications (Stand-Up India, Budget ₹2 Cr); Gate S8 plays Kannada KFS audio + Noto Sans Kannada PDF and requires OTP. Tab 2 live-traverses `[:SUPERSEDES]` edges: CGFMU fee drops **$1.00\% \rightarrow 0.75\%$** and dual coverage basis activates (disbursement on ₹1.20L WC; outstanding on ₹1.80L TL), verified verbatim by Tool B against **PIB PRID 2334976**; Stand-Up India remains disqualified for Savitha. |
| **Scenario 4: Stalled-Case Follow-Up via Cognis Memory** | Core (Built 5–9 Dec) | Trigger simulated `+7 days` scheduler event on Rekha's paused Tier 3 case. | Agent 1 retrieves Rekha's exact pending milestones from Cognis memory (clear ₹1,800 gold-loan overdue; route ₹18,000/mo onto UPI QR) and drafts a personalized Kannada voice/message nudge with her updated 3-to-6-month counterfactual projection (`46.01` $\rightarrow$ `60.68` $\rightarrow$ `69.66`). |

---

## 6. Functional Requirements (GSD Spec-Ready)

### FR-1: Vernacular Voice Intake & Split Client/Server Voice Resilience
* **FR-1.1:** Support Kannada-first conversational discovery (code-mixed Kannada/English tailoring terms) via Agent 2, explicitly prompting for existing informal hand loans (principal, monthly interest, rolling vs. amortizing status) and monthly household draw.
* **FR-1.2:** Enforce a clean client/server split across the 3 header-toggleable voice modes (with zero local Whisper/PyTorch dependencies):
  * `LIVE_BHASHINI` (Backend default online): Backend `VoiceAdapter` caches ULCA `getModelsPipeline` config once at startup and invokes Dhruva `kn` ASR and female `kn` TTS with a strict **$3.5\text{s}$ timeout**. On timeout or HTTP `429`/`5xx`, the backend returns a fallback directive (`USE_BROWSER_WEB_SPEECH`).
  * `FALLBACK_ASR_TTS` (Frontend Browser Capability): Executed strictly inside **Frontend JS** using `window.SpeechRecognition` / `window.webkitSpeechRecognition` (`kn-IN`) and `window.speechSynthesis`. If the browser lacks Web Speech support or microphone permission is denied, frontend JS degrades cleanly to `DEMO_CACHED_AUDIO` + text input.
  * `DEMO_CACHED_AUDIO` (Backend Static Pack): Backend serves pre-rendered studio-clear Kannada `.mp3`/`.wav` clips with synced transcripts from `backend/assets/demo_audio/manifest.json` guaranteeing $< 200\text{ ms}$ playback during venue Wi-Fi congestion.

### FR-2: Consent Governance, ReBIT `DEPOSIT` Ingestion & Purge (Tool A + `mock_dpi.py`)
* **FR-2.1:** Render a standalone, itemized Kannada/English DPDP Rule 3 consent notice before any financial fetch; block all downstream financial tool invocations unless Tool A validates an active, unexpired `ONETIME` Purpose Code `103` `ConsentArtefact` enforcing Sahamati v2.2.0 (`CC016` revocability, `CC017` Data Life vs. Storage separation, `CC032` no wrapper consent). Agent 2's `consent_ready` flag only signals intake readiness and never constitutes authorization.
* **FR-2.2:** `POST /api/v1/mock/aa` must return a synthetic JSON fixture conforming to the **ReBIT `DEPOSIT` v1.1.3** schema (`Account` $\rightarrow$ `Profile`, `Summary`, `Transactions` with `mode: "UPI"` and `UPI/CR/...`, `UPI/DR/...` narrations), clearly badged `SANDBOX / SIMULATED`.
* **FR-2.3:** `POST /api/v1/tools/a/consent/revoke-purge` must be idempotent and execute in strict fail-closed order: (1) immediately mark consent `REVOKED` in persistent SQLite, (2) reject every subsequent financial tool call against the consent store with HTTP `403 CONSENT_REVOKED` and discard any late responses arriving for the revoked session, (3) issue an explicit SuperFlow cancellation attempt (`S_HALT`) with failure handling, (4) purge `rebit_raw` and `ocr_images`, (5) purge `cognis_financial_facts` with retry backoff, (6) confirm completion and write only the minimal 365-day non-financial RE compliance event, and (7) emit `erasure_receipt_id` **only after all required deletions confirm** (honestly scoped to BharatCredit-controlled stores, without claiming instant erasure from an external LLM provider's transient in-flight context).

### FR-3: Document OCR Audit & Autonomous Recovery (Agent 3 + Deterministic Python)
* **FR-3.1:** Audit uploaded *naap* ledger images and vendor sewing-machine quotations against scheme requirements with strict responsibility separation: Agent 3 performs OCR text extraction, GSTIN string extraction, and Kannada retake coaching, while deterministic Python owns 15-character GSTIN checksum validation, UPI variance calculation, and final `PASS`/`FAIL`.
* **FR-3.2:** Trigger an autonomous recovery loop whenever Python detects: (a) Vision-OCR confidence $< 0.75$, (b) deterministic 15-character Indian GSTIN checksum validation failure, or (c) ledger-to-UPI variance exceeding $15\%$.
* **FR-3.3:** Preserve full case state during recovery, deliver targeted Kannada retake instructions naming the exact defect, re-verify replacement uploads, and resume SuperFlow automatically upon pass.
* **FR-3.4 (Deterministic Demo Fallback):** When Tab 1's quick-load test buttons (*"Cropped Ledger + 14-Digit GSTIN"* vs. *"Clean Retake"*) are clicked, pass a deterministic `fixture_id` alongside the image so the backend can execute a hybrid deterministic validation path if the Tier 3 Vision-OCR LLM times out or returns noisy output during live demos.

### FR-4: Temporal Policy Graph, Cited Eligibility & Verbatim Substring Checker (Tool B + Agent 4)
* **FR-4.1:** Maintain a temporal policy graph (JSON/NetworkX) indexing verified primary schemes (PMMY/CGFMU, CGTMSE Revamped CGS-I, Stand-Up India, CCME ₹5L Card, PMEGP 2.0 Conditional, Budget ₹2 Cr Hard DO NOT ROUTE, RBI ₹20L Collateral-Free Mandate) with explicit `[:SUPERSEDES]` edges keyed by effective date and **symmetric** `[:MUTUALLY_EXCLUSIVE_WITH]` edges between CGTMSE and CGFMU.
* **FR-4.2:** Support live policy-date evaluation (`policy_as_of_date`: `"2026-11-01"` vs. `"2026-11-15"`). Switching to `2026-11-15` must dynamically update CGFMU micro guarantee fee from $1.00\%$ to $0.75\%$ p.a., activate the 11 November 2026 dual coverage basis (*disbursement amount for WC limits; outstanding amount for term loans*), and reflect extensions through `31.03.2031`.
* **FR-4.3:** Evaluate and output both `eligible_schemes[]` and `disqualified_schemes[]` via deterministic eligibility predicates (explicitly disqualifying Savitha from Stand-Up India due to existing-unit + $>$₹10L greenfield rule and blocking the unnotified Budget ₹2 Cr scheme).
* **FR-4.4:** Keep deterministic eligibility predicates and human-reviewed policy mappings separate from quote verification; **Tool B is the sole authority** setting `verbatim_match: true/false` against local primary statutory texts in `/citations/texts/` (Agent 4 cannot self-attest verification). Every displayed eligibility or disqualification explanation must have at least one associated, successfully verified primary-source citation; an empty `claimed_citations[]` array blocks unsupported explanations from rendering.

### FR-5: Deterministic Cashflow Synthesis, Core DSCR & End-Use Control (Tool C)
* **FR-5.1:** Strip internal self-transfers and 72-hour bidirectional round-tripping pairs (net imbalance $< 5\%$) from ReBIT `DEPOSIT` transactions.
* **FR-5.2:** Enforce physical cloth-input capacity ceiling and ledger alignment discounting:
  $$C_m^{\text{phys}} = \frac{\text{Cloth Spend}_m}{0.40}$$
  $$R_m^{\text{synth}} = R_m^{\text{UPI}} + \min\!\left(\lambda_{\text{trust}} \cdot R_m^{\text{ledger\_cash}},\; \max\!\left(0,\; C_m^{\text{phys}} - R_m^{\text{UPI}}\right)\right)$$
* **FR-5.3:** Deseasonalize 12-month turnover and compute Projected Annual Turnover using an intra-year H2-vs-H1 growth rate floored at $0\%$ and strictly capped at $10\%$, feeding the Nayak Committee Working Capital formulas ($20\%$ MPBF and $5\%$ Borrower WC Margin):
  $$g_{\text{capped}} = \min\!\left(\max\!\left(0,\; \left(\frac{\bar{R}_{\text{deseas, H2}}}{\bar{R}_{\text{deseas, H1}}}\right)^2 - 1\right),\; 0.10\right)$$
  $$\text{Projected Annual Turnover} = \left(\sum_{m=1}^{12} R_m^{\text{synth}}\right)(1 + g_{\text{capped}})$$
  $$\text{MPBF}_{\text{Nayak}} = 0.20 \times \text{Projected Annual Turnover}, \quad \text{Borrower WC Margin} = 0.05 \times \text{Projected Annual Turnover}$$
* **FR-5.4:** Compute strict Core DSCR using the canonical 36-month amortizing composite loan denominator ($\text{Annual Debt Service} = 12 \times \text{EMI} = I_{\text{annual}} + P_{\text{annual}}$, where $\text{EMI} = P \cdot \frac{r(1+r)^n}{(1+r)^n - 1}$, $r = 0.11/12$, $n = 36$), deducting direct operating expenses, verified informal debt interest, explicit owner household draw, and tax. Apply the hard approval gate ($\ge 1.40\times$) on unrounded **`core_dscr_raw`** and return both `core_dscr_raw` (for Tool D) and 2-decimal display `core_dscr`:
  $$\text{DSCR}_{\text{core}} = \frac{\sum_{m=1}^{12}\left(R_m^{\text{synth}} - E_m^{\text{opex}}\right) - I_{\text{informal, existing}} - \text{Draw}_{\text{owner}} - \text{Tax}}{12 \times \text{EMI}} \ge 1.40$$
* **FR-5.5:** Output diagnostic sensitivity figures (`omitted_interest_false_pass_dscr`, `double_deducted_sanity_dscr`), `post_emi_free_surplus_annual`, and lock `end_use_control` (`disbursement_mode: "DIRECT_NEFT_TO_GSTIN_VENDOR"`, `mudra_informal_refinance_blocked: true`, citing RBI Digital Lending Directions 2025 Para 9).

### FR-6: BCRI Scorecard, Counterfactual Recourse & Offline Fairness Audit (Tool D)
* **FR-6.1:** Compute the 12-feature strictly monotonic **BCRI (0–100)** score using documented Phase 1 expert-assigned heuristic priors (`x1` Seasonality-Adj. CV: 10, `x2` Active Days: 8, `x3` Net Operating Margin `(operating_ebitda - informal_debt_interest) / r_synth`: 8, `x4` Median AMB/EMI: 8, `x5` Inward Bounces [piecewise discrete]: 8, `x6` Business-Personal Sep.: 6, `x7` UPI Entropy: 8, `x8` Repeat Customer Ratio: 6, `x9` Ledger Alignment: 8, `x10` Utility Regularity: 6, `x11` Strict Core DSCR [`core_dscr_raw`]: 16, `x12` Bureau / Neutral NTC: 8) using per-feature 2-decimal rounding: $\text{BCRI} = \text{round}(\sum_{i=1}^{12} \text{round}(s_i, 2), 2)$. Strictly exclude all protected attributes (Gender, Caste, Religion, District).
* **FR-6.2:** Classify tiers deterministically with zero boundary gaps using unrounded `core_dscr_raw`:
  * **Tier 1 Bank-Ready:** $\text{BCRI} \ge 68.0$ **AND** `core_dscr_raw` $\ge 1.40$
  * **Tier 2 Manual Review:** $55.0 \le \text{BCRI} < 68.0$ **AND** `core_dscr_raw` $\ge 1.40$
  * **Tier 3 Coaching:** $\text{BCRI} < 55.0$ **OR** `core_dscr_raw` $< 1.40$
* **FR-6.3:** Output exact additive feature variances against the population median (`53.26`) for Tab 2 explainability, and execute realistic 3-month (`T+3M`) and 6-month (`T+6M`) counterfactual re-scoring obeying trailing-12-month feature physics and RBI/2024-25/60 fortnightly CIC reporting lag for Tab 1 coaching.
* **FR-6.4:** Provide a reproducible offline script `scripts/fairness_audit.py` ($N = 2,000$, `seed = 42`, injected rural deflation/seasonality/NTC distortions) exporting pre-computed JSON rendered as 1 static chart on Tab 2, transparently disclosing that it validates pipeline/normalization behavior rather than real-world empirical default fairness.

### FR-7: Dossier Compilation, Kannada KFS PDF & Udyam/DIC Hand-Off (Tool E)
* **FR-7.1:** Generate **strictly 2 live downloadable files** (while `POST /api/v1/tools/e/dossier` returns structured JSON as an **internal API response** powering the UI cards, checklist, and audit drawer—not a third download):
  1. **WeasyPrint Noto Sans Kannada RBI KFS & APR PDF** (`GET /api/v1/tools/e/download/kfs/{case_id}.pdf`) detailing loan quantum (₹3,00,000), indicative PSB APR ($11.0\%$), EMI (₹9,822), zero-collateral right (`RBI/2025-26/206`), 100% direct vendor NEFT end-use rule, $\ge 1$-day penalty-free cooling-off window (RBI Para 10), zero borrower fees (RBI Para 9.iv), Nodal Grievance Officer link, and a prominent **"ILLUSTRATIVE PROTOTYPE KFS — NOT AN ACTUAL LOAN SANCTION"** watermark/header.
  2. **OpenPyXL 3-Sheet CMA / Nayak WC & Guarantee Election Excel Workbook** (`GET /api/v1/tools/e/download/cma/{case_id}.xlsx`).
* **FR-7.2:** Output **3 structured printable UI card payloads** (Zero-Diversion TEV-DPR summary, Net-Worth summary, and Udyam/DIC Hand-Off Packet) plus the **15-item Applicant/Statutory Checklist Table** with explicit status pills (`Verified-Mock`, `OCR-Checked`, `DIC-Routed`, `Pending`, `N/A`).
* **FR-7.3:** When `/api/v1/mock/uli-dic` returns `"udyam_status": "MISSING"`, auto-generate a pre-filled Udyam (NIC-2008 `14105`) or SIDBI UAP draft routed (`SANDBOX / SIMULATED`) to the exact jurisdictional DIC:
  * **Bengaluru Rural DIC:** Beerasandra Village, Devanahalli Taluk – 562110 (`jd-bang-r@karnatakaindustry.gov.in`, Tel: `080-29787458`).
  * **Ramanagara DIC:** Industrial Estate, Ramanagara – 571511 (`jd-ramanagara@karnatakaindustry.gov.in`, Tel: `080-7273008`).

### FR-8: Mutually Exclusive Guarantee Election & Amortizing Credit-Cost P&L (Tab 2)
* **FR-8.1:** Enforce a strict **Either/Or radio selector** per loan account between:
  * **Option A — CGTMSE Revamped CGS-I:** 90% Women cover, 0% first-loss, ~0.333% base AGF (0.37% less 10% women concession), mandatory Udyam/UAC, citing CGTMSE CGS-I Clause (iii).
  * **Option B — CGFMU (Post-11 Nov 2026 Revision):** 0.75% p.a. fee (was 1.00%), dual coverage basis (disbursement on ₹1.20L WC; outstanding on ₹1.80L TL), 72.75% baseline effective cover (3% first loss + 75% of 97%, 15% cap), Udyam not required (NCGTC FAQ Q34), citing PIB PRID 2334976 & NCGTC FAQ Q42.
* **FR-8.2:** When Udyam is missing, disable Option A with an inline tooltip and display a **Zero-Delay Credit Fallback Banner** highlighting immediate sanction via Option B (CGFMU) while DIC registration runs in parallel.
* **FR-8.3:** Render an interactive **Adjustable Amortizing Credit-Cost P&L & Officer Capacity Calculator** defaulting to conservative PSB parameters (₹750/hr loaded rate; 600 enquiries $\rightarrow$ 390 disbursed / +150 incremental; 5.5% NII spread; 4.00% NPA stress test vs. 2.05% actual RS USQ 1030) leading with single-cohort amortizing branch value (**₹44.30L–₹45.16L/branch/yr**) and displaying steady-state maturity (₹55.31L CGTMSE / ₹50.33L CGFMU) as a secondary footnote.

### FR-9: Multi-Session Orchestration, Cognis Memory & Durable Approval Gates (Lyzr)
* **FR-9.1:** Orchestrate all 4 agents via Lyzr Agent Studio Manager Agent + journaled SuperFlow DAGs invoking FastAPI Tools A–E via OpenAPI 3.1 Custom Tools / HTTP Request nodes with API-key auth and retries.
* **FR-9.2:** Persist multi-session case milestones (`owner_id`, `session_id`) inside **Lyzr Cognis** memory using a strict allowlisted schema (requiring active consent before financial memory writes), powering Scenario 4's `+7 days` stalled-case follow-up for Rekha and clean deletion upon Scenario 2 revocation.
* **FR-9.3:** Enforce durable `Wait for Approval` pauses at **Gate S1 (AA Consent)** and **Gate S8 (Kannada KFS OTP)** resolved strictly via `POST https://inference.studio.lyzr.ai/api/approvals/{approval_id}/resolve`.
* **FR-9.4:** Render RBI Digital Lending Para 6 unbiased multi-lender offer comparison view (naming unmatched lenders transparently, showing APR/EMI/KFS links, zero dark patterns) prior to final mock CBS submission.

### FR-10: Explicit Failure & Degradation States
* **Unavailable Banking / DPI Services:** If `/api/v1/mock/aa`, `/api/v1/mock/uli-dic`, or `/api/v1/mock/cbs` returns HTTP `503` or times out, display an explicit non-blocking error banner with a manual retry button without corrupting case state.
* **OCR Extraction Failure:** If Vision-OCR fails or times out on a non-fixture upload, prompt the facilitator to retry with a clearer photo or switch to manual verified entry with a `MANUAL_OVERRIDE` audit tag.
* **Browser Speech / Mic Permission Failure:** If `window.SpeechRecognition` is unsupported or microphone permission is denied during `FALLBACK_ASR_TTS`, notify the facilitator cleanly and fall back to `DEMO_CACHED_AUDIO` + text input without interrupting the stepper.
* **Expired or Revoked Consent:** Any request referencing an expired or `REVOKED` `consent_artefact_id` fails closed with HTTP `403 CONSENT_REVOKED` / `403 CONSENT_EXPIRED`, halting downstream tools immediately and discarding any late in-flight responses for that session.
* **Failed Data Deletion (Partial Purge):** If Cognis memory deletion fails during revocation, Tool A marks `purge_completion_status: "PARTIAL_RETRY_PENDING"`, retains fail-closed access blocking and SuperFlow halt, retries with backoff, and **does not issue a final Erasure Receipt** until all required stores confirm deletion.

---

## 7. UI/UX & Stitch Frontend Handoff Specification

This section serves as the direct functional contract for **Stitch** to design `DESIGN.md` and export responsive HTML/CSS components for the **single unified 2-tab web application** (vanilla HTML/CSS/JS + locally bundled pinned Chart.js, served from `/` by FastAPI `StaticFiles`).

### 7.1 Global Application Shell & Persistent Controls
* **Top Navigation Bar:**
  * Brand mark: **BharatCredit** + Subtitle (*Verified Agentic MSME Underwriting Co-Pilot*).
  * **Role Switcher Tabs:** `Tab 1: Facilitator & Borrower (Kannada)` | `Tab 2: Branch Manager Co-Pilot`.
  * **Case Fixture Selector:** `Savitha (Tier 1 — ₹3.0L Kishore)` | `Rekha (Tier 3 — Coaching)` + `Missing Udyam Toggle` (to demonstrate DIC hand-off).
  * **Policy Date Toggle (Live Demo Control):** `01 Nov 2026 (Pre-Revision)` $\leftrightarrow$ `15 Nov 2026 (Post-11 Nov CGFMU)`.
  * **Discreet Voice Mode Switcher:** `LIVE_BHASHINI` | `FALLBACK_ASR_TTS` | `DEMO_CACHED_AUDIO`.
* **Persistent Disclosure Strip:** Crisp pill badges visible across views: `ILLUSTRATIVE (SYNTHETIC) BORROWER DATA` | `SANDBOX / SIMULATED DPI RAILS` | `MODELED ROI (PENDING FIELD CALIBRATION)` | `PROTOTYPE — NOT AN ACTUAL LOAN SANCTION`.

### 7.2 Tab 1: Facilitator & Borrower Kannada Journey (Mobile-First & Tablet-Ready)
1. **Voice Intake & Case Progress Stepper (Steps 1–8):** Large Kannada/English push-to-talk mic control, live transcript feed, informal hand-loan disclosure card, and Cognis session status pill.
2. **Gate S1 — DPDP Rule 3 Consent & ReBIT AA Card:** Standalone itemized Kannada/English notice, `Approve Purpose Code 103 Fetch` CTA, live ReBIT `DEPOSIT` summary preview, and high-visibility red **"Revoke Consent & Delete My Data"** button (triggering Scenario 2 `403 CONSENT_REVOKED` banner + viewable Erasure Receipt modal).
3. **Document Upload & Autonomous Retake Coach:** Dropzone for *naap* ledger & vendor quote (with quick-load test buttons for *"Cropped Ledger + 14-Digit GSTIN"* vs. *"Clean Retake"*), OCR confidence bar, deterministic Python GSTIN validation badge, and Agent 3 Kannada audio/text retake instruction bubble.
4. **"What You Qualify For & Why" Cited Eligibility Card:**
   * **Green Check Cards (Eligible):** PMMY Kishore (₹3.0L Composite), RBI ₹20L Zero-Collateral Right (`RBI/2025-26/206`), CCME ₹5L Revolving Card (if Udyam present).
   * **Red-X Cards (Cited Disqualifications):** Stand-Up India (*Disqualified: existing boutique & ₹3.0L below $>$₹10L greenfield floor, citing PIB PRID 2334978*), Budget ₹2 Cr Scheme (*Not Notified — Do Not Route, citing 333rd Standing Committee Report*).
   * Every card displays an expandable **Verbatim Primary Source Snippet** verified by Tool B.
5. **Udyam / DIC Hand-Off Card (Conditional on Missing Udyam):** Pre-filled Udyam (`NIC 14105`) / SIDBI UAP summary routed to Ramanagara or Bengaluru Rural DIC (`SANDBOX / SIMULATED`).
6. **Gate S8 — Kannada KFS Readout, Multi-Lender View & OTP Approval:** Audio player for Kannada KFS summary, inline Noto Sans Kannada PDF preview + download, unbiased multi-lender comparison table (RBI Para 6, explicitly listing unmatched lenders), and OTP input + **"Approve & Submit Sandbox Application"** button resolving Lyzr `Wait for Approval` (displaying a clearly badged sandbox receipt noting it is not an actual loan sanction).
7. **Rekha Tier 3 Coaching & `+7d` Nudge Panel (Active when Rekha is selected):** Visual 3-to-6-month progress ladder (`T0: 46.01` $\rightarrow$ `T+3M: 60.68` $\rightarrow$ `T+6M: 69.66`), right-sized ₹2.4L EMI comparison, mandatory user-facing recourse disclaimer, and `"Simulate +7 Days Cognis Follow-Up"` button triggering Scenario 4.

### 7.3 Tab 2: Branch Manager Co-Pilot (Desktop-Optimized Executive Layout)
1. **Credit Appraisal & Core DSCR Panel:** Synthesized turnover breakdown ($R_{\text{UPI}}$ vs. capped cash vs. cloth capacity), strict **Core DSCR badge ($1.52\times$ PASS)**, explicit **Informal Interest Sensitivity Callout** (*Omitting ₹30k informal interest falsely inflates DSCR to $1.77\times$*), Post-EMI Free Surplus (₹60,941/yr), and locked **Zero-Diversion Direct Vendor NEFT** badge.
2. **BCRI (0–100) Scorecard & Attribution Chart (Local Chart.js):** Score gauge (`78.64 / 100`, Tier 1), prominent mandatory disclaimer (*"Measures alternative cashflow readiness — NOT a CIBIL/bureau score or calibrated PD model; Phase 1 heuristic priors"*), and horizontal bar chart of exact additive deltas vs. population median (`53.26`).
3. **Mutually Exclusive Guarantee Election Panel (Either/Or Radio):**
   * Side-by-side comparison cards for **Option A: CGTMSE (90% Women, ~0.333% AGF, Udyam Required)** vs. **Option B: CGFMU (Post-11 Nov 2026: 0.75% fee + Dual Basis on ₹1.20L WC disbursement & ₹1.80L TL outstanding, Udyam Not Required)**.
   * Live visual diff highlight whenever the header Policy Date Toggle flips between `01 Nov 2026` and `15 Nov 2026`.
   * Conditional **Zero-Delay Credit Fallback Banner** when Udyam is missing.
4. **Dossier Artifacts & 15-Item Checklist:**
   * **2 Live Download Buttons:** `Download Kannada KFS PDF (.pdf)` and `Download CMA & Guarantee Workbook (.xlsx)`.
   * **3 Printable UI Summary Cards:** Zero-Diversion TEV-DPR, Net-Worth Statement, Udyam/DIC Packet.
   * **15-Item Statutory Checklist Table** with color-coded status pills.
5. **Amortizing Credit-Cost P&L & Officer Capacity Calculator:** Interactive sliders (Hourly PSB/NBFC Rate, Annual Enquiries, NPA Stress %), displaying **4,984.8 hrs/yr freed**, **₹33.86L/yr officer capacity freed**, headline **₹44.30L–₹45.16L/branch/yr** single-cohort amortizing branch value, and collapsible steady-state maturity table.
6. **Offline Synthetic Fairness Audit Chart (Local Chart.js):** Pre-computed `scripts/fairness_audit.py` ($N=2,000$, `seed=42`) chart comparing baseline distorted vs. normalized BCRI Disparate Impact Ratios ($\text{DIR} \ge 0.80$ guardrail) with explicit synthetic-pipeline validation disclaimer.
7. **Collapsible "Back-Stage Audit & Citations" Drawer:** Houses Tool B verbatim match logs, ReBIT `DEPOSIT` raw JSON inspector, Sahamati v2.2.0 / RBI Digital Lending compliance matrix, DPDP 1-year RE log vs. LSP immediate purge reconciliation, and Lyzr SuperFlow trace metadata—keeping the front-stage canvas uncluttered for judges.

---

## 8. Regulatory, Privacy, Security & Disclosure Requirements

> **Statutory Fact vs. Prototype Design Note:** Statutory citations below reflect verified primary circulars archived in `/citations`. Architectural mappings (such as splitting Cognis financial memory from the SQLite RE audit log) represent BharatCredit's proposed prototype design to satisfy those clauses, not formal legal counsel.

| Regulatory Framework | Verified Statutory Clause | Proposed Prototype Enforcement |
| :--- | :--- | :--- |
| **RBI (Digital Lending) Directions, 2025** (`RBI/2025-26/36`, `Id=12848`) | Para 6, Para 8, Para 9 (9.iv & direct end-use), Para 10, Para 12, Para 13 | Unbiased multi-lender view naming unmatched lenders; mandatory vernacular KFS; zero borrower fees (LSP paid strictly by RE); 100% direct vendor NEFT for ₹1.80L machine TL; $\ge 1$-day penalty-free cooling-off window; one-time camera/mic permission only; zero biometrics; India-only servers; immediate deletion upon revocation. |
| **DPDP Act, 2023 & DPDP Rules, 2025** (`G.S.R. 846(E)` & `G.S.R. 892(E)`) | Rule 1, Rule 3, Rule 4, Rule 6(1)(e), Rule 8(1)–(3) | Standalone itemized Kannada/English notice with comparable-ease withdrawal; architectural reconciliation: LSP immediately purges raw ReBIT financial payloads & Cognis financial facts on revocation (RBI Para 12.ii/13.i), while RE retains only minimal non-financial compliance audit event for 1 year (DPDP Rule 6(1)(e)/8(3)). |
| **Sahamati AA Code v2.2.0 & ReBIT `DEPOSIT`** | Purpose Code `103`; `CC016`, `CC017`, `CC032` | Strictly `ONETIME` underwriting consent; deprecated PC004/PC005 excluded; ReBIT `DEPOSIT` v1.1.3 schema. |
| **RBI MSE Collateral & TAT Rules** | `RBI/2025-26/206` (`Id=13290`); MSME Master Direction (`id=11060`) | Mandatory zero-collateral disclosure for MSE loans $\le$ ₹20 lakh (w.e.f. 01 Apr 2026); $\le 14$ working days decision SLA for loans $\le$ ₹25 lakh. |
| **CGFMU & CGTMSE Exclusivity** | PIB PRID 2334976/2334977 (11 Nov 2026); DCMSME Cir. 251/2024-25; SBI Clause (iii); NCGTC FAQ Q34 & Q42 | Strict Either/Or radio lock; 0.75% post-11 Nov CGFMU fee + dual coverage basis (WC disbursement / TL outstanding); 90% Women CGTMSE cover (~0.333% base AGF) requiring Udyam/UAC. |
| **RBI CIC Fortnightly Reporting** | `RBI/2024-25/60` (`Id=12718`) | Honest 12–27 day cleared-overdue update vs. 36-month CIBIL DPD history reflected in Rekha's 3-to-6-month recourse model. |

### Mandatory User-Facing Disclaimers
1. **Non-Sanction Disclaimer (UI Header, KFS PDF & Submission Receipt):** *"BharatCredit is a hackathon prototype. Completing this workflow or receiving a sandbox receipt does NOT constitute an actual loan sanction, binding credit offer, or fund disbursement."*
2. **BCRI Disclaimer (Every Score Screen):** *"BCRI (0–100) measures alternative cashflow readiness for branch packaging — it is NOT a Credit Bureau / CIBIL score or a calibrated probability-of-default model. Phase 1 uses transparent expert-assigned heuristic priors."*
3. **Recourse Disclaimer (Rekha Coaching View):** *"Reaching Tier 2 (~60.7 at 3 months) or Tier 1 (~69.7 at 6 months) qualifies the dossier for lender re-application if sustained; final sanction and credit-bureau adjudication remain strictly the lending institution's independent decision."*
4. **Fairness Chart Disclaimer (Tab 2):** *"Generated from an offline synthetic dataset ($N=2,000$, `seed=42`) with injected distortions to validate our normalization and audit pipeline — not real-world empirical default fairness."*

---

## 9. Non-Functional Requirements & Venue Reliability

* **Indic PDF Typography Integrity:** Backend Docker container must install Debian Pango/HarfBuzz dependencies (`libpango-1.0-0`, `libpangoft2-1.0-0`, `libharfbuzz-subset0`, `fontconfig`, `fonts-noto-core`) and bundle `NotoSansKannada-Regular.ttf` / `Bold.ttf` via explicit `@font-face`. Pre-merge acceptance requires visual inspection of this exact Kannada UTF-8 *ottakshara* verification string:
  > ಪ್ರಧಾನ ಮಂತ್ರಿ ಮುದ್ರಾ ಯೋಜನೆ - ಕಿಶೋರ್ ಸಾಲ ₹3,00,000, ಅಡಮಾನ ರಹಿತ ಹಕ್ಕು (RBI/2025-26/206), ಮತ್ತು ಮಾಸಿಕ ಕಂತು (EMI) ₹9,822.
* **Latency & Cloud Resilience:**
  * Host FastAPI backend + mounted static frontend on Railway (with a persistent volume mounted at `/data` for SQLite) to prevent cold-start timeouts, state loss across redeploys, and CORS failures.
  * Keep all deterministic math, WeasyPrint rendering, and policy graph queries strictly inside FastAPI (respecting Lyzr SuperFlow's 10-second JS Code node execution cap).
  * Voice failover must trigger automatically if `LIVE_BHASHINI` exceeds $3.5\text{ seconds}$.
* **Security & PII Hygiene:** Zero raw borrower documents, real phone numbers, or personal bank statements from field interviews may ever be committed to Git or bundled into Docker images (enforced by `.gitignore` and `.dockerignore`). All API keys (`LYZR_API_KEY`, `BHASHINI_API_KEY`, webhook secrets) must be loaded exclusively via `.env`.
* **Honest Venue Failover Protocol (27 Dec Bangalore Main Palace):**
  * **Primary Live Plan B (Wi-Fi Congestion):** Dedicated 5G mobile hotspot (dual-carrier standby) keeping Lyzr SuperFlow, `Wait for Approval`, and live Traces running end-to-end, paired with `DEMO_CACHED_AUDIO`.
  * **Total Signal Blackout Fallback:** Pre-recorded Local Trace Replay (bundled `lyzr/sample_traces/` + local Docker FastAPI deterministic Tools A–E + locally bundled Chart.js + `DEMO_CACHED_AUDIO` on `http://localhost:8000`), transparently badged `RECORDED LYZR TRACE REPLAY (OFFLINE FALLBACK)` and verified with external internet disabled.

---

## 10. Reconciled Economics & Karnataka GTM (Productized in Tab 2)

Tab 2 embeds the following verified, 100% reconciled 600-enquiry hub branch model (conservative ₹750/hr PSB officer rate anchored in 9th Joint Note + IBA 02 Nov 2026 DA circular):

* **Funnel Reconciliation (600 Annual Enquiries):** $360$ Direct Sanctioned + $48$ Edge-Escalated ($30$ approved / $18$ declined) + $120$ Deferred to Edge Coaching ($60$ verified graduations $\rightarrow$ Year 2 pipeline; zero double-counting) + $42$ Hard-Ineligible Auto-Screened + $30$ Incomplete/Revoked Drop-Off ($5.0\%$) = **$600$ exact enquiries** yielding **$390$ disbursed loans** ($+150$ incremental over legacy $240$).
* **Officer Capacity Freed:** Internal processing drops from $5,730.0\text{ hrs/yr}$ (₹47.28L) to $745.2\text{ hrs/yr}$ (₹6.82L) — freeing **$4,984.8\text{ hrs/yr}$ ($-87.0\%$)**. Net of ₹6.60L/yr RE-paid platform + facilitator fees, branches unlock **₹33.86L/branch/yr** equivalent officer capacity ($-82.5\%$ unit origination resource cost: ₹19,700 $\rightarrow$ ₹3,442/loan).
* **Headline Single-Cohort Amortizing Branch Value (4.00% NPA Stress Test, 5.5% Spread, 90% CGTMSE Women):**
  * Year-1 Amortizing Avg. Balance (₹2.19 Cr): ₹12.05L NII $-$ ₹0.88L net loss $-$ ₹0.73L AGF = **+₹10.44L net credit profit** $\rightarrow$ **₹44.30L/branch/yr** total value.
  * 36-Month Lifecycle Avg. Balance (₹2.37 Cr): ₹13.04L NII $-$ ₹0.95L net loss $-$ ₹0.79L AGF = **+₹11.30L net credit profit** $\rightarrow$ **₹45.16L/branch/yr** total value.
  * *Steady-State Maturity Reference (₹4.50 Cr avg. balance):* **₹55.31L/yr** (CGTMSE 90%, 4.00% stress) / **₹50.33L/yr** (CGFMU 72.75% cover, 0.75% fee).
* **Platform Dual Margins:** ₹6.60L/branch/yr Gross Lender Billings (₹1.80L SaaS + ₹4.68L origination + ₹0.12L curing) $-$ ₹3.24L facilitator pass-through = **₹3.36L Platform Net Revenue** $-$ ₹45,960 variable API/LLM COGS = **₹2,90,040 Platform Gross Profit** (**44.0% Gross Margin on Gross Billings** / **86.3% Gross Margin on Net Revenue**).
* **Karnataka Beachhead GTM (Verified 2026 Filings):**
  * **Phase 1 (Months 1–6, 10 Branches):** Bengaluru-HQ SFBs/NBFCs — Ujjivan SFB (880 br.), Jana SFB (829 outlets), CreditAccess Grameen (2,326 br.), Kinara Capital (79 br.).
  * **Phase 2 (Months 7–18, 100 Branches):** Karnataka Grameena Bank (KaGB — 1,751 branches incl. 20 Bengaluru Rural & 14 Ramanagara; Canara Bank 35% sponsor) + SHG Bank Sakhi network.
  * **Phase 3 (Months 19–36, 500 Branches):** Multi-state RRBs, SFBs, and PSB Zonal/HQ empanelments across KA, TN, AP, and MH.

---

## 11. Workflow Integration & Pre-Submission Release Gate

### 11.1 Role of `prd.md` in the Build Pipeline

```text
Raw Sources (/citations PDFs + Field Notes + Synthetic Datasets)
   |
   v
NotebookLM MCP  -----> Grounded Q&A & exact statutory clause extraction
   |
   v
Obsidian LLM Wiki ---> Persistent interlinked knowledge (index.md, log.md, policy/entity pages)
   |
   v
Antigravity + GSD ---> Reads prd.md + blueprint.md + plan.md -> atomic tasks, code, tests
   |                       |                                       ^
   | (Feedback Loop)       +---> Stitch (Section 7 -> DESIGN.md + HTML/CSS for 2-Tab UI)
   v                                                               |
Shippable Prototype (FastAPI Tools A-E + mock_dpi.py + Lyzr SuperFlow + Stitch UI)
```

### 11.2 Mandatory Pre-Submission Release Gate (12 December 2026)

Before freezing the repository, submitting on HackCulture, or exporting the 3-page Judge Brief, all four release checks must pass with zero errors:
1. **End-to-End 4-Scenario Verification:** Scenarios 1, 2, 3, and 4 pass live with verifiable Lyzr Agent Studio Traces and WeasyPrint Kannada *ottakshara* inspection.
2. **Primary `/citations` Bundle Committed:** All Part A statutory PDFs archived locally and passing Tool B verbatim substring tests.
3. **Field Validation Populated:** Problem 3.2 official questions Q1–Q6 and derived validation metric Q7 updated with real anonymized Bengaluru/Ramanagara tailor and credit-officer quotes.
4. **Automated Artifact & Secondary-Source Linter (`bash scripts/lint_artifacts.sh`):** Must exit `0` (`LINT PASS`, zero matches; script wraps `grep -Ern` to invert its exit code so zero matches pass CI/pre-commit cleanly).