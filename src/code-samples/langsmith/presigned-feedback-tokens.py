# :snippet-start: presigned-feedback-token-py
# :codegroup-tab: Python
from datetime import datetime

from langsmith import Client

client = Client()
run_id = "<run_id>"
session_id = "<session_id>"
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

print(token.url)
# https://api.smith.langchain.com/api/v1/feedback/tokens/<token_id>
# :snippet-end:

# :remove-start:
assert token.url
print("✓ presigned-feedback-token validated")
# :remove-end:


# :snippet-start: presigned-feedback-token-expiration-py
# :codegroup-tab: Python
from datetime import datetime, timedelta

from langsmith import Client

client = Client()
run_id = "<run_id>"
session_id = "<session_id>"
start_time = datetime.fromisoformat("2026-12-29T12:00:00+00:00")
# :remove-start:
run_id, session_id, start_time = str(run.id), str(run.project_id), run.start_time
# :remove-end:

token = client.create_presigned_feedback_token(
    run_id,
    feedback_key="user_score",
    session_id=session_id,
    start_time=start_time,
    expiration=timedelta(hours=24),
)
# :snippet-end:

# :remove-start:
assert token.url
print("✓ presigned-feedback-token-expiration validated")
# :remove-end:


# :snippet-start: presigned-feedback-token-config-py
# :codegroup-tab: Python
from datetime import datetime

from langsmith import Client

client = Client()
run_id = "<run_id>"
session_id = "<session_id>"
start_time = datetime.fromisoformat("2026-12-29T12:00:00+00:00")
# :remove-start:
run_id, session_id, start_time = str(run.id), str(run.project_id), run.start_time
# :remove-end:

token = client.create_presigned_feedback_token(
    run_id,
    feedback_key="user_score",
    session_id=session_id,
    start_time=start_time,
    feedback_config={
        "type": "continuous",
        "min": 0,
        "max": 1,
    },
)
# :snippet-end:

# :remove-start:
assert token.url
print("✓ presigned-feedback-token-config validated")
# :remove-end:


# :snippet-start: presigned-feedback-tokens-batch-py
# :codegroup-tab: Python
from datetime import datetime

from langsmith import Client

client = Client()
run_id = "<run_id>"
session_id = "<session_id>"
start_time = datetime.fromisoformat("2026-12-29T12:00:00+00:00")
# :remove-start:
run_id, session_id, start_time = str(run.id), str(run.project_id), run.start_time
# :remove-end:

tokens = client.create_presigned_feedback_tokens(
    run_id,
    feedback_keys=["thumbs_up", "thumbs_down"],
    session_id=session_id,
    start_time=start_time,
)

for token in tokens:
    print(f"{token.id}: {token.url}")
# :snippet-end:

# :remove-start:
assert all(token.url for token in tokens)
print("✓ presigned-feedback-tokens-batch validated")
# :remove-end:
