# :snippet-start: managed-agents-quickstart-model-py
# :codegroup-tab: agent.py
from managed_deepagents import define_deep_agent

agent = define_deep_agent(
    name="persistent-agent",
    # KEEP MODEL
    model="langsmith:moonshotai/kimi-k3",
)
# :snippet-end:

# :remove-start:
import json
import subprocess
import sys
import tempfile
from pathlib import Path

assert agent.config["name"] == "persistent-agent"
assert agent.config["model"] == "langsmith:moonshotai/kimi-k3"

mda_bin = Path(sys.executable).parent / "mda"
snippet_source = Path(__file__).read_text(encoding="utf-8")
snippet_lines: list[str] = []
in_snippet = False
for line in snippet_source.splitlines():
    stripped = line.strip()
    if stripped == "# :snippet-start: managed-agents-quickstart-model-py":
        in_snippet = True
        continue
    if stripped == "# :snippet-end:":
        break
    if in_snippet and not stripped.startswith(("# :codegroup-tab:", "# KEEP MODEL")):
        snippet_lines.append(line)
agent_code = "\n".join(snippet_lines) + "\n"


def _build_and_read_deps(code: str) -> tuple[dict, str]:
    with tempfile.TemporaryDirectory() as tmp:
        project_dir = Path(tmp) / "persistent-agent"
        project_dir.mkdir()
        (project_dir / "pyproject.toml").write_text(
            '[project]\nname = "persistent-agent"\nversion = "0.1.0"\n'
            'dependencies = ["managed-deepagents"]\n',
            encoding="utf-8",
        )
        (project_dir / "agent.py").write_text(code, encoding="utf-8")
        result = subprocess.run(  # noqa: S603
            [str(mda_bin), "build", str(project_dir)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, (
            f"mda build failed ({result.returncode}): {result.stderr}"
        )
        langgraph = json.loads(
            (project_dir / ".mda" / "build" / "langgraph.json").read_text(
                encoding="utf-8"
            )
        )
        pyproject = (project_dir / ".mda" / "build" / "pyproject.toml").read_text(
            encoding="utf-8"
        )
        return langgraph, pyproject


langgraph_cfg, built_pyproject = _build_and_read_deps(agent_code)
assert "persistent-agent" in langgraph_cfg["graphs"]
assert "langchain-openai" in built_pyproject

# Validate documented model-provider prefixes against mda CLI resolution.
for model_id, expected_dep in (
    ("langsmith:moonshotai/kimi-k3", "langchain-openai"),
    ("langsmith:anthropic/claude-sonnet-4-6", "langchain-openai"),
    ("anthropic:claude-sonnet-4-6", "langchain-anthropic"),
    ("openai:gpt-6.1-sol", "langchain-openai"),
    ("google_genai:gemini-4-hydrogen", "langchain-google-genai"),
    ("google:gemini-4-hydrogen", "langchain-google-"),
):
    _, deps = _build_and_read_deps(
        "from managed_deepagents import define_deep_agent\n"
        f'agent = define_deep_agent(name="persistent-agent", model="{model_id}")\n'
    )
    assert expected_dep in deps, (
        f"mda build did not resolve {expected_dep!r} for {model_id!r}"
    )

# Confirm an invalid prefix resolves to no Google integration package.
_, invalid_deps = _build_and_read_deps(
    "from managed_deepagents import define_deep_agent\n"
    "agent = define_deep_agent(\n"
    '    name="persistent-agent",\n'
    '    model="google-gemini:gemini-4-hydrogen",\n'
    ")\n"
)
assert "langchain-google-" not in invalid_deps
print("✓ managed-agents-quickstart-model validated")
# :remove-end:
