
// :snippet-start: runs-query-scoped-filters-after-js
// :codegroup-tab: After
import { Client } from "langsmith";

const client = new Client();
const project = await client.readProject({ projectName: "default" });
const runs = client.runs.query({
  project_ids: [project.id],
  filter: 'name:RetrieveDocs',
  trace_filter: 'feedback.user_score.score:1',
  tree_filter: 'name:ExpandQuery',
});
// :snippet-end:
