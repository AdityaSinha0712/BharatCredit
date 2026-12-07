---
title: "MSME Credit Schemes, Unnotified Budget Guardrail & Udyam DIC NIC-14105"
category: policies
status: active
effective_date: "2026-11-11"
sources:
  - "citations/pdfs/CCME ₹5L Card (PIB 2265005, Canara Bank CCME Terms), PMEGP 2.0 (PIB 2278392 & 2329819), and 333rd Parliamentary Standing Committee Report (Budget ₹2 Cr unnotified guardrail).pdf"
  - "citations/pdfs/PIB PRID 2334978 & 2334979 (11 Nov 2026 Stand-Up India extension) + Lok Sabha USQ 2243.pdf"
  - "citations/pdfs/DCMSME CGTMSE CGS-I Cir. 2512024-25, Cir. 241259261 & IME circular, Lok Sabha USQ 4416 & 3043, PIB 2157443, and SBI CGTMSE CGS-I Terms (Clause iii exclusivity).pdf"
  - "citations/pdfs/Udyam S.O. 1364(E), RBI2023-2427 (SIDBI UAP IMEs), and MoSPI NIC-2008 (14105).pdf"
  - "citations/texts/CCME_PMEGP_BUDGET2CR.txt"
  - "citations/texts/PIB_PRID_2334978.txt"
  - "citations/texts/UDYAM_NIC_14105.txt"
last_updated: 2026-12-08
tags: [policies, pmmy, stand-up-india, ccme, pmegp, udyam, nic-14105, unnotified-guardrail]
---

# MSME Credit Schemes, Unnotified Budget Guardrail & Udyam DIC NIC-14105

Statutory eligibility boundaries separating active credit rails from unoperationalised budget announcements, non-qualifying greenfield thresholds, and Udyam / DIC routing for custom tailoring (`NIC 14105`).

## 1. PMMY Kishore vs. Stand-Up India & PMEGP Disqualification Rules

- **Pradhan Mantri Mudra Yojana (PMMY — Tarun/Kishore up to ₹20L):**
  - Confirmed in `CGTMSE_CGS1_CLAUSE_III.txt` (Lok Sabha USQ 3043): *"Pradhan Mantri Mudra Yojana (PMMY) facilitates collateral-free institutional credit of up to ₹20 lakh to eligible micro enterprises."* Supports Savitha's `₹3,00,000` Kishore machinery + WC expansion when Core DSCR $\ge 1.40\times$ and guarantees rely on either [[cgfmu-nov11-2026]] or [[cgtmse-cgs1-exclusivity]].
- **Stand-Up India (`₹10 lakh` to `₹1 crore` Greenfield Only — Disqualified for ₹3.0L Existing Unit):**
  - Verified verbatim across Page 1 (`PIB PRID 2334978`, `11 NOV 2026`, OCR-verified from local PDF: extension *"for a period of 5 years upto 31.03.2031"*, `Rs.4,111 crore` corpus, *"for setting up new/green field enterprises"*, Composite/Term loan *"above Rs.10.00 lakh and upto Rs.1.00 crore (upto 85% of the project cost)"*) and Pages 2–4 (`Lok Sabha USQ 2243` dated `12.02.2026`, `2.75` lakh loans with `83%` women) inside `citations/texts/PIB_PRID_2334978.txt` (`OK_WITH_OCR_PAGES`).
  - **Savitha Disqualification Proof:** Disqualified on two deterministic predicates: loan request `₹3,00,000` $\le ₹10,00,000$ minimum AND enterprise is an **existing brownfield** tailoring shop, not a first-time greenfield setup.
- **PMEGP Margin Money (`Up to 35% Rural / 25% Urban Women Special Category`):**
  - Confirmed in `PIB_PRID_2334978.txt` (USQ 2243) and `CGTMSE_CGS1_CLAUSE_III.txt` (USQ 3043): margin money subsidy up to `35%` in rural areas / `25%` urban for Special Categories including women, strictly for **setting up of new micro enterprises** in the non-farm sector (collateral-free up to `₹20 lakh` per `RBI_2025_26_206.txt`). Disqualified for an existing enterprise expansion, though note **conditional** eligibility if pivoting to a documented new entity.

## 2. Hard Unnotified Budget Guardrails (333rd Parliamentary Standing Committee Report, March 2026)

Verified verbatim in `citations/texts/CCME_PMEGP_BUDGET2CR.txt` (Rajya Sabha Department-Related Parliamentary Standing Committee on Industry Report No. 333 on Demands for Grants `2026-27`, Pages 16–98):

- **Budget ₹2 Crore Scheme for First-Time Women / SC / ST Entrepreneurs:**
  - Committee Status Table Item 4: *"₹2 crore for five lakh women and SC/ST first-time entrepreneurs over five years ... EFC memorandum under examination; stakeholder inputs shared. **Not operationalised**."*
- **Credit Cards for Micro Enterprises (CCME — `₹5 lakh` Limit):**
  - Committee Status Table Item 3: *"Customised credit cards with ₹5 lakh limit for Udyam-registered micro enterprises; ten lakh cards targeted in first year ... Draft scheme prepared; stakeholder consultations held; inter-ministerial meeting conducted. **Not operationalised**."*
  - Verbatim Para `2.10–2.11` warning: Both flagship Budget initiatives *"remain unimplemented nearly twelve months after their announcement"*.
- **BharatCredit Guardrail:** Agent 4 & Tool B MUST treat unnotified schemes (specifically Budget ₹2 Cr term loan) as `NOT_OPERATIONALISED` / blocked rather than recommending unnotified Budget quotas as live bank rails. *(Note: Pages 1–15 of `CCME...pdf` containing PIB/Canara Bank CCME web printouts are image-only/sparse captures in `pypdf`; parliamentary status is anchored verbatim on Pages 16–98.)*

## 3. Udyam Reclassification, UAP IMEs & NIC-2008 `14105`

Extracted cleanly from `citations/texts/UDYAM_NIC_14105.txt`:

- **`S.O. 1364(E)` (21 Mar 2025, w.e.f. 01 Apr 2025):** Raised Micro investment/turnover ceilings from `₹1 cr / ₹5 cr` to **`₹2.5 crore` investment and `₹10 crore` turnover** (amending `S.O. 2119(E)`).
- **`S.O. 2119(E)` Para 9(2) & 9(4):** Designates District Industries Centres (**DICs**) as Single Window facilitation centres for Udyam registration/grievance redressal (`Bengaluru Rural DIC` / `Ramanagara DIC` in Tool E & `mock_dpi.py`).
- **`RBI/2023-24/27` (09 May 2023 — Udyam Assist Platform):** Formalizes GST-exempt Informal Micro Enterprises (**IMEs**) via SIDBI's Udyam Assist Platform (UAP); UAC is treated *"at par with Udyam Registration Certificate for the purpose of availing Priority Sector Lending (PSL) benefits."*
- **MoSPI NIC-2008 Class `14105`:** Explicitly defines Division `14` (Manufacture of wearing apparel) -> **`14105 Custom tailoring`**, matching both Savitha and Rekha's tailoring businesses.
