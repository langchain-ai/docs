"""Example of using nostream tag to exclude LLM output from the stream."""

# :snippet-start: nostream-tag-py
from typing import Any, TypedDict

from langchain_anthropic import ChatAnthropic
from langgraph.graph import START, StateGraph

# KEEP MODEL
stream_model = ChatAnthropic(model_name="claude-haiku-4-5-20251001")
# KEEP MODEL
internal_model = ChatAnthropic(model_name="claude-haiku-4-5-20251001").with_config(
    {"tags": ["nostream"]}
)


class State(TypedDict):
    topic: str
    answer: str
    notes: str


def answer(state: State) -> dict[str, Any]:
    r = stream_model.invoke(
        [{"role": "user", "content": f"Reply briefly about {state['topic']}"}]
    )
    return {"answer": r.content}


def internal_notes(state: State) -> dict[str, Any]:
    # Tokens from this model are omitted from stream_mode="messages" because of nostream
    r = internal_model.invoke(
        [{"role": "user", "content": f"Private notes on {state['topic']}"}]
    )
    return {"notes": r.content}


graph = (
    StateGraph(State)
    .add_node("write_answer", answer)
    .add_node("internal_notes", internal_notes)
    .add_edge(START, "write_answer")
    .add_edge("write_answer", "internal_notes")
    .compile()
)

initial_state: State = {"topic": "AI", "answer": "", "notes": ""}
stream = graph.stream(initial_state, stream_mode="messages", version="v2")

# :remove-start:
streamed_nodes: list[str] = []
for chunk in stream:
    msg, metadata = chunk["data"]
    if msg.content:
        streamed_nodes.append(metadata["langgraph_node"])
assert "write_answer" in streamed_nodes, streamed_nodes
assert "internal_notes" not in streamed_nodes, (
    "No tokens from the nostream model should appear in the stream"
)

if __name__ == "__main__":
    print("\n✓ nostream tag example works as expected")
# :remove-end:
# :snippet-end:
