# :remove-start:
import os

if not os.environ.get("OPENAI_API_KEY"):
    print("OPENAI_API_KEY not set; skipping trace-with-langgraph-custom")
    raise SystemExit(0)
# :remove-end:

# :snippet-start: trace-with-langgraph-custom-py
import json
import operator
from typing import Annotated, Literal, TypedDict

import openai
from langgraph.graph import StateGraph
from langsmith.wrappers import wrap_openai

from langsmith import traceable


class State(TypedDict):
    messages: Annotated[list, operator.add]


tool_schema = {
    "type": "function",
    "function": {
        "name": "search",
        "description": "Call to surf the web.",
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
}


# Decorating the tool function will automatically trace it with the correct context
@traceable(run_type="tool", name="Search Tool")
def search(query: str):
    """Call to surf the web."""
    if "sf" in query.lower() or "san francisco" in query.lower():
        return "It's 60 degrees and foggy."
    return "It's 90 degrees and sunny."


tools = [search]


def call_tools(state):
    function_name_to_function = {"search": search}
    messages = state["messages"]
    tool_call = messages[-1]["tool_calls"][0]
    function_name = tool_call["function"]["name"]
    function_arguments = tool_call["function"]["arguments"]
    arguments = json.loads(function_arguments)
    function_response = function_name_to_function[function_name](**arguments)
    tool_message = {
        "tool_call_id": tool_call["id"],
        "role": "tool",
        "name": function_name,
        "content": function_response,
    }
    return {"messages": [tool_message]}


wrapped_client = wrap_openai(openai.Client())


def should_continue(state: State) -> Literal["tools", "__end__"]:
    messages = state["messages"]
    last_message = messages[-1]
    if last_message["tool_calls"]:
        return "tools"
    return "__end__"


def call_model(state: State):
    messages = state["messages"]
    # Calling the wrapped client will automatically infer the correct tracing context
    response = wrapped_client.chat.completions.create(
        # KEEP MODEL
        # GPT-6 models reject function tools on chat completions unless reasoning is disabled.
        messages=messages,
        model="gpt-6-luna",
        tools=[tool_schema],
        reasoning_effort="none",
    )
    raw_tool_calls = response.choices[0].message.tool_calls
    tool_calls = (
        [tool_call.to_dict() for tool_call in raw_tool_calls] if raw_tool_calls else []
    )
    response_message = {
        "role": "assistant",
        "content": response.choices[0].message.content,
        "tool_calls": tool_calls,
    }
    return {"messages": [response_message]}


workflow = StateGraph(State)
workflow.add_node("agent", call_model)
workflow.add_node("tools", call_tools)
workflow.add_edge("__start__", "agent")
workflow.add_conditional_edges(
    "agent",
    should_continue,
)
workflow.add_edge("tools", "agent")

app = workflow.compile()

final_state = app.invoke(
    {"messages": [{"role": "user", "content": "what is the weather in sf"}]}
)

final_state["messages"][-1]["content"]
# :snippet-end:

# :remove-start:
assert len(final_state["messages"]) > 1, "expected a multi-message trace"
assert final_state["messages"][-1]["content"], "expected a non-empty final answer"
print("✓ trace-with-langgraph-custom validated")
# :remove-end:
