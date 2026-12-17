#!/usr/bin/env python3
"""Find files in src/ that nothing in the published docs uses, and optionally delete them.

A file is in use when the site can reach it. The search starts at src/docs.json
(navigation, logos, fonts, OpenAPI sources, redirect destinations), the files
Mintlify loads by convention (root .js and .css files, .well-known/, .mintlify/),
and any src/ path that a file outside src/ names (scripts, workflows, tests).
From there it follows page links, snippet imports, image and asset paths, and
code-sample snippet names.

Pages are out of scope: an unused page is never reported or deleted, because
removing one needs a redirect and a judgment call. Files that only an unused
page uses count as used while the page exists.

Files with uncommitted changes, untracked files, and the files they use count
as used, so a local run never deletes work in progress.

Before a file counts as deletable, a second, independent check searches every
other file in the repository for the file's path as plain text: its repository
path (``src/images/a.png``), its site path (``/images/a.png``), its published URL
(``docs.langchain.com/images/a.png``), and, for a code sample, the paths of the
snippets it generates. Any mention keeps the file. The second check shares no
code with the reference walk, so a reference form the walk does not understand
keeps the file instead of deleting it. The same check keeps a code sample whose
snippet code appears in another file, such as a hand-written snippet that copies
it, and keeps the snippets a kept sample generates. See ``confirm_unmentioned``.

The walk also matches a file name a code sample writes, such as ``"audio.wav"``,
to a file of that name below the sample's directory, because samples often build
fixture paths at runtime.

The check reports three kinds of orphan:

- **Deletable**: images, videos, snippets, generated code-sample snippets with no
  source, code samples whose snippets no page uses, and diagram sources with no
  used export. ``--fix`` deletes these.
- **Kept because another file mentions it**: the walk found no use, but the
  plain-text search found the path. ``--fix`` keeps these. Remove a stale
  mention to let the next run delete the file, or add a real use to the
  exceptions file.
- **Unused code-sample snippets**: generated MDX for a snippet whose sample is
  still in use. Remove the ``:snippet-start:`` block from the sample, run
  ``make code-snippets``, then delete the MDX file. Deleting only the MDX is not
  enough, because ``make code-snippets`` regenerates it from the block.

Usage:
    python scripts/check_orphaned_files.py        # report only (make check-orphans)
    python scripts/check_orphaned_files.py --fix  # delete deletable orphans (make clean-orphans)
"""

from __future__ import annotations

import argparse
import fnmatch
import json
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
TRACE_MANIFEST = "src/code-samples/trace-links.json"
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
# A quoted file name in a code sample, such as "audio.wav" or "fixtures/a.pdf".
SAMPLE_FILE_RE = re.compile(r"""["'`]([\w./-]*\w\.\w+)["'`]""")

# The independent mention check (confirm_unmentioned) splits text into runs of
# characters that can make up a path or URL, then matches whole path segments.
PATH_TOKEN_RE = re.compile(r"[\w./%:@+~-]+")
PATH_SEGMENT_CHAR_RE = re.compile(r"[\w-]")
# A code sample whose snippet code appears in another file is kept. Shorter
# bodies match too easily by chance.
MIN_COPIED_LINES = 2
DOCS_ORIGIN = "docs.langchain.com"
# Generated output and agent-written indexes name files because they exist, not
# because anything uses them, so their mentions do not count.
MENTION_SKIPPED_PREFIXES = ("build/", "openwiki/")
# The trace manifest is pruned along with the samples it lists, and the
# exceptions file is applied before this check.
MENTION_SKIPPED_FILES = {TRACE_MANIFEST, EXCEPTIONS_FILE}
BINARY_SNIFF_BYTES = 8192


@dataclass
class Report:
    """Orphans found in one run, grouped by what fixes them."""

    deletable: list[str] = field(default_factory=list)
    # Walk found no use, but another file mentions the path: file -> mentioners.
    kept: dict[str, list[str]] = field(default_factory=dict)
    unused_snippets: dict[str, list[str]] = field(default_factory=dict)

    @property
    def total(self) -> int:
        """Return the number of orphaned files."""
        return (
            len(self.deletable)
            + len(self.kept)
            + sum(len(v) for v in self.unused_snippets.values())
        )


def list_files(repo_root: Path, *args: str) -> list[str]:
    """Return repository-relative file paths from git ls-files."""
    out = subprocess.run(
        ["git", "ls-files", "-z", *args],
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
        self.by_name: dict[str, list[str]] = defaultdict(list)
        for f in src_files:
            if f.startswith("src/code-samples/"):
                self.by_name[posixpath.basename(f)].append(f)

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

    def sample_file(self, token: str, referrer: str) -> list[str]:
        """Match a code sample's relative file name to a file below its directory.

        Samples build fixture paths at runtime, for example
        ``resolve(sampleDir, "fixtures/multimodal")`` and then ``"audio.wav"``.
        """
        tail = "/" + posixpath.normpath(token)
        prefix = posixpath.dirname(referrer) + "/"
        return [
            f
            for f in self.by_name.get(posixpath.basename(tail), ())
            if f.startswith(prefix) and f.endswith(tail)
        ]


def generated_snippets(sample: str, text: str) -> list[str]:
    """Return the snippet MDX paths that a code sample generates."""
    rel = Path(sample).relative_to("src/code-samples").parts
    subdir = f"{rel[-2]}/" if len(rel) > 2 else ""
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
    """Return src/ files named by files outside src/."""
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


def read_text(repo_root: Path, path: str) -> str | None:
    """Return a file's text, or None for a binary or unreadable file."""
    try:
        data = (repo_root / path).read_bytes()
    except OSError:
        return None
    if b"\0" in data[:BINARY_SNIFF_BYTES]:
        return None
    return data.decode("utf-8", errors="ignore")


def mention_forms(path: str, text: str | None = None) -> set[str]:
    """Return the strings that name a src/ file when written in another file.

    ``text`` is the file's own content. For a code sample it supplies the
    ``:snippet-start:`` names, so a mention of a generated snippet keeps the
    sample that generates it.
    """
    site_path = path.removeprefix("src")
    forms = {path, site_path, DOCS_ORIGIN + site_path}
    forms |= {urllib.parse.quote(form) for form in forms}
    if text and path.startswith("src/code-samples/"):
        for snippet in generated_snippets(path, text):
            forms |= mention_forms(snippet)
    return forms


def snippet_bodies(text: str) -> list[str]:
    """Return each ``:snippet-start:`` body as it appears in docs, one stripped line per line.

    Marker lines and ``:remove-start:`` regions are dropped, as in generated
    snippets. Bodies shorter than MIN_COPIED_LINES are skipped.
    """
    bodies: list[str] = []
    body: list[str] | None = None
    removing = False
    for raw in text.splitlines():
        line = raw.strip()
        if SNIPPET_START_RE.search(line):
            body, removing = [], False
        elif ":snippet-end:" in line:
            if body is not None and len(body) >= MIN_COPIED_LINES:
                bodies.append("\n".join(body))
            body = None
        elif ":remove-start:" in line:
            removing = True
        elif ":remove-end:" in line:
            removing = False
        elif body is not None and line and not removing and ":codegroup-" not in line:
            body.append(line)
    return bodies


def _stripped_lines(text: str) -> str:
    """Return text as stripped, non-empty lines framed by newlines."""
    return (
        "\n" + "\n".join(s for line in text.splitlines() if (s := line.strip())) + "\n"
    )


def find_copies(texts: dict[str, str], candidates: list[str]) -> dict[str, set[str]]:
    """Return, for each candidate code sample, the files that contain its code.

    A page can show a sample's code through a hand-written snippet instead of
    importing the generated one. The sample is still its tested source.
    """
    bodies = {
        c: snippet_bodies(texts[c])
        for c in candidates
        if c.startswith("src/code-samples/") and c in texts
    }
    bodies = {c: b for c, b in bodies.items() if b}
    own = {c: {c, *generated_snippets(c, texts[c])} for c in bodies}
    copies: dict[str, set[str]] = defaultdict(set)
    if not bodies:
        return copies
    for path, text in texts.items():
        flat = _stripped_lines(text)
        for candidate, candidate_bodies in bodies.items():
            if path not in own[candidate] and any(
                f"\n{b}\n" in flat for b in candidate_bodies
            ):
                copies[candidate].add(path)
    return copies


def _starts_segment(token: str, index: int) -> bool:
    """Return whether ``token[index:]`` starts at a path-segment boundary.

    This stops ``/images/a.png`` from matching inside ``/oss/images/a.png``.
    """
    return index == 0 or not PATH_SEGMENT_CHAR_RE.match(token[index - 1])


def find_mentions(
    texts: dict[str, str], forms_of: dict[str, set[str]]
) -> dict[str, set[str]]:
    """Return, for each candidate, the files whose text mentions one of its forms.

    A form matches only as a whole trailing run of path segments: the token must
    end with the form, and the form must start a segment. A form containing a
    space cannot fall inside one token, so it is matched as a plain substring.
    """
    by_last_segment: dict[str, list[tuple[str, str]]] = defaultdict(list)
    spaced: list[tuple[str, str]] = []
    for candidate, forms in forms_of.items():
        for form in forms:
            if " " in form:
                spaced.append((form, candidate))
            else:
                by_last_segment[form.rsplit("/", 1)[-1]].append((form, candidate))

    mentions: dict[str, set[str]] = defaultdict(set)
    for path, text in texts.items():
        for raw in PATH_TOKEN_RE.findall(text):
            token = raw.rstrip(".:")
            for form, candidate in by_last_segment.get(token.rsplit("/", 1)[-1], ()):
                if token.endswith(form) and _starts_segment(
                    token, len(token) - len(form)
                ):
                    mentions[candidate].add(path)
        for form, candidate in spaced:
            if form in text:
                mentions[candidate].add(path)
    return mentions


def confirm_unmentioned(
    repo_root: Path, files: list[str], candidates: list[str]
) -> tuple[list[str], dict[str, list[str]]]:
    """Split deletion candidates into those no other file mentions and those kept.

    This is the second, independent check. It ignores how the site resolves
    references and asks only whether a candidate's path appears as text in any
    other file, inside src/ or out. A mention from a file that is itself being
    deleted does not count, so a chain of unused files is deleted together. A
    candidate kept because of a mention can in turn keep the candidates it
    mentions; the loop repeats until nothing changes.

    Returns the candidates to delete and a map from each kept candidate to the
    files that mention it.
    """
    texts = {
        path: text
        for path in files
        if not path.startswith(MENTION_SKIPPED_PREFIXES)
        and path not in MENTION_SKIPPED_FILES
        and (text := read_text(repo_root, path)) is not None
    }
    forms_of = {c: mention_forms(c, texts.get(c)) for c in candidates}
    mentions = find_mentions(texts, forms_of)
    for candidate, copied_in in find_copies(texts, candidates).items():
        mentions[candidate] |= copied_in
    for path, text in texts.items():
        if path.startswith("src/code-samples/"):
            for snippet in generated_snippets(path, text):
                if snippet in forms_of:
                    mentions[snippet].add(path)

    to_delete = set(candidates)
    while kept_now := {
        c for c in to_delete if any(m not in to_delete for m in mentions[c])
    }:
        to_delete -= kept_now

    kept = {
        c: sorted(m for m in mentions[c] if m not in to_delete and m != c)
        for c in candidates
        if c not in to_delete
    }
    return sorted(to_delete), kept


def find_orphans(
    repo_root: Path,
    files: list[str],
    exceptions: list[str],
    *,
    protected: set[str] | None = None,
) -> Report:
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
        if referrer.startswith("src/code-samples/"):
            for token in SAMPLE_FILE_RE.findall(text):
                targets.update(resolver.sample_file(token, referrer))
        targets.discard(referrer)
        if referrer != TRACE_MANIFEST:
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
    roots |= (protected or set()) & src_files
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
            continue
        if f in sample_of and any(s in reachable for s in sample_of[f]):
            sample = sorted(s for s in sample_of[f] if s in reachable)[0]
            report.unused_snippets.setdefault(sample, []).append(f)
        else:
            report.deletable.append(f)
    report.deletable, report.kept = confirm_unmentioned(
        repo_root, files, report.deletable
    )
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
    if report.kept:
        lines.append(
            f"Kept because another file mentions it ({len(report.kept)}). Nothing "
            "uses these as far as the site can tell, but their path, or a code "
            "sample's code, appears in the files listed under each. If a mention is "
            "stale, remove it and the next "
            "cleanup deletes the file. If it is a real use, add the file to "
            f"{EXCEPTIONS_FILE}:"
        )
        for path, mentioners in sorted(report.kept.items()):
            lines.append(f"  {path}")
            lines += [f"    mentioned in {m}" for m in mentioners]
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
    lines.append(f"After changes, run `{CHECK_COMMAND}` again.")
    return "\n".join(lines)


def locally_changed(repo_root: Path) -> set[str]:
    """Return paths under src/ with uncommitted changes."""
    out = subprocess.run(
        [
            "git",
            "status",
            "--porcelain",
            "-z",
            "--no-renames",
            "--untracked-files=all",
            "--",
            "src",
        ],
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


def prune_trace_links(repo_root: Path, paths: list[str], changed: set[str]) -> None:
    """Remove manifest entries for deleted code samples without overwriting edits."""
    manifest_path = repo_root / TRACE_MANIFEST
    deleted_samples = {p for p in paths if p.startswith("src/code-samples/")}
    if not deleted_samples or not manifest_path.is_file():
        return
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    snippets = manifest.get("snippets", {})
    skipped = manifest.get("skipped_multi_snippet", {})
    removed = [
        name
        for name, entry in snippets.items()
        if entry.get("source") in deleted_samples
    ]
    removed_skipped = deleted_samples & skipped.keys()
    if not removed and not removed_skipped:
        return
    if TRACE_MANIFEST in changed:
        sys.exit(
            f"Cannot clean up code samples while {TRACE_MANIFEST} has local edits."
        )
    for name in removed:
        del snippets[name]
    for path in removed_skipped:
        del skipped[path]
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def scan(repo_root: Path) -> Report:
    """Report orphans without treating in-progress files as deletion candidates."""
    tracked = list_files(repo_root, "--cached")
    untracked = set(list_files(repo_root, "--others", "--exclude-standard"))
    return find_orphans(
        repo_root,
        tracked + sorted(untracked),
        load_exceptions(repo_root),
        protected=locally_changed(repo_root) | untracked,
    )


def main(argv: list[str] | None = None) -> int:
    """Run the check."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fix", action="store_true", help="delete deletable orphans")
    args = parser.parse_args(argv)

    report = scan(REPO_ROOT)
    if args.fix and report.deletable:
        prune_trace_links(REPO_ROOT, report.deletable, locally_changed(REPO_ROOT))
        delete_files(REPO_ROOT, report.deletable)
        print(f"Deleted {len(report.deletable)} files. Review with `git status`.\n")
        report = scan(REPO_ROOT)

    print(format_report(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
