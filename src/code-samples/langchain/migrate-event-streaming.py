"""Move from event streaming to stream() with stream modes."""

# :remove-start:
from deepagents import create_deep_agent
from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain.tools import ToolRuntime, tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.types import interrupt

model = init_chat_model("openai:gpt-6.1-sol")


@tool
def get_weather(city: str, runtime: ToolRuntime) -> str:
    """Get the weather for a city."""
    runtime.emit_output_delta(f"Looking up {city}...")
    return f"It is always sunny in {city}."


agent = create_agent(model=model, tools=[get_weather])
inputs = {"messages": [{"role": "user", "content": "What is the weather in San Francisco?"}]}
# :remove-end:

# :snippet-start: migrate-event-streaming-values-py
final_state = None
for part in agent.stream(inputs, stream_mode="values", version="v2"):
    final_state = part["data"]
    print(final_state["messages"][-1].text)
# :snippet-end:

# :remove-start:
assert final_state is not None
assert final_state["messages"][-1].type == "ai", final_state
# :remove-end:

# :snippet-start: migrate-event-streaming-messages-py
from langchain.messages import AIMessageChunk

for part in agent.stream(inputs, stream_mode="messages", version="v2"):
    token, metadata = part["data"]
    if isinstance(token, AIMessageChunk):
        print(token.text, end="", flush=True)
# :snippet-end:

# :remove-start:
messages = [{"role": "user", "content": "Write a haiku about the sea."}]
# :remove-end:

# :snippet-start: migrate-event-streaming-chat-model-py
full = None
for chunk in model.stream(messages):
    print(chunk.text, end="", flush=True)
    full = chunk if full is None else full + chunk
# :snippet-end:

# :remove-start:
assert full is not None and full.text, full
# :remove-end:

# :snippet-start: migrate-event-streaming-tools-py
from langchain.messages import AIMessageChunk

for part in agent.stream(inputs, stream_mode=["messages", "tools"], version="v2"):
    if part["type"] == "messages":
        token, metadata = part["data"]
        if isinstance(token, AIMessageChunk):
            print(token.text, end="", flush=True)
    elif part["type"] == "tools":
        event = part["data"]
        if event["event"] == "tool-started":
            print(f"\n{event['tool_name']}({event.get('input')})")
        elif event["event"] == "tool-output-delta":
            print(f"partial output: {event['delta']}")
        elif event["event"] == "tool-finished":
            print(f"output: {event['output']}")
        elif event["event"] == "tool-error":
            print(f"error: {event['message']}")
# :snippet-end:


# :remove-start:
def approve(state: MessagesState) -> dict:
    decision = interrupt({"question": "Send the reply?"})
    return {"messages": [{"role": "ai", "content": f"Decision: {decision}"}]}


graph = StateGraph(MessagesState).add_node(approve).add_edge(START, "approve").compile(checkpointer=InMemorySaver())
# :remove-end:

# :snippet-start: migrate-event-streaming-interrupts-py
from langgraph.types import Command

config = {"configurable": {"thread_id": "1"}}

result = graph.invoke(inputs, config, version="v2")
if result.interrupts:
    for pending in result.interrupts:
        print(pending.id, pending.value)
    result = graph.invoke(
        Command(resume={"decisions": [{"type": "approve"}]}),
        config,
        version="v2",
    )

final_state = result.value
# :snippet-end:

# :remove-start:
assert not result.interrupts, result.interrupts
assert final_state["messages"][-1].text.startswith("Decision:"), final_state

agent = create_deep_agent(
    model=model,
    system_prompt=(
        "Delegate every request to the poet subagent with the task tool, "
        "then reply with the poet's haiku."
    ),
    subagents=[
        {
            "name": "poet",
            "description": "Writes haiku.",
            "system_prompt": "Write one haiku about the topic you are given.",
        }
    ],
)
# :remove-end:

# :snippet-start: migrate-event-streaming-subagents-py
from langchain.messages import AIMessageChunk

for part in agent.stream(
    {"messages": [{"role": "user", "content": "Write me a haiku about the sea"}]},
    stream_mode=["messages", "tools"],
    subgraphs=True,
    version="v2",
):
    if part["type"] == "tools":
        event = part["data"]
        if event["event"] == "tool-started" and event["tool_name"] == "task":
            task = event["input"]
            print(f"\nStarted {task['subagent_type']}: {task['description']}")
    elif any(segment.startswith("tools:") for segment in part["ns"]):
        token, metadata = part["data"]
        if isinstance(token, AIMessageChunk):
            print(token.text, end="", flush=True)
# :snippet-end:

# :remove-start:
inputs = {"messages": [{"role": "user", "content": "Search for news about LangGraph."}]}
# :remove-end:

# :snippet-start: migrate-event-streaming-custom-py
from langchain.agents import create_agent
from langchain.tools import tool
from langgraph.config import get_stream_writer


@tool
def search(query: str) -> str:
    """Search for information."""
    writer = get_stream_writer()
    writer({"tool": "search", "status": "searching", "query": query})
    return f"Results for {query}"


agent = create_agent(model=model, tools=[search])

for part in agent.stream(inputs, stream_mode="custom", version="v2"):
    print(part["data"])
# :snippet-end:

# :remove-start:
if __name__ == "__main__":
    print("\n✓ migrate-event-streaming samples ran")
# :remove-end:
