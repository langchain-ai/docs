# :snippet-start: managed-agents-quickstart-mcp-py
# :codegroup-tab: tools/mcp.py
from managed_deepagents import define_mcp

mcp = define_mcp(
    servers={
        "tool_gateway": {
            "transport": "http",
            "url": "https://api.smith.langchain.com/v1/managed-tools/kits/me/mcp?mode=search",
            "auth": "langsmith",
        },
    },
    throw_on_load_error=False,
)
# :snippet-end:

# :remove-start:
import subprocess
import sys
import tempfile
from pathlib import Path

assert "tool_gateway" in mcp.config["servers"]
assert mcp.config["servers"]["tool_gateway"]["auth"] == "langsmith"
assert mcp.config["throw_on_load_error"] is False

mda_bin = Path(sys.executable).parent / "mda"
snippet_source = Path(__file__).read_text(encoding="utf-8")
snippet_lines: list[str] = []
in_snippet = False
for line in snippet_source.splitlines():
    stripped = line.strip()
    if stripped == "# :snippet-start: managed-agents-quickstart-mcp-py":
        in_snippet = True
        continue
    if stripped == "# :snippet-end:":
        break
    if in_snippet and not stripped.startswith("# :codegroup-tab:"):
        snippet_lines.append(line)
mcp_code = "\n".join(snippet_lines) + "\n"

with tempfile.TemporaryDirectory() as tmp:
    project_dir = Path(tmp) / "persistent-agent"
    (project_dir / "tools").mkdir(parents=True)
    (project_dir / "pyproject.toml").write_text(
        '[project]\nname = "persistent-agent"\nversion = "0.1.0"\n'
        'dependencies = ["managed-deepagents"]\n',
        encoding="utf-8",
    )
    (project_dir / "agent.py").write_text(
        "from managed_deepagents import define_deep_agent\n"
        "agent = define_deep_agent(\n"
        '    name="persistent-agent",\n'
        '    model="langsmith:moonshotai/kimi-k3",\n'
        ")\n",
        encoding="utf-8",
    )
    (project_dir / "tools" / "mcp.py").write_text(mcp_code, encoding="utf-8")
    result = subprocess.run(  # noqa: S603
        [str(mda_bin), "build", str(project_dir)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, (
        f"mda build failed ({result.returncode}): {result.stderr}"
    )
    assert (project_dir / ".mda" / "build" / "_mda_connectors.py").exists()

print("✓ managed-agents-quickstart-mcp validated")
# :remove-end:
