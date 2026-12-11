// :remove-start:
import { createAgent, tool } from "langchain";
import * as z from "zod";

const getWeather = tool(
  async function* ({ city }: { city: string }) {
    yield `Looking up ${city}...`;
    return `It is always sunny in ${city}.`;
  },
  {
    name: "get_weather",
    description: "Get the weather for a city.",
    schema: z.object({ city: z.string() }),
  },
);

const agent = createAgent({
  model: "openai:gpt-6.1-sol",
  tools: [getWeather],
});
const inputs = {
  messages: [{ role: "user", content: "What is the weather in San Francisco?" }],
};
// :remove-end:

// :snippet-start: migrate-event-streaming-tools-js
import { AIMessageChunk } from "langchain";

for await (const [mode, chunk] of await agent.stream(inputs, {
  streamMode: ["messages", "tools"],
})) {
  if (mode === "messages") {
    const [token] = chunk;
    if (AIMessageChunk.isInstance(token)) {
      process.stdout.write(token.text);
    }
  } else if (mode === "tools") {
    switch (chunk.event) {
      case "on_tool_start":
        console.log(`\n${chunk.name}(${chunk.input})`);
        break;
      case "on_tool_event":
        console.log("partial output:", chunk.data);
        break;
      case "on_tool_end":
        console.log("output:", chunk.output);
        break;
      case "on_tool_error":
        console.log("error:", chunk.error);
        break;
    }
  }
}
// :snippet-end:

// :remove-start:
console.log("\n✓ migrate-event-streaming tools sample ran");
// :remove-end:
