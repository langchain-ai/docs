"""Fail when a code block that a pull request adds or changes does not parse.

`test-code-samples` runs the files under `src/code-samples/`, but most examples
are written inline in MDX pages, and nothing checked those. This script parses
Python blocks with `ast` and JavaScript and TypeScript blocks with the
TypeScript parser. It checks syntax only and never runs the code.

Many blocks already on `main` do not parse, so only blocks that differ from the
merge base are checked. Editing a page does not make its older blocks fail.
Snippets generated from `src/code-samples/` are skipped, since
`test-code-samples` runs their source.

Accepted on purpose:

- `<UPPER_CASE>` placeholders, such as `get_client(url=<DEPLOYMENT_URL>)`.
- Install lines in Python blocks: `%pip`, `!pip`, `pip`, and `uv`.
- Blocks that elide code with `...`, such as `evaluate(..., {`.

Check the current branch against `origin/main`, or another base::

    uv run python scripts/check_code_blocks.py
    uv run python scripts/check_code_blocks.py --base origin/my-base

JavaScript and TypeScript blocks need the `typescript` package on `NODE_PATH`::

    npm install --no-save --prefix /tmp/ts typescript@5.9.3
    NODE_PATH=/tmp/ts/node_modules uv run python scripts/check_code_blocks.py
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import subprocess
import sys
import textwrap
import warnings
from dataclasses import dataclass

PYTHON = {"python", "py"}
JS = {"typescript", "ts", "tsx", "javascript", "js", "jsx"}
FENCE = re.compile(r"^(?P<indent>[ \t]*)(?P<fence>`{3,}|~{3,})(?P<info>.*)$")
GENERATED = "src/snippets/code-samples/"
PLACEHOLDER = re.compile(r"<([A-Z][A-Z0-9_]+)>")
JS_ELISION = re.compile(r"\.\.\.(?![\w$\[({\"'`])")
JS_COMMENT = re.compile(r"//.*|/\*[\s\S]*?\*/")
PY_COMMENT = re.compile(r"#.*")
PY_SHELL = re.compile(r"^(\s*)(?=[%!]|pip |uv )", re.MULTILINE)

TS_PARSE = """
const ts = require("typescript");
const blocks = JSON.parse(require("fs").readFileSync(0, "utf8"));
const firstError = (code, ext) => {
  const { diagnostics } = ts.transpileModule(code, {
    fileName: "block." + ext,
    reportDiagnostics: true,
    compilerOptions: { target: ts.ScriptTarget.ESNext, jsx: ts.JsxEmit.Preserve },
  });
  const d = diagnostics.find((x) => x.file && x.start !== undefined);
  if (!d) return null;
  const { line } = d.file.getLineAndCharacterOfPosition(d.start);
  return { line, message: ts.flattenDiagnosticMessageText(d.messageText, " ") };
};
// Blocks often mix JSX and type annotations, so a block passes if it parses as
// either .ts or .tsx.
const out = blocks.map((code) => firstError(code, "ts") && firstError(code, "tsx"));
process.stdout.write(JSON.stringify(out));
"""


@dataclass(frozen=True)
class Block:
    """A fenced code block in an MDX file."""

    path: str
    line: int
    lang: str
    code: str


@dataclass(frozen=True)
class Failure:
    """A block that does not parse."""

    path: str
    line: int
    lang: str
    message: str


def extract_blocks(text: str, path: str = "") -> list[Block]:
    """Return the Python, JavaScript, and TypeScript blocks in an MDX file."""
    lines = text.splitlines()
    blocks = []
    i = 0
    while i < len(lines):
        match = FENCE.match(lines[i])
        if not match:
            i += 1
            continue
        fence = match["fence"]
        close = re.compile(rf"^[ \t]*{re.escape(fence[0])}{{{len(fence)},}}[ \t]*$")
        end = i + 1
        while end < len(lines) and not close.match(lines[end]):
            end += 1
        info = match["info"].split()
        lang = info[0].lower() if info else ""
        if lang in PYTHON or lang in JS:
            code = textwrap.dedent("\n".join(lines[i + 1 : end]))
            code = "\n".join(line.rstrip() for line in code.splitlines())
            blocks.append(Block(path, i + 2, lang, code))
        i = end + 1
    return blocks


def check_python(block: Block) -> Failure | None:
    """Parse a Python block and return its first syntax error."""
    code = PY_SHELL.sub(r"\1# ", PLACEHOLDER.sub(r"_\1_", block.code))
    code = "\n" * (block.line - 1) + code
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            compile(code, block.path, "exec", ast.PyCF_ONLY_AST | ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
    except SyntaxError as err:
        if "..." in PY_COMMENT.sub("", block.code):
            return None
        return Failure(block.path, err.lineno or block.line, block.lang, err.msg)
    return None


def check_js(blocks: list[Block]) -> list[Failure]:
    """Parse JavaScript and TypeScript blocks with the TypeScript parser."""
    if not blocks:
        return []
    payload = [PLACEHOLDER.sub(r"_\1_", b.code) for b in blocks]
    result = subprocess.run(
        ["node", "-e", TS_PARSE],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        sys.exit(
            "Could not run the TypeScript parser. Install it and set NODE_PATH:\n"
            "  npm install --no-save --prefix /tmp/ts typescript@5.9.3\n"
            "  export NODE_PATH=/tmp/ts/node_modules\n\n" + result.stderr
        )
    failures = []
    for block, diag in zip(blocks, json.loads(result.stdout), strict=True):
        if diag and not JS_ELISION.search(JS_COMMENT.sub("", block.code)):
            failures.append(
                Failure(block.path, block.line + diag["line"], block.lang, diag["message"])
            )
    return failures


def check_blocks(blocks: list[Block]) -> list[Failure]:
    """Return a failure for every block that does not parse."""
    failures = [f for b in blocks if b.lang in PYTHON and (f := check_python(b))]
    failures += check_js([b for b in blocks if b.lang in JS])
    return sorted(failures, key=lambda f: (f.path, f.line))


def git(*args: str) -> str:
    """Run git and return stdout."""
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def changed_blocks(base: str) -> list[Block]:
    """Return blocks in changed MDX files whose code is not in the merge base."""
    merge_base = git("merge-base", "HEAD", base).strip()
    paths = [
        p
        for p in git("diff", "--name-only", "--no-renames", merge_base, "--", "src").split()
        if p.endswith(".mdx") and not p.startswith(GENERATED)
    ]
    old_code = set()
    for path in paths:
        show = subprocess.run(
            ["git", "show", f"{merge_base}:{path}"], capture_output=True, text=True, check=False
        )
        if show.returncode == 0:
            old_code.update(b.code for b in extract_blocks(show.stdout))
    blocks = []
    for path in paths:
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                blocks += [b for b in extract_blocks(f.read(), path) if b.code not in old_code]
    return blocks


def main() -> int:
    """Check the code blocks that the current branch adds or changes."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--base", default="origin/main", help="branch to compare against")
    args = parser.parse_args()

    blocks = changed_blocks(args.base)
    failures = check_blocks(blocks)
    in_ci = os.environ.get("GITHUB_ACTIONS")
    for f in failures:
        where = f"::error file={f.path},line={f.line}::" if in_ci else f"{f.path}:{f.line}: "
        print(f"{where}{f.lang} block does not parse: {f.message}")
    print(f"Checked {len(blocks)} new or changed code blocks, {len(failures)} do not parse.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
