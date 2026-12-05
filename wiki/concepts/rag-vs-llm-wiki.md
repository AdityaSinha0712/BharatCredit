---
title: RAG vs. LLM Wiki
type: concept
created: 2026-12-02
updated: 2026-12-02
tags:
  - rag
  - pkm
  - llm-agents
sources:
  - "[[llm-wiki-pattern]]"
source_count: 1
status: active
---

# RAG vs. LLM Wiki

Compares standard Retrieval-Augmented Generation (RAG) workflows against the persistent [[llm-wiki|LLM Wiki]] pattern [[llm-wiki-pattern]].

| Dimension | Standard RAG (e.g., NotebookLM, file uploads) | [[llm-wiki\|LLM Wiki]] |
| --- | --- | --- |
| **When synthesis happens** | At query time, from scratch on every question | At ingest time, compiled once and updated incrementally |
| **Knowledge accumulation** | None — fragments are re-retrieved each time | Compounding — cross-references, summaries, and query answers persist |
| **Contradiction handling** | Often missed or re-discovered per query | Explicitly flagged and tracked across pages |
| **Retrieval mechanism** | Vector/chunk embeddings over raw files | `index.md` catalog (and optional hybrid search like `qmd` at scale) |
| **Human visibility** | Opaque vector index | Transparent, browsable markdown graph in [[obsidian\|Obsidian]] |

## Key Insight
Standard RAG treats documents as a static search index; an [[llm-wiki|LLM Wiki]] treats knowledge as a living, compiled codebase where both ingested sources and answered queries compound over time [[llm-wiki-pattern]].

## Related
- [[llm-wiki|LLM Wiki]]
- [[llm-wiki-pattern|Source: LLM Wiki Pattern Idea File]]
