# :snippet-start: langgraph-mcp-docs-search-py
import asyncio
from typing import NotRequired, TypedDict

from langchain.mcp import MCPAdapter
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph


class SearchState(TypedDict):
    query: str
    publish: bool
    results: NotRequired[list[str]]
    output: NotRequired[str]


async def search_docs(state: SearchState):
    async with MCPAdapter("https://docs.langchain.com/mcp") as adapter:
        tools = {tool.name: tool for tool in await adapter.list_tools()}
        search = tools["search_docs_by_lang_chain"]
        blocks = await search.ainvoke({"query": state["query"]})
    return {"results": [block["text"] for block in blocks if block["type"] == "text"]}


def route_results(state: SearchState):
    return "publish_results" if state["publish"] and state["results"] else END


def publish_results(state: SearchState):
    return {"output": "\n\n".join(state["results"])}


graph = (
    StateGraph(SearchState)
    .add_node("search_docs", search_docs)
    .add_node("publish_results", publish_results)
    .add_edge(START, "search_docs")
    .add_conditional_edges("search_docs", route_results, ["publish_results", END])
    .add_edge("publish_results", END)
    .compile(checkpointer=InMemorySaver(), interrupt_after=["search_docs"])
)


async def main():
    config = RunnableConfig(configurable={"thread_id": "docs-search"})
    paused = await graph.ainvoke(
        {"query": "LangGraph checkpoint persistence", "publish": True}, config
    )
    print(paused["results"])

    reviewed_config = await graph.aupdate_state(
        config, {"publish": False}, as_node="search_docs"
    )
    result = await graph.ainvoke(None, reviewed_config)
    print(result.get("output", "No results published."))


if __name__ == "__main__":
    asyncio.run(main())
# :snippet-end:
