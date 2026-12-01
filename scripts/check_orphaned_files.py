#!/usr/bin/env python3
"""Find files in src/ that nothing in the published docs uses, and optionally delete them.

A file is in use when the site can reach it. The search starts at src/docs.json
(navigation, logos, fonts, OpenAPI sources, redirect destinations), the files
Mintlify loads by convention (root .js and .css files, .well-known/, .mintlify/),
and any src/ path that a tracked file outside src/ names (scripts, workflows,
tests). From there it follows page links, snippet imports, image and asset
paths, and code-sample snippet names. Files that only an unused page or an
exception page uses are left alone, so they never become deletable while the
page still exists.

The check reports four kinds of orphan:

- **Deletable**: images, videos, snippets, generated code-sample snippets with no
  source, code samples whose snippets no page uses, and diagram sources with no
  used export. ``--fix`` deletes these.
- **Unused code-sample snippets**: generated MDX for a snippet whose sample is
  still in use. Remove the ``:snippet-start:`` block from the sample, run
  ``make code-snippets``, then delete the MDX file. Deleting only the MDX is not
  enough, because ``make code-snippets`` regenerates it from the block.
- **Pages**: never deleted automatically. Link the page, delete it and add a
  redirect in docs.json, or add it to the exceptions file.

Usage:
    python scripts/check_orphaned_files.py           # report (exits 0)
    python scripts/check_orphaned_files.py --fix     # delete deletable orphans
                                                     # (skips files with local edits)
    python scripts/check_orphaned_files.py --strict  # exit 1 if any orphan remains
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import posixpath
import re
import subprocess
import sys
import urllib.parse
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
EXCEPTIONS_FILE = "scripts/data/orphan_exceptions.txt"
CLEAN_COMMAND = "make clean-orphans"
CHECK_COMMAND = "make check-orphans"

ROOT_PATTERNS = (
    "src/docs.json",
    "src/index.mdx",
    "src/*.js",
    "src/*.css",
    "src/.codespellignore",
)
IGNORED_REFERRER_PREFIXES = ("build/", "openwiki/", "src/")
MANIFESTS = {"src/code-samples/trace-links.json"}
TEXT_SUFFIXES = {
    ".mdx", ".md", ".json", ".js", ".jsx", ".tsx", ".ts", ".css", ".py", ".yml",
    ".yaml", ".sh", ".txt", ".toml", ".cfg", ".mmd", ".java", ".kt", ".go", ".html",
}  # fmt: skip
MEDIA_SUFFIXES = {".png", ".svg", ".gif", ".jpg", ".jpeg", ".webp", ".mp4", ".webm"}
DIAGRAM_SOURCE_SUFFIXES = {".excalidraw", ".mmd"}
PAGE_SUFFIXES = (".mdx", ".md")

ASSET_RE = re.compile(
    r"[A-Za-z0-9_./@%~+-]*[A-Za-z0-9_@%~+-]\."
    r"(?:png|svg|gif|jpe?g|webp|webm|mp4|mdx|md|json|jsx|tsx|js|css|woff2|"
    r"excalidraw|mmd|txt|py|ts|java|kt|go|sh|ya?ml)\b",
    re.IGNORECASE,
)
ROUTE_RE = re.compile(
    r"""(?:(?<=["'(\s=])|^)(/?(?:oss|langsmith|images|snippets|use-these-docs|"""
    r"""build-overview|playground|index)(?:/[A-Za-z0-9_.%#?=&-]*)*)""",
    re.MULTILINE,
)
RELATIVE_LINK_RE = re.compile(
    r"""\]\((\.{1,2}/[^)\s]+)\)|href=["'](\.{1,2}/[^"']+)["']"""
)
SNIPPET_START_RE = re.compile(r":snippet-start:\s*([\w.-]+)")


@dataclass
class Report:
    """Orphans found in one run, grouped by what fixes them."""

    deletable: list[str] = field(default_factory=list)
    unused_snippets: dict[str, list[str]] = field(default_factory=dict)
    pages: list[str] = field(default_factory=list)

    @property
    def total(self) -> int:
        """Return the number of orphaned files."""
        return (
            len(self.deletable)
            + sum(len(v) for v in self.unused_snippets.values())
            + len(self.pages)
        )


def list_tracked_files(repo_root: Path) -> list[str]:
    """Return repository-relative paths of files tracked by git."""
    out = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=repo_root,
        capture_output=True,
        check=True,
    ).stdout.decode("utf-8")
    return [f for f in out.split("\0") if f and (repo_root / f).is_file()]


def load_exceptions(repo_root: Path) -> list[str]:
    """Return glob patterns from the exceptions file, ignoring comments."""
    path = repo_root / EXCEPTIONS_FILE
    if not path.exists():
        return []
    patterns = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            patterns.append(line)
    return patterns


def matches_any(path: str, patterns: list[str] | tuple[str, ...]) -> bool:
    """Return whether a path matches any glob pattern (``*`` crosses ``/``)."""
    return any(fnmatch.fnmatchcase(path, p) for p in patterns)


def is_root(path: str) -> bool:
    """Return whether a path matches ROOT_PATTERNS (``*`` stays within one directory)."""
    return any(
        fnmatch.fnmatchcase(path, p) and path.count("/") == p.count("/")
        for p in ROOT_PATTERNS
    ) or path.startswith(("src/.well-known/", "src/.mintlify/"))


def is_page(path: str) -> bool:
    """Return whether a src/ file is published as a page."""
    return (
        path.startswith("src/")
        and path.endswith(PAGE_SUFFIXES)
        and not path.startswith(("src/snippets/", "src/code-samples/", "src/."))
    )


class Resolver:
    """Resolve reference strings to tracked src/ files."""

    def __init__(self, src_files: set[str]) -> None:
        """Index the src/ files that references can resolve to."""
        self.src_files = src_files
        self.lower = {f.lower(): f for f in src_files}

    def _existing(self, candidates: list[str]) -> list[str]:
        found = []
        for c in candidates:
            if c in self.src_files:
                found.append(c)
            elif c.lower() in self.lower:
                found.append(self.lower[c.lower()])
        return found

    def route(self, route: str) -> list[str]:
        """Map a site route such as ``/oss/langchain/agents`` to source pages."""
        r = urllib.parse.unquote(route).split("#")[0].split("?")[0].strip("/")
        r = re.sub(r"\.(mdx|md)$", "", r)
        if not r:
            return []
        bases = [r]
        if m := re.match(r"^(oss|langsmith)/(python|javascript)/(.+)$", r):
            bases.append(f"{m.group(1)}/{m.group(3)}")
        elif m := re.match(r"^oss/(.+)$", r):
            bases += [f"oss/python/{m.group(1)}", f"oss/javascript/{m.group(1)}"]
        candidates = [
            f"src/{b}{suffix}"
            for b in bases
            for suffix in (".mdx", ".md", "/index.mdx", "/index.md")
        ]
        return self._existing(candidates)

    def asset(self, token: str, referrer: str) -> list[str]:
        """Map a file path written in ``referrer`` to tracked src/ files."""
        t = urllib.parse.unquote(token).split("#")[0].split("?")[0]
        candidates = []
        if "/src/" in t:
            candidates.append(t[t.index("/src/") + 1 :])
        if t.startswith("/"):
            candidates += ["src" + t, t.lstrip("/")]
        elif t.startswith("src/"):
            candidates.append(t)
        else:
            joined = posixpath.join(posixpath.dirname(referrer), t)
            candidates += [posixpath.normpath(joined), "src/" + t, t]
        return self._existing(candidates)


def generated_snippets(sample: str, text: str) -> list[str]:
    """Return the snippet MDX paths that a code sample generates."""
    rel = Path(sample).relative_to("src/code-samples").parts
    subdir = f"{rel[-2]}/" if len(rel) > 2 else ""  # noqa: PLR2004
    return [
        f"src/snippets/code-samples/{subdir}{name}.mdx"
        for name in SNIPPET_START_RE.findall(text)
    ]


def collect_roots(docs_json: dict, src_files: set[str], resolver: Resolver) -> set[str]:
    """Return the files the site uses directly."""
    roots = {f for f in src_files if is_root(f)}

    def walk(node: object) -> None:
        if isinstance(node, str):
            roots.update(resolver.route(node))
        elif isinstance(node, dict):
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(docs_json.get("navigation", {}))
    for redirect in docs_json.get("redirects", []):
        roots.update(resolver.route(redirect.get("destination", "")))
    return roots


def external_references(
    repo_root: Path, files: list[str], resolver: Resolver
) -> set[str]:
    """Return src/ files named by tracked files outside src/."""
    found: set[str] = set()
    for f in files:
        if (
            f.startswith(IGNORED_REFERRER_PREFIXES)
            or Path(f).suffix not in TEXT_SUFFIXES
        ):
            continue
        if f in (EXCEPTIONS_FILE, "scripts/check_orphaned_files.py"):
            continue
        text = (repo_root / f).read_text(encoding="utf-8", errors="ignore")
        for token in ASSET_RE.findall(text):
            if "src/" in token:
                found.update(resolver.asset(token, f))
    return found


def _reach(
    roots: set[str], edges: dict[str, set[str]], sample_of: dict[str, set[str]]
) -> set[str]:
    reachable = set(roots)
    queue = list(roots)
    while queue:
        current = queue.pop()
        for nxt in edges.get(current, set()) | sample_of.get(current, set()):
            if nxt not in reachable:
                reachable.add(nxt)
                queue.append(nxt)
    return reachable


def find_orphans(repo_root: Path, files: list[str], exceptions: list[str]) -> Report:
    """Return the orphaned files under src/."""
    src_files = {f for f in files if f.startswith("src/")}
    resolver = Resolver(src_files)
    texts = {
        f: (repo_root / f).read_text(encoding="utf-8", errors="ignore")
        for f in src_files
        if Path(f).suffix in TEXT_SUFFIXES
    }

    edges: dict[str, set[str]] = defaultdict(set)
    for referrer, text in texts.items():
        targets: set[str] = set()
        for token in ASSET_RE.findall(text):
            targets.update(resolver.asset(token, referrer))
        for token in ROUTE_RE.findall(text):
            targets.update(resolver.route(token))
        if referrer.endswith(PAGE_SUFFIXES):
            route_dir = posixpath.dirname(referrer.removeprefix("src/"))
            for a, b in RELATIVE_LINK_RE.findall(text):
                link = posixpath.normpath(posixpath.join(route_dir, a or b))
                targets.update(resolver.route(link))
        for f in src_files:
            if " " in f and f.removeprefix("src") in text:
                targets.add(f)
        targets.discard(referrer)
        if referrer not in MANIFESTS:
            edges[referrer] = targets

    snippets_of: dict[str, list[str]] = {}
    sample_of: dict[str, set[str]] = defaultdict(set)
    for f, text in texts.items():
        if f.startswith("src/code-samples/"):
            snippets_of[f] = generated_snippets(f, text)
            for snippet in snippets_of[f]:
                sample_of[snippet].add(f)

    docs_json = json.loads(texts.get("src/docs.json", "{}"))
    roots = collect_roots(docs_json, src_files, resolver)
    roots |= external_references(repo_root, files, resolver)
    reachable = _reach(roots, edges, sample_of)
    kept_pages = {f for f in src_files - reachable if is_page(f)}
    reachable |= _reach(kept_pages, edges, sample_of) - kept_pages

    reachable_stems = {
        Path(f).stem for f in reachable if Path(f).suffix.lower() in MEDIA_SUFFIXES
    }
    report = Report()
    for f in sorted(src_files - reachable):
        if matches_any(f, exceptions):
            continue
        if (
            Path(f).suffix in DIAGRAM_SOURCE_SUFFIXES
            and Path(f).stem in reachable_stems
        ):
            continue
        if is_page(f):
            report.pages.append(f)
        elif f in sample_of and any(s in reachable for s in sample_of[f]):
            sample = sorted(s for s in sample_of[f] if s in reachable)[0]
            report.unused_snippets.setdefault(sample, []).append(f)
        else:
            report.deletable.append(f)
    return report


def format_report(report: Report) -> str:
    """Return a human-readable report."""
    if report.total == 0:
        return "✅ No orphaned files in src/."
    lines = [f"⚠️  {report.total} orphaned files in src/.", ""]
    if report.deletable:
        lines.append(f"Deletable ({len(report.deletable)}). To clean up, run:")
        lines.append(f"    {CLEAN_COMMAND}")
        lines += [f"  {f}" for f in report.deletable]
        lines.append("")
    if report.unused_snippets:
        count = sum(len(v) for v in report.unused_snippets.values())
        lines.append(
            f"Unused code-sample snippets ({count}). Remove the :snippet-start: block "
            "from the sample, run `make code-snippets`, then delete the MDX file:"
        )
        for sample, snippets in sorted(report.unused_snippets.items()):
            lines.append(f"  {sample}")
            lines += [f"    {s}" for s in snippets]
        lines.append("")
    if report.pages:
        lines.append(
            f"Pages ({len(report.pages)}). Not deleted automatically. Link the page, "
            "delete it and add a redirect in src/docs.json, or add it to "
            f"{EXCEPTIONS_FILE}. Files that only these pages use are reported after "
            "the page is deleted:"
        )
        lines += [f"  {f}" for f in report.pages]
        lines.append("")
    lines.append(f"After changes, run `{CHECK_COMMAND}` again.")
    return "\n".join(lines)


def write_github_output(report: Report) -> None:
    """Emit a warning annotation and a job summary when running in GitHub Actions."""
    if report.total:
        print(
            f"::warning title=Orphaned files::{report.total} orphaned files in src/. "
            f"To clean up, run `{CLEAN_COMMAND}` locally. See the job summary."
        )
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with Path(summary).open("a", encoding="utf-8") as fh:
            fh.write("## Orphaned files\n\n```\n" + format_report(report) + "\n```\n")


def locally_changed(repo_root: Path) -> set[str]:
    """Return paths under src/ with uncommitted changes."""
    out = subprocess.run(
        ["git", "status", "--porcelain", "-z", "--", "src"],
        cwd=repo_root,
        capture_output=True,
        check=True,
    ).stdout.decode("utf-8")
    return {entry[3:] for entry in out.split("\0") if len(entry) > 3}


def delete_files(repo_root: Path, paths: list[str]) -> None:
    """Delete files and any directories they leave empty."""
    for rel in paths:
        path = repo_root / rel
        path.unlink(missing_ok=True)
        parent = path.parent
        src_dir = repo_root / "src"
        while parent != src_dir and parent.is_dir() and not any(parent.iterdir()):
            parent.rmdir()
            parent = parent.parent


def main(argv: list[str] | None = None) -> int:
    """Run the check."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fix", action="store_true", help="delete deletable orphans")
    parser.add_argument(
        "--strict", action="store_true", help="exit 1 when orphans remain"
    )
    parser.add_argument(
        "--github", action="store_true", help="emit GitHub Actions annotations"
    )
    args = parser.parse_args(argv)

    exceptions = load_exceptions(REPO_ROOT)
    report = find_orphans(REPO_ROOT, list_tracked_files(REPO_ROOT), exceptions)
    if args.fix and report.deletable:
        changed = locally_changed(REPO_ROOT)
        skipped = [f for f in report.deletable if f in changed]
        to_delete = [f for f in report.deletable if f not in changed]
        delete_files(REPO_ROOT, to_delete)
        print(f"🗑️  Deleted {len(to_delete)} files. Review with `git status`.")
        if skipped:
            print(f"Skipped {len(skipped)} files with uncommitted changes:")
            print("\n".join(f"  {f}" for f in skipped))
        print()
        report = find_orphans(REPO_ROOT, list_tracked_files(REPO_ROOT), exceptions)

    print(format_report(report))
    if args.github:
        write_github_output(report)
    return 1 if args.strict and report.total else 0


if __name__ == "__main__":
    sys.exit(main())
