// :remove-start:
import { initChatModel } from "langchain";

const model = await initChatModel("openai:gpt-6.1-sol");
const messages = [{ role: "user", content: "Write a haiku about the sea." }];
// :remove-end:

// :snippet-start: migrate-event-streaming-chat-model-js
import type { AIMessageChunk } from "langchain";

let full: AIMessageChunk | undefined;
for await (const chunk of await model.stream(messages)) {
  process.stdout.write(chunk.text);
  full = full === undefined ? chunk : full.concat(chunk);
}
// :snippet-end:

// :remove-start:
if (!full?.text) {
  throw new Error("expected streamed text from the chat model");
}
console.log("\n✓ migrate-event-streaming chat model sample ran");
// :remove-end:
