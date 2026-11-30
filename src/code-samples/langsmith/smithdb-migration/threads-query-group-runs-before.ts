// :snippet-start: threads-query-group-runs-before-js
// :codegroup-tab: Before
import { Client } from "langsmith";

const client = new Client();
for await (const thread of client.listGroupRuns({
  projectName: "default",
  groupBy: "conversation",
  filter: 'eq(status, "error")',
  startTime: new Date(Date.now() - 30 * 24 * 60 * 60 * 1000),
  endTime: new Date(),
})) {
  console.log(thread.thread_id, thread.count);
  // :remove-start:
  break;
  // :remove-end:
}
// :snippet-end:
