// :snippet-start: managed-agents-quickstart-model-js
// :codegroup-tab: agent.ts
import { defineDeepAgent } from "managed-deepagents";

export const agent = defineDeepAgent({
  name: "persistent-agent",
  // KEEP MODEL
  model: "langsmith:moonshotai/kimi-k3",
});
// :snippet-end:

// :remove-start:
import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

if (agent.config.name !== "persistent-agent") {
  throw new Error(`unexpected agent name: ${agent.config.name}`);
}
if (agent.config.model !== "langsmith:moonshotai/kimi-k3") {
  throw new Error(`unexpected agent model: ${String(agent.config.model)}`);
}

const mdaBin = path.resolve("node_modules/.bin/mda");
const sourceLines = readFileSync(fileURLToPath(import.meta.url), "utf-8").split("\n");
const snippetLines: string[] = [];
let inSnippet = false;
for (const line of sourceLines) {
  const trimmed = line.trim();
  if (trimmed === "// :snippet-start: managed-agents-quickstart-model-js") {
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

function buildAndReadDeps(code: string): {
  langgraph: { graphs: Record<string, string> };
  deps: Record<string, string>;
} {
  const tmp = mkdtempSync(path.join(tmpdir(), "mda-docs-ts-"));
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
    writeFileSync(path.join(tmp, "agent.ts"), code);
    execFileSync(mdaBin, ["build", tmp], { stdio: "pipe" });
    const langgraph = JSON.parse(
      readFileSync(path.join(tmp, ".mda", "build", "langgraph.json"), "utf-8"),
    );
    const pkg = JSON.parse(
      readFileSync(path.join(tmp, ".mda", "build", "package.json"), "utf-8"),
    );
    return { langgraph, deps: pkg.dependencies ?? {} };
  } finally {
    rmSync(tmp, { recursive: true, force: true });
  }
}

const built = buildAndReadDeps(agentCode);
if (!("persistent-agent" in built.langgraph.graphs)) {
  throw new Error("persistent-agent missing from langgraph.json");
}
if (!("@langchain/openai" in built.deps)) {
  throw new Error("@langchain/openai missing from mda build dependencies");
}

// Validate documented model-provider prefixes against mda CLI resolution.
const prefixCases: Array<[string, string]> = [
  ["langsmith:moonshotai/kimi-k3", "@langchain/openai"],
  ["langsmith:anthropic/claude-sonnet-4-6", "@langchain/openai"],
  ["anthropic:claude-sonnet-4-6", "@langchain/anthropic"],
  ["openai:gpt-6.1-sol", "@langchain/openai"],
  ["google_genai:gemini-4-hydrogen", "@langchain/google-genai"],
  ["google:gemini-4-hydrogen", "@langchain/google"],
];
for (const [modelId, expectedPrefix] of prefixCases) {
  const { deps } = buildAndReadDeps(
    `import { defineDeepAgent } from "managed-deepagents";\n` +
      `export const agent = defineDeepAgent({ name: "persistent-agent", model: "${modelId}" });\n`,
  );
  const matched = Object.keys(deps).some((name) => name.startsWith(expectedPrefix));
  if (!matched) {
    throw new Error(
      `mda build did not resolve dependency matching ${expectedPrefix} for ${modelId}`,
    );
  }
}

// Confirm an invalid provider prefix does not resolve to any Google provider package.
const { deps: invalidDeps } = buildAndReadDeps(
  `import { defineDeepAgent } from "managed-deepagents";\n` +
    `export const agent = defineDeepAgent({ name: "persistent-agent", model: "google-gemini:gemini-4-hydrogen" });\n`,
);
if (Object.keys(invalidDeps).some((name) => name.startsWith("@langchain/google"))) {
  throw new Error("invalid provider prefix unexpectedly resolved a Google dependency");
}

console.log("✓ managed-agents-quickstart-model validated");
// :remove-end:
