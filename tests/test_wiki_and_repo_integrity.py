"""Automated wiki, citations manifest, policy graph, and repository hygiene integrity tests."""

import json
from pathlib import Path

from scripts.lint_wiki import (
    REPO_ROOT,
    audit_citations_and_policy_graph,
    audit_no_tracked_secrets_or_raw_audio,
    audit_secondary_urls_and_hype,
    audit_wiki_links_and_frontmatter,
    run_all_audits,
)


def test_wiki_links_frontmatter_orphans_and_log_format_pass() -> None:
    errors = audit_wiki_links_and_frontmatter(REPO_ROOT)
    assert errors == [], f"Wiki link/frontmatter issues: {errors}"


def test_zero_secondary_urls_and_zero_hype_claims_across_wiki_and_agents() -> None:
    errors = audit_secondary_urls_and_hype(REPO_ROOT)
    assert errors == [], f"Secondary URL or hype issues: {errors}"


def test_all_fourteen_citations_and_nine_policy_graph_nodes_verify_cleanly() -> None:
    manifest = json.loads(
        (REPO_ROOT / "citations" / "manifest.json").read_text(encoding="utf-8")
    )
    graph = json.loads(
        (
            REPO_ROOT / "data" / "policy_graph" / "schemes_temporal_graph.json"
        ).read_text(encoding="utf-8")
    )
    assert len(manifest) == 14
    assert len(graph["nodes"]) == 9

    errors = audit_citations_and_policy_graph(REPO_ROOT)
    assert errors == [], f"Citations or policy graph issues: {errors}"


def test_no_tracked_secrets_or_raw_media_and_full_audit_clean() -> None:
    media_errors = audit_no_tracked_secrets_or_raw_audio(REPO_ROOT)
    assert media_errors == [], f"Secret or raw media issues: {media_errors}"

    report = run_all_audits(REPO_ROOT)
    assert all(len(v) == 0 for v in report.values()), f"Audit failures: {report}"
