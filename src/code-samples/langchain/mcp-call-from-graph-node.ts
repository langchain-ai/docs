// :snippet-start: mcp-call-from-graph-node-js
import { MCPAdapter } from "@langchain/mcp-adapters";
import {
  END,
  START,
  StateGraph,
  StateSchema,
  type GraphNode,
} from "@langchain/langgraph";
import * as z from "zod";

const State = new StateSchema({
  query: z.string(),
  results: z.array(z.string()).optional(),
});

const searchDocs: GraphNode<typeof State> = async (state) => {
  const adapter = new MCPAdapter({
    servers: { docs: { url: "https://docs.langchain.com/mcp" } },
  });
  try {
    const tools = Object.fromEntries(
      (await adapter.listTools()).map((tool) => [tool.name, tool]),
    );
    // JS prefixes tool names with the server key by default.
    const search = tools.docs_search_docs_by_lang_chain;
    const blocks = await search.invoke({ query: state.query });
    const textBlocks = Array.isArray(blocks) ? blocks : [];
    return {
      results: textBlocks
        .filter(
          (block): block is { type: "text"; text: string } =>
            typeof block === "object" &&
            block !== null &&
            "type" in block &&
            block.type === "text" &&
            "text" in block &&
            typeof block.text === "string",
        )
        .map((block) => block.text),
    };
  } finally {
    await adapter.close();
  }
};

const graph = new StateGraph(State)
  .addNode("search_docs", searchDocs)
  .addEdge(START, "search_docs")
  .addEdge("search_docs", END)
  .compile();

const result = await graph.invoke({
  query: "LangGraph checkpoint persistence",
});
console.log(result.results);
// :snippet-end:

// :remove-start:
if (!Array.isArray(result.results) || result.results.length === 0) {
  throw new Error(`Expected non-empty results, got ${JSON.stringify(result)}`);
}
if (!result.results.every((item) => typeof item === "string" && item.length > 0)) {
  throw new Error("Expected results to be non-empty strings");
}
console.log("✓ mcp-call-from-graph-node: MCP tool invoked from a graph node");
// :remove-end:
