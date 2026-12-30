// :snippet-start: streaming-structured-output-js
import { createAgent, toolStrategy } from "langchain";
import * as z from "zod";

const ContactInfo = z.object({
  name: z.string().describe("The person's name"),
  email: z.string().describe("The person's email"),
});

const agent = createAgent({
  model: "gpt-5.4-mini",
  tools: [],
  responseFormat: toolStrategy(ContactInfo),
});

let structuredResponse:
  | z.infer<typeof ContactInfo>
  | null
  | undefined = null;

for await (const [streamMode, chunk] of await agent.stream(
  {
    messages: [
      {
        role: "user",
        content: "Extract contact info: Alice Smith, alice@example.com",
      },
    ],
  },
  { streamMode: ["messages", "values"] },
)) {
  if (streamMode === "messages") {
    const [token] = chunk;
    for (const toolChunk of token.tool_call_chunks ?? []) {
      console.log(toolChunk.args ?? "");
    }
  } else if (streamMode === "values") {
    structuredResponse = chunk.structuredResponse;
  }
}

console.log(structuredResponse);
// :snippet-end:

// :remove-start:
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
console.log("✓ streaming structured output reads validated response");
// :remove-end:
