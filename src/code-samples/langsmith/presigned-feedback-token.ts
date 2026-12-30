// :snippet-start: presigned-feedback-token-js
// :codegroup-tab: TypeScript
import { Client } from "langsmith";

const client = new Client();
let runId = "<run_id>";
let sessionId = "<session_id>";
let startTime = "2026-12-29T12:00:00Z";
// :remove-start:
const project = await client.readProject({ projectName: "default" });
const found = await client.runs.query({
  project_ids: [project.id],
  min_start_time: new Date(Date.now() - 30 * 24 * 60 * 60 * 1000).toISOString(),
  selects: ["ID", "PROJECT_ID", "START_TIME"],
  page_size: 1,
});
const run = (found.items ?? [])[0];
if (!run) {
  throw new Error("expected at least one run in the 'default' project");
}
runId = run.id!;
sessionId = run.project_id!;
startTime = run.start_time!;
// :remove-end:

const token = await client.createPresignedFeedbackToken(runId, "user_score", {
  sessionId,
  startTime,
});

console.log(token.url);
// https://api.smith.langchain.com/api/v1/feedback/tokens/<token_id>
// :snippet-end:

// :remove-start:
if (!token.url) throw new Error("expected a token URL");
console.log("✓ presigned-feedback-token validated");
// :remove-end:
