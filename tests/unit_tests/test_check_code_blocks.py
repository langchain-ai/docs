"""Tests for the inline code block syntax check.

The broken examples are drawn from blocks fixed in langchain-ai/docs#8384.
"""

import shutil
import subprocess

import pytest

from scripts import check_code_blocks as checker


def failures(lang: str, code: str) -> list[checker.Failure]:
    """Check one block that starts on line 10 of a page."""
    return checker.check_blocks([checker.Block("page.mdx", 10, lang, code)])


def test_extract_blocks_dedents_and_keeps_line_numbers() -> None:
    """Blocks indented inside components are dedented, and line points at the code."""
    text = "<Tab>\n    ```python Python\n    x = 1\n    ```\n</Tab>\n"
    assert checker.extract_blocks(text, "page.mdx") == [
        checker.Block("page.mdx", 3, "python", "x = 1")
    ]


def test_extract_blocks_skips_fences_nested_in_longer_fences() -> None:
    """A fence inside a four-backtick block is example text, not a code block."""
    text = "````markdown\n```python\nnot code(\n```\n````\n"
    assert checker.extract_blocks(text) == []


def test_python_reports_bad_indentation_with_page_line() -> None:
    """An unindented function body fails, reported at its line in the page."""
    [failure] = failures("python", "def f():\n# Your code here...\npass\n")
    assert failure.line == 12


@pytest.mark.parametrize(
    "code",
    [
        "client = get_client(url=<DEPLOYMENT_URL>)",
        "%pip install -qU langchain\n!pip install x\npip install y\nuv add z",
        "loader = BoxLoader(\n    box_auth=auth,\n    ...\n)",
        "from langchain.retrievers import ...",
        "def f(): ...",
        "await graph.ainvoke(inputs)",
    ],
)
def test_python_accepts_doc_conventions(code: str) -> None:
    """Placeholders, install lines, elisions, and top-level await are accepted."""
    assert failures("python", code) == []


@pytest.mark.parametrize(
    "code",
    [
        'x: str = Field(..., description="d")\n\ndef f(:\n    pass',
        "def g(): ...\n\ndef f(:\n    pass",
        'print("Thinking...")\ndef f(:\n    pass',
    ],
)
def test_python_ellipsis_elsewhere_does_not_hide_errors(code: str) -> None:
    """A valid `...` in one place does not excuse a syntax error in another."""
    assert len(failures("python", code)) == 1


def typescript_available() -> bool:
    """Return whether node can load the typescript package."""
    if not shutil.which("node"):
        return False
    probe = subprocess.run(
        ["node", "-e", "require('typescript')"],  # noqa: S607
        capture_output=True,
        check=False,
    )
    return probe.returncode == 0


needs_typescript = pytest.mark.skipif(
    not typescript_available(), reason="typescript is not on NODE_PATH"
)


@needs_typescript
@pytest.mark.parametrize(
    "code",
    [
        'let inputs = { messages: [{ role: "user", content: Some query" }] };',
        "awwait dbOwnTable.addDocuments(moreDocs);",
        "await graph.invoke(inputs, config);# [!code highlight]",
        'new SystemMessage(content: "You are a helpful assistant.");',
        "const s = { ...state };\nfoo(;",
        'const status = "Thinking... please wait";\nfoo(;',
    ],
)
def test_js_reports_broken_blocks(code: str) -> None:
    """Typos that #8384 fixed are reported, and other `...` does not hide errors."""
    assert len(failures("typescript", code)) == 1


@needs_typescript
@pytest.mark.parametrize(
    "code",
    [
        "const x: Array<string> = [...items];",
        "const el = <div>{items.map((i) => <p>{i}</p>)}</div>;",
        "const graph = new RemoteGraph({ url: <DEPLOYMENT_URL> });",
        "await evaluate(..., { data: 'ds' });",
        "import { ... } from 'langchain';",
    ],
)
def test_js_accepts_doc_conventions(code: str) -> None:
    """Spread, JSX in a TypeScript fence, placeholders, and elisions are accepted."""
    assert failures("typescript", code) == []
