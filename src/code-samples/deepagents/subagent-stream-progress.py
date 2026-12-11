"""Subagents: stream coordinator and delegated subagent progress."""

# :snippet-start: subagent-stream-progress-py
from deepagents import (
    create_deep_agent
)
from langchain.messages import AIMessage

agent = create_deep_agent(
    model="openai:gpt-6.1-sol",
    system_prompt=(
        "You are a project coordinator with no research knowledge. "
        "For every user request, you must call the task() tool with "
        "subagent_type set to research-agent. Never answer research "
        "questions yourself."
    ),
    subagents=[
        {
            "name": "research-agent",
            "description": (
                "Delegate research to this subagent. Give one topic at a time."
            ),
            "system_prompt": (
                "You are a great researcher. Return a brief summary."
            ),
        },
    ],
    name="main-agent",
)

if __name__ == "__main__":
    # :remove-start:
    agent_names = set()
    # :remove-end:
    current_agent = None
    for chunk in agent.stream(
        {
            "messages": [
                {
                    "role": "user",
                    "content": "Research one recent advance in quantum computing.",
                }
            ]
        },
        stream_mode="messages",
        subgraphs=True,
        version="v2",
    ):
        token, metadata = chunk["data"]
        if not isinstance(token, AIMessage) or not token.text:
            continue
        agent_name = metadata.get("lc_agent_name")
        if agent_name != current_agent:
            current_agent = agent_name
            print(f"\n[{agent_name}] ", end="")
        print(token.text, end="", flush=True)
        # :remove-start:
        agent_names.add(agent_name)
        # :remove-end:
# :snippet-end:

# :remove-start:
    assert {"main-agent", "research-agent"} <= agent_names, (
        "expected tokens from the coordinator and the research-agent subagent, "
        f"got {agent_names}"
    )
    print("\n✓ subagent stream progress sample completed")
# :remove-end:
