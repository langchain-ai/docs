import { defineMcp } from "managed-deepagents";

const serverConfig =
  // :snippet-start: managed-agents-mcp-select-tools-js
  {
    transport: "http",
    url: "https://docs.langchain.com/mcp",
    includeTools: ["search_docs_by_lang_chain"],
  }
  // :snippet-end:
  ;

export const mcp = defineMcp({
  servers: {
    langchainDocs: {
      ...serverConfig,
      transport: "http",
    },
  },
});

const tools = mcp.servers.langchainDocs.includeTools;
if (!tools || tools.length !== 1 || tools[0] !== "search_docs_by_lang_chain") {
  throw new Error(`unexpected includeTools: ${JSON.stringify(tools)}`);
}
console.log("✓ managed-agents-mcp-select-tools validated");
