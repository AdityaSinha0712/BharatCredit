---
title: Obsidian
type: entity
created: 2026-12-02
updated: 2026-12-02
tags:
  - tools
  - pkm
sources:
  - "[[llm-wiki-pattern]]"
source_count: 1
status: active
---

# Obsidian

**Obsidian** is a local-first markdown knowledge base application used as the human-facing reading and exploration interface ("the IDE") in the [[llm-wiki|LLM Wiki]] workflow [[llm-wiki-pattern]].

## Role in This Vault
- **Real-time browsing:** View LLM-authored edits live alongside the agent, following `[[wikilinks]]` and backlinks.
- **Graph View:** Visually inspect the shape of the knowledge base — identifying hub pages, topic clusters, and orphan notes.
- **Web Clipper & Local Assets:** Clip web articles into `raw/articles/` and download attachments locally into `raw/assets/` so the LLM can inspect images directly.
- **Optional Plugins:**
  - *Dataview:* Query YAML frontmatter (`tags`, `updated`, `source_count`, `status`) to render dynamic tables.
  - *Marp:* Generate slide decks directly from wiki markdown.

## Related
- [[llm-wiki|LLM Wiki]]
- [[llm-wiki-pattern|Source: LLM Wiki Pattern Idea File]]
