---
title: "CGFMU Guarantee Scheme & Post-11 Nov 2026 Policy Regime"
category: policies
status: active
effective_date: "2026-11-11"
sources:
  - "citations/pdfs/PIB PRID 2334976 & 2334977 (11 Nov 2026 CGFMU extension, 0.75% fee cut & dual coverage basis).pdf"
  - "citations/pdfs/NCGTC Official CGFMU FAQ (18 Feb 2025 — Q8, Q16, Q34, Q42).pdf"
  - "citations/texts/NCGTC_CGFMU_FAQ.txt"
  - "citations/texts/PIB_PRID_2334976.txt"
last_updated: 2026-12-08
tags: [policies, cgfmu, ncgtc, guarantee, nov-2026, udyam-fallback]
---

# CGFMU Guarantee Scheme & Post-11 Nov 2026 Policy Regime

Part A statutory reference for Credit Guarantee Fund for Micro Units (CGFMU), governing pre- vs. post-11 Nov 2026 regime toggling, Zero-Delay fallback when Udyam is missing, and non-duplication rules.

## 1. NCGTC Official CGFMU FAQ Provisions (Verified Verbatim Text Layer)

Extracted from `citations/texts/NCGTC_CGFMU_FAQ.txt` (`NCGTC Official CGFMU FAQ (18 Feb 2025 — Q8, Q16, Q34, Q42).pdf`, Pages 1 & 3):

- **Q8 (MUDRA Exposure Stacking Guardrail):** Allows an eligible borrower with an existing MUDRA loan to avail another covered facility provided total exposure does not exceed the maximum eligible scheme limit under CGFMU.
- **Q16 (Coverage Mechanics — FY 2020-21 Onward Micro Loans):**
  - Verbatim clause: *"First loss to the extent of 3% of the amount in default will be borne by the MLI and therefore, will be excluded for the claim. Out of the balance portion, the 'extent of guarantee' will be to 75% of 'Amount in Default', subject to maximum pay out cap of 15% of the crystallized portfolio."*
  - Net effective guarantee coverage on amount in default: $0.75 \times (1 - 0.03) = 72.75\%$ (and $75\%$ with zero first-loss / no $15\%$ payout cap for guaranteed SHG portfolios).
- **Q34 (Zero-Delay Fallback When Udyam Is Missing):**
  - Verbatim Q&A: *"34. Whether registration under MSMED Act is necessary for micro loans covered under CGFMU? No."*
  - **BharatCredit Product Impact:** When a borrower (such as `Savitha` with `missing_udyam=true`) lacks Udyam Registration, CGTMSE is disabled and the lender can elect CGFMU immediately with zero sanction delay while routing pre-filled NIC-2008 `14105` drafts to the jurisdictional District Industries Centre (DIC). See [[schemes-pmmy-standup-ccme-pmegp-udyam]].
- **Q42 (Mutual Exclusivity / Non-Duplication Rule):**
  - Verbatim rule: *"42. The Scheme does not permit obtention of insurance / Guarantee cover in which risks are additionally covered by Government or by any general insurer or any other person or association of persons carrying on the business of insurance, guarantee or indemnity to the extent they are so covered."*
  - **Cross-Reference:** Pairs symmetrically with [[cgtmse-cgs1-exclusivity]] to enforce BharatCredit's strict Either/Or guarantee radio lock (`[:MUTUALLY_EXCLUSIVE_WITH]`).

## 2. Temporal Transition Regime (`2026-11-01` vs. `2026-11-15`)

- **Spec & Temporal Node Contract (`prd.md` §4.3, `blueprint.md` §4.2):**
  - **Pre-11 Nov 2026 (`CGFMU_PRE_NOV2026`, evaluated at `2026-11-01`):** `1.00%` annual fee on composite portfolio basis under legacy CGFMU window.
  - **Post-11 Nov 2026 (`CGFMU_POST_NOV2026`, evaluated at `2026-11-15`):** `PIB PRID 2334976` (OCR-verified verbatim from Page 1 of the local PDF in `citations/texts/PIB_PRID_2334976.txt`) extends CGFMU for five years `upto 31.03.2031` (`FY 2026-27 to FY 2030-31`, `Rs.5,000 crore` corpus facilitating `Rs.12.6 lakh crore`), decreases the guarantee fee *"from @1% p.a. to @ 0.75% p.a."* (SHG `0.25%` Year 1 / `0.50%` subsequent unchanged), and establishes dual coverage basis: *"Linked to the disbursement amount in case of working capital limits and outstanding amount for term loan accounts to reflect the actual risk exposure of LIs."*
- **Extraction Status:** `OCR_VERIFIED_FROM_LOCAL_PDF` — Page 1 vector-outlined text verified visually from local PDF into `citations/texts/PIB_PRID_2334976.txt` for direct Tool B verbatim matching.
