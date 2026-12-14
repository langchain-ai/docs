// :remove-start:
import { createDeepAgent } from "deepagents";

const agent = createDeepAgent({
  model: "openai:gpt-6.1-sol",
  systemPrompt:
    "Delegate every request to the poet subagent with the task tool, then reply with the poet's haiku.",
  subagents: [
    {
      name: "poet",
      description: "Writes haiku.",
      systemPrompt: "Write one haiku about the topic you are given.",
    },
  ],
});
// :remove-end:

// :snippet-start: migrate-event-streaming-subagents-js
import { AIMessageChunk } from "langchain";

for await (const [namespace, mode, chunk] of await agent.stream(
  { messages: [{ role: "user", content: "Write me a haiku about the sea" }] },
  { streamMode: ["messages", "tools"], subgraphs: true },
)) {
  if (mode === "tools") {
    if (chunk.event === "on_tool_start" && chunk.name === "task") {
      console.log(`\nStarted subagent: ${chunk.input}`);
    }
  } else if (namespace.some((segment) => segment.startsWith("tools:"))) {
    const [token] = chunk;
    if (AIMessageChunk.isInstance(token)) {
      process.stdout.write(token.text);
    }
  }
}
// :snippet-end:

// :remove-start:
console.log("\n✓ migrate-event-streaming subagents sample ran");
// :remove-end:
