"""Build a data analysis agent from scratch using create_agent and Deep Agents middleware."""

# :snippet-start: deep-agent-from-scratch-minimal-py
from langchain.agents import create_agent

agent = create_agent(model="google_genai:gemini-4-hydrogen", tools=[])
# :snippet-end:

# :snippet-start: deep-agent-from-scratch-sandbox-py
from langchain.agents import create_agent
from deepagents.backends.langsmith import LangSmithSandbox
from deepagents.middleware import FilesystemMiddleware
from langsmith.sandbox import SandboxClient

client = SandboxClient()
# :remove-start:
import atexit
import time
from langchain_core.utils.uuid import uuid7
from langsmith.sandbox._exceptions import SandboxAuthenticationError

# Per-run name so Python/TS CI jobs do not collide on "langchain-docs".
SANDBOX_NAME = f"langchain-docs-{uuid7().hex[:8]}"

# Multi-workspace service keys need an explicit tenant header. SandboxClient
# does not read LANGSMITH_WORKSPACE_ID on its own. Kept in :remove-start so
# published snippets omit it. Hardcoded to the workspace that owns the
# docs-test-ci sandbox snapshot used below.
_workspace_id = "b04e3bfa-9f9f-44fb-b9d4-ece483bcfbcf"
client = SandboxClient(
    headers={
        "X-Tenant-Id": _workspace_id,
        "x-tenant-id": _workspace_id,
    }
)

_workspace_create_sandbox = client.create_sandbox


def _named_sandboxes() -> list[object]:
    try:
        return [
            sb
            for sb in client.list_sandboxes()
            if getattr(sb, "name", None) == SANDBOX_NAME
        ]
    except SandboxAuthenticationError:
        return []


def _delete_named_sandboxes() -> None:
    for existing in _named_sandboxes():
        for identifier in (
            getattr(existing, "id", None),
            getattr(existing, "sandbox_id", None),
            getattr(existing, "name", None),
            SANDBOX_NAME,
        ):
            if not identifier:
                continue
            try:
                client.delete_sandbox(identifier)
                break
            except Exception:
                continue
    # Name stays reserved while status is "deleting"; wait for it to clear.
    try:
        client.delete_sandbox(SANDBOX_NAME)
    except Exception:
        pass


def _wait_for_name_free(*, timeout_s: float = 90.0, poll_s: float = 2.0) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if not _named_sandboxes():
            return
        _delete_named_sandboxes()
        time.sleep(poll_s)
    remaining = _named_sandboxes()
    statuses = [getattr(sb, "status", None) for sb in remaining]
    raise RuntimeError(
        f"Sandbox name {SANDBOX_NAME!r} still reserved after {timeout_s}s "
        f"(statuses={statuses})"
    )


def _create_sandbox(*args, **kwargs):  # noqa: ANN002, ANN003
    if kwargs.get("name") == "langchain-docs":
        kwargs = {**kwargs, "name": SANDBOX_NAME}
    try:
        return _workspace_create_sandbox(*args, **kwargs)
    except SandboxAuthenticationError:
        # CI's LangSmith key cannot access the docs-test-ci workspace. Fall
        # back to the key's default workspace without a custom snapshot.
        print(
            "[deep-agent-from-scratch] Workspace sandbox create returned 403; "
            "falling back to default sandbox (no snapshot).",
            flush=True,
        )
        fallback = SandboxClient()
        fallback_kwargs = {k: v for k, v in kwargs.items() if k != "snapshot_name"}
        return fallback.create_sandbox(*args, **fallback_kwargs)


client.create_sandbox = _create_sandbox  # type: ignore[method-assign]

_delete_named_sandboxes()
_wait_for_name_free()
atexit.register(_delete_named_sandboxes)
# :remove-end:
sandbox = client.create_sandbox(name="langchain-docs", snapshot_name="docs-test-ci")
backend = LangSmithSandbox(sandbox=sandbox)

agent = create_agent(
    model="google_genai:gemini-4-hydrogen",
    tools=[],
    middleware=[FilesystemMiddleware(backend=backend)],
)

# :snippet-end:

# :snippet-start: deep-agent-from-scratch-upload-py
import csv
import io

from langchain.messages import AIMessage

rows = [
    ["Date", "Product", "Units", "Revenue"],
    ["2025-08-01", "Widget A", 10, 250],
    ["2025-08-02", "Widget B", 5, 125],
    ["2025-08-03", "Widget A", 7, 175],
    ["2025-08-04", "Widget C", 3, 90],
]
buf = io.StringIO()
csv.writer(buf).writerows(rows)
backend.upload_files([("/sales.csv", buf.getvalue().encode())])

for chunk in agent.stream(
    {
        "messages": [
            {
                "role": "user",
                "content": (
                    "Read /sales.csv and summarize total revenue by product in one "
                    "sentence. Do not run shell commands."
                ),
            }
        ]
    },
    config={"recursion_limit": 8},
    stream_mode="messages",
    version="v2",
):
    token, metadata = chunk["data"]
    if isinstance(token, AIMessage) and token.text:
        print(token.text, end="", flush=True)
# :snippet-end:

# :snippet-start: deep-agent-from-scratch-summarization-py
from deepagents.middleware import FilesystemMiddleware, SummarizationMiddleware

model = "google_genai:gemini-4-hydrogen"

agent = create_agent(
    model=model,
    tools=[],
    middleware=[
        FilesystemMiddleware(backend=backend),
        SummarizationMiddleware(model=model, backend=backend),
    ],
)
# :snippet-end:

# :snippet-start: deep-agent-from-scratch-skills-upload-py
from pathlib import Path

skills_dir = (Path(__file__).resolve().parent / "skills").resolve()
# :remove-start:
skills_dir = Path("src/code-samples/langchain/skills").resolve()
# :remove-end:
skill_files: list[tuple[str, bytes]] = []
for path in sorted(skills_dir.rglob("*")):
    if not path.is_file():
        continue
    rel = path.resolve().relative_to(skills_dir)
    skill_files.append((f"/skills/{rel.as_posix()}", path.read_bytes()))
backend.upload_files(skill_files)
# :snippet-end:

# :snippet-start: deep-agent-from-scratch-skills-py
from deepagents.middleware import FilesystemMiddleware, SkillsMiddleware, SummarizationMiddleware

model = "google_genai:gemini-4-hydrogen"

agent = create_agent(
    model=model,
    tools=[],
    middleware=[
        FilesystemMiddleware(backend=backend),
        SummarizationMiddleware(model=model, backend=backend),
        SkillsMiddleware(backend=backend, sources=["/skills/"]),
    ],
)
# :snippet-end:

# :snippet-start: deep-agent-from-scratch-subagent-py
from deepagents import SubAgent
from deepagents.middleware import (
    FilesystemMiddleware,
    SkillsMiddleware,
    SubAgentMiddleware,
    SummarizationMiddleware,
)
from langchain.agents.middleware import TodoListMiddleware

model = "google_genai:gemini-4-hydrogen"

visualizer: SubAgent = {
    "name": "visualizer",
    "description": "Generates charts and visualizations from data files in the sandbox.",
    "system_prompt": "You are a data visualization specialist. Write Python scripts using matplotlib and seaborn. Save all figures as PNG files.",
    "tools": [],
    "model": model,
}

agent = create_agent(
    model=model,
    tools=[],
    middleware=[
        FilesystemMiddleware(backend=backend),
        SummarizationMiddleware(model=model, backend=backend),
        SkillsMiddleware(backend=backend, sources=["/skills/"]),
        TodoListMiddleware(),
        SubAgentMiddleware(backend=backend, subagents=[visualizer]),
    ],
)
# :snippet-end:

# :remove-start:
try:
    assert backend.read("/sales.csv").error is None
    assert backend.read("/skills/pandas-patterns/SKILL.md").error is None
    assert agent is not None
    print("✓ deep-agent-from-scratch sample completed")
finally:
    _delete_named_sandboxes()
# :remove-end:
