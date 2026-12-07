---
title: "RBI Digital Lending Directions 2025, DPDP Rules 2025 & Sahamati AA Guardrails"
category: policies
status: active
effective_date: "2025-11-13"
sources:
  - "citations/texts/RBI_Digital_Lending_Directions_2025_Id12848.txt"
  - "citations/pdfs/MeitY_DPDP_Rules_2025_Gazette.pdf"
  - "citations/texts/DPDP_RULES_2025.txt"
  - "citations/pdfs/Sahamati_Code_of_Conduct_v2.2.0_Oct2026.pdf"
  - "citations/texts/SAHAMATI_COC_V2_2_0.txt"
  - "citations/texts/Sahamati_Purpose_Codes.txt"
  - "citations/texts/ReBIT_AA_deposit_schema_doc.txt"
last_updated: 2026-12-08
tags: [policies, rbi-digital-lending, dpdp-2025, sahamati, rebit-deposit, consent]
---

# RBI Digital Lending Directions 2025, DPDP Rules 2025 & Sahamati AA Guardrails

Primary statutory contract governing unbiased lender views, vernacular KFS, zero borrower LSP fees, direct vendor NEFT end-use control, DPDP consent/purge partitioning, and Sahamati v2.2.0 Account Aggregator codes.

## 1. RBI (Digital Lending) Directions, 2025 (`RBI/2025-26/36`, Dated 08 May 2025)

Extracted from `citations/texts/RBI_Digital_Lending_Directions_2025_Id12848.txt`:

- **Para 6 — Multiple Lenders View (w.e.f. 01 Nov 2025):**
  - Verbatim clause: *"LSP shall provide a digital view of all the loan offers matching the borrower's request on the DLA which meets the requirement of the borrower. The name of the unmatched lenders shall also be disclosed in the digital view."* (`/api/v1/mock/cbs` in `mock_dpi.py`).
- **Para 8 — Key Fact Statement (KFS) & APR:** Mandates transparent KFS per Circular `DOR.STR.REC.13/13.03.00/2024-25` (rendered in Kannada + English by Tool E at `/api/v1/tools/e/download/kfs/{case_id}.pdf`).
- **Para 9 — Direct Disbursal, Specific End-Use & Zero Borrower Fee (`9.i` & `9.iv`):**
  - Verbatim `9.i`: Enables *"disbursals for specific end use, provided the loan is disbursed directly into the bank account of the end-beneficiary"* and bars disbursement into LSP or third-party accounts — anchoring BharatCredit's `DIRECT_NEFT_TO_GSTIN_VENDOR` lock for Savitha's `₹1,80,000` machinery Term Loan and prohibition on informal debt refinancing.
  - Verbatim `9.iv`: *"any fees, charges, reimbursements, etc. payable to LSP are paid directly by the RE and are not charged to or collected from the borrowers separately by LSP."*
- **Para 10 — Cooling-Off Period:** Penalty-free exit window by paying principal + proportionate APR for a Board-determined period *"not being less than one day"* (`cooling_off_days >= 1`).
- **Para 11 — Grievance Redressal:** Nodal Grievance Redressal Officer details of RE and LSP displayed prominently on DLA/website and inside KFS.
- **Para 12 & Para 13 — Consent, Revocation Deletion & India Localization:**
  - `12.i`: Prohibits accessing mobile files/media/contact lists/call logs; permits one-time camera/mic access solely with explicit borrower consent.
  - `12.ii`: Grants borrower right to *"revoke consent already granted to collect personal data and if required, make the RE/LSP delete/ forget the data."*
  - `13.i / 13.iii / 13.iv`: LSP may not store personal data beyond basic minimal operational identifiers; **no biometric data** stored/collected; **all data stored only in servers located within India**.

## 2. MeitY DPDP Rules, 2025 (`G.S.R. 846(E)`, Dated 13 Nov 2025)

Extracted from `citations/texts/DPDP_RULES_2025.txt`:

- **Rule 3 — Standalone Itemized Notice:** Notice given by Data Fiduciary must *"be presented and be understandable independently of any other information"* with itemized goods/services and specific purpose.
- **Rule 6(1)(e) — 1-Year Audit & Security Log Retention:** Requires retaining *"such logs and personal data for a period of one year, unless compliance with any law for the time being in force requires otherwise"* for detection/remediation of unauthorized access.
- **Rule 8 & Third/Seventh Schedules:** Defines erasure timelines when specified purpose is no longer served (with 48-hour advance notice under `8(2)` and minimum 1-year processing log retention under `8(3)` / Seventh Schedule).
- **Prototype Architectural Partition (`tool_a_consent.py` + `state_store.py`):** Immediately purges `rebit_raw`, `ocr_images`, and `cognis_financial_facts` upon revocation (`RBI Para 12.ii/13.i`) with fail-closed `403 CONSENT_REVOKED`, while keeping strictly non-financial compliance events (`case_id_hash`, `consent_artefact_id`, `event_type`, `erasure_receipt_id`) for `365 days`.

## 3. Sahamati Code of Conduct v2.2.0 & ReBIT `DEPOSIT` v1.1.3

- **Sahamati CoC v2.2 (14 Oct 2026, `SAHAMATI_COC_V2_2_0.txt`):**
  - **`CC016` (Mandatory):** *"A consent artefact can never be 'irrevocable'... All consent requests placed in the AA ecosystem must be revocable."*
  - **`CC017` (Clarificatory):** Separates `'Data Life'` (FIU raw-data processing window) from `'Data Storage'` (regulatory archival rules); soft-delete / non-processing once Data Life expires.
  - **`CC032` (Mandatory):** Prohibits seeking an *"overriding/ wrapper consent on top of a consent for data to be fetched through the AA framework."*
- **Sahamati Purpose Code `103` (`Sahamati_Purpose_Codes.txt`):** Category `2` (`Financial Reporting`) — `"Aggregated statement"` (`Purpose 103`), paired with `ONETIME` fetch in Tool A.
- **ReBIT `deposit.xsd` v1.1.3 (`ReBIT_AA_deposit_schema_doc.txt`):** Canonical namespace `http://api.rebit.org.in/FISchema/deposit` (`Account`, `Holder`, `Holders`, `Pending`, `Profile`, `Summary`, `Transaction`, `Transactions`) enforced via `ConfigDict(extra="forbid")` in `backend/schemas/rebit_deposit.py`.
