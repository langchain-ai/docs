// :snippet-start: managed-agents-quickstart-agent-js
// :codegroup-tab: agent.ts
import { defineDeepAgent, scheduleTools } from "managed-deepagents";

export const agent = defineDeepAgent({
  name: "persistent-agent",
  // KEEP MODEL
  model: "langsmith:moonshotai/kimi-k3", // keep the model you chose
  tools: [...scheduleTools()],
});
// :snippet-end:

// :remove-start:
import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const toolNames = new Set((agent.config.tools ?? []).map((t) => t.name));
for (const expected of [
  "create_schedule",
  "list_schedules",
  "update_schedule",
  "delete_schedule",
]) {
  if (!toolNames.has(expected)) {
    throw new Error(`missing expected schedule tool: ${expected}`);
  }
}

const mdaBin = path.resolve("node_modules/.bin/mda");
const sourceLines = readFileSync(fileURLToPath(import.meta.url), "utf-8").split("\n");
const snippetLines: string[] = [];
let inSnippet = false;
for (const line of sourceLines) {
  const trimmed = line.trim();
  if (trimmed === "// :snippet-start: managed-agents-quickstart-agent-js") {
    inSnippet = true;
    continue;
  }
  if (trimmed === "// :snippet-end:") {
    break;
  }
  if (
    inSnippet &&
    !trimmed.startsWith("// :codegroup-tab:") &&
    !trimmed.startsWith("// KEEP MODEL")
  ) {
    snippetLines.push(line);
  }
}
const agentCode = `${snippetLines.join("\n")}\n`;

const tmp = mkdtempSync(path.join(tmpdir(), "mda-docs-agent-ts-"));
try {
  writeFileSync(
    path.join(tmp, "package.json"),
    JSON.stringify({
      name: "persistent-agent",
      version: "0.1.0",
      type: "module",
      dependencies: { "managed-deepagents": "^0.11.7" },
    }),
  );
  writeFileSync(path.join(tmp, "agent.ts"), agentCode);
  execFileSync(mdaBin, ["build", tmp], { stdio: "pipe" });
  const langgraph = JSON.parse(
    readFileSync(path.join(tmp, ".mda", "build", "langgraph.json"), "utf-8"),
  );
  if (!("persistent-agent" in langgraph.graphs)) {
    throw new Error("persistent-agent missing from langgraph.json");
  }
} finally {
  rmSync(tmp, { recursive: true, force: true });
}

console.log("✓ managed-agents-quickstart-agent validated");
// :remove-end:
