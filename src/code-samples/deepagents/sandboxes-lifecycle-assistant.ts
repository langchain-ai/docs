// :snippet-start: deepagents-sandbox-lifecycle-factory-assistant-js
import { createDeepAgent, LangSmithSandbox } from "deepagents";
import { Client } from "langsmith";
import type { LangGraphRunnableConfig } from "@langchain/langgraph";

const { sandboxes } = new Client();

export async function agent(config: LangGraphRunnableConfig) {
  const assistantId = config.configurable?.assistant_id as string; // [!code highlight]
  const sandboxName = `assistant-${assistantId}`;
  const existing = (await sandboxes.listSandboxes()).filter(
    (sb) => sb.name === sandboxName,
  );
  const lsSandbox =
    existing[0] ??
    (await sandboxes.createSandbox({
      name: sandboxName,
    }));
  return createDeepAgent({
    model: "google:gemini-4-hydrogen",
    backend: new LangSmithSandbox({ sandbox: lsSandbox }),
  });
}
// :snippet-end:

// :remove-start:
if (typeof agent !== "function") {
  throw new Error("expected agent export");
}
console.log("✓ deepagents-sandbox-lifecycle-factory-assistant-js validated");
// :remove-end:
