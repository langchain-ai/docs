from langchain.agents import create_agent
from langchain.tools import tool
# :snippet-start: agents-streaming-progress-py
from langchain.messages import AIMessage, HumanMessage

# :remove-start:
@tool
def search(query: str) -> str:
    """Search for information."""
    return f"Results for: {query}"


agent = create_agent(
    model="openai:gpt-5.4",
    tools=[search],
)
# :remove-end:

for chunk in agent.stream(
    {"messages": [{"role": "user", "content": "Search for AI news and summarize the findings"}]},
    stream_mode="values",
    version="v2",
):
    # Each chunk contains the full state at that point
    latest_message = chunk["data"]["messages"][-1]
    if latest_message.content:
        if isinstance(latest_message, HumanMessage):
            print(f"User: {latest_message.content}")
        elif isinstance(latest_message, AIMessage):
            print(f"Agent: {latest_message.content}")
    elif latest_message.tool_calls:
        print(f"Calling tools: {[tc['name'] for tc in latest_message.tool_calls]}")
# :snippet-end:

# :remove-start:
if __name__ == "__main__":
    chunks = list(
        agent.stream(
            {"messages": [{"role": "user", "content": "Search for AI news and summarize the findings"}]},
            stream_mode="values",
            version="v2",
        )
    )
    assert chunks and all(chunk["type"] == "values" for chunk in chunks), chunks
    assert isinstance(chunks[-1]["data"]["messages"][-1], AIMessage), chunks[-1]
    print("✓ agents streaming progress emits a state snapshot per step")
# :remove-end:
