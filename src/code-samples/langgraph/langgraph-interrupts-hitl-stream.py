# :remove-start:
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class StreamState(TypedDict):
    step: int
    done: bool


def first_interrupt(state: StreamState):
    interrupt("first question")
    return {"step": 1}


def second_interrupt(state: StreamState):
    interrupt("second question")
    return {"done": True}


graph = (
    StateGraph(StreamState)
    .add_node("first", first_interrupt)
    .add_node("second", second_interrupt)
    .add_edge(START, "first")
    .add_edge("first", "second")
    .add_edge("second", END)
    .compile(checkpointer=InMemorySaver())
)

config = {"configurable": {"thread_id": "stream-1"}}
initial_input: dict = {}


def display_streaming_content(content: str) -> None:
    pass


questions: list[object] = []


def get_user_input(interrupt_info: object) -> str:
    questions.append(interrupt_info)
    return "ok"
# :remove-end:

# :snippet-start: langgraph-interrupts-hitl-stream-py
from langchain.messages import AIMessage
from langgraph.types import Command

stream_input: dict | Command = initial_input

while True:
    interrupts = ()
    for chunk in graph.stream(
        stream_input,
        config=config,
        stream_mode=["messages", "values"],
        subgraphs=True,
        version="v2",
    ):
        if chunk["type"] == "messages":
            message, _ = chunk["data"]
            if isinstance(message, AIMessage) and message.text:
                display_streaming_content(message.text)
        elif chunk["type"] == "values" and chunk["interrupts"]:
            interrupts = chunk["interrupts"]

    if not interrupts:
        break

    user_response = get_user_input(interrupts[0].value)
    stream_input = Command(resume=user_response)
# :snippet-end:

# :remove-start:
if __name__ == "__main__":
    assert questions == ["first question", "second question"], questions
    assert graph.get_state(config).values["done"]
    print("✓ langgraph-interrupts-hitl-stream")
# :remove-end:
