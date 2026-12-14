"""Tests for the code snippet MDX generator."""

import json
import re
import textwrap
from pathlib import Path

from scripts.extract_code_snippets import extract_snippets
from scripts.generate_code_snippet_mdx import (
    format_snippet_mdx,
    maybe_expand_deepagents_quickstart_codegroup,
    model_call_sites,
)

TAB_COUNT = 8
GATEWAY_TAB = "Vercel AI Gateway"

CODE_SAMPLES = Path(__file__).resolve().parent.parent.parent / "src" / "code-samples"

# First @langchain/google release that sets tool_config.includeServerSideTool-
# Invocations when built-in and function tools are mixed. Older versions send no
# tool_config, and Gemini rejects the request.
GOOGLE_TOOL_CONFIG_MIN = (0, 2, 6)


def _version_tuple(raw: str) -> tuple[int, ...]:
    """Parse a semver-ish version into a comparable tuple, ignoring range chars.

    Deliberately stdlib-only: `packaging` is not a declared project dependency,
    so importing it here would rely on a transitive install.
    """
    cleaned = raw.strip().lstrip("^~>=< ")
    match = re.match(r"(\d+)(?:\.(\d+))?(?:\.(\d+))?", cleaned)
    assert match is not None, f"cannot parse version {raw!r}"
    return tuple(int(part) if part else 0 for part in match.groups())


PY_RAG_SAMPLE = """embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
agent = create_agent(model="anthropic:claude-sonnet-5", tools=tools)
"""

TS_RAG_SAMPLE = """const embeddings = new OpenAIEmbeddings({ model: "text-embedding-3-small" });
const agent = createAgent({ model: "anthropic:claude-sonnet-5", tools });
"""  # noqa: E501

PY_KEEP_SAMPLE = """# KEEP MODEL
agent = create_agent(model="anthropic:claude-sonnet-5", tools=tools)
"""


def test_embeddings_model_is_not_expanded_python() -> None:
    """A RAG sample varies its chat model, never its embeddings model."""
    expanded, _ = maybe_expand_deepagents_quickstart_codegroup(
        PY_RAG_SAMPLE, language="python", fence_lang="python"
    )
    assert expanded is not None
    # The embeddings model survives untouched in every tab.
    embeddings_call = 'OpenAIEmbeddings(model="text-embedding-3-small")'
    assert expanded.count(embeddings_call) == TAB_COUNT
    # The chat model is the one each tab varies.
    assert 'create_agent(model="openai:gpt-6.1-sol"' in expanded
    assert 'create_agent(model="google_genai:gemini-4-hydrogen"' in expanded


def test_embeddings_model_is_not_expanded_typescript() -> None:
    """The TypeScript property form is recognized the same way."""
    expanded, _ = maybe_expand_deepagents_quickstart_codegroup(
        TS_RAG_SAMPLE, language="ts", fence_lang="typescript"
    )
    assert expanded is not None
    embeddings_call = 'new OpenAIEmbeddings({ model: "text-embedding-3-small" })'
    assert expanded.count(embeddings_call) == TAB_COUNT
    assert 'createAgent({ model: "openai:gpt-6.1-sol"' in expanded
    # The Google tab routes to @langchain/google, whose provider key is "google".
    # Python has no equivalent key and stays on "google_genai" (see the
    # python test above), so the two tables intentionally differ.
    assert 'createAgent({ model: "google:gemini-4-hydrogen"' in expanded
    # @langchain/google-genai is long-term support only. Its key must not leak
    # back into TypeScript output.
    assert "google-genai:" not in expanded


def test_provider_specific_chat_class_is_not_expanded() -> None:
    """`ChatOpenAI` takes a bare OpenAI ID, so no tab may rewrite it."""
    expanded, stripped = maybe_expand_deepagents_quickstart_codegroup(
        'model = ChatOpenAI(model="gpt-4o-mini")\n',
        language="python",
        fence_lang="python",
    )
    # Nothing routable to vary, so the snippet stays a single fenced block
    # rather than offering six tabs of code that cannot run.
    assert expanded is None
    assert 'ChatOpenAI(model="gpt-4o-mini")' in stripped


def test_multiline_provider_specific_chat_class_is_not_expanded() -> None:
    """A `model:` property on the line after `new ChatOpenAI({` is still bare."""
    sample = (
        "const model = new ChatOpenAI({\n"
        '  model: "gpt-5.4-mini",\n'
        "  temperature: 0,\n"
        "}).bindTools(tools);\n"
    )
    expanded, stripped = maybe_expand_deepagents_quickstart_codegroup(
        sample, language="ts", fence_lang="typescript"
    )
    assert expanded is None
    assert 'model: "gpt-5.4-mini"' in stripped


def test_agent_model_after_multiline_chat_class_is_expanded() -> None:
    """Only the enclosing call decides, not an earlier closed one."""
    sample = (
        "const grader = new ChatOpenAI({\n"
        '  model: "gpt-5.4-mini",\n'
        "});\n"
        'const agent = createAgent({ model: "openai:gpt-6.1-sol", tools });\n'
    )
    expanded, _ = maybe_expand_deepagents_quickstart_codegroup(
        sample, language="ts", fence_lang="typescript"
    )
    assert expanded is not None
    assert expanded.count('model: "gpt-5.4-mini"') == TAB_COUNT
    assert 'createAgent({ model: "google:gemini-4-hydrogen"' in expanded


def test_embeddings_only_sample_is_left_alone() -> None:
    """A sample with no chat model produces no CodeGroup."""
    expanded, stripped = maybe_expand_deepagents_quickstart_codegroup(
        'embeddings = OpenAIEmbeddings(model="text-embedding-3-small")\n',
        language="python",
        fence_lang="python",
    )
    assert expanded is None
    assert "text-embedding-3-small" in stripped


def test_typescript_samples_use_camel_case_google_search() -> None:
    """@langchain/google only accepts the camelCase built-in search key.

    The legacy @langchain/google-genai spelling is `google_search`. Passing that
    to @langchain/google misses its built-in tool allowlist, falls through to
    the function-declaration converter, and throws InvalidToolError before any
    request is sent. The Python SDK does accept the snake_case key, so this
    check is TypeScript-only.
    """
    offenders = [
        path.relative_to(CODE_SAMPLES).as_posix()
        for path in sorted(CODE_SAMPLES.rglob("*.ts"))
        if "node_modules" not in path.parts and "google_search" in path.read_text()
    ]
    assert offenders == [], (
        "TypeScript samples must use { googleSearch: {} }; the snake_case "
        f"google_search key is legacy-only and fails before any request is "
        f"sent. Offending files: {offenders}"
    )


def test_typescript_samples_use_the_typescript_google_provider_key() -> None:
    """TypeScript samples must not carry Python's `google_genai` provider key.

    `initChatModel` resolves provider keys per language. `google_genai` is
    registered by Python's `init_chat_model` only, so in TypeScript it fails
    with "Unable to infer model provider" before any request is sent. The
    TypeScript key is `google`, which routes to @langchain/google.
    """
    offenders = [
        path.relative_to(CODE_SAMPLES).as_posix()
        for path in sorted(CODE_SAMPLES.rglob("*.ts"))
        if "node_modules" not in path.parts and "google_genai:" in path.read_text()
    ]
    assert offenders == [], (
        "TypeScript samples must use the 'google:' provider key; "
        "'google_genai:' is Python-only and raises 'Unable to infer model "
        f"provider' before any request is sent. Offending files: {offenders}"
    )


def test_python_samples_keep_the_python_google_provider_key() -> None:
    """The inverse guard: Python must not be migrated to the TypeScript key.

    `init_chat_model` registers `google_genai` and has no `google` key, so
    `init_chat_model("google:...")` raises in Python. This keeps the two
    languages from being "fixed" in the same direction.
    """
    offenders = [
        path.relative_to(CODE_SAMPLES).as_posix()
        for path in sorted(CODE_SAMPLES.rglob("*.py"))
        if "node_modules" not in path.parts
        and re.search(r"(?<![_a-z])google:", path.read_text())
    ]
    assert offenders == [], (
        "Python samples must keep 'google_genai:'; 'google:' is TypeScript-only "
        f"and raises in init_chat_model. Offending files: {offenders}"
    )


def test_typescript_samples_pin_a_google_version_that_sends_tool_config() -> None:
    """Built-in tools mixed with function tools need @langchain/google 0.2.6+.

    Gemini rejects the request with "Please enable
    tool_config.include_server_side_tool_invocations to use Built-in tools with
    Function calling" unless that flag is set. @langchain/google first sets it in
    0.2.6, so an older resolved version silently breaks the search-tool sample
    even though the provider string and tool key are both correct.
    """
    package_json = json.loads((CODE_SAMPLES / "package.json").read_text())
    declared = package_json["dependencies"]["@langchain/google"]
    assert _version_tuple(declared) >= GOOGLE_TOOL_CONFIG_MIN, (
        f"@langchain/google {declared} predates the tool_config fix; "
        f"need {'.'.join(str(p) for p in GOOGLE_TOOL_CONFIG_MIN)} or later"
    )

    lockfile = (CODE_SAMPLES / "package-lock.json").read_text()
    resolved = re.search(
        r'"node_modules/@langchain/google":\s*\{[^}]*?"version":\s*"([^"]+)"',
        lockfile,
        re.DOTALL,
    )
    assert resolved is not None, "lockfile no longer pins @langchain/google"
    # The declared range already permitted a fixed version, so a stale lockfile
    # is the failure mode that actually reaches the sample runner.
    assert _version_tuple(resolved.group(1)) >= GOOGLE_TOOL_CONFIG_MIN, (
        f"lockfile resolves @langchain/google to {resolved.group(1)}, which "
        "predates the tool_config fix"
    )


def test_keep_model_marker_still_pins_the_next_model() -> None:
    """The new check runs after the marker, so marker behavior is unchanged."""
    expanded, stripped = maybe_expand_deepagents_quickstart_codegroup(
        PY_KEEP_SAMPLE, language="python", fence_lang="python"
    )
    assert expanded is None
    assert "# KEEP MODEL" not in stripped
    assert 'model="anthropic:claude-sonnet-5"' in stripped


def _tab(expanded: str, title: str) -> str | None:
    """Return the code inside one CodeGroup tab, or None when the tab is absent."""
    match = re.search(
        rf"^    ```\w+ {re.escape(title)}\n(.*?)^    ```$",
        expanded,
        re.MULTILINE | re.DOTALL,
    )
    return textwrap.dedent(match.group(1)) if match else None


def _expand(sample: str, language: str) -> str:
    fence_lang = "python" if language == "python" else "typescript"
    expanded, _ = maybe_expand_deepagents_quickstart_codegroup(
        sample, language=language, fence_lang=fence_lang
    )
    assert expanded is not None
    return expanded


PY_GATEWAY_SAMPLE = """from deepagents import create_deep_agent

agent = create_deep_agent(
    model="anthropic:claude-sonnet-5",
    tools=tools,
)
"""

PY_GATEWAY_TAB = """import os

from deepagents import create_deep_agent
from langchain.chat_models import init_chat_model

gateway_model = init_chat_model(
    "openai:anthropic/claude-sonnet-5",
    base_url="https://ai-gateway.vercel.sh/v1",
    api_key=os.environ["AI_GATEWAY_API_KEY"],
)

agent = create_deep_agent(
    model=gateway_model,
    tools=tools,
)
"""

TS_GATEWAY_SAMPLE = """import { createDeepAgent } from "deepagents";

const agent = createDeepAgent({
  model: "anthropic:claude-sonnet-5",
  tools,
});
"""

TS_GATEWAY_TAB = """import { createDeepAgent } from "deepagents";
import { ChatOpenAI } from "@langchain/openai";

const gatewayModel = new ChatOpenAI({
  model: "anthropic/claude-sonnet-5",
  apiKey: process.env.AI_GATEWAY_API_KEY,
  configuration: {
    baseURL: "https://ai-gateway.vercel.sh/v1",
  },
});

const agent = createDeepAgent({
  model: gatewayModel,
  tools,
});
"""


def test_gateway_tab_passes_a_model_object_python() -> None:
    """The gateway has no `provider:model` string, so its tab builds the model."""
    assert _tab(_expand(PY_GATEWAY_SAMPLE, "python"), GATEWAY_TAB) == PY_GATEWAY_TAB


def test_gateway_tab_passes_a_model_object_typescript() -> None:
    """The TypeScript tab builds the same model with `ChatOpenAI`."""
    assert _tab(_expand(TS_GATEWAY_SAMPLE, "ts"), GATEWAY_TAB) == TS_GATEWAY_TAB


def test_gateway_tab_leaves_the_string_tabs_alone() -> None:
    """Adding the gateway tab changes no other provider's code."""
    expanded = _expand(PY_GATEWAY_SAMPLE, "python")
    assert _tab(expanded, "Anthropic") == PY_GATEWAY_SAMPLE
    assert _tab(expanded, "OpenRouter") == PY_GATEWAY_SAMPLE.replace(
        "anthropic:claude-sonnet-5", "openrouter:z-ai/glm-5.2"
    )


def test_gateway_tab_works_on_a_sample_without_imports() -> None:
    """A fragment with no imports gets them, and the model, at the top."""
    tab = _tab(_expand(PY_RAG_SAMPLE, "python"), GATEWAY_TAB)
    assert tab is not None
    assert tab.startswith(
        "import os\n"
        "\n"
        "from langchain.chat_models import init_chat_model\n"
        "\n"
        "gateway_model = init_chat_model(\n"
    )
    assert "agent = create_agent(model=gateway_model, tools=tools)\n" in tab


def test_gateway_tab_keeps_python_imports_sorted() -> None:
    """New imports join the standard library and third-party groups in order."""
    sample = (
        "import json\n"
        "from typing import Literal\n"
        "\n"
        "from deepagents import create_deep_agent\n"
        "from langgraph.checkpoint.memory import MemorySaver\n"
        "\n"
        'agent = create_deep_agent(model="anthropic:claude-sonnet-5")\n'
    )
    tab = _tab(_expand(sample, "python"), GATEWAY_TAB)
    assert tab is not None
    assert tab.startswith(
        "import json\n"
        "import os\n"
        "from typing import Literal\n"
        "\n"
        "from deepagents import create_deep_agent\n"
        "from langchain.chat_models import init_chat_model\n"
        "from langgraph.checkpoint.memory import MemorySaver\n"
        "\n"
        "gateway_model = init_chat_model(\n"
    )


def test_gateway_tab_joins_an_existing_import_group() -> None:
    """A new import goes next to its own group, not across the blank line."""
    sample = (
        "import asyncio\n"
        "\n"
        "from deepagents import create_deep_agent\n"
        "\n"
        'agent = create_deep_agent(model="anthropic:claude-sonnet-5")\n'
    )
    tab = _tab(_expand(sample, "python"), GATEWAY_TAB)
    assert tab is not None
    assert tab.startswith(
        "import asyncio\n"
        "import os\n"
        "\n"
        "from deepagents import create_deep_agent\n"
        "from langchain.chat_models import init_chat_model\n"
        "\n"
        "gateway_model = init_chat_model(\n"
    )


def test_gateway_tab_defines_the_model_after_a_multiline_import() -> None:
    """A parenthesized import is one statement; nothing lands inside it."""
    sample = (
        "from deepagents import (\n"
        "    SubAgent,\n"
        "    create_deep_agent,\n"
        ")\n"
        "\n"
        'agent = create_deep_agent(model="anthropic:claude-sonnet-5")\n'
    )
    tab = _tab(_expand(sample, "python"), GATEWAY_TAB)
    assert tab is not None
    assert tab.startswith(
        "import os\n"
        "\n"
        "from deepagents import (\n"
        "    SubAgent,\n"
        "    create_deep_agent,\n"
        ")\n"
        "from langchain.chat_models import init_chat_model\n"
        "\n"
        "gateway_model = init_chat_model(\n"
    )


def test_gateway_tab_defines_the_model_after_a_multiline_import_typescript() -> None:
    """A braced TypeScript import spanning lines is one statement."""
    sample = (
        "import {\n"
        "  createDeepAgent,\n"
        "  StateBackend,\n"
        '} from "deepagents";\n'
        "\n"
        'const agent = createDeepAgent({ model: "anthropic:claude-sonnet-5" });\n'
    )
    tab = _tab(_expand(sample, "ts"), GATEWAY_TAB)
    assert tab is not None
    assert tab.startswith(
        "import {\n"
        "  createDeepAgent,\n"
        "  StateBackend,\n"
        '} from "deepagents";\n'
        'import { ChatOpenAI } from "@langchain/openai";\n'
        "\n"
        "const gatewayModel = new ChatOpenAI({\n"
    )
    assert "createDeepAgent({ model: gatewayModel });\n" in tab


def test_gateway_tab_reads_past_a_comment_on_an_import_typescript() -> None:
    """A trailing comment on an import does not hide where the imports end."""
    sample = (
        'import { createAgent } from "langchain"; // [!code highlight]\n'
        "\n"
        'const agent = createAgent({ model: "anthropic:claude-sonnet-5" });\n'
    )
    tab = _tab(_expand(sample, "ts"), GATEWAY_TAB)
    assert tab is not None
    assert tab.startswith(
        'import { createAgent } from "langchain"; // [!code highlight]\n'
        'import { ChatOpenAI } from "@langchain/openai";\n'
        "\n"
        "const gatewayModel = new ChatOpenAI({\n"
    )
    assert tab.endswith("const agent = createAgent({ model: gatewayModel });\n")


def test_gateway_tab_keeps_a_future_import_first() -> None:
    """`from __future__` must stay the first statement in the file."""
    sample = (
        "from __future__ import annotations\n"
        "\n"
        "from deepagents import create_deep_agent\n"
        "\n"
        'agent = create_deep_agent(model="anthropic:claude-sonnet-5")\n'
    )
    tab = _tab(_expand(sample, "python"), GATEWAY_TAB)
    assert tab is not None
    assert tab.startswith(
        "from __future__ import annotations\n"
        "\n"
        "import os\n"
        "\n"
        "from deepagents import create_deep_agent\n"
        "from langchain.chat_models import init_chat_model\n"
    )


def test_gateway_tab_keeps_a_continued_import_whole() -> None:
    """A backslash-continued import is one statement."""
    sample = (
        "from deepagents import create_deep_agent, \\\n"
        "    SubAgent\n"
        "\n"
        'agent = create_deep_agent(model="anthropic:claude-sonnet-5")\n'
    )
    tab = _tab(_expand(sample, "python"), GATEWAY_TAB)
    assert tab is not None
    assert (
        "from deepagents import create_deep_agent, \\\n"
        "    SubAgent\n"
        "from langchain.chat_models import init_chat_model\n"
    ) in tab


def test_gateway_tab_puts_imports_after_a_leading_docstring() -> None:
    """A module docstring stays first, ahead of every import."""
    sample = (
        '"""Build a research agent."""\n'
        "\n"
        "from deepagents import create_deep_agent\n"
        "\n"
        'agent = create_deep_agent(model="anthropic:claude-sonnet-5")\n'
    )
    tab = _tab(_expand(sample, "python"), GATEWAY_TAB)
    assert tab is not None
    assert tab.startswith(
        '"""Build a research agent."""\n'
        "\n"
        "import os\n"
        "\n"
        "from deepagents import create_deep_agent\n"
        "from langchain.chat_models import init_chat_model\n"
        "\n"
        "gateway_model = init_chat_model(\n"
    )


def test_gateway_tab_imports_a_name_the_sample_only_has_under_an_alias() -> None:
    """An aliased import does not bind the plain name the gateway model calls."""
    sample = (
        "from langchain.chat_models import init_chat_model as icm\n"
        "\n"
        'agent = create_deep_agent(model="anthropic:claude-sonnet-5")\n'
    )
    tab = _tab(_expand(sample, "python"), GATEWAY_TAB)
    assert tab is not None
    assert "from langchain.chat_models import init_chat_model\n" in tab


def test_gateway_tab_needs_a_value_import_typescript() -> None:
    """A type-only import cannot construct the model, so the value import is added."""
    sample = (
        'import type { ChatOpenAI } from "@langchain/openai";\n'
        "\n"
        'const agent = createAgent({ model: "anthropic:claude-sonnet-5" });\n'
    )
    tab = _tab(_expand(sample, "ts"), GATEWAY_TAB)
    assert tab is not None
    assert 'import { ChatOpenAI } from "@langchain/openai";\n' in tab


def test_gateway_tab_recognizes_a_single_quoted_import_typescript() -> None:
    """The quote style of an existing import does not cause a second one."""
    sample = (
        "import { ChatOpenAI } from '@langchain/openai';\n"
        "\n"
        'const agent = createAgent({ model: "anthropic:claude-sonnet-5" });\n'
    )
    tab = _tab(_expand(sample, "ts"), GATEWAY_TAB)
    assert tab is not None
    assert tab.count("ChatOpenAI }") == 1


def test_gateway_tab_does_not_repeat_an_import_the_sample_has() -> None:
    """A sample that already imports what the gateway model needs keeps one copy."""
    sample = (
        "import os\n"
        "\n"
        "from deepagents import create_deep_agent\n"
        "from langchain.chat_models import init_chat_model\n"
        "\n"
        'agent = create_deep_agent(model="anthropic:claude-sonnet-5")\n'
    )
    tab = _tab(_expand(sample, "python"), GATEWAY_TAB)
    assert tab is not None
    assert tab.count("import os\n") == 1
    assert tab.count("from langchain.chat_models import init_chat_model\n") == 1


def test_gateway_tab_shares_one_model_between_two_uses() -> None:
    """Every swapped use points at the same model object."""
    sample = (
        "agent = create_deep_agent(\n"
        '    model="anthropic:claude-sonnet-5",\n'
        '    middleware=[RubricMiddleware(model="anthropic:claude-sonnet-5")],\n'
        ")\n"
    )
    tab = _tab(_expand(sample, "python"), GATEWAY_TAB)
    assert tab is not None
    assert tab.count("init_chat_model(\n") == 1
    assert tab.count("model=gateway_model") == 2


def test_gateway_tab_is_left_out_where_only_a_string_works() -> None:
    """`init_chat_model` rejects a model object, so that sample has no gateway tab."""
    sample = (
        'model = init_chat_model(model="google_genai:gemini-4-hydrogen")\n'
        "agent = create_deep_agent(model=model)\n"
    )
    expanded = _expand(sample, "python")
    assert _tab(expanded, GATEWAY_TAB) is None
    assert _tab(expanded, "Ollama") is not None


# Call sites checked to accept a model object as well as a string. The empty
# name is a plain assignment such as `model = "..."`.
MODEL_OBJECT_CALL_SITES = {
    "",
    "create_deep_agent",
    "create_agent",
    "RubricMiddleware",
    "createDeepAgent",
    "createAgent",
    "createSubAgentMiddleware",
    "DeepAgentsServer",
}
# Call sites that take a string only. The gateway tab is left out there.
STRING_ONLY_CALL_SITES = {"init_chat_model"}


def test_samples_put_model_strings_only_where_a_model_object_works() -> None:
    """A gateway tab is never executed in CI, so its call sites are pinned here.

    A sample that puts a model string in a new call gets a gateway tab passing a
    model object to that call. Check that the call accepts one, then add it to
    `MODEL_OBJECT_CALL_SITES`, or to the generator's string-only list.
    """
    known = MODEL_OBJECT_CALL_SITES | STRING_ONLY_CALL_SITES
    unknown = {
        f"{path.relative_to(CODE_SAMPLES).as_posix()}: {site}"
        for suffix, language in ((".py", "python"), (".ts", "ts"))
        for path in sorted(CODE_SAMPLES.rglob(f"*{suffix}"))
        if "node_modules" not in path.parts
        for site in model_call_sites(path.read_text(), language=language)
        if site not in known
    }
    assert unknown == set()


GATEWAY_MODEL_NAMES = {"python": "gateway_model", "ts": "gatewayModel"}


def _real_gateway_tabs() -> list[tuple[str, str, str, str | None]]:
    """Return `(snippet, language, gateway tab, Anthropic tab)` for each real sample."""
    tabs: list[tuple[str, str, str, str | None]] = []
    for suffix, language in ((".py", "python"), (".ts", "ts")):
        for path in sorted(CODE_SAMPLES.rglob(f"*{suffix}")):
            if "node_modules" in path.parts:
                continue
            for snippet, body in extract_snippets(path.read_text(), language=language):
                mdx = format_snippet_mdx(body, language=language, fence_lang=language)
                tab = _tab(mdx, GATEWAY_TAB)
                if tab is not None:
                    tabs.append((snippet, language, tab, _tab(mdx, "Anthropic")))
    return tabs


def test_real_gateway_tabs_define_the_model_before_using_it() -> None:
    """In every published sample, the model exists by the line that passes it."""
    tabs = _real_gateway_tabs()
    assert len(tabs) > 100
    used_first = []
    for snippet, language, tab, _ in tabs:
        name = GATEWAY_MODEL_NAMES[language]
        first = re.search(rf"\b{name}\b", tab)
        assert first is not None, snippet
        line = tab[tab.rfind("\n", 0, first.start()) + 1 : first.end() + 2]
        if not line.endswith(f"{name} ="):
            used_first.append(snippet)
    assert used_first == []


def test_real_python_gateway_tabs_compile() -> None:
    """A gateway tab is valid Python wherever the sample itself is."""
    broken = []
    for snippet, language, tab, anthropic in _real_gateway_tabs():
        if language != "python" or anthropic is None:
            continue
        try:
            compile(anthropic, snippet, "exec")
        except SyntaxError:
            continue
        try:
            compile(tab, snippet, "exec")
        except SyntaxError as error:
            broken.append(f"{snippet}: {error.msg}")
    assert broken == []
