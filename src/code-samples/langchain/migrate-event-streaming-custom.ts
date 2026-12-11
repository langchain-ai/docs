// :remove-start:
const model = "openai:gpt-6.1-sol";
const inputs = {
  messages: [{ role: "user", content: "Search for news about LangGraph." }],
};
// :remove-end:

// :snippet-start: migrate-event-streaming-custom-js
import type { LangGraphRunnableConfig } from "@langchain/langgraph";
import { createAgent, tool } from "langchain";
import * as z from "zod";

const search = tool(
  async ({ query }, config: LangGraphRunnableConfig) => {
    config.writer?.({ tool: "search", status: "searching", query });
    return `Results for ${query}`;
  },
  {
    name: "search",
    description: "Search for information.",
    schema: z.object({ query: z.string() }),
  },
);

const agent = createAgent({ model, tools: [search] });

for await (const chunk of await agent.stream(inputs, { streamMode: "custom" })) {
  console.log(chunk);
}
// :snippet-end:

// :remove-start:
console.log("✓ migrate-event-streaming custom sample ran");
// :remove-end:
