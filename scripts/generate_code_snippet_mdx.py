"""Generate MDX snippet files from extracted code snippet files.

Reads .snippet.*.py, .snippet.*.ts, .snippet.*.java, .snippet.*.kt, .snippet.*.go, and .snippet.*.sh files from src/code-samples-generated/
(produced by ``scripts/extract_code_snippets.py``, Bluehawk-compatible layout).
and creates corresponding MDX files in src/snippets/code-samples/ for use in docs.

When a snippet uses a LangChain-style model string, the generated MDX can be wrapped in
<CodeGroup> with the same provider/model options as /oss/deepagents/quickstart
(Google, OpenAI, Anthropic, OpenRouter, Fireworks, Baseten, Ollama, Vercel AI Gateway).
Recognized forms:

- Python: ``model="…"`` / ``model = "…"`` (kwargs or assignments)
- TypeScript: ``model: "…"`` (object properties) or ``model = "…"`` (assignments,
  including ``let model = "…"`` / ``const model = "…"``)

The quoted model ID is what gets swapped per tab, so assignment vs property syntax is
preserved. Every non-kept occurrence of that same ID in the snippet is updated together
(so a shared ``model = "…"`` plus later ``model`` references stay consistent).

Vercel AI Gateway has no ``provider:model`` string. Its tab starts with a block that
builds a model object, then passes that object wherever the string was.

Snippets are left as a single fenced block when no model string is found, or when all
model strings are marked to keep.

To keep a specific model line:

- In Python, put `# KEEP MODEL` on the line immediately before the `model="..."` line.
- In TypeScript, put `// KEEP MODEL` on the line immediately before the `model: "..."`
  or `model = "..."` line.

The marker line is stripped during processing and that model occurrence is not
replaced/expanded.

Run as part of `make code-snippets` after `extract_code_snippets.py`.

Optional **CodeGroup tab label** (Mintlify `` ```lang TabTitle``` `` inside ``<CodeGroup>``):

- Put as the **first line inside** the snippet body (after ``:snippet-start:``): ``# :codegroup-tab: Python`` or ``// :codegroup-tab: Java``. Stripped from emitted code.
- Optional **fence modifiers** (for example long samples): the **next** line after a tab marker, or the **first** line when there is no tab, can be ``# :codegroup-fence-mods: expandable wrap`` or ``// :codegroup-fence-mods: expandable wrap``. Stripped from emitted code. Omit for short snippets.
- The fence becomes e.g. `` ```java Java``, `` ```python expandable wrap`` (mods only), or `` ```java Java expandable wrap`` (tab + mods).
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path

# Allow importing sibling helpers when run as ``python scripts/….py``.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from code_sample_tracing import append_trace_link, load_manifest

# Optional prefix lines in extracted snippet body; stripped from output. See module docstring.
_CODEGROUP_TAB_MARKER_RE = re.compile(
    r"^\s*(?:#|//)\s*:codegroup-tab:\s*(.+?)\s*$",
)
_CODEGROUP_FENCE_MODS_RE = re.compile(
    r"^\s*(?:#|//)\s*:codegroup-fence-mods:\s*(.+?)\s*$",
)

# Python: keyword argument or assignment model="…" / model = "…".
DEEPAGENTS_PY_MODEL_KWARG_RE = re.compile(r'\bmodel\s*=\s*"([^"]+)"')

# TypeScript: object property model: "…" or assignment model = "…"
# (also matches let/const/var model = "…").
DEEPAGENTS_TS_MODEL_KWARG_RE = re.compile(r'\bmodel\s*(?::|=)\s*"([^"]+)"')


@dataclass(frozen=True)
class ModelObject:
    """A model a tab builds itself, for a provider with no `provider:model` string.

    `imports` joins the snippet's opening imports, and `setup` defines
    `variable` after them.
    """

    variable: str
    imports: str
    setup: str


VERCEL_AI_GATEWAY_PY = ModelObject(
    variable="gateway_model",
    imports="""import os

from langchain_openai import ChatOpenAI""",
    setup="""gateway_model = ChatOpenAI(
    model="anthropic/claude-sonnet-5",
    base_url="https://ai-gateway.vercel.sh/v1",
    api_key=os.environ["AI_GATEWAY_API_KEY"],
)""",
)

VERCEL_AI_GATEWAY_TS = ModelObject(
    variable="gatewayModel",
    imports='import { ChatOpenAI } from "@langchain/openai";',
    setup="""const gatewayModel = new ChatOpenAI({
  model: "anthropic/claude-sonnet-5",
  apiKey: process.env.AI_GATEWAY_API_KEY,
  configuration: {
    baseURL: "https://ai-gateway.vercel.sh/v1",
  },
});""",
)

# Tab title and model for each variant (matches /oss/deepagents/quickstart).
# JS uses @langchain/google, whose provider key is "google"; Python has no
# equivalent key and stays on "google_genai" (langchain-google-genai).
DEEPAGENTS_QUICKSTART_PY_MODEL_TABS: list[tuple[str, str | ModelObject]] = [
    ("Google", "google_genai:gemini-4-hydrogen"),
    ("OpenAI", "openai:gpt-6.1-sol"),
    ("Anthropic", "anthropic:claude-sonnet-5"),
    ("OpenRouter", "openrouter:z-ai/glm-5.2"),
    ("Fireworks", "fireworks:accounts/fireworks/models/glm-5p2"),
    ("Baseten", "baseten:zai-org/GLM-5.2"),
    ("Ollama", "ollama:north-mini-code-1.0"),
    ("Vercel AI Gateway", VERCEL_AI_GATEWAY_PY),
]

DEEPAGENTS_QUICKSTART_TS_MODEL_TABS: list[tuple[str, str | ModelObject]] = [
    ("Google", "google:gemini-4-hydrogen"),
    ("OpenAI", "openai:gpt-6.1-sol"),
    ("Anthropic", "anthropic:claude-sonnet-5"),
    ("OpenRouter", "openrouter:z-ai/glm-5.2"),
    ("Fireworks", "fireworks:accounts/fireworks/models/glm-5p2"),
    ("Baseten", "baseten:zai-org/GLM-5.2"),
    ("Ollama", "ollama:north-mini-code-1.0"),
    ("Vercel AI Gateway", VERCEL_AI_GATEWAY_TS),
]


KEEP_MODEL_MARKER_PY = "# KEEP MODEL"
KEEP_MODEL_MARKER_TS = "// KEEP MODEL"

# The tabs vary one thing: the routable `provider:model` string an agent is
# built from. A `model` argument does not always hold one. An embeddings
# constructor takes its own model, and a provider-specific chat class such as
# `ChatOpenAI` takes a bare ID that provider understands. Substituting a
# `provider:model` string into either produces code that cannot run.
#
# This matters beyond the bad line. A RAG sample builds its retriever before
# its agent, so the embeddings model is the first match in the file and becomes
# the ID every tab rewrites, which leaves the agent model, the one the tabs
# exist to vary, identical in every tab.
PROVIDER_SPECIFIC_CALLEE_RE = re.compile(r"\b(?:\w*Embeddings|Chat\w+)\s*$")
EMBEDDING_MODEL_ID_RE = re.compile(r"embedding", re.IGNORECASE)

# Calls that accept a model string but reject a model object. A snippet that
# swaps a string inside one gets no `ModelObject` tab.
STRING_ONLY_CALLEE_RE = re.compile(r"\binit_chat_model\s*$")
CALLEE_NAME_RE = re.compile(r"(\w+)\s*$")

# A TypeScript step that assigns to a name it does not declare continues an
# earlier step on the same page. Readers combine those steps into one script,
# where a second `const` or a second import of the same name does not compile.
TS_ASSIGNMENT_RE = re.compile(r"^(\w+)\s*=(?![=>])", re.MULTILINE)


# One whole top-level import statement. A Python import continued with a
# backslash does not match, so the setup never lands inside one.
IMPORT_STATEMENT_RE = {
    "python": re.compile(
        r"(?:from [\w.]+ import|import) (?:\([^)]*\)|[^\n(\\]*)[ \t]*(?:#[^\n]*)?\n"
    ),
    "ts": re.compile(
        r"""import (?:type )?(?:[\w*{}\s,$]+from\s+)?["'][^"'\n]+["'];?[^\n]*\n"""
    ),
}
BLANK_OR_COMMENT_LINE_RE = re.compile(r"[ \t]*(?:(?:#|//)[^\n]*)?\n")


def _enclosing_callee(text: str, pos: int) -> str:
    """Return the text before the call whose parentheses enclose `pos`.

    Walks back past any unclosed `{` or `[`, so the `model:` property in
    `new ChatOpenAI({\\n  model: "..."})` resolves to `new ChatOpenAI`.
    """
    depth = 0
    for i in range(pos - 1, -1, -1):
        char = text[i]
        if char in ")]}":
            depth += 1
        elif char in "([{":
            if depth:
                depth -= 1
            elif char == "(":
                return text[:i]
    return ""


def _takes_a_provider_specific_model(text: str, pos: int, model_id: str) -> bool:
    """Report whether the `model` occurrence at `pos` holds a provider-specific ID."""
    callee = _enclosing_callee(text, pos)
    return bool(PROVIDER_SPECIFIC_CALLEE_RE.search(callee)) or bool(
        EMBEDDING_MODEL_ID_RE.search(model_id)
    )


def model_call_sites(content: str, *, language: str) -> list[str]:
    """Name the call enclosing each model string the tabs would swap.

    A plain assignment such as `model = "..."` has no enclosing call and is
    named `""`. A model under a keep marker is never swapped, so it is skipped.
    """
    if language == "python":
        model_re, keep_marker = DEEPAGENTS_PY_MODEL_KWARG_RE, KEEP_MODEL_MARKER_PY
    else:
        model_re, keep_marker = DEEPAGENTS_TS_MODEL_KWARG_RE, KEEP_MODEL_MARKER_TS
    sites: list[str] = []
    offset = 0
    keep_next_model = False
    for line in content.splitlines(keepends=True):
        if line.strip() == keep_marker:
            keep_next_model = True
        for match in model_re.finditer(line):
            pos = offset + match.start()
            if keep_next_model:
                keep_next_model = False
            elif not _takes_a_provider_specific_model(content, pos, match.group(1)):
                name = CALLEE_NAME_RE.search(_enclosing_callee(content, pos))
                sites.append(name.group(1) if name else "")
        offset += len(line)
    return sites


def _continues_an_earlier_step(content: str) -> bool:
    """Report whether a TypeScript snippet reassigns a name it does not declare."""
    return any(
        not re.search(rf"\b(?:let|const|var)\s+{name}\b", content)
        for name in TS_ASSIGNMENT_RE.findall(content)
    )


def _opening_imports_end(content: str, language: str) -> int:
    """Return where the snippet's opening run of imports ends, or 0 without one."""
    end = position = 0
    while True:
        if statement := IMPORT_STATEMENT_RE[language].match(content, position):
            end = position = statement.end()
        elif skipped := BLANK_OR_COMMENT_LINE_RE.match(content, position):
            position = skipped.end()
        else:
            return end


def _use_model_object(
    content: str,
    model_id_spans: list[tuple[int, int]],
    model: ModelObject,
    language: str,
) -> str:
    """Pass `model` wherever the snippet had a model string, after setting it up.

    The setup follows the snippet's opening imports, so imports stay on top.
    """
    code = content
    for start, end in reversed(model_id_spans):
        # The span covers the ID only; the quotes around it go too.
        code = _replace_span(code, start - 1, end + 1, model.variable)
    if language == "ts" and _continues_an_earlier_step(content):
        return code
    # Model strings never sit in an import, so the offset holds for `code` too.
    imports_end = _opening_imports_end(content, language)
    own_imports, rest = code[:imports_end], code[imports_end:]
    # Keep the blank lines the snippet had after its imports, and add one if none.
    gap = "" if rest.startswith("\n") else "\n"
    own_lines = own_imports.split("\n")
    added = "\n".join(
        line for line in model.imports.split("\n") if not line or line not in own_lines
    ).strip()
    return f"{added}\n{own_imports}\n{model.setup}\n{gap}{rest}"


def _strip_codegroup_markers(content: str) -> tuple[str | None, str | None, str]:
    """Strip optional ``:codegroup-tab:`` and ``:codegroup-fence-mods:`` prefix lines.

    Returns ``(tab_title, fence_mods, rest)``. Tab is optional; fence-mods may follow a tab
    or appear alone as the first line (for standalone fenced blocks outside ``<CodeGroup>``).
    """
    if not content:
        return None, None, content
    lines = content.splitlines(keepends=True)
    if not lines:
        return None, None, content
    i = 0
    tab_title: str | None = None
    fence_mods: str | None = None
    first = lines[0].splitlines()[0] if lines[0] else ""
    m = _CODEGROUP_TAB_MARKER_RE.match(first)
    if m:
        tab_title = m.group(1).strip()
        i = 1
    if i < len(lines):
        line = lines[i].splitlines()[0] if lines[i] else ""
        m2 = _CODEGROUP_FENCE_MODS_RE.match(line)
        if m2:
            fence_mods = m2.group(1).strip()
            i += 1
    if tab_title is None and fence_mods is None:
        return None, None, content
    rest = "".join(lines[i:])
    return tab_title, fence_mods, rest


def _codegroup_fence(tab_title: str, fence_lang: str, code: str) -> str:
    """One fenced code block inside a <CodeGroup> (indent matches docs conventions)."""
    body = "\n".join("    " + line for line in code.splitlines())
    return "\n".join(
        [
            f"    ```{fence_lang} {tab_title}",
            body,
            "    ```",
        ]
    )


def _replace_span(text: str, start: int, end: int, replacement: str) -> str:
    return text[:start] + replacement + text[end:]


def _expand_to_deepagents_codegroup(
    content: str,
    *,
    model_id_spans: list[tuple[int, int]],
    tab_definitions: list[tuple[str, str | ModelObject]],
    language: str,
    fence_lang: str,
) -> str:
    """Wrap `content` in a CodeGroup, one tab per quickstart model variant.

    ``model_id_spans`` are character ranges of the quoted model ID only (not the
    ``model=`` / ``model:`` prefix), so assignment and property syntax are preserved.
    A `ModelObject` tab is left out when a span sits in a string-only call.
    """
    string_only = any(
        STRING_ONLY_CALLEE_RE.search(_enclosing_callee(content, start))
        for start, _ in model_id_spans
    )
    parts: list[str] = []
    for title, model in tab_definitions:
        if isinstance(model, ModelObject):
            if string_only:
                continue
            code = _use_model_object(content, model_id_spans, model, language)
        else:
            code = content
            for start, end in reversed(model_id_spans):
                code = _replace_span(code, start, end, model)
        parts.append(_codegroup_fence(title, fence_lang, code))
    return "<CodeGroup>\n" + "\n\n".join(parts) + "\n</CodeGroup>\n"


def maybe_expand_deepagents_quickstart_codegroup(
    content: str,
    *,
    language: str,
    fence_lang: str,
) -> tuple[str | None, str]:
    """Return (expanded_mdx_or_none, content_with_keep_markers_stripped)."""
    model_re: re.Pattern[str]
    tab_definitions: list[tuple[str, str | ModelObject]]
    keep_marker: str
    if language == "python":
        model_re = DEEPAGENTS_PY_MODEL_KWARG_RE
        tab_definitions = DEEPAGENTS_QUICKSTART_PY_MODEL_TABS
        keep_marker = KEEP_MODEL_MARKER_PY
    elif language == "ts":
        model_re = DEEPAGENTS_TS_MODEL_KWARG_RE
        tab_definitions = DEEPAGENTS_QUICKSTART_TS_MODEL_TABS
        keep_marker = KEEP_MODEL_MARKER_TS
    else:
        return None, content

    # Strip marker lines while recording which model ID occurrences to expand.
    out_lines: list[str] = []
    keep_next_model = False
    canonical_model_id: str | None = None
    model_id_spans: list[tuple[int, int]] = []

    for line in content.splitlines(keepends=True):
        if line.strip() == keep_marker:
            keep_next_model = True
            continue

        out_offset = sum(len(l) for l in out_lines)
        for m in model_re.finditer(line):
            if keep_next_model:
                keep_next_model = False
                continue
            model_id = m.group(1)
            # Checked after the keep marker so its semantics do not change.
            if _takes_a_provider_specific_model(
                "".join(out_lines) + line, out_offset + m.start(), model_id
            ):
                continue
            if canonical_model_id is None:
                canonical_model_id = model_id
            if model_id == canonical_model_id:
                model_id_spans.append(
                    (out_offset + m.start(1), out_offset + m.end(1))
                )

        out_lines.append(line)

    stripped = "".join(out_lines)
    if not model_id_spans:
        return None, stripped

    return (
        _expand_to_deepagents_codegroup(
            stripped,
            model_id_spans=model_id_spans,
            tab_definitions=tab_definitions,
            language=language,
            fence_lang=fence_lang,
        ),
        stripped,
    )


def format_snippet_mdx(content: str, *, language: str, fence_lang: str) -> str:
    """Return final MDX body for a snippet file."""
    content = content.rstrip() + "\n"
    tab_title, fence_mods, content = _strip_codegroup_markers(content)
    expanded, content = maybe_expand_deepagents_quickstart_codegroup(
        content, language=language, fence_lang=fence_lang
    )
    if expanded is not None:
        return expanded
    if tab_title is not None:
        parts = [fence_lang, tab_title]
        if fence_mods:
            parts.append(fence_mods)
        fence_opener = " ".join(parts)
    elif fence_mods:
        fence_opener = f"{fence_lang} {fence_mods}"
    else:
        fence_opener = fence_lang
    return f"```{fence_opener}\n{content.rstrip()}\n```\n"


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    generated_dir = repo_root / "src" / "code-samples-generated"
    snippets_dir = repo_root / "src" / "snippets" / "code-samples"
    trace_manifest = load_manifest(repo_root)
    trace_links = trace_manifest.get("snippets", {})

    if not generated_dir.exists():
        return

    snippets_dir.mkdir(parents=True, exist_ok=True)

    snippet_configs = [
        ("*.snippet.*.py", "python", "python"),
        ("*.snippet.*.ts", "ts", "ts"),
        ("*.snippet.*.java", "java", "java"),
        ("*.snippet.*.kt", "kotlin", "kotlin"),
        ("*.snippet.*.go", "go", "go"),
        ("*.snippet.*.sh", "bash", "bash"),
    ]

    lang_suffix = {
        "python": "-py",
        "ts": "-js",
        "java": "-java",
        "kotlin": "-kt",
        "go": "-go",
        "bash": "-sh",
    }

    for glob_pattern, language, fence_lang in snippet_configs:
        for snippet_file in generated_dir.rglob(glob_pattern):
            snippet_name = ".".join(snippet_file.stem.split(".")[2:])
            expected_suffix = lang_suffix[language]
            if not snippet_name.endswith(expected_suffix):
                continue

            content = snippet_file.read_text(encoding="utf-8")
            mdx_content = format_snippet_mdx(
                content, language=language, fence_lang=fence_lang
            )
            entry = trace_links.get(snippet_name)
            url = entry.get("url") if isinstance(entry, dict) else None
            mdx_content = append_trace_link(mdx_content, url)
            rel_parent = snippet_file.parent.relative_to(generated_dir)
            out_subdir = snippets_dir / rel_parent
            out_subdir.mkdir(parents=True, exist_ok=True)
            mdx_path = out_subdir / f"{snippet_name}.mdx"
            mdx_path.write_text(mdx_content, encoding="utf-8")
            print(f"Generated {mdx_path.relative_to(repo_root)}")


if __name__ == "__main__":
    main()
