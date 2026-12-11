# :snippet-start: mcp-call-from-graph-node-py
import asyncio
from typing import NotRequired, TypedDict

from langchain.mcp import MCPAdapter
from langgraph.graph import END, START, StateGraph


class SearchState(TypedDict):
    query: str
    results: NotRequired[list[str]]


async def search_docs(state: SearchState):
    async with MCPAdapter("https://docs.langchain.com/mcp") as adapter:
        tools = {tool.name: tool for tool in await adapter.list_tools()}
        search = tools["search_docs_by_lang_chain"]
        blocks = await search.ainvoke({"query": state["query"]})
    return {"results": [block["text"] for block in blocks if block["type"] == "text"]}


graph = (
    StateGraph(SearchState)
    .add_node("search_docs", search_docs)
    .add_edge(START, "search_docs")
    .add_edge("search_docs", END)
    .compile()
)


async def main():
    result = await graph.ainvoke({"query": "LangGraph checkpoint persistence"})
    print(result["results"])


if __name__ == "__main__":
    asyncio.run(main())
# :snippet-end:

# :remove-start:
_result = asyncio.run(graph.ainvoke({"query": "LangGraph checkpoint persistence"}))
assert isinstance(_result["results"], list)
assert _result["results"]
assert all(isinstance(item, str) and item for item in _result["results"])
print("✓ mcp-call-from-graph-node: MCP tool invoked from a graph node")
# :remove-end:
