---
title: "Source: LLM Wiki Pattern Idea File"
type: source
created: 2026-12-02
updated: 2026-12-02
tags:
  - pkm
  - llm-agents
  - knowledge-management
raw_source: "raw/notes/llm-wiki-pattern.md"
sources:
  - "[[llm-wiki-pattern]]"
source_count: 1
status: active
---

# Source: LLM Wiki Pattern Idea File

**Raw file:** `raw/notes/llm-wiki-pattern.md`
**Ingested:** 2026-12-02

## Summary
Proposes the [[llm-wiki|LLM Wiki]] pattern as an alternative to standard RAG for personal knowledge management. Instead of re-deriving synthesis from raw document chunks on every query, an LLM agent compiles and continuously maintains a persistent, interlinked markdown wiki inside [[obsidian|Obsidian]] governed by a co-evolved schema (`CLAUDE.md`).

## Key Takeaways
- **Compounding over re-derivation:** Knowledge is compiled once on ingest and kept current across pages, rather than re-synthesized at query time (see [[rag-vs-llm-wiki|RAG vs. LLM Wiki]]).
- **Division of labor:** The human curates raw sources, explores, and asks questions; the LLM handles summarizing, cross-referencing, contradiction tracking, and bookkeeping.
- **Three-layer architecture:** Immutable `raw/` sources, LLM-owned `wiki/` markdown files, and a co-evolved `CLAUDE.md` schema.
- **Three core operations:** `ingest` (integrate new sources across 10–15 pages), `query` (answer with citations and file good answers back into the wiki), and `lint` (periodic health checks for contradictions, orphans, and gaps).
- **Lightweight navigation:** `index.md` (content catalog) + `log.md` (append-only chronological history) scale to hundreds of pages without requiring vector databases; optional tools like `qmd` can be added later.
- **Historical lineage:** Realizes the maintenance layer missing from Vannevar Bush's 1945 [[memex|Memex]] vision.

## Concepts & Entities Linked
- [[llm-wiki|LLM Wiki]]
- [[rag-vs-llm-wiki|RAG vs. LLM Wiki]]
- [[obsidian|Obsidian]]
- [[memex|Memex]]
