// :remove-start:
import { createAgent, tool } from "langchain";
import * as z from "zod";

const getWeather = tool(async ({ city }) => `It is always sunny in ${city}.`, {
  name: "get_weather",
  description: "Get the weather for a city.",
  schema: z.object({ city: z.string() }),
});

const agent = createAgent({
  model: "openai:gpt-6.1-sol",
  tools: [getWeather],
});
const inputs = {
  messages: [{ role: "user", content: "What is the weather in San Francisco?" }],
};
// :remove-end:

// :snippet-start: migrate-event-streaming-values-js
let finalState;
for await (const state of await agent.stream(inputs, { streamMode: "values" })) {
  finalState = state;
  console.log(state.messages.at(-1)?.text);
}
// :snippet-end:

// :remove-start:
if (finalState?.messages.at(-1)?.type !== "ai") {
  throw new Error("expected the final state to end with an AI message");
}
// :remove-end:

// :snippet-start: migrate-event-streaming-messages-js
import { AIMessageChunk } from "langchain";

for await (const [token, metadata] of await agent.stream(inputs, {
  streamMode: "messages",
})) {
  if (AIMessageChunk.isInstance(token)) {
    process.stdout.write(token.text);
  }
}
// :snippet-end:

// :remove-start:
console.log("\n✓ migrate-event-streaming values and messages samples ran");
// :remove-end:
