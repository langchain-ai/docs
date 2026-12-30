import { createAgent, tool } from "langchain";
import * as z from "zod";

// :remove-start:
const search = tool(({ query }) => `Results for: ${query}`, {
  name: "search",
  description: "Search for information",
  schema: z.object({ query: z.string() }),
});

const agent = createAgent({
  model: "openai:gpt-5.4",
  tools: [search],
});
// :remove-end:
// :snippet-start: agents-streaming-progress-js
for await (const chunk of await agent.stream(
  {
    messages: [
      {
        role: "user",
        content: "Search for AI news and summarize the findings",
      },
    ],
  },
  { streamMode: "values" },
)) {
  // Each chunk contains the full state at that point
  const latestMessage = chunk.messages.at(-1);
  if (latestMessage?.content) {
    if (latestMessage.type === "human") {
      console.log(`User: ${latestMessage.content}`);
    } else if (latestMessage.type === "ai") {
      console.log(`Agent: ${latestMessage.content}`);
    }
  } else if (latestMessage?.tool_calls?.length) {
    const toolCallNames = latestMessage.tool_calls.map((tc) => tc.name);
    console.log(`Calling tools: ${toolCallNames.join(", ")}`);
  }
}
// :snippet-end:

// :remove-start:
async function main() {
  const snapshots: Array<{ messages: Array<{ type: string }> }> = [];
  for await (const chunk of await agent.stream(
    {
      messages: [
        {
          role: "user",
          content: "Search for AI news and summarize the findings",
        },
      ],
    },
    { streamMode: "values" },
  )) {
    snapshots.push(chunk);
  }
  if (snapshots.at(-1)?.messages.at(-1)?.type !== "ai") {
    throw new Error("expected the last state snapshot to end with an AI message");
  }
  console.log("✓ agents streaming progress emits a state snapshot per step");
}

main();
// :remove-end:
