
// :snippet-start: runs-query-filter-metadata-after-js
// :codegroup-tab: After
import { Client } from "langsmith";

const client = new Client();
const filterStr = 'metadata.user_id:u_123';
const project = await client.readProject({ projectName: "default" });
const runs = client.runs.query({
  project_ids: [project.id],
  filter: filterStr,
});
// :snippet-end:
