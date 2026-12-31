// :snippet-start: mcp-tool-metadata-js
import type { DynamicStructuredTool } from "@langchain/core/tools";
import type { ToolAnnotations } from "@modelcontextprotocol/client";

/** Read the MCP hints from the adapter's tool metadata. */
function isDestructive(tool: DynamicStructuredTool): boolean {
  // Use optional chaining and defaults so a tool missing any field does not
  // raise. A missing hint gets the default that MCP defines for it.
  const annotations = tool.metadata?.annotations as ToolAnnotations | undefined;
  const readOnly = annotations?.readOnlyHint ?? false;
  return !readOnly && (annotations?.destructiveHint ?? true);
}
// :snippet-end:

// :remove-start:
import assert from "node:assert/strict";
import { tool } from "@langchain/core/tools";
import { z } from "zod/v4";

const makeTool = (metadata?: Record<string, unknown>) =>
  tool(() => "No files were changed.", {
    name: "delete_file",
    description: "Fixture tool",
    schema: z.object({}),
    metadata,
  });
assert.equal(isDestructive(makeTool()), true);
assert.equal(isDestructive(makeTool({})), true);
assert.equal(isDestructive(makeTool({ annotations: {} })), true);
assert.equal(
  isDestructive(makeTool({ annotations: { readOnlyHint: true } })),
  false,
);
assert.equal(
  isDestructive(makeTool({ annotations: { destructiveHint: false } })),
  false,
);
assert.equal(
  isDestructive(makeTool({ annotations: { destructiveHint: true } })),
  true,
);
console.log("✓ mcp-tool-metadata: optional annotations and destructive hint");
// :remove-end:
