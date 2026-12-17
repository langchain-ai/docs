# :snippet-start: skills-sandbox-py
import asyncio
from pathlib import Path
from typing import Any

from deepagents import create_deep_agent
from deepagents.backends import CompositeBackend, StoreBackend
from deepagents.backends.langsmith import LangSmithSandbox
from deepagents.backends.utils import create_file_data
from langchain.agents.middleware import AgentMiddleware, AgentState

# :remove-start:
from langchain.messages import HumanMessage

# :remove-end:
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore
from langsmith.sandbox import Sandboxes

# Identical skill bundles for every user: one shared store namespace.
SKILLS_SHARED_NAMESPACE = ("skills", "builtin")


class SkillSandboxSyncMiddleware(AgentMiddleware[AgentState, Any, Any]):
    """Copy shared skill files from the store into the sandbox before each agent run."""

    def __init__(self, sandbox: LangSmithSandbox) -> None:
        super().__init__()
        # Call the sandbox directly. CompositeBackend routes /skills/ to
        # StoreBackend, so aupload_files on the composite would write back to
        # the store instead of seeding the container for script execution.
        self.sandbox = sandbox

    async def abefore_agent(self, state: AgentState, runtime: Runtime[Any]) -> None:
        store = runtime.store

        files: list[tuple[str, bytes]] = []
        for item in await store.asearch(SKILLS_SHARED_NAMESPACE):
            key = str(item.key)
            if ".." in key or any(c in key for c in ("*", "?")):
                msg = f"Invalid key: {key}"
                raise ValueError(msg)
            normalized = key if key.startswith("/") else f"/{key}"
            files.append((f"/skills{normalized}", item.value["content"].encode()))

        if files:
            await self.sandbox.aupload_files(files)


async def seed_skill_store(store: InMemoryStore) -> None:
    """Load canonical skill files from disk into the shared store namespace (run once at deploy).
    You can retrieve skills from any source (local filesystem, remote URL, etc.).
    """
    skills_dir = Path(__file__).resolve().parent / "skills"
    for file_path in sorted(p for p in skills_dir.rglob("*") if p.is_file()):
        # :remove-start:
        # Skip Finder metadata and other non-skill junk (e.g. .DS_Store).
        if any(part.startswith(".") for part in file_path.relative_to(skills_dir).parts):
            continue
        # :remove-end:
        rel = file_path.relative_to(skills_dir).as_posix()
        key = f"/{rel}"
        await store.aput(
            SKILLS_SHARED_NAMESPACE,
            key,
            create_file_data(file_path.read_text(encoding="utf-8")),
        )


async def main() -> None:
    store = InMemoryStore()
    await seed_skill_store(store)

    sandboxes = Sandboxes()
    ls_sandbox = sandboxes.create_sandbox()
    sandbox_backend = LangSmithSandbox(sandbox=ls_sandbox)

    backend = CompositeBackend(
        default=sandbox_backend,
        routes={
            "/skills/": StoreBackend(
                store=store,
                namespace=lambda _rt: SKILLS_SHARED_NAMESPACE,
            ),
        },
    )

    try:
        agent = create_deep_agent(
            model="anthropic:claude-sonnet-4-6",
            backend=backend,
            skills=["/skills/"],
            store=store,
            middleware=[SkillSandboxSyncMiddleware(sandbox_backend)],
        )

        # :remove-start:
        result = await agent.ainvoke(
            {
                "messages": [
                    HumanMessage(
                        content=(
                            "Use the write-timestamp skill to write the current date and time "
                            "to a file, then tell me what you wrote."
                        ),
                    ),
                ],
            },
            config={"configurable": {"thread_id": "skills-sandbox-demo"}},
        )

        messages = result.get("messages", [])
        if messages:
            print(getattr(messages[-1], "content", ""))
        # :remove-end:
    finally:
        sandboxes.delete_sandbox(ls_sandbox.name)


if __name__ == "__main__":
    asyncio.run(main())
# :snippet-end:
