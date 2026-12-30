// :snippet-start: feedback-token-create-before-js
// :codegroup-tab: Before
import { Client } from "langsmith";

const client = new Client();
let runId = "<run-id>";
// :remove-start:
const runs = [];
for await (const run of client.listRuns({ projectName: "default", limit: 1 })) {
  runs.push(run);
}
if (runs.length === 0) {
  throw new Error("expected at least one run in the 'default' project");
}
runId = runs[0].id;
// :remove-end:

const token = await client.createPresignedFeedbackToken(runId, "user_score");
// :snippet-end:

// :remove-start:
if (!token.url) throw new Error("expected a token URL");
console.log("✓ feedback-token-create-before validated");
// :remove-end:
