---
title: "Problem 3.2 Field Validation Ledger (Q1-Q6 + Derived Metric Q7)"
category: field-evidence
status: partially-calibrated
sources:
  - "Wave 1 & Wave 2 Field Interviews (Peri-Urban Bengaluru & Karnataka, Dec 2026 — Anonymized)"
  - "Problem Statement 3.2 (problem_explanation_x1uluhgbk9f.pdf)"
last_updated: 2026-12-10
tags: [field-evidence, q1-q7, validation, bcri, seasonality, trust]
---

# Problem 3.2 Field Validation Ledger (Wave 2 — Banker-03 Calibrated)

> **Privacy & Anonymization Notice:** All respondent identifiers below are coarsened non-identifying codes. Zero real names, shop names, phone numbers, bank details, or raw media files (`raw_field_interviews/`) are stored in this repository or uploaded to NotebookLM.

## 1. Anonymized Respondent Roster (3 of 4 Completed)

| Code | Coarsened Segment & Profile | Key Economic & Behavioral Observations |
| :--- | :--- | :--- |
| **`Tailor-01`** | Peri-Urban Bengaluru, Ladies' Blouse Tailoring | **Daily revenue:** 3–4 blouses/day = **₹2,000–₹3,000/day** (regular). **Festival peak:** +2–3 extra blouses/day = **₹4,000–₹6,000/day** (~2x seasonal surge). **Scheme awareness:** Zero knowledge of bank loans/schemes; zero outreach received. **Cyber/OTP posture:** High scam awareness; keeps cybercrime helpline saved. |
| **`Worker-02`** | Peri-Urban Bengaluru, Piece-Rate Gents' Tailor (Non-Owner) | **Piece-rate earnings:** ₹150/shirt, ₹250/pant = **₹500–₹600/day** (₹5,000–₹15,000/mo, volatile; "some months nothing at all"). Notes structural slowdown in gents' tailoring due to readymade garments. **Credit posture:** Believes loans require a shop license, ITRs, and collateral/security; actively declines credit because unstable piece-work cannot service fixed EMIs. **Digital rails:** Shop owner tracks daily inflows via **Paytm and Google Pay (predominantly Google Pay)**. **Scam exposure:** Receives fraudulent *"Reserve Bank calling for ATM/account number"* loan calls; refuses to share OTPs. |
| **`Banker-03`** | Karnataka, SBI Branch Manager (Public Sector Bank — 10 Dec 2026) | **Clean PMMY Kishore ₹3L file:** **3–5 working hours** (midpoint **4.0h**: 30–45m initial verification, 30–45m KYC/docs, 1h bank statement/cashflow analysis, 1h business verification, 1–2h credit assessment & sanction). **Incomplete / stalled file:** **8–12 working hours** (midpoint **10.0h**: repeated doc verification, applicant re-contact, bank statement transaction legality re-checks, clarifying existing income, liabilities, and assets). **Top delay/rejection triggers (Q5):** (1) missing/incomplete documents, (2) undisclosed existing loans/liabilities, (3) CIBIL/credit bureau issues, (4) incorrect declared income / bank transaction errors. **Key finding:** Incomplete-file rework (`2.5x` clean effort) is the primary branch bottleneck; recalibrated Tab 2 P&L from desk `₹44.30L–₹45.16L` to **₹34.65L–₹35.51L/branch/yr** (`3,814.8 hrs/yr` freed). |
| **`Boutique-04 / BC-04`** | *[Pending]* 2–4 Machine Ladies' Boutique Owner + Bank Mitra / CSC | Required to capture **Q2** (actual loan stall point), **Primary Metric #1 / Q3** (Bank Mitra/middleman fee), **Q4** (*naap* book sharing & 40% cloth-spend share), and **Q6** (branch visit wage loss). |

---

## 2. Consented Anonymized Verbatim Quotes (Pitch Deck & Judge Brief Ready)

* **Zero Scheme Outreach (`Tailor-01`):** *"I don't have much of an idea about [bank loans or schemes]. Nobody has called us about things like that yet, and we haven't looked into or learned about any such schemes."*
* **2x Festival Seasonality (`Tailor-01`):** *"In a day, we get around three to four blouses—roughly ₹2,000 to ₹3,000. When festivals or occasions come around, we get two or three extra blouses, so we earn around ₹4,000 to ₹6,000. It depends on the season."*
* **Perceived Collateral & Documentation Wall (`Worker-02`):** *"On what trust would anyone give it to us? We don't have security... As for shop owners, they have IDs, income returns, and shop licenses. Because of that, they don't give us anything."*
* **Why Hard Core DSCR & Non-Over-Indebtedness Guardrails Matter (`Worker-02`):** *"If we take a loan, we won't be able to pay the interest, because we don't have a fixed monthly income. One month we make ₹15,000, and the next month we might make nothing at all."*
* **Real-World Loan-Scam & OTP Fear (`Worker-02`):** *"We get calls saying, 'We will give you a loan, we are speaking from the Reserve Bank, tell us your ATM card number, tell us your account number.' ... So we don't share OTPs or any of those details."*

---

## 3. Problem 3.2 Hypothesis Ledger (Official Q1–Q6 + Derived Metric Q7)

| Question | Desk Baseline Hypothesis | Captured Field Evidence (As of 5 Dec 2026) | Status |
| :--- | :--- | :--- | :--- |
| **Q1. Schemes heard of & source?** | High "Mudra Shishu" awareness; near-zero awareness of RBI ₹20L collateral-free mandate or CGTMSE/CGFMU. | **Lower awareness than hypothesized:** `Tailor-01` has zero awareness of *any* government loan scheme and has never received outreach; `Worker-02` assumes all schemes require a shop license, ITR, and collateral. Zero awareness of `RBI/2025-26/206` or SIDBI UAP. | **Revised** *(Awareness even lower than baseline)* |
| **Q2. Last loan stall point?** | ₹2L financial-statement cliff, boilerplate DPR rejections, or informal collateral demands. | `Worker-02` self-excluded before applying due to perceived ITR/shop-license/security wall ("On what trust would anyone give it to us?"). *Still need an owner who attempted a formal application.* | **Pending** *(Self-exclusion observed; need owner attempt)* |
| **Q3. Agent fee & actual work? (Primary Metric #1)** | ₹2,500–₹5,000 upfront + 10–15% cut for portal entry and template CMA. | Not yet captured in Interviews #1–#3 (kept open / desk-modeled). | **Pending (Open / Desk-Modeled)** *(Prioritize in Interview #4)* |
| **Q4. Informal records & sharing terms?** | *Naap* books, UPI QR, cloth bills; fear of tax/GST exposure and customer phone leaks. | **UPI confirmed:** `Worker-02` confirms shop owner uses **Paytm and Google Pay** (mostly Google Pay) for daily receipts. **New Trust Barrier Uncovered:** Both `Tailor-01` and `Worker-02` are actively wary of OTP/bank-detail sharing due to fake "Reserve Bank" loan scam calls. *Still need naap book photo & cloth-spend % check.* | **Partially Confirmed** *(UPI + OTP scam fear confirmed; naap/cloth % pending)* |
| **Q5. Banker "Yes" criteria & guarantee choice?** | Clean 12m banking, strict Core DSCR >= 1.40x, GSTIN quote, Udyam; CGFMU vs. CGTMSE choice. | **Validated (`Banker-03`, SBI Branch Manager, 10 Dec 2026):** Top 4 PMMY Kishore ₹3L delay/rejection reasons map 1:1 to BharatCredit modules: (1) missing/incomplete documents -> Agent 3 + `gstin_validator.py` + Tool E 15-item checklist; (2) undisclosed existing loans/liabilities -> Agent 2 informal debt probing + Tool C Core DSCR deduction (`1.77x` omitted-interest false-pass defense); (3) CIBIL/credit bureau issues -> Scenario 4 Rekha coaching + `RBI/2024-25/60` fortnightly CIC reporting; (4) incorrect declared income / bank transaction errors -> ReBIT AA `DEPOSIT` v1.1.3 de-noising + 40% cloth physical ceiling (`C_phys`). | **Validated** *(1:1 architecture alignment confirmed)* |
| **Q6. Midway drop-off drivers?** | 5–8 visits losing ₹800–₹1,500/visit; >30-day wait missing seasonal demand. | `Tailor-01` confirms ₹2,000–₹3,000/day regular revenue (₹4,000–₹6,000 peak), implying a single half-day branch trip costs **₹1,000–₹1,500+ in lost stitching revenue**—directly matching our desk range. *Still need direct visit-count testimony.* | **Partially Confirmed** *(Daily opportunity cost matches ₹800–₹1,500/visit)* |
| **Derived Q7. Lender cost of incomplete file? (Primary Metric #2)** | Modeled 8.25 hrs stalled vs. 11.50 hrs clean; modeled 1.65 hrs agentic (Tab 2 ROI currently `MODELED`). | **Validated & Recalibrated (`Banker-03`, SBI Branch Manager, 10 Dec 2026):** Clean file takes **3–5 working hours** (midpoint **4.0h**: 30–45m initial verification, 30–45m KYC/docs, 1h bank statement/cashflow analysis, 1h business verification, 1–2h credit assessment & sanction). Incomplete/stalled file takes **8–12 working hours** (midpoint **10.0h**: repeated doc verification, applicant re-contact, bank statement transaction legality re-checks, clarifying existing income, liabilities, and assets). Incomplete-file rework (`2.5x` clean effort) is the primary branch bottleneck. Honest downward recalibration from desk baseline (`4,984.8 hrs/yr`, `₹33.86L/yr`, `₹44.30L–₹45.16L`) to SBI field-calibrated (`3,814.8 hrs/yr` freed, `₹24.21L/yr` capacity freed, `₹34.65L–₹35.51L/branch/yr` single-cohort value). | **Validated & Recalibrated** *(Tab 2 defaults to `FIELD-CALIBRATED (NOV–DEC 2026)` with live Desk Baseline toggle)* |

---

## 4. Product & Architecture Insights Compounded from Interviews #1–#2

1. **Validates Ladies' Boutique Vertical Targeting (`[[prd]]` §3):** `Tailor-01` (ladies' blouse stitching: ₹2k–₹3k/day regular, ₹4k–₹6k/day peak) shows strong unit economics and demand, whereas `Worker-02` confirms gents' piece-rate tailoring is shrinking due to readymade garments. Locking our vertical slice onto established **ladies' tailoring boutiques** is validated by ground reality.
2. **Validates Seasonality-Adjusted BCRI `x1` (`[[tool_d_bcri]]`):** A 2x revenue jump during festivals (`Tailor-01`) proves why naive variance scoring penalizes viable tailors and why BharatCredit's seasonality-adjusted CV (`x1`) is essential.
3. **Validates Hard Core DSCR >= 1.40x Anti-Over-Indebtedness Gate (`[[tool_c_cashflow]]`):** `Worker-02`'s candid refusal of debt due to volatile ₹0–₹15,000/month earnings validates why BharatCredit screens out sub-scale/volatile applicants into **Tier 3 Coaching / Hard-Ineligible** rather than pushing unsuitable credit.
4. **Refines UX Trust Design for Gate S1 & Gate S8 OTP (`[[RBI-Digital-Lending-2025]]`):** Because respondents actively receive fraudulent *"Reserve Bank loan"* OTP scam calls, **cold-calling or unsolicited OTP links will fail**. This validates BharatCredit's in-person **SHG Bank Sakhi / JanAI Facilitator** assisted workflow, standalone Kannada DPDP Rule 3 notice, visible one-tap **"Revoke Consent & Delete My Data"** button, and printed/audio Kannada KFS before OTP entry.
