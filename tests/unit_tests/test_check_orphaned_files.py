"""Tests for the orphaned-file checker."""

import json
from pathlib import Path

from scripts.check_orphaned_files import delete_files, find_orphans, format_report

DOCS_JSON = {
    "navigation": {"pages": ["oss/python/langchain/agents", "langsmith/home"]},
    "redirects": [{"source": "/old", "destination": "/langsmith/moved"}],
}


def _repo(tmp_path: Path, files: dict[str, str]) -> list[str]:
    files = {"src/docs.json": json.dumps(DOCS_JSON), **files}
    for rel, content in files.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return sorted(files)


def test_referenced_files_are_not_orphans(tmp_path: Path) -> None:
    """Images, snippets, linked pages, and redirect targets count as used."""
    files = _repo(
        tmp_path,
        {
            "src/oss/langchain/agents.mdx": (
                "import Note from '/snippets/oss/note.mdx';\n"
                '<img src="/oss/images/loop.png" />\n'
                "See [unlisted](/oss/langchain/unlisted).\n"
            ),
            "src/snippets/oss/note.mdx": "![Diagram](/images/diagram.svg)",
            "src/oss/images/loop.png": "",
            "src/images/diagram.svg": "",
            "src/oss/langchain/unlisted.mdx": "![x](./images/rel.png)",
            "src/oss/langchain/images/rel.png": "",
            "src/langsmith/home.mdx": "",
            "src/langsmith/moved.mdx": "",
        },
    )
    report = find_orphans(tmp_path, files, [])
    assert report.total == 0


def test_unreferenced_files_are_reported(tmp_path: Path) -> None:
    """Unused images and snippets are deletable; unused pages are reported."""
    files = _repo(
        tmp_path,
        {
            "src/langsmith/home.mdx": "",
            "src/langsmith/images/unused.png": "",
            "src/snippets/unused.mdx": "",
            "src/langsmith/hidden.mdx": "![Only here](/langsmith/images/hidden.png)",
            "src/langsmith/images/hidden.png": "",
        },
    )
    report = find_orphans(tmp_path, files, [])
    assert report.deletable == [
        "src/langsmith/images/hidden.png",
        "src/langsmith/images/unused.png",
        "src/snippets/unused.mdx",
    ]
    assert report.pages == ["src/langsmith/hidden.mdx"]


def test_diagram_source_kept_when_export_is_used(tmp_path: Path) -> None:
    """A diagram source counts as used when an image with its name is used."""
    files = _repo(
        tmp_path,
        {
            "src/langsmith/home.mdx": "![Arch](/langsmith/images/arch.png)",
            "src/langsmith/images/arch.png": "",
            "src/langsmith/mermaid/arch.mmd": "",
            "src/langsmith/images/old.excalidraw": "",
        },
    )
    report = find_orphans(tmp_path, files, [])
    assert report.deletable == ["src/langsmith/images/old.excalidraw"]


def test_code_samples(tmp_path: Path) -> None:
    """Code samples are used through the snippets they generate."""
    files = _repo(
        tmp_path,
        {
            "src/langsmith/home.mdx": (
                "import A from '/snippets/code-samples/used-py.mdx';\n"
            ),
            "src/code-samples/langsmith/used.py": (
                "# :snippet-start: used-py\n# :snippet-end:\n"
                "# :snippet-start: extra-py\n# :snippet-end:\n"
            ),
            "src/code-samples/langsmith/dead.py": "# :snippet-start: dead-py\n",
            "src/snippets/code-samples/used-py.mdx": "",
            "src/snippets/code-samples/extra-py.mdx": "",
            "src/snippets/code-samples/dead-py.mdx": "",
            "src/snippets/code-samples/stale-py.mdx": "",
        },
    )
    report = find_orphans(tmp_path, files, [])
    assert report.deletable == [
        "src/code-samples/langsmith/dead.py",
        "src/snippets/code-samples/dead-py.mdx",
        "src/snippets/code-samples/stale-py.mdx",
    ]
    assert report.unused_snippets == {
        "src/code-samples/langsmith/used.py": ["src/snippets/code-samples/extra-py.mdx"]
    }


def test_exceptions_are_skipped(tmp_path: Path) -> None:
    """Files matching an exception pattern are never reported."""
    files = _repo(
        tmp_path,
        {
            "src/langsmith/home.mdx": "",
            "src/oss/langchain/errors/BAD_INPUT.mdx": "",
            "src/images/ui/LICENSE": "",
        },
    )
    report = find_orphans(tmp_path, files, ["src/oss/*/errors/*.mdx", "*/LICENSE"])
    assert report.total == 0
    assert format_report(report) == "✅ No orphaned files in src/."


def test_delete_files_removes_empty_directories(tmp_path: Path) -> None:
    """Deleting the last file in a directory removes the directory."""
    _repo(tmp_path, {"src/images/old/a.png": "", "src/images/keep.png": ""})
    delete_files(tmp_path, ["src/images/old/a.png"])
    assert not (tmp_path / "src/images/old").exists()
    assert (tmp_path / "src/images/keep.png").exists()
