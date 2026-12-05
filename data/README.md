# BharatCredit Data & Fixtures Specification (`data/README.md`)

**Synthetic Provenance, Schema Contracts, Golden Underwriting Anchors & Zero-PII Certification (v1.3 Final)**

> **Filename Note:** Save this file on disk and in Git at **`data/README.md`**.
>
> **MANDATORY TRANSPARENCY NOTICE:** Every borrower profile, ReBIT Account Aggregator payload, and fairness audit dataset inside `data/` is **100% `ILLUSTRATIVE (SYNTHETIC)`** or **`SANDBOX / SIMULATED`**. Zero real borrower PII, bank statements, phone numbers, Aadhaar/PAN identifiers, or unredacted field photographs are stored in this repository.

---

## 1. Directory Inventory & Provenance Classification

| Path | Classification Badge | Owner | Purpose & Consumers |
| :--- | :--- | :--- | :--- |
| `data/fixtures/savitha_rebit_deposit.json` | `ILLUSTRATIVE (SYNTHETIC)` + `SANDBOX / SIMULATED` | M3 | 12-month synthetic JSON fixture conforming to **ReBIT `DEPOSIT` v1.1.3** (`mode: "UPI"`) for Hero Case Savitha; served by `POST /api/v1/mock/aa` and consumed by Tool C. |
| `data/fixtures/savitha_profile.json` | `ILLUSTRATIVE (SYNTHETIC)` | M3 | Savitha boutique inputs (*naap* cash ledger, cloth spend, OpEx, ₹1.00L rolling hand loan, household draw, raw `x1..x12`) + golden expected Tool C/D outputs for `pytest`. |
| `data/fixtures/rekha_rebit_deposit.json` | `ILLUSTRATIVE (SYNTHETIC)` + `SANDBOX / SIMULATED` | M3 | 12-month synthetic JSON fixture conforming to **ReBIT `DEPOSIT` v1.1.3** for Coaching Case Rekha (cash-heavy collections + active ₹1,800 gold-loan overdue). |
| `data/fixtures/rekha_profile.json` | `ILLUSTRATIVE (SYNTHETIC)` | M3 | Rekha `T0` (₹3.0L), `T+3M` (₹2.4L), and `T+6M` (₹2.4L) counterfactual vectors + golden expected Tool C/D outputs + Cognis Scenario 4 milestones. |
| `data/policy_graph/schemes_temporal_graph.json` | `PRIMARY-SOURCE VERIFIED` | M2 | Temporal policy graph nodes (`SchemeVersion`) and edges (`[:SUPERSEDES]`, symmetric `[:MUTUALLY_EXCLUSIVE_WITH]`) linked to immutable primary PDFs/texts in `citations/`. |
| `data/generated/fairness_audit_results.json` | `ILLUSTRATIVE (SYNTHETIC)` | M3 | Reproducible offline output of `scripts/fairness_audit.py` ($N = 2,000$, `seed = 42`); served via `GET /api/v1/economics/fairness-audit` to render Tab 2's fairness chart. |

---

## 2. ReBIT Account Aggregator `DEPOSIT` v1.1.3 Synthetic Fixture Schema

All mock bank statement fixtures are **synthetic JSON payloads constructed to conform to** the ReBIT Account Aggregator `DEPOSIT` specification (`http://api.rebit.org.in/FISchema/deposit`, v1.1.3) and Sahamati Member Code of Conduct v2.2.0:

* **Root Metadata:**
  * `sandbox_badge`: `"SANDBOX / SIMULATED REBIT DEPOSIT v1.1.3 Schema"`
  * `consent_artefact_id`: Active `ONETIME` artefact validated by Tool A
  * `purpose_code`: `"103"` (Aggregated statement for underwriting; deprecated `PC004`/`PC005` strictly excluded)
  * `fi_type`: `"DEPOSIT"`
* **Account Envelope (Unmistakably Mock-Only Sentinels):**
  * `Account.Profile.Holders.Holder[]`: Synthetic holder metadata clearly tagged `(ILLUSTRATIVE SYNTHETIC)` using unmistakably mock-only sentinels (`mobile: "0000000001"`, `pan: "MOCK-PAN-00001"` — explicitly a non-PAN test sentinel not suitable for real PAN regex/NSDL validation).
  * `Account.Summary`: Opening date, active status, INR currency, current balance, and synthetic sandbox IFSC (`PKGB0013141` — sandbox fixture string modeled on Karnataka Grameena Bank Ramanagara format; not a live verified CBS routing identifier).
  * `Account.Transactions.Transaction[]`: 12 months of dated synthetic transactions (`2025-11-20` to `2026-11-19`) with `"mode": "UPI"`, `"type": "CREDIT"` or `"DEBIT"`, and standard narrations (`UPI/CR/...` customer stitching inflows; `UPI/DR/...` cloth purchases, utilities, and monthly ₹2,500 informal hand-loan interest debits).
* **De-Noising Test Cases Embedded in Fixtures:** Both fixtures include synthetic self-transfer entries and at least one 72-hour bidirectional round-trip pair (net imbalance $< 5\%$) so Tool C's de-noising filter is deterministically exercised during `pytest` runs.

---

## 3. Canonical Synthetic Personas & Golden Test Anchors

Unit tests (`tests/test_tool_c_cashflow.py` and `tests/test_tool_d_bcri.py`) assert against these exact locked figures. Do not alter fixture values without updating `prd.md`, `blueprint.md`, and running the full test suite.

### 3.1 Hero Case: Savitha — 3-Machine Tailoring Boutique (Ramanagara, Tier 1 Bank-Ready)

* **Loan Request & Canonical Amortization Model:** ₹3,00,000 PMMY Kishore composite loan (**₹1,80,000 Term Loan** for 2 computerized sewing/embroidery machines + **₹1,20,000 Working Capital**). For conservative underwriting, the **entire ₹3,00,000 composite facility is modeled as a single 36-month amortizing loan** at $11.0\%$ p.a. indicative PSB rate (`Annual Debt Service = 12 * EMI = ₹1,17,859.38`).

| Metric / Field (`savitha_profile.json`) | Exact Golden Value | Notes & Verification Rule |
| :--- | :--- | :--- |
| Verified UPI Commercial Revenue ($R_{\text{UPI}}$) | `1032000.00` (₹10.32L) | $71.3\%$ of recognized turnover after self-transfer/round-trip removal |
| Raw *Naap* Cash Ledger / Cloth Spend | `488000.00` / `608000.00` | Physical capacity $C_{\text{phys}} = ₹6,08,000 / 0.40 = ₹15,20,000$ |
| Alignment Discount ($\lambda_{\text{trust}}$) / Recognized Cash | `0.85` / `414800.00` | Bounded strictly by $\max(0, C_{\text{phys}} - R_{\text{UPI}})$ |
| Synthesized 12-Month Turnover ($R_{\text{synth}}$) | `1446800.00` (₹14.47L) | Realistic ₹1.21L/mo 3-machine semi-urban boutique |
| Direct Operating Expenses ($E_{\text{opex}}$) | `1040000.00` | Cloth ₹6.08L + Rent ₹1.20L + 2 Tailors ₹2.64L + Power/Maint ₹0.48L |
| Operating EBITDA | `406800.00` ($28.1\%$) | $R_{\text{synth}} - E_{\text{opex}}$ |
| Existing Informal Debt Interest ($I_{\text{informal}}$) | `30000.00` (₹2,500/mo) | ₹1.00L at $30\%$ p.a.; classified `ROLLING_INTEREST_ONLY_HAND_LOAN` |
| Net Business Cashflow (Numerator for BCRI `x3`) | `376800.00` (`26.04%`) | `operating_ebitda - informal_debt_interest`; `x3 = 376800 / 1446800 = 0.2604368...` |
| Explicit Owner Household Draw ($\text{Draw}_{\text{owner}}$) | `198000.00` (₹16,500/mo) | Tax = `0.00` (Sec 44AD / New Regime) |
| **Core CFADS** | **`178800.00`** | Net of OpEx, informal interest, household draw, and tax |
| Monthly EMI / Annual Debt Service (`12 * EMI`) | `9821.62` / `117859.38` | KFS Kannada readout displays rounded `₹9,822` |
| **Strict Core DSCR (Hard Gate $\ge 1.40\times$)** | **`1.52`** (`core_dscr_raw: 1.51706...`, `PASS`) | **Precision Rule:** Tool D **must** consume unrounded `core_dscr_raw` (`1.51706...`) for both the `1.40` tier gate and `x11 = 8.27` (not `8.32`). Sensitivity: Omitted-interest = **`1.77`**; Double-deducted = **`1.26`**. |
| Post-EMI Organic Free Surplus | `60940.62` / yr | Backs voluntary hand-loan retirement without touching MUDRA funds |
| Deseasonalized Growth ($g_{\text{capped}}$) / Projected Turnover | `8.60%` / `1571224.80` | Displayed as `₹15,71,225`; growth strictly floored at $0\%$ and capped at $10\%$ |
| Nayak MPBF (`20%` Proj. Turnover) / Borrower WC Margin (`5%`) | `314244.96` / `78561.24` | `0.20 * 1571224.80 = 314244.96`; `0.05 * 1571224.80 = 78561.24` |
| End-Use Lock (`end_use_control`) | `DIRECT_NEFT_TO_GSTIN_VENDOR` | `mudra_informal_refinance_blocked: true` (RBI Digital Lending 2025 Para 9) |
| **BCRI Score (0–100)** | **`78.64`** (`+25.38` vs. `53.26`) | **Tier 1 Bank-Ready** ($\text{BCRI} \ge 68.0$ AND `core_dscr_raw` $\ge 1.40$) |

### 3.2 Coaching & Stalled-Case Fixture: Rekha — 2-Machine Tailor (Bengaluru Rural, Tier 3 $\rightarrow$ Tier 1)

| Milestone (`rekha_profile.json`) | Loan Quantum / EMI | Core CFADS | Strict Core DSCR | BCRI (0–100) | Tier & Key Behavioral Drivers |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`T0` (Initial Application)** | ₹3,00,000 / ₹9,821.62 | `155574.00` | **`1.32`** (`FAIL`) | **`46.01`** | **Tier 3 Coaching** — Active ₹1,800 gold-loan overdue (`x12 = 0.20`), cash-heavy collections, over-leveraged at ₹3.0L |
| **`T+3M` (3-Month Counterfactual)** | ₹2,40,000 / ₹7,857.29 | `155574.00` | **`1.65`** (`PASS`) | **`60.68`** (`+14.67`) | **Tier 2 Manual Review** ($55.0 \le \text{BCRI} < 68.0$ AND `core_dscr_raw` $\ge 1.40$) — Right-sized to ₹2.4L, ₹1,800 overdue cleared (`RBI/2024-25/60` 12–27d update; `x12` capped at `0.45`), +₹18k/mo onto UPI QR |
| **`T+6M` (6-Month Counterfactual)** | ₹2,40,000 / ₹7,857.29 | `155574.00` | **`1.65`** (`PASS`) | **`69.66`** (`+23.65`) | **Tier 1 Bank-Ready** ($\text{BCRI} \ge 68.0$ AND `core_dscr_raw` $\ge 1.40$) — Sustained +₹18k/mo UPI QR lifts trailing-12m cashflow ratios; `x12` conservatively held at `0.65` (36m CIBIL DPD history) |

### 3.3 BCRI 12-Feature Vector Specification (Exact Math & Rounding Rules)

> **Mandatory BCRI Disclaimer:** BCRI (0–100) measures alternative cashflow readiness for branch packaging — it is **NOT** a Credit Bureau / CIBIL score or a calibrated probability-of-default model. Phase 1 weights are transparent expert-assigned heuristic priors; protected attributes (Gender, Caste, Religion, District) are strictly excluded.

**Locked Math Rules for `tool_d_bcri.py` (Preventing `pytest` Drift):**
1. **`x3` Numerator Rule:** `x3 = (operating_ebitda - informal_debt_interest) / r_synth` (Net Business Cashflow margin after informal interest: `376,800 / 1,446,800 = 0.2604368...` $\rightarrow$ `4.81` pts for Savitha — **never** `operating_ebitda / r_synth`).
2. **`x5` Piecewise Discrete Rule:** `0` bounces $\rightarrow$ `8.00` pts (`100%`), `1` bounce $\rightarrow$ `4.40` pts (`55%`), `2` bounces $\rightarrow$ `1.60` pts (`20%`), $\ge 3$ bounces $\rightarrow$ `0.00` pts (`0%`).
3. **Per-Feature 2-Decimal Rounding Rule:** Compute `total_bcri = round(sum(round(s_i, 2) for s_i in feature_scores), 2)`. This locks Population Median at **`53.26`**, Savitha at **`78.64`**, and Rekha `T0` at **`46.01`** without `0.01` rounding drift.

| Feature Key | Description | Weight | Scoring Function / Bounds ($0 \rightarrow \text{Full}$) | Pop. Median: Raw (`Pts`) | Savitha: Raw (`Pts`) | Rekha `T0`: Raw (`Pts`) |
| :--- | :--- | :---: | :--- | :---: | :---: | :---: |
| `x1` | Seasonality-Adjusted CV | `10` | Inverted linear: $0.60 \rightarrow 0.10$ | `0.30` (`6.00`) | `0.10` (`10.00`) | `0.30` (`6.00`) |
| `x2` | Active Transacting Days Ratio | `8` | Linear: $0.20 \rightarrow 0.85$ | `0.55` (`4.31`) | `0.80` (`7.38`) | `0.48` (`3.45`) |
| `x3` | Net Operating Margin (after informal int.) | `8` | Linear: $0.05 \rightarrow 0.40$ | `0.22` (`3.89`) | `0.260437` (`4.81`) | `0.22` (`3.89`) |
| `x4` | Median AMB / EMI Buffer | `8` | Linear: $0.25\times \rightarrow 2.50\times$ | `1.10x` (`3.02`) | `1.80x` (`5.51`) | `0.85x` (`2.13`) |
| `x5` | Inward Bounces (12 Months) | `8` | Piecewise: $\ge 3$:0; 2:1.60; 1:4.40; 0:8.00 | `0` (`8.00`) | `0` (`8.00`) | `0` (`8.00`) |
| `x6` | Business-Personal Separation | `6` | Linear: $0.30 \rightarrow 0.90$ | `0.60` (`3.00`) | `0.82` (`5.20`) | `0.54` (`2.40`) |
| `x7` | Normalized UPI Entropy | `8` | Linear: $0.20 \rightarrow 0.85$ | `0.55` (`4.31`) | `0.82` (`7.63`) | `0.50` (`3.69`) |
| `x8` | Repeat Customer Ratio | `6` | Linear: $0.10 \rightarrow 0.65$ | `0.35` (`2.73`) | `0.54` (`4.80`) | `0.31` (`2.29`) |
| `x9` | Ledger Alignment ($\lambda_{\text{trust}}$) | `8` | Linear: $0.40 \rightarrow 0.90$ | `0.65` (`4.00`) | `0.85` (`7.20`) | `0.64` (`3.84`) |
| `x10` | Utility Payment Regularity | `6` | Linear: $0.50 \rightarrow 1.00$ | `0.80` (`3.60`) | `0.92` (`5.04`) | `0.80` (`3.60`) |
| `x11` | Strict Core DSCR (`core_dscr_raw`) | `16` | Linear: $1.00\times \rightarrow 2.00\times$ | `1.35x` (`5.60`) | `1.51706x` (`8.27`) | `1.32x` (`5.12`) |
| `x12` | Bureau / Neutral NTC Sub-Score | `8` | Direct ($8 \times x_{12}$): `0.00` def; `0.60` NTC; `1.00` $\ge 720$ | `0.60` (`4.80`) | `0.60` (`4.80`) | `0.20` (`1.60`) |
| **TOTAL** | **BCRI (0–100) [Per-Feature Rounded Sum]** | **`100`** | — | **`53.26`** | **`78.64`** | **`46.01`** |

---

## 4. Temporal Policy Graph Schema (`data/policy_graph/schemes_temporal_graph.json`)

Tool B loads `schemes_temporal_graph.json` into a NetworkX `DiGraph` paired with immutable extracted primary statutory texts in `citations/texts/`:

* **Indexed Nodes (`SchemeVersion`):** `CGFMU_PRE_NOV2026`, `CGFMU_POST_NOV2026`, `CGTMSE_CGS1_WOMEN_90`, `PMMY_KISHORE`, `RBI_COLLATERAL_FREE_20L`, `STAND_UP_INDIA_2026`, `CCME_5L_CARD`, `PMEGP_2_0_CONDITIONAL`, `BUDGET_2CR_UNNOTIFIED`.
* **Directed & Reciprocal Edges:**
  * `CGFMU_POST_NOV2026 -[:SUPERSEDES {effective_date: "2026-11-11", circular_id: "PIB_PRID_2334976"}]-> CGFMU_PRE_NOV2026`
  * **Symmetric Exclusivity (Reciprocal Edges):**
    * `CGTMSE_CGS1_WOMEN_90 -[:MUTUALLY_EXCLUSIVE_WITH {circular_id: "CGTMSE_CLAUSE_III_NCGTC_Q42"}]-> CGFMU_POST_NOV2026`
    * `CGFMU_POST_NOV2026 -[:MUTUALLY_EXCLUSIVE_WITH {circular_id: "CGTMSE_CLAUSE_III_NCGTC_Q42"}]-> CGTMSE_CGS1_WOMEN_90`
    * *(Same reciprocal pair added for `CGFMU_PRE_NOV2026`.)*
* **Verbatim Verification Rule:** Every node's `verbatim_excerpts[]` must match an exact normalized substring inside `citations/texts/{circular_id}.txt`. Secondary web blogs, Scribd uploads, and Wikipedia are strictly barred.

---

## 5. Offline Reproducible Synthetic Fairness Dataset (`data/generated/fairness_audit_results.json`)

Generated deterministically by `scripts/fairness_audit.py` ($N = 2,000$, `seed = 42`, injected rural revenue deflation $-35\%$, seasonal variance inflation $+40\%$, and higher women/rural NTC share $65\%$ vs. $30\%$).

* **Regeneration Command:**
  ```bash
  python scripts/fairness_audit.py --n 2000 --seed 42 --out data/generated/fairness_audit_results.json
  ```
* **Mandatory Chart Disclaimer:** *"Generated from an offline synthetic dataset ($N=2,000$, `seed=42`) with injected distortions to validate our normalization and audit pipeline — never presented as empirical proof of real-world lending fairness."*

---

## 6. Field Validation Data & PII Redaction Protocol (Official Q1–Q6 + Derived Metric Q7)

Primary evidence collected from Bengaluru Rural / Ramanagara tailors, bank credit officers, and Business Correspondents obeys three strict rules:

1. **Zero Raw Personal Data in Git:** Raw interview audio, unredacted *naap* ledger photos, real customer phone numbers, personal bank accounts, and real full names must remain strictly local inside ignored folders (`raw_field_interviews/`, `pii_local/`) and are **never committed**.
2. **Coarsened Anonymized Storage:** Consented, redacted quotes and hypothesis statuses (`Confirmed` / `Revised` / `Unchanged`) for official questions Q1–Q6 and derived validation metric Q7 are stored strictly as anonymized Markdown syntheses inside `wiki/field-evidence/q1_q7_field_ledger.md` and `wiki/field-evidence/usability_validation_dec10_11.md` using **coarsened** non-identifying codes (e.g., `Tailor-01, Peri-Urban Bengaluru, 5–10 yrs` rather than exact neighborhood + exact tenure).
3. **ROI Calibration Handoff:** Once Primary Metric #2 (Derived Q7: local credit officer hours for stalled vs. clean ₹3.0L PMMY Kishore files) is recorded, update default operational sliders in `backend/routers/economics.py` and switch Tab 2's disclosure pill from `MODELED (PENDING FIELD CALIBRATION)` to `FIELD-CALIBRATED (NOV–DEC 2026)`.