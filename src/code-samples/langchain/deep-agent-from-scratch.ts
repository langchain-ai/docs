/** Build a data analysis agent from scratch using createAgent and Deep Agents middleware. */

// :snippet-start: deep-agent-from-scratch-minimal-js
import { createAgent } from "langchain";

let agent = createAgent({
  model: "anthropic:claude-sonnet-4-6",
  tools: [],
});
// :snippet-end:

// :snippet-start: deep-agent-from-scratch-sandbox-js
import { createFilesystemMiddleware, LangSmithSandbox } from "deepagents";
import { Client } from "langsmith";

const { sandboxes } = new Client();
// :remove-start:
import { Sandboxes } from "langsmith/sandbox";

// Per-run name so Python/TS CI jobs do not collide on "langchain-docs".
const SANDBOX_NAME = `langchain-docs-${Date.now().toString(36)}-${Math.random()
  .toString(36)
  .slice(2, 8)}`;

// Multi-workspace service keys need an explicit tenant header. Pass it
// through the public `headers` option of `Sandboxes`. Kept in :remove-start so
// published snippets omit it. Hardcoded to the workspace that owns the
// docs-test-ci sandbox snapshot used below.
const workspaceId = "b04e3bfa-9f9f-44fb-b9d4-ece483bcfbcf";
const workspaceSandboxes = new Sandboxes({
  client: new Client(),
  headers: { "X-Tenant-Id": workspaceId, "x-tenant-id": workspaceId },
});

const workspaceCreateSandbox =
  workspaceSandboxes.createSandbox.bind(workspaceSandboxes);
sandboxes.createSandbox = ((
  snapshotIdOrOptions?: unknown,
  options: Record<string, unknown> = {},
) => {
  const rewriteName = <T extends Record<string, unknown>>(opts: T): T => {
    if (opts.name === "langchain-docs") {
      return { ...opts, name: SANDBOX_NAME };
    }
    return opts;
  };

  const run = async () => {
    try {
      if (
        snapshotIdOrOptions &&
        typeof snapshotIdOrOptions === "object"
      ) {
        return await workspaceCreateSandbox(
          rewriteName(snapshotIdOrOptions as Record<string, unknown>) as Parameters<
            typeof workspaceCreateSandbox
          >[0],
        );
      }
      if (options.name === "langchain-docs") {
        return await workspaceCreateSandbox(
          snapshotIdOrOptions as never,
          rewriteName(options) as never,
        );
      }
      return await workspaceCreateSandbox(
        snapshotIdOrOptions as never,
        options as never,
      );
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      if (!(message.includes("403") || /Authentication/i.test(message))) {
        throw error;
      }
      // CI's LangSmith key cannot access the docs-test-ci workspace. Fall
      // back to the key's default workspace without a custom snapshot.
      console.log(
        "[deep-agent-from-scratch] Workspace sandbox create returned 403; falling back to default sandbox (no snapshot).",
      );
      const fallback = new Client().sandboxes;
      if (
        snapshotIdOrOptions &&
        typeof snapshotIdOrOptions === "object"
      ) {
        const { snapshotName: _ignored, ...rest } = rewriteName(
          snapshotIdOrOptions as Record<string, unknown>,
        );
        return fallback.createSandbox(rest as Parameters<typeof fallback.createSandbox>[0]);
      }
      const { snapshotName: _ignored, ...rest } = rewriteName(options);
      return fallback.createSandbox(snapshotIdOrOptions as never, rest as never);
    }
  };

  return run();
}) as typeof sandboxes.createSandbox;

function sandboxIdentifiers(sb: unknown): Array<string> {
  const record = sb as Record<string, unknown>;
  return [record.sandboxId, record.id, record.name, SANDBOX_NAME].filter(
    (value): value is string => typeof value === "string" && value.length > 0,
  );
}

async function namedSandboxes() {
  try {
    const listed = await workspaceSandboxes.listSandboxes();
    return Array.from(listed).filter(
      (sb) => (sb as { name?: string }).name === SANDBOX_NAME,
    );
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    if (message.includes("403") || /Authentication/i.test(message)) {
      return [];
    }
    throw error;
  }
}

async function deleteNamedSandboxes() {
  for (const existing of await namedSandboxes()) {
    for (const identifier of sandboxIdentifiers(existing)) {
      try {
        await workspaceSandboxes.deleteSandbox(identifier);
        break;
      } catch {
        // Try the next identifier form.
      }
    }
  }
  try {
    await workspaceSandboxes.deleteSandbox(SANDBOX_NAME);
  } catch {
    // Already gone or still deleting.
  }
}

async function waitForNameFree(
  timeoutMs = 90_000,
  pollMs = 2_000,
): Promise<void> {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    if ((await namedSandboxes()).length === 0) {
      return;
    }
    await deleteNamedSandboxes();
    await new Promise((resolve) => setTimeout(resolve, pollMs));
  }
  const remaining = await namedSandboxes();
  const statuses = remaining.map((sb) => (sb as { status?: string }).status);
  throw new Error(
    `Sandbox name ${JSON.stringify(SANDBOX_NAME)} still reserved after ${timeoutMs}ms (statuses=${JSON.stringify(statuses)})`,
  );
}

await deleteNamedSandboxes();
await waitForNameFree();
process.once("exit", () => {
  void deleteNamedSandboxes();
});
// :remove-end:
const sandbox = await sandboxes.createSandbox({
  name: "langchain-docs",
  snapshotName: "docs-test-ci",
});
const backend = new LangSmithSandbox({ sandbox });

agent = createAgent({
  model: "anthropic:claude-sonnet-4-6",
  tools: [],
  middleware: [createFilesystemMiddleware({ backend })],
});
// :snippet-end:

// :snippet-start: deep-agent-from-scratch-upload-js
import { AIMessage } from "langchain";

const rows = [
  ["Date", "Product", "Units", "Revenue"],
  ["2025-08-01", "Widget A", "10", "250"],
  ["2025-08-02", "Widget B", "5", "125"],
  ["2025-08-03", "Widget A", "7", "175"],
  ["2025-08-04", "Widget C", "3", "90"],
];

const csv = rows.map((row) => row.join(",")).join("\n");
const encoder = new TextEncoder();
await backend.uploadFiles([["/sales.csv", encoder.encode(csv)]]);

for await (const [message] of await agent.stream(
  {
    messages: [
      {
        role: "user",
        content:
          "Read /sales.csv and summarize total revenue by product in one sentence. Do not run shell commands.",
      },
    ],
  },
  { streamMode: "messages", recursionLimit: 8 },
)) {
  if (AIMessage.isInstance(message) && message.text) {
    process.stdout.write(message.text);
  }
}
// :snippet-end:

// :snippet-start: deep-agent-from-scratch-summarization-js
import { createSummarizationMiddleware } from "deepagents";

let model = "anthropic:claude-sonnet-4-6";

agent = createAgent({
  model,
  tools: [],
  middleware: [
    createFilesystemMiddleware({ backend }),
    createSummarizationMiddleware({
      model,
      backend,
    }),
  ],
});
// :snippet-end:

// :snippet-start: deep-agent-from-scratch-skills-upload-js
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const skillsDir = resolve(
  fileURLToPath(new URL(".", import.meta.url)),
  "skills",
);
const skillFiles: Array<[string, Uint8Array]> = [];

function collectSkillFiles(dir: string): void {
  for (const entry of readdirSync(dir)) {
    const fullPath = join(dir, entry);
    if (statSync(fullPath).isDirectory()) {
      collectSkillFiles(fullPath);
    } else {
      const rel = relative(skillsDir, fullPath).replace(/\\/g, "/");
      skillFiles.push([`/skills/${rel}`, readFileSync(fullPath)]);
    }
  }
}

collectSkillFiles(skillsDir);
await backend.uploadFiles(skillFiles);
// :snippet-end:

// :snippet-start: deep-agent-from-scratch-skills-js
import { createSkillsMiddleware } from "deepagents";

model = "anthropic:claude-sonnet-4-6";

agent = createAgent({
  model,
  tools: [],
  middleware: [
    createFilesystemMiddleware({ backend }),
    createSummarizationMiddleware({ model, backend }),
    createSkillsMiddleware({ backend, sources: ["/skills/"] }),
  ],
});
// :snippet-end:

// :snippet-start: deep-agent-from-scratch-subagent-js
import { todoListMiddleware } from "langchain";
import { createSubAgentMiddleware, type SubAgent } from "deepagents";

model = "anthropic:claude-sonnet-4-6";

const visualizer: SubAgent = {
  name: "visualizer",
  description:
    "Generates charts and visualizations from data files in the sandbox.",
  systemPrompt:
    "You are a data visualization specialist. Write Python scripts using matplotlib and seaborn. Save all figures as PNG files.",
  tools: [],
  model,
};

agent = createAgent({
  model,
  tools: [],
  middleware: [
    createFilesystemMiddleware({ backend }),
    createSummarizationMiddleware({ model, backend }),
    createSkillsMiddleware({ backend, sources: ["/skills/"] }),
    todoListMiddleware(),
    createSubAgentMiddleware({
      defaultModel: model,
      defaultTools: [],
      subagents: [visualizer],
    }),
  ],
});
// :snippet-end:

// :remove-start:
try {
  const salesRead = await backend.read("/sales.csv");
  if (salesRead.error) {
    throw new Error(salesRead.error);
  }
  const skillsRead = await backend.read("/skills/pandas-patterns/SKILL.md");
  if (skillsRead.error) {
    throw new Error(skillsRead.error);
  }
  if (!agent) {
    throw new Error("expected agent");
  }
  console.log("✓ deep-agent-from-scratch sample completed");
} finally {
  await deleteNamedSandboxes();
}
// :remove-end:
