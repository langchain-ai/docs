# :snippet-start: deepagents-sandbox-lifecycle-factory-assistant-py
from deepagents import create_deep_agent
from deepagents.backends.langsmith import LangSmithSandbox
from langchain_core.runnables import RunnableConfig
from langsmith.sandbox import Sandboxes

sandboxes = Sandboxes()


async def agent(config: RunnableConfig):
    assistant_id = config["configurable"]["assistant_id"]  # [!code highlight]
    sandbox_name = f"assistant-{assistant_id}"
    existing = [
        sb
        for sb in sandboxes.list_sandboxes()
        if getattr(sb, "name", None) == sandbox_name
    ]
    if existing:
        ls_sandbox = existing[0]
    else:
        ls_sandbox = sandboxes.create_sandbox(name=sandbox_name)
    return create_deep_agent(
        model="google_genai:gemini-4-hydrogen",
        backend=LangSmithSandbox(sandbox=ls_sandbox),
    )


# :snippet-end:

# :remove-start:
if __name__ == "__main__":
    assert callable(agent)
    print("✓ deepagents-sandbox-lifecycle-factory-assistant-py validated")
# :remove-end:
