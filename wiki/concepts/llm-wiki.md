---
title: LLM Wiki
type: concept
created: 2026-12-02
updated: 2026-12-02
tags:
  - pkm
  - llm-agents
  - architecture
sources:
  - "[[llm-wiki-pattern]]"
source_count: 1
status: active
---

# LLM Wiki

An **LLM Wiki** is a personal knowledge base architecture where an LLM agent incrementally builds, cross-references, and maintains a persistent collection of interlinked markdown files on behalf of a human curator [[llm-wiki-pattern]].

## Core Metaphor
> [[obsidian|Obsidian]] is the IDE; the LLM is the programmer; the wiki is the codebase [[llm-wiki-pattern]].

## Three-Layer Architecture
1. **Raw Sources (`raw/`):** Immutable ground truth curated by the human (articles, papers, notes, images). The LLM reads from this layer but never modifies it.
2. **The Wiki (`wiki/`):** LLM-owned markdown files — source summaries, concept pages, entity pages, syntheses, and an evolving [[overview|Overview]].
3. **The Schema (`CLAUDE.md`):** A co-evolved specification defining directory structure, formatting conventions, and the exact workflows for `ingest`, `query`, and `lint`.

## Operations
- **Ingest:** Process a new raw source into a summary page, update all affected concept/entity pages, flag contradictions, update `index.md`, and append to `log.md`.
- **Query:** Use `index.md` to locate relevant pages, synthesize cited answers, and file high-value answers back into `wiki/syntheses/` so explorations compound.
- **Lint:** Audit the wiki for contradictions, stale claims, orphan pages, missing concept pages, and research gaps.

## Why It Works
Human-maintained wikis typically fail because bookkeeping overhead grows faster than value. Delegating cross-referencing, summarization, and consistency checks to an LLM drives maintenance cost near zero, fulfilling the associative-trail vision of the [[memex|Memex]] [[llm-wiki-pattern]].

## Related
- [[rag-vs-llm-wiki|RAG vs. LLM Wiki]]
- [[obsidian|Obsidian]]
- [[memex|Memex]]
