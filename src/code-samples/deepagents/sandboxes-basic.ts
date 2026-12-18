// :snippet-start: deepagents-sandbox-basic-js
import { createDeepAgent, LangSmithSandbox } from "deepagents";
import { ChatAnthropic } from "@langchain/anthropic";
import { Client } from "langsmith";

const { sandboxes } = new Client();
const lsSandbox = await sandboxes.createSandbox();

try {
  const agent = createDeepAgent({
    model: new ChatAnthropic({ model: "claude-opus-4-8" }),
    systemPrompt: "You are a coding assistant with sandbox access.",
    backend: new LangSmithSandbox({ sandbox: lsSandbox }),
  });

  const result = await agent.invoke({
    messages: [
      {
        role: "user",
        content: "Create a hello world Python script and run it",
      },
    ],
  });
  void result;
} finally {
  await sandboxes.deleteSandbox(lsSandbox.name);
}
// :snippet-end:

// :remove-start:
console.log("✓ deepagents-sandbox-basic-js validated");
// :remove-end:
