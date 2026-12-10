"""Tests for the removed-pages redirect checker."""

import json
import subprocess
import sys
from pathlib import Path
from typing import Never

import pytest

from scripts import check_removed_pages_redirects


def test_main_accepts_base_ref(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The CLI accepts --base-ref and passes it to the git-backed loader."""
    base_docs: dict[str, object] = {"navigation": {"products": []}}
    src_dir = tmp_path / "src"
    src_dir.mkdir()
    (src_dir / "docs.json").write_text(json.dumps(base_docs), encoding="utf-8")

    calls: list[tuple[str, Path]] = []

    def fake_load_base_docs_from_ref(
        base_ref: str,
        head_path: Path,
    ) -> dict[str, object]:
        calls.append((base_ref, head_path))
        return base_docs

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        check_removed_pages_redirects,
        "_load_base_docs_from_ref",
        fake_load_base_docs_from_ref,
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "check_removed_pages_redirects.py",
            "--base-ref",
            "HEAD",
            "src/docs.json",
        ],
    )

    assert check_removed_pages_redirects.main() == 0
    assert calls == [("HEAD", Path("src/docs.json"))]


def test_load_base_docs_from_ref_reads_docs_json_from_git(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The base-ref loader reads docs.json from the requested git ref."""
    calls: list[tuple[list[str], int, bool]] = []
    base_docs: dict[str, object] = {"navigation": {"products": []}}

    def fake_check_output(cmd: list[str], stderr: int, text: bool) -> str:
        calls.append((cmd, stderr, text))
        return json.dumps(base_docs)

    monkeypatch.setattr(subprocess, "check_output", fake_check_output)

    result = check_removed_pages_redirects._load_base_docs_from_ref(
        "origin/main",
        Path("src/docs.json"),
    )

    assert result == base_docs
    assert calls == [
        (
            ["git", "show", "origin/main:src/docs.json"],
            subprocess.PIPE,
            True,
        )
    ]


def test_load_base_docs_from_ref_returns_none_when_git_show_fails(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The base-ref loader reports git-show failures instead of raising."""

    def fake_check_output(cmd: list[str], stderr: int, text: bool) -> Never:
        raise subprocess.CalledProcessError(
            128,
            cmd,
            stderr="fatal: invalid object name\n",
        )

    monkeypatch.setattr(subprocess, "check_output", fake_check_output)

    result = check_removed_pages_redirects._load_base_docs_from_ref(
        "missing-ref",
        Path("src/docs.json"),
    )

    assert result is None
    captured = capsys.readouterr()
    assert "could not read src/docs.json from base ref missing-ref" in captured.err
    assert "fatal: invalid object name" in captured.err


def test_extract_all_pages_reads_every_navigation_level() -> None:
    """Pages nested under menu items, versions, and group roots are all extracted."""
    docs: dict[str, object] = {
        "navigation": {
            "products": [
                {
                    "product": "Governance",
                    "menu": [
                        {
                            "item": "Setup",
                            "tabs": [
                                {
                                    "tab": "Self-hosted",
                                    "versions": [
                                        {
                                            "version": "v2",
                                            "groups": [
                                                {
                                                    "group": "Install",
                                                    "root": "sh/install",
                                                    "pages": [
                                                        "sh/kubernetes",
                                                        {
                                                            "group": "Nested",
                                                            "pages": ["sh/nested"],
                                                        },
                                                    ],
                                                }
                                            ],
                                        },
                                        {
                                            "version": "v1",
                                            "pages": ["sh/v1/kubernetes"],
                                        },
                                    ],
                                }
                            ],
                        }
                    ],
                },
                {
                    "product": "Build",
                    "dropdowns": [
                        {
                            "dropdown": "Python",
                            "tabs": [
                                {"tab": "Overview", "pages": ["oss/python/overview"]}
                            ],
                        }
                    ],
                },
            ]
        }
    }

    assert check_removed_pages_redirects.extract_all_pages(docs) == {
        "sh/install",
        "sh/kubernetes",
        "sh/nested",
        "sh/v1/kubernetes",
        "oss/python/overview",
    }


def test_check_pages_exist_maps_langsmith_language_routes(tmp_path: Path) -> None:
    """Language-prefixed Managed Deep Agents routes map to langsmith/ sources."""
    (tmp_path / "langsmith").mkdir()
    (tmp_path / "langsmith" / "managed-deep-agents-overview.mdx").write_text(
        "---\ntitle: Overview\n---\n", encoding="utf-8"
    )
    docs: dict[str, object] = {
        "navigation": {
            "products": [
                {
                    "pages": [
                        "langsmith/python/managed-deep-agents-overview",
                        "langsmith/javascript/managed-deep-agents-overview",
                        "langsmith/missing",
                    ]
                }
            ]
        }
    }

    assert check_removed_pages_redirects.check_pages_exist(docs, tmp_path) == [
        "langsmith/missing"
    ]


def test_main_reports_page_removed_from_menu_without_redirect(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A page removed from menu-based navigation fails until it gets a redirect."""
    src_dir = tmp_path / "src"
    (src_dir / "langsmith").mkdir(parents=True)
    (src_dir / "langsmith" / "kept.mdx").write_text(
        "---\ntitle: Kept\n---\n", encoding="utf-8"
    )

    def nav(pages: list[str]) -> dict[str, object]:
        return {
            "navigation": {
                "products": [
                    {
                        "menu": [
                            {
                                "item": "Setup",
                                "tabs": [{"tab": "Self-hosted", "pages": pages}],
                            }
                        ]
                    }
                ]
            }
        }

    base_path = tmp_path / "base_docs.json"
    base_path.write_text(
        json.dumps(nav(["langsmith/kept", "langsmith/removed"])), encoding="utf-8"
    )
    head_path = src_dir / "docs.json"
    head_path.write_text(json.dumps(nav(["langsmith/kept"])), encoding="utf-8")
    monkeypatch.setattr(
        sys,
        "argv",
        ["check_removed_pages_redirects.py", str(base_path), str(head_path)],
    )

    assert check_removed_pages_redirects.main() == 1
    assert "langsmith/removed" in capsys.readouterr().err
