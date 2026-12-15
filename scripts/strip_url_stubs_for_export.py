#!/usr/bin/env python3
"""Remove Mintlify ``url:`` redirect stubs from ``build/`` before ``mint export``.

Pages with ``url:`` frontmatter answer with HTTP 307. ``mint export`` treats
those responses as generation failures and aborts (often citing ~35 pages).
Htmltest only needs real pages and external URLs, so ``make export-htmltest``
strips stubs from the built tree (never from ``src/``) before export.

Usage::

    uv run python scripts/strip_url_stubs_for_export.py
    uv run python scripts/strip_url_stubs_for_export.py --dry-run
    uv run python scripts/strip_url_stubs_for_export.py --build-dir /tmp/build
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BUILD_DIR = REPO_ROOT / "build"


def _frontmatter(path: Path) -> dict[str, Any]:
    """Return YAML frontmatter for an MDX file, or ``{}`` if none."""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---", 4)
    if end == -1:
        return {}
    loaded = yaml.safe_load(text[4:end])
    return loaded if isinstance(loaded, dict) else {}


def _ensure_within(build_dir: Path, path: Path) -> Path:
    """Resolve ``path`` and require it to stay under ``build_dir``."""
    build_resolved = build_dir.resolve()
    resolved = path.resolve()
    resolved.relative_to(build_resolved)
    return resolved


def find_url_stub_mdx(build_dir: Path) -> list[Path]:
    """Return MDX files under ``build_dir`` whose frontmatter sets ``url:``."""
    build_resolved = build_dir.resolve()
    stubs: list[Path] = []
    for path in sorted(build_resolved.rglob("*.mdx")):
        _ensure_within(build_resolved, path)
        if _frontmatter(path).get("url"):
            stubs.append(path)
    return stubs


def stub_nav_paths(build_dir: Path, stub_files: list[Path]) -> set[str]:
    """Map stub file paths to docs.json page ids (posix, no ``.mdx``)."""
    build_resolved = build_dir.resolve()
    return {
        path.relative_to(build_resolved).with_suffix("").as_posix()
        for path in stub_files
    }


def prune_nav_stub_refs(node: Any, stub_paths: set[str]) -> Any:
    """Drop navigation page strings that match stub paths; recurse into lists/dicts."""
    if isinstance(node, list):
        pruned: list[Any] = []
        for item in node:
            if isinstance(item, str) and item in stub_paths:
                continue
            pruned.append(prune_nav_stub_refs(item, stub_paths))
        return pruned
    if isinstance(node, dict):
        return {
            key: prune_nav_stub_refs(value, stub_paths) for key, value in node.items()
        }
    return node


def strip_url_stubs(
    build_dir: Path, *, dry_run: bool = False
) -> tuple[list[str], int]:
    """Delete stub MDX files and remove their nav entries from ``docs.json``.

    Returns ``(deleted_relative_paths, nav_refs_removed)``.
    """
    build_resolved = build_dir.resolve()
    if not build_resolved.is_dir():
        raise FileNotFoundError(f"Build directory not found: {build_resolved}")

    stub_files = find_url_stub_mdx(build_resolved)
    nav_paths = stub_nav_paths(build_resolved, stub_files)
    deleted = [
        path.relative_to(build_resolved).as_posix() for path in stub_files
    ]

    docs_json_path = _ensure_within(build_resolved, build_resolved / "docs.json")
    nav_removed = 0
    if docs_json_path.is_file() and nav_paths:
        docs = json.loads(docs_json_path.read_text(encoding="utf-8"))
        before = json.dumps(docs, sort_keys=True)
        docs = prune_nav_stub_refs(docs, nav_paths)
        after = json.dumps(docs, sort_keys=True)
        # Count how many stub path string occurrences disappeared from the JSON.
        before_counts = sum(before.count(json.dumps(p)) for p in nav_paths)
        after_counts = sum(after.count(json.dumps(p)) for p in nav_paths)
        nav_removed = before_counts - after_counts
        if not dry_run and before != after:
            docs_json_path.write_text(
                json.dumps(docs, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )

    if not dry_run:
        for path in stub_files:
            _ensure_within(build_resolved, path).unlink()

    return deleted, nav_removed


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--build-dir",
        type=Path,
        default=DEFAULT_BUILD_DIR,
        help=f"Built docs directory (default: {DEFAULT_BUILD_DIR})",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="List stubs that would be removed without writing",
    )
    args = parser.parse_args(argv)

    try:
        deleted, nav_removed = strip_url_stubs(args.build_dir, dry_run=args.dry_run)
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"Error: path escapes build dir: {exc}", file=sys.stderr)
        return 1

    prefix = "Would remove" if args.dry_run else "Removed"
    print(f"{prefix} {len(deleted)} url: stub page(s); pruned {nav_removed} nav ref(s).")
    for rel in deleted:
        print(f"  {rel}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
