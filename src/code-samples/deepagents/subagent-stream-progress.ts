// :snippet-start: subagent-stream-progress-js
import { AIMessage } from "@langchain/core/messages";
import { createDeepAgent } from "deepagents";

const agent = createDeepAgent({
  model: "openai:gpt-6.1-sol",
  name: "main-agent",
  systemPrompt:
    "You are a project coordinator with no research knowledge. " +
    "For every user request, you must call the task() tool with " +
    "subagent_type set to research-agent. Never answer research " +
    "questions yourself.",
  subagents: [
    {
      name: "research-agent",
      description:
        "Delegate research to this subagent. Give one topic at a time.",
      systemPrompt: "You are a great researcher. Return a brief summary.",
    },
  ],
});

async function streamSubagentProgress() {
  // :remove-start:
  const agentNames = new Set<string>();
  // :remove-end:
  let currentAgent: string | undefined;
  for await (const [, [message, metadata]] of await agent.stream(
    {
      messages: [
        {
          role: "user",
          content: "Research one recent advance in quantum computing.",
        },
      ],
    },
    { streamMode: "messages", subgraphs: true },
  )) {
    if (!AIMessage.isInstance(message) || !message.text) continue;
    const agentName = metadata.lc_agent_name;
    if (agentName !== currentAgent) {
      currentAgent = agentName;
      process.stdout.write(`\n[${agentName}] `);
    }
    process.stdout.write(message.text);
    // :remove-start:
    agentNames.add(agentName);
    // :remove-end:
  }
  // :remove-start:
  return agentNames;
  // :remove-end:
}
// :snippet-end:

// :remove-start:
async function main() {
  const agentNames = await streamSubagentProgress();
  if (!agentNames.has("main-agent") || !agentNames.has("research-agent")) {
    throw new Error(
      `expected tokens from main-agent and research-agent, got ${[...agentNames].join(", ")}`,
    );
  }
  console.log("\n✓ subagent stream progress sample completed");
}

await main();
// :remove-end:
