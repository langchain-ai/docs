"""Tests for the orphaned-file checker."""

import json
import subprocess
from pathlib import Path

import pytest

from scripts import check_orphaned_files
from scripts.check_orphaned_files import (
    delete_files,
    find_orphans,
    format_report,
    locally_changed,
)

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
    """Unused images and snippets are deletable; unused pages are never reported."""
    files = _repo(
        tmp_path,
        {
            "src/langsmith/home.mdx": "",
            "src/langsmith/images/unused.png": "",
            "src/snippets/unused.mdx": "",
            "src/nested/extra.js": "",
            "src/langsmith/hidden.mdx": "![Only here](/langsmith/images/hidden.png)",
            "src/langsmith/images/hidden.png": "",
        },
    )
    report = find_orphans(tmp_path, files, [])
    assert report.deletable == [
        "src/langsmith/images/unused.png",
        "src/nested/extra.js",
        "src/snippets/unused.mdx",
    ]
    assert report.unused_snippets == {}


def test_files_named_outside_src_are_used(tmp_path: Path) -> None:
    """A src/ path named by a script or workflow counts as used."""
    files = _repo(
        tmp_path,
        {
            "src/langsmith/home.mdx": "",
            "src/langsmith/egress.json": "",
            "src/code-samples/trace-links.json": '{"src/code-samples/x/dead.py": ""}',
            "src/code-samples/x/dead.py": "",
            "scripts/gen.py": 'PATH = "src/langsmith/egress.json"',
            ".github/workflows/t.yml": "run: git add src/code-samples/trace-links.json",
        },
    )
    report = find_orphans(tmp_path, files, [])
    assert report.deletable == ["src/code-samples/x/dead.py"]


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


def test_sample_fixture_named_by_file_name_is_used(tmp_path: Path) -> None:
    """A fixture below a used sample's directory is used when the sample names it."""
    files = _repo(
        tmp_path,
        {
            "src/langsmith/home.mdx": (
                "import A from '/snippets/code-samples/audio-js.mdx';\n"
            ),
            "src/code-samples/langchain/audio.ts": (
                'const dir = resolve(sampleDir, "fixtures/multimodal");\n'
                'copyFileSync(resolve(dir, "audio.wav"), "audio.wav");\n'
                "// :snippet-start: audio-js\n// :snippet-end:\n"
            ),
            "src/snippets/code-samples/audio-js.mdx": "",
            "src/code-samples/langchain/fixtures/multimodal/audio.wav": "",
            "src/code-samples/langchain/fixtures/multimodal/unused.wav": "",
        },
    )
    report = find_orphans(tmp_path, files, [])
    assert report.deletable == [
        "src/code-samples/langchain/fixtures/multimodal/unused.wav"
    ]


def test_copied_sample_code_keeps_the_sample(tmp_path: Path) -> None:
    """A sample whose code a hand-written snippet copies is kept with its snippet."""
    files = _repo(
        tmp_path,
        {
            "src/langsmith/home.mdx": (
                "import A from '/snippets/code-samples/search-py.mdx';\n"
            ),
            "src/snippets/code-samples/search-py.mdx": (
                "<CodeGroup>\n    ```python OpenAI\n"
                "    from deepagents import create_deep_agent\n\n"
                '    internet_search = {"type": "web_search"}\n'
                "    ```\n</CodeGroup>\n"
            ),
            "src/code-samples/deepagents/search-openai.py": (
                "# :snippet-start: search-openai-py\n"
                "# :codegroup-tab: OpenAI\n"
                "from deepagents import create_deep_agent\n\n"
                '# :remove-start:\nprint("setup")\n# :remove-end:\n'
                'internet_search = {"type": "web_search"}\n'
                "# :snippet-end:\n"
            ),
            "src/snippets/code-samples/search-openai-py.mdx": (
                "```python OpenAI\nfrom deepagents import create_deep_agent\n\n"
                'internet_search = {"type": "web_search"}\n```\n'
            ),
            "src/code-samples/deepagents/dead.py": (
                "# :snippet-start: dead-py\nx = 1\ny = 2\n# :snippet-end:\n"
            ),
        },
    )
    report = find_orphans(tmp_path, files, [])
    assert report.deletable == ["src/code-samples/deepagents/dead.py"]
    assert report.kept == {
        "src/code-samples/deepagents/search-openai.py": [
            "src/snippets/code-samples/search-py.mdx"
        ],
        "src/snippets/code-samples/search-openai-py.mdx": [
            "src/code-samples/deepagents/search-openai.py"
        ],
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


def test_locally_changed_lists_edited_files(tmp_path: Path) -> None:
    """Files with uncommitted edits are reported so cleanup can skip them."""
    _repo(tmp_path, {"src/images/a.png": "a", "src/images/b.png": "b"})
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
    for args in (["init", "-q"], ["add", "."], ["commit", "-qm", "init"]):
        subprocess.run([*git, *args], cwd=tmp_path, check=True)  # noqa: S603
    (tmp_path / "src/images/a.png").write_text("edited", encoding="utf-8")
    assert locally_changed(tmp_path) == {"src/images/a.png"}


def test_cleanup_keeps_untracked_files_and_their_assets(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Keep untracked files and the tracked assets they use during cleanup."""
    files = _repo(
        tmp_path,
        {
            "src/images/used.png": "",
            "src/images/unused.png": "",
            "src/oss/draft.mdx": "![Draft image](/images/used.png)",
            "src/snippets/draft.mdx": "Draft snippet",
        },
    )
    untracked = ["src/oss/draft.mdx", "src/snippets/draft.mdx"]
    monkeypatch.setattr(check_orphaned_files, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(
        check_orphaned_files,
        "list_files",
        lambda root, *args: untracked
        if "--others" in args
        else [f for f in files if f not in untracked and (root / f).exists()],
    )
    monkeypatch.setattr(check_orphaned_files, "locally_changed", lambda _: set())

    assert check_orphaned_files.main(["--fix"]) == 0
    assert (tmp_path / "src/images/used.png").is_file()
    assert not (tmp_path / "src/images/unused.png").exists()
    assert all((tmp_path / path).is_file() for path in untracked)


def test_prune_trace_links_only_for_deleted_samples(tmp_path: Path) -> None:
    """Prune both trace mappings, but refuse to overwrite local manifest edits."""
    dead = "src/code-samples/dead.py"
    retained = "src/code-samples/retain.py"
    path = check_orphaned_files.TRACE_MANIFEST
    manifest = {
        "version": 1,
        "snippets": {"dead": {"source": dead}, "retain": {"source": retained}},
        "skipped_multi_snippet": {dead: ["old"], retained: ["active"]},
    }
    _repo(tmp_path, {path: json.dumps(manifest)})

    with pytest.raises(SystemExit, match="has local edits"):
        check_orphaned_files.prune_trace_links(tmp_path, [dead], {path})
    assert json.loads((tmp_path / path).read_text()) == manifest

    check_orphaned_files.prune_trace_links(tmp_path, [dead], set())
    assert json.loads((tmp_path / path).read_text()) == {
        "version": 1,
        "snippets": {"retain": {"source": retained}},
        "skipped_multi_snippet": {retained: ["active"]},
    }


def test_mention_keeps_a_file_the_walk_misses(tmp_path: Path) -> None:
    """A published URL the walk cannot resolve still keeps the image."""
    files = _repo(
        tmp_path,
        {
            "src/langsmith/home.mdx": "![A](https://docs.langchain.com/images/a.png)",
            "src/images/a.png": "",
        },
    )
    report = find_orphans(tmp_path, files, [])
    assert report.deletable == []
    assert report.kept == {"src/images/a.png": ["src/langsmith/home.mdx"]}


def test_mention_must_match_whole_path_segments(tmp_path: Path) -> None:
    """A longer path that ends with the same segments is a different file."""
    files = _repo(
        tmp_path,
        {
            "src/langsmith/home.mdx": "![A](/oss/images/a.png)",
            "src/oss/images/a.png": "",
            "src/images/a.png": "",
        },
    )
    report = find_orphans(tmp_path, files, [])
    assert report.deletable == ["src/images/a.png"]
    assert report.kept == {}


def test_mentions_from_deleted_files_do_not_count(tmp_path: Path) -> None:
    """A chain of unused files is deleted together."""
    files = _repo(
        tmp_path,
        {
            "src/snippets/unused.mdx": "![A](/images/a.png)",
            "src/images/a.png": "",
        },
    )
    report = find_orphans(tmp_path, files, [])
    assert report.deletable == ["src/images/a.png", "src/snippets/unused.mdx"]
    assert report.kept == {}


def test_kept_file_keeps_what_it_mentions(tmp_path: Path) -> None:
    """Keeping a file for a mention also keeps the files it mentions."""
    files = _repo(
        tmp_path,
        {
            "notes/plan.md": "Reuse /snippets/unused.mdx later.",
            "src/snippets/unused.mdx": "![A](/images/a.png)",
            "src/images/a.png": "",
        },
    )
    report = find_orphans(tmp_path, files, [])
    assert report.deletable == []
    assert report.kept == {
        "src/images/a.png": ["src/snippets/unused.mdx"],
        "src/snippets/unused.mdx": ["notes/plan.md"],
    }


def test_mention_of_generated_snippet_keeps_its_sample(tmp_path: Path) -> None:
    """A code sample is kept when a file names a snippet it generates."""
    files = _repo(
        tmp_path,
        {
            "notes/plan.md": "See /snippets/code-samples/demo-py.mdx.",
            "src/code-samples/demo.py": "# :snippet-start: demo-py\nx = 1\n",
        },
    )
    report = find_orphans(tmp_path, files, [])
    assert report.deletable == []
    assert report.kept == {"src/code-samples/demo.py": ["notes/plan.md"]}


def test_generated_and_binary_files_do_not_count_as_mentions(tmp_path: Path) -> None:
    """Mentions in openwiki/, build/, or a binary file do not keep a file."""
    files = _repo(
        tmp_path,
        {
            "openwiki/index.md": "/images/a.png",
            "build/images/page.mdx": "/images/a.png",
            "src/images/a.png": "",
        },
    )
    (tmp_path / "src/images/b.png").write_bytes(b"\0/images/a.png")
    report = find_orphans(tmp_path, [*files, "src/images/b.png"], [])
    assert report.deletable == ["src/images/a.png", "src/images/b.png"]
    assert report.kept == {}


def test_mention_of_path_with_space(tmp_path: Path) -> None:
    """A path containing a space is matched as written."""
    files = _repo(
        tmp_path,
        {
            "notes/plan.md": "Old screenshot: src/images/old shot.png",
            "src/images/old shot.png": "",
        },
    )
    report = find_orphans(tmp_path, files, [])
    assert report.kept == {"src/images/old shot.png": ["notes/plan.md"]}


def test_format_report_lists_kept_files_and_mentions(tmp_path: Path) -> None:
    """The report names each kept file and the files that mention it."""
    report = check_orphaned_files.Report(kept={"src/images/a.png": ["notes/plan.md"]})
    text = format_report(report)
    assert "Kept because another file mentions it (1)" in text
    assert "  src/images/a.png\n    mentioned in notes/plan.md" in text
