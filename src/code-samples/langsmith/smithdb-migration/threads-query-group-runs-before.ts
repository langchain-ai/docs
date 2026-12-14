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
  // listGroupRuns() returns the thread ID as group_key, though its type says thread_id.
  console.log((thread as unknown as { group_key: string }).group_key, thread.count);
  // :remove-start:
  break;
  // :remove-end:
}
// :snippet-end:
