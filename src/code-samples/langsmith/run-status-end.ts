// :snippet-start: run-status-end-js
// :codegroup-tab: TypeScript
import { RunTree } from "langsmith";

const run = new RunTree({ name: "my_run", run_type: "chain", inputs: { question: "..." } });
await run.postRun();
// The user stopped the run.
await run.end(undefined, "Stopped by user", undefined, undefined, "cancelled");
// Or: the run is waiting for human input.
// await run.end(undefined, "Waiting for approval", undefined, undefined, "interrupted");
await run.patchRun();
// :snippet-end:

// :remove-start:
import assert from "node:assert/strict";

assert.equal(run.status, "cancelled");
assert.equal(run.error, "Stopped by user");
console.log("✓ run-status-end validated");
// :remove-end:
