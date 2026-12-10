---
title: Wiki Activity Log
type: log
updated: 2026-12-10
---

# Wiki Activity Log

Append-only chronological record of all `init`, `ingest`, `query`, and `lint` operations.
Format: `## [YYYY-MM-DD] <operation> | <title>`

---

## [2026-12-02] init | Bootstrap LLM Wiki Vault
- **Schema:** Created `CLAUDE.md` with 3-layer architecture, folder conventions, YAML frontmatter standard, and `ingest` / `query` / `lint` workflows.
- **Directories:** Created `raw/{articles,papers,notes,assets}` and `wiki/{sources,concepts,entities,syntheses}`.
- **Navigation:** Initialized `index.md`, `log.md`, and `wiki/overview.md`.

## [2026-12-02] ingest | LLM Wiki Pattern Idea File
- **Raw source:** `raw/notes/llm-wiki-pattern.md`
- **Created:**
  - `wiki/sources/llm-wiki-pattern.md`
  - `wiki/concepts/llm-wiki.md`
  - `wiki/concepts/rag-vs-llm-wiki.md`
  - `wiki/entities/obsidian.md`
  - `wiki/entities/memex.md`
- **Updated:**
  - `wiki/overview.md`
  - `index.md`

## [2026-12-05] ingest | Wave 1 Field Interviews #1 & #2 (Tailor-01 & Worker-02, Peri-Urban Bengaluru)
- Populated `wiki/field-evidence/q1_q7_field_ledger.md` with coarsened anonymized summaries and verbatim quotes.
- Revised Q1 (scheme awareness even lower than desk baseline); partially confirmed Q4 (Google Pay/Paytm usage + major OTP/RBI-impersonation scam trust barrier) and Q6 (₹2k-₹3k daily blouse revenue implies ₹1k-₹1.5k/visit opportunity cost).
- Validated ladies' boutique vertical targeting, BCRI `x1` seasonality adjustment (2x festival swing), hard Core DSCR anti-over-indebtedness screening, and assisted facilitator trust model for Gate S1/S8 OTP.
- Open P0 field gaps remaining: Q3 (agent fee), Q4 (*naap* book & 40% cloth share), Q5 (banker criteria/guarantee), and Derived Q7 (officer hours).

## [2026-12-08] ingest | Part A Primary Statutory Citations & Policy Wiki Pages
- **Primary archival index:** Extracted UTF-8 `.txt` from all 10 PDFs in `citations/pdfs/` via `pypdf` inside `bharatcredit:t14` into `citations/texts/` without modifying any existing files; indexed all 14 sources (`10` PDF-extracted + `4` existing primary texts) in `citations/manifest.json` with SHA-256 checksums and character counts.
- **Honesty extraction flags:** `citations/pdfs/PIB PRID 2334976 & 2334977 (11 Nov 2026 CGFMU extension, 0.75% fee cut & dual coverage basis).pdf` extracted `17` chars (`=== [PAGE 1] ===`, `IMAGE_ONLY_LT_200_CHARS` — `0` body chars in text layer); partial image-only page ranges also recorded for `PIB PRID 2334978...pdf` (page 1), `DCMSME CGTMSE CGS-I...pdf` (pages 9-10), `CCME...pdf` (pages 1-15), and `NCGTC Official CGFMU FAQ...pdf` (page 2 worked examples).
- **Created policy wiki pages:**
  - `wiki/policies/cgfmu-nov11-2026.md`
  - `wiki/policies/cgtmse-cgs1-exclusivity.md`
  - `wiki/policies/rbi-digital-lending-2025-and-dpdp.md`
  - `wiki/policies/rbi-mse-collateral-and-cic.md`
  - `wiki/policies/schemes-pmmy-standup-ccme-pmegp-udyam.md`
- **Updated:** `wiki/index.md` and `wiki/log.md`.

## [2026-12-08] ingest | Surgical OCR Verification of Vector-Outlined PDF Pages
- **Scope:** Visually inspected rendered page screenshots directly from immutable local PDFs for vector-outlined pages that had `0` selectable `pypdf` chars and transcribed exact verbatim text into existing `citations/texts/`:
  - `citations/texts/PIB_PRID_2334976.txt` (Page 1: `PIB PRID 2334976`, `0.75%` fee cut, dual coverage basis, `upto 31.03.2031`, status `OCR_VERIFIED_FROM_LOCAL_PDF`).
  - `citations/texts/PIB_PRID_2334978.txt` (Page 1: `PIB PRID 2334978` Stand-Up India extension `upto 31.03.2031`, `Rs.10.00 lakh` to `Rs.1.00 crore` greenfield rule prepended before unmodified Pages 2-4 `Lok Sabha USQ 2243`, status `OK_WITH_OCR_PAGES`).
  - `citations/texts/CGTMSE_CGS1_CLAUSE_III.txt` (Pages 9-10: `PIB PRID 2157443` and SBI CGTMSE CGS-I Clause `(iii)` excluding credit facilities covered via NCGTC Ltd appended after unmodified Pages 1-8, status `OK_WITH_OCR_PAGES`).
- **Updated:** `citations/manifest.json`, `wiki/policies/cgfmu-nov11-2026.md`, `wiki/policies/cgtmse-cgs1-exclusivity.md`, `wiki/policies/schemes-pmmy-standup-ccme-pmegp-udyam.md`, `wiki/index.md`, and `wiki/log.md`; deleted `tmp/ocr_pages/`.

## [2026-12-09] lint | Mid-Sprint Wiki, Citations & Policy Graph Integrity Audit
- **Auditor:** Added deterministic `scripts/lint_wiki.py` and locked automated checks in `tests/test_wiki_and_repo_integrity.py`.
- **Wiki Fixes Applied:** Replaced stale broken `[[CLAUDE|Operating Schema]]` wikilinks in `wiki/index.md` and `wiki/overview.md` with canonical `AGENTS.md` references; updated `updated: 2026-12-09` frontmatter.
- **Verified Clean:** Zero broken wikilinks, zero orphan wiki pages, valid YAML frontmatter across all `wiki/**/*.md`, all 14 `citations/manifest.json` SHA-256 hashes and PDF paths verified, all 9 `schemes_temporal_graph.json` nodes linked to valid manifest IDs with verbatim local excerpts, zero forbidden secondary URLs or hype claims, and zero tracked `.env` or raw `.mp4`/`.m4a` field media.

## [2026-12-10] ingest | Wave 2 Field Interview (Banker-03 SBI Manager) — Q5 & Q7 Calibration
- **Respondent:** `Banker-03` (SBI Branch Manager, Karnataka — anonymized, zero PII).
- **Q7 Calibration:** Clean PMMY Kishore ₹3L file takes `3–5` working hours (midpoint `4.0h`), whereas an incomplete/stalled file takes `8–12` working hours (midpoint `10.0h`, `2.5x` rework bottleneck). Recalibrated Tab 2 P&L from desk baseline (`4,984.8 hrs/yr`, `₹33.86L/yr`, `₹44.30L–₹45.16L`) to SBI Field-Calibrated (`3,814.8 hrs/yr` freed, `₹24.21L/yr` capacity freed, `₹34.65L–₹35.51L/branch/yr` single-cohort value).
- **Q5 Validated:** Missing/incomplete docs, undisclosed existing loans/liabilities, CIBIL/credit bureau issues, and incorrect declared income/bank transaction errors map 1:1 to Agent 3 + `gstin_validator.py` + Tool E, Agent 2 + Tool C Core DSCR, Scenario 4 + `RBI/2024-25/60`, and ReBIT AA de-noising + `C_phys`.
- **Open Gap Retained:** Q3 (Bank Mitra/middleman fee) remains honestly marked open/desk-modeled pending `Boutique-04 / BC-04`.
- **Updated:** `wiki/field-evidence/q1_q7_field_ledger.md`, `wiki/index.md`, `wiki/log.md`, `frontend/index.html`, `frontend/js/tab2_branch_mgr.js`, `README.md`, and `tests/test_economics_pnl.py`.
