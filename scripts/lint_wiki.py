"""Deterministic Obsidian LLM Wiki, Citations Manifest, Policy Graph & Hygiene Auditor."""

import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent

FORBIDDEN_SECONDARY_DOMAINS = (
    "scribd.com",
    "wikipedia.org",
    "cleartax.in",
    "bankbazaar.com",
    "paisabazaar.com",
    "indiatimes.com",
)

FORBIDDEN_HYPE_PHRASES = (
    "audit-proof",
    "zero hallucinations",
    "zero-hallucination",
    "guaranteed sanction",
    "instant approval",
    "100% accurate",
)

WIKILINK_REGEX = re.compile(r"\[\[([^\]|\\]+)(?:\\?\|[^\]]+)?\]\]")
LOG_HEADING_REGEX = re.compile(
    r"^## \[\d{4}-\d{2}-\d{2}\] (?:init|ingest|query|lint) \| .+$"
)
FENCED_CODE_REGEX = re.compile(r"```.*?```", re.DOTALL)
INLINE_CODE_REGEX = re.compile(r"`[^`\n]+`")


def _normalize_ws(text: str) -> str:
    return " ".join(text.split()).lower()


def _has_valid_yaml_frontmatter(text: str) -> bool:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return False
    closing_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            closing_idx = idx
            break
    if closing_idx is None or closing_idx <= 1:
        return False
    fm_lines = [ln for ln in lines[1:closing_idx] if ln.strip()]
    return any(":" in ln for ln in fm_lines)


def _extract_wikilinks(markdown_text: str) -> list[str]:
    stripped = FENCED_CODE_REGEX.sub("", markdown_text)
    stripped = INLINE_CODE_REGEX.sub("", stripped)
    return [m.group(1).strip() for m in WIKILINK_REGEX.finditer(stripped)]


def audit_wiki_links_and_frontmatter(repo_root: Path = REPO_ROOT) -> list[str]:
    errors: list[str] = []
    wiki_dir = repo_root / "wiki"
    if not wiki_dir.is_dir():
        return ["Missing wiki/ directory."]

    md_files = sorted(wiki_dir.rglob("*.md"))
    valid_stems = {p.stem for p in md_files}
    valid_rel_no_ext = {
        p.relative_to(wiki_dir).with_suffix("").as_posix() for p in md_files
    }

    for md_path in md_files:
        rel = md_path.relative_to(repo_root).as_posix()
        text = md_path.read_text(encoding="utf-8")

        if md_path.name != "CLAUDE.md" and not _has_valid_yaml_frontmatter(text):
            errors.append(f"FRONTMATTER_INVALID: {rel}")

        for raw_target in _extract_wikilinks(text):
            target_no_anchor = raw_target.split("#", 1)[0].strip()
            if not target_no_anchor:
                continue
            target_clean = target_no_anchor.removesuffix(".md")
            target_stem = Path(target_clean).name
            if target_clean not in valid_rel_no_ext and target_stem not in valid_stems:
                errors.append(
                    f"BROKEN_WIKILINK: {rel} -> [[{raw_target}]]"
                )

    index_path = wiki_dir / "index.md"
    if not index_path.is_file():
        errors.append("MISSING_INDEX: wiki/index.md not found.")
    else:
        index_text = index_path.read_text(encoding="utf-8")
        index_links = {
            Path(t.split("#", 1)[0].strip().removesuffix(".md")).name
            for t in _extract_wikilinks(index_text)
        }
        for folder in ("policies", "field-evidence", "concepts", "entities"):
            sub_dir = wiki_dir / folder
            if not sub_dir.is_dir():
                continue
            for page in sorted(sub_dir.glob("*.md")):
                if page.stem not in index_links:
                    rel = page.relative_to(repo_root).as_posix()
                    errors.append(f"ORPHAN_WIKI_PAGE: {rel} not linked in wiki/index.md")

    log_path = wiki_dir / "log.md"
    if not log_path.is_file():
        errors.append("MISSING_LOG: wiki/log.md not found.")
    else:
        log_lines = log_path.read_text(encoding="utf-8").splitlines()
        log_headings = [ln for ln in log_lines if ln.startswith("## [")]
        if not log_headings:
            errors.append("EMPTY_LOG: wiki/log.md has no parseable ## [YYYY-MM-DD] entries.")
        for heading in log_headings:
            if not LOG_HEADING_REGEX.fullmatch(heading):
                errors.append(f"MALFORMED_LOG_ENTRY: {heading}")

    return errors


def audit_secondary_urls_and_hype(repo_root: Path = REPO_ROOT) -> list[str]:
    errors: list[str] = []
    scan_paths: list[Path] = []

    for folder in ("wiki", "lyzr/agents", "frontend"):
        target_dir = repo_root / folder
        if target_dir.is_dir():
            for path in sorted(target_dir.rglob("*")):
                if not path.is_file():
                    continue
                if "assets/vendor" in path.as_posix():
                    continue
                if path.suffix.lower() in (".md", ".html", ".css", ".js", ".json", ".txt"):
                    scan_paths.append(path)

    readme = repo_root / "README.md"
    if readme.is_file():
        scan_paths.append(readme)

    for path in scan_paths:
        rel = path.relative_to(repo_root).as_posix()
        text_lower = path.read_text(encoding="utf-8", errors="ignore").lower()
        for domain in FORBIDDEN_SECONDARY_DOMAINS:
            if domain in text_lower:
                errors.append(f"FORBIDDEN_SECONDARY_URL: {rel} contains {domain!r}")
        for phrase in FORBIDDEN_HYPE_PHRASES:
            if phrase in text_lower:
                errors.append(f"FORBIDDEN_HYPE_PHRASE: {rel} contains {phrase!r}")

    return errors


def audit_citations_and_policy_graph(repo_root: Path = REPO_ROOT) -> list[str]:
    errors: list[str] = []
    manifest_path = repo_root / "citations" / "manifest.json"
    graph_path = repo_root / "data" / "policy_graph" / "schemes_temporal_graph.json"

    if not manifest_path.is_file():
        return ["MISSING_MANIFEST: citations/manifest.json not found."]
    if not graph_path.is_file():
        return ["MISSING_POLICY_GRAPH: data/policy_graph/schemes_temporal_graph.json not found."]

    manifest: dict[str, Any] = json.loads(manifest_path.read_text(encoding="utf-8"))
    txt_cache: dict[str, str] = {}

    for cid, entry in manifest.items():
        txt_rel = entry.get("extracted_txt")
        if not txt_rel:
            errors.append(f"MANIFEST_MISSING_TXT_FIELD: {cid}")
            continue
        txt_path = repo_root / txt_rel
        if not txt_path.is_file():
            errors.append(f"MANIFEST_TXT_NOT_FOUND: {cid} -> {txt_rel}")
            continue

        raw_bytes = txt_path.read_bytes()
        actual_sha = hashlib.sha256(raw_bytes).hexdigest()
        expected_sha = entry.get("sha256_txt")
        if actual_sha != expected_sha:
            errors.append(
                f"MANIFEST_SHA256_MISMATCH: {cid} expected={expected_sha} actual={actual_sha}"
            )

        char_count = int(entry.get("char_count", 0))
        if char_count < 500:
            errors.append(f"MANIFEST_CHAR_COUNT_LOW: {cid} char_count={char_count}")

        pdf_rel = entry.get("pdf_path")
        if pdf_rel is not None and not (repo_root / pdf_rel).is_file():
            errors.append(f"MANIFEST_PDF_NOT_FOUND: {cid} -> {pdf_rel}")

        txt_cache[cid] = _normalize_ws(raw_bytes.decode("utf-8", errors="replace"))

    graph: dict[str, Any] = json.loads(graph_path.read_text(encoding="utf-8"))
    nodes = graph.get("nodes", [])
    if not nodes:
        errors.append("POLICY_GRAPH_EMPTY: no nodes found.")

    for node in nodes:
        node_id = node.get("node_id") or node.get("id") or "UNKNOWN"
        cid = node.get("circular_id")
        if cid not in manifest:
            errors.append(f"POLICY_NODE_UNKNOWN_CIRCULAR: {node_id} -> {cid}")
            continue

        excerpts = node.get("verbatim_excerpts") or []
        if not excerpts:
            errors.append(f"POLICY_NODE_NO_EXCERPTS: {node_id}")
            continue

        norm_source = txt_cache.get(cid, "")
        matched_any = False
        for excerpt in excerpts:
            norm_ex = _normalize_ws(str(excerpt))
            if norm_ex and norm_ex in norm_source:
                matched_any = True
                break
        if not matched_any:
            errors.append(
                f"POLICY_NODE_VERBATIM_MISMATCH: {node_id} ({cid}) has no matching excerpt"
            )

    return errors


def audit_no_tracked_secrets_or_raw_audio(repo_root: Path = REPO_ROOT) -> list[str]:
    errors: list[str] = []

    if (repo_root / ".git").exists():
        try:
            proc = subprocess.run(
                ["git", "ls-files", "--error-unmatch", ".env"],
                cwd=str(repo_root),
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode == 0:
                errors.append("TRACKED_SECRET_FILE: .env is tracked in Git.")
        except FileNotFoundError:
            pass

    for folder in ("wiki", "frontend"):
        target_dir = repo_root / folder
        if not target_dir.is_dir():
            continue
        for media_path in sorted(target_dir.rglob("*")):
            if media_path.is_file() and media_path.suffix.lower() in (".mp4", ".m4a"):
                rel = media_path.relative_to(repo_root).as_posix()
                errors.append(f"RAW_FIELD_MEDIA_FOUND: {rel}")

    return errors


def run_all_audits(repo_root: Path = REPO_ROOT) -> dict[str, list[str]]:
    return {
        "wiki_links_and_frontmatter": audit_wiki_links_and_frontmatter(repo_root),
        "secondary_urls_and_hype": audit_secondary_urls_and_hype(repo_root),
        "citations_and_policy_graph": audit_citations_and_policy_graph(repo_root),
        "secrets_and_raw_audio": audit_no_tracked_secrets_or_raw_audio(repo_root),
    }


def main() -> int:
    report = run_all_audits(REPO_ROOT)
    total_errors = 0
    for section, errs in report.items():
        if errs:
            total_errors += len(errs)
            print(f"[FAIL] {section} ({len(errs)} issues):")
            for item in errs:
                print(f"  - {item}")
        else:
            print(f"[PASS] {section}")

    if total_errors > 0:
        print(f"WIKI_AUDIT_FAIL: {total_errors} total issue(s) found.")
        return 1
    print("WIKI_AUDIT_PASS: All wiki, citations, policy graph, and hygiene checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
