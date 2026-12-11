// :snippet-start: event-streaming-structured-output-js
import { createAgent, toolStrategy } from "langchain";
import * as z from "zod";

const ContactInfo = z.object({
  name: z.string().describe("The person's name"),
  email: z.string().describe("The person's email"),
});

const agent = createAgent({
  model: "gpt-5-nano",
  tools: [],
  responseFormat: toolStrategy(ContactInfo),
});

const stream = await agent.streamEvents(
  {
    messages: [
      {
        role: "user",
        content: "Extract contact info: Alice Smith, alice@example.com",
      },
    ],
  },
  { version: "v3" },
);

for await (const message of stream.messages) {
  for await (const event of message) {
    if (event.event !== "content-block-delta") {
      continue;
    }
    if (event.delta.type === "tool-call-delta") {
      console.log(event.delta.args);
    } else if (
      event.delta.type === "block-delta" &&
      event.delta.fields.type === "tool_call_chunk"
    ) {
      console.log(event.delta.fields.args);
    }
  }
}

const finalState = await stream.output;
console.log(finalState.structuredResponse);
// :snippet-end:

// :remove-start:
const structuredResponse = finalState.structuredResponse;
if (!structuredResponse?.name?.trim()) {
  throw new Error(
    `expected structured name, got ${JSON.stringify(structuredResponse)}`,
  );
}
if (!structuredResponse.email?.includes("@")) {
  throw new Error(
    `expected structured email, got ${JSON.stringify(structuredResponse)}`,
  );
}
console.log("✓ event streaming structured output reads validated response");
// :remove-end:
