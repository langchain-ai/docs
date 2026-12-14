# :remove-start:
import os

if not os.environ.get("OPENAI_API_KEY"):
    print("OPENAI_API_KEY not set; skipping trace-with-langgraph-langchain")
    raise SystemExit(0)
# :remove-end:

# :snippet-start: trace-with-langgraph-langchain-py
from typing import Literal

from langchain.messages import HumanMessage
from langchain.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.graph import MessagesState, StateGraph
from langgraph.prebuilt import ToolNode


@tool
def search(query: str):
    """Call to surf the web."""
    if "sf" in query.lower() or "san francisco" in query.lower():
        return "It's 60 degrees and foggy."
    return "It's 90 degrees and sunny."


tools = [search]
tool_node = ToolNode(tools)

# KEEP MODEL
model = ChatOpenAI(model="gpt-6-luna").bind_tools(tools)


def should_continue(state: MessagesState) -> Literal["tools", "__end__"]:
    messages = state["messages"]
    last_message = messages[-1]
    if last_message.tool_calls:
        return "tools"
    return "__end__"


def call_model(state: MessagesState):
    messages = state["messages"]
    # Invoking `model` will automatically infer the correct tracing context
    response = model.invoke(messages)
    return {"messages": [response]}


workflow = StateGraph(MessagesState)
workflow.add_node("agent", call_model)
workflow.add_node("tools", tool_node)
workflow.add_edge("__start__", "agent")
workflow.add_conditional_edges(
    "agent",
    should_continue,
)
workflow.add_edge("tools", "agent")

app = workflow.compile()

final_state = app.invoke(
    {"messages": [HumanMessage(content="what is the weather in sf")]},
    config={"configurable": {"thread_id": 42}},
)

print(final_state["messages"][-1].content)
# :snippet-end:

# :remove-start:
assert len(final_state["messages"]) > 1, "expected a multi-message trace"
assert final_state["messages"][-1].content, "expected a non-empty final answer"
print("✓ trace-with-langgraph-langchain validated")
# :remove-end:
