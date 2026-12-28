# :snippet-start: managed-agents-quickstart-agent-py
# :codegroup-tab: agent.py
from managed_deepagents import define_deep_agent, schedule_tools

agent = define_deep_agent(
    name="persistent-agent",
    # KEEP MODEL
    model="langsmith:moonshotai/kimi-k3",  # keep the model you chose
    tools=[*schedule_tools()],
)
# :snippet-end:

# :remove-start:
import json
import subprocess
import sys
import tempfile
from pathlib import Path

tool_names = [t.name for t in agent.config["tools"]]
assert set(tool_names) == {
    "create_schedule",
    "list_schedules",
    "update_schedule",
    "delete_schedule",
}

mda_bin = Path(sys.executable).parent / "mda"
snippet_source = Path(__file__).read_text(encoding="utf-8")
snippet_lines: list[str] = []
in_snippet = False
for line in snippet_source.splitlines():
    stripped = line.strip()
    if stripped == "# :snippet-start: managed-agents-quickstart-agent-py":
        in_snippet = True
        continue
    if stripped == "# :snippet-end:":
        break
    if in_snippet and not stripped.startswith(("# :codegroup-tab:", "# KEEP MODEL")):
        snippet_lines.append(line)
agent_code = "\n".join(snippet_lines) + "\n"

with tempfile.TemporaryDirectory() as tmp:
    project_dir = Path(tmp) / "persistent-agent"
    project_dir.mkdir()
    (project_dir / "pyproject.toml").write_text(
        '[project]\nname = "persistent-agent"\nversion = "0.1.0"\n'
        'dependencies = ["managed-deepagents"]\n',
        encoding="utf-8",
    )
    (project_dir / "agent.py").write_text(agent_code, encoding="utf-8")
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
        (project_dir / ".mda" / "build" / "langgraph.json").read_text(encoding="utf-8")
    )
    assert "persistent-agent" in langgraph["graphs"]

print("✓ managed-agents-quickstart-agent validated")
# :remove-end:
