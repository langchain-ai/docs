# :snippet-start: feedback-token-create-before-py
# :codegroup-tab: Before
from langsmith import Client

client = Client()
run_id = "<run-id>"
# :remove-start:
runs = list(client.list_runs(project_name="default", limit=1))
assert len(runs) > 0, "expected at least one run in the 'default' project"
run_id = str(runs[0].id)
# :remove-end:

token = client.create_presigned_feedback_token(
    run_id,
    feedback_key="user_score",
)
# :snippet-end:

# :remove-start:
assert token.url
print("✓ feedback-token-create-before validated")
# :remove-end:


# :snippet-start: feedback-token-create-after-py
# :codegroup-tab: After
from datetime import datetime

from langsmith import Client

client = Client()
run_id = "<run-id>"
session_id = "<session-id>"
start_time = datetime.fromisoformat("2026-12-29T12:00:00+00:00")
# :remove-start:
import asyncio
import datetime as dt


async def _find_run():
    project = client.read_project(project_name="default")
    page = await client.runs.query(
        project_ids=[str(project.id)],
        min_start_time=dt.datetime.now(dt.UTC) - dt.timedelta(days=30),
        selects=["ID", "PROJECT_ID", "START_TIME"],
        page_size=1,
    )
    assert len(page.items) > 0, "expected at least one run in the 'default' project"
    return page.items[0]


run = asyncio.run(_find_run())
run_id, session_id, start_time = str(run.id), str(run.project_id), run.start_time
# :remove-end:

token = client.create_presigned_feedback_token(
    run_id,
    feedback_key="user_score",
    session_id=session_id,
    start_time=start_time,
)
# :snippet-end:

# :remove-start:
assert token.url
print("✓ feedback-token-create-after validated")
# :remove-end:
