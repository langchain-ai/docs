"""Tests for scripts/strip_url_stubs_for_export.py."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest

from scripts.strip_url_stubs_for_export import (
    find_url_stub_mdx,
    prune_nav_stub_refs,
    strip_url_stubs,
    stub_nav_paths,
)

if TYPE_CHECKING:
    from pathlib import Path


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_find_url_stub_mdx(tmp_path: Path) -> None:
    """Only pages with url: frontmatter count as stubs."""
    stub = tmp_path / "langsmith" / "remote-graph.mdx"
    real = tmp_path / "langsmith" / "studio.mdx"
    _write(
        stub,
        "---\ntitle: RemoteGraph\nurl: https://example.com/ref\nnoindex: true\n---\n\n",
    )
    _write(real, "---\ntitle: Studio\ndescription: Real page\n---\n\nBody.\n")

    found = find_url_stub_mdx(tmp_path)
    assert [p.name for p in found] == ["remote-graph.mdx"]


def test_prune_nav_stub_refs_drops_matching_strings() -> None:
    """Nested pages arrays lose stub path strings and keep other entries."""
    nav = {
        "navigation": {
            "products": [
                {
                    "tabs": [
                        {
                            "pages": [
                                "langsmith/studio",
                                "langsmith/remote-graph",
                                {
                                    "group": "SDK",
                                    "pages": [
                                        "langsmith/langgraph-python-sdk",
                                        "langsmith/deploy-overview",
                                    ],
                                },
                            ]
                        }
                    ]
                }
            ]
        }
    }
    stubs = {
        "langsmith/remote-graph",
        "langsmith/langgraph-python-sdk",
    }
    pruned = prune_nav_stub_refs(nav, stubs)
    pages = pruned["navigation"]["products"][0]["tabs"][0]["pages"]
    assert pages[0] == "langsmith/studio"
    assert pages[1]["pages"] == ["langsmith/deploy-overview"]


def test_strip_url_stubs_deletes_files_and_prunes_docs_json(tmp_path: Path) -> None:
    """Mutate build/: delete stub MDX and remove matching docs.json page ids."""
    stub = tmp_path / "oss" / "python" / "studio.mdx"
    real = tmp_path / "langsmith" / "studio.mdx"
    _write(
        stub,
        '---\ntitle: Studio\nurl: "https://docs.langchain.com/langsmith/studio"\n'
        "noindex: true\n---\n\n",
    )
    _write(real, "---\ntitle: Studio\n---\n\nReal content.\n")
    docs = {
        "navigation": {
            "pages": [
                "oss/python/studio",
                "langsmith/studio",
                {"group": "Empty after", "pages": ["oss/python/studio"]},
            ]
        }
    }
    docs_path = tmp_path / "docs.json"
    docs_path.write_text(json.dumps(docs, indent=2) + "\n", encoding="utf-8")

    deleted, nav_removed = strip_url_stubs(tmp_path)
    assert deleted == ["oss/python/studio.mdx"]
    assert nav_removed == 2
    assert not stub.exists()
    assert real.exists()

    updated = json.loads(docs_path.read_text(encoding="utf-8"))
    assert updated["navigation"]["pages"][0] == "langsmith/studio"
    assert updated["navigation"]["pages"][1]["pages"] == []


def test_strip_url_stubs_dry_run_writes_nothing(tmp_path: Path) -> None:
    """Dry-run reports stubs but leaves files and docs.json unchanged."""
    stub = tmp_path / "academy.mdx"
    _write(stub, "---\ntitle: Academy\nurl: https://academy.example/\n---\n\n")
    docs_path = tmp_path / "docs.json"
    original = {"pages": ["academy", "other"]}
    docs_path.write_text(json.dumps(original) + "\n", encoding="utf-8")

    deleted, nav_removed = strip_url_stubs(tmp_path, dry_run=True)
    assert deleted == ["academy.mdx"]
    assert nav_removed == 1
    assert stub.exists()
    assert json.loads(docs_path.read_text(encoding="utf-8")) == original


def test_stub_nav_paths_are_posix_without_suffix(tmp_path: Path) -> None:
    """Nav ids match Mintlify page paths under build/."""
    stub = tmp_path / "oss" / "javascript" / "studio.mdx"
    _write(stub, "---\nurl: https://example.com\n---\n")
    paths = stub_nav_paths(tmp_path, [stub.resolve()])
    assert paths == {"oss/javascript/studio"}


def test_strip_url_stubs_rejects_missing_build_dir(tmp_path: Path) -> None:
    """Missing build dir is a hard error."""
    with pytest.raises(FileNotFoundError):
        strip_url_stubs(tmp_path / "missing")
