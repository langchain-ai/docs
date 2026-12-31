# :remove-start:
import asyncio as _asyncio

from langsmith import Client as _Client


async def _find_run():
    client = _Client()
    project = await client.aread_project(project_name="default")
    async for run in client.runs.query(
        project_ids=[str(project.id)], selects=["ID", "START_TIME"]
    ):
        return run
    raise RuntimeError("no run in the default project")


_run = _asyncio.run(_find_run())
# :remove-end:

# :snippet-start: runs-retrieve-by-id-before-py
# :codegroup-tab: Before
from langsmith import Client

client = Client()
run_id = "<run-id>"
# :remove-start:
run_id = str(_run.id)
# :remove-end:
run = client.read_run(run_id)
# :snippet-end:

# :snippet-start: runs-retrieve-by-id-after-py
# :codegroup-tab: After
import asyncio

from langsmith import Client


async def main():
    client = Client()
    project = await client.aread_project(project_name="default")
    run_id = "<run-id>"
    start_time = "2026-06-01T12:00:00Z"  # Optional, but speeds up retrieval
    # :remove-start:
    run_id = str(_run.id)
    start_time = _run.start_time
    # :remove-end:
    return await client.runs.retrieve(
        run_id,
        project_id=str(project.id),
        start_time=start_time,
    )


run = asyncio.run(main())
# :snippet-end:

# :remove-start:
if __name__ == "__main__":
    assert str(run.id) == str(_run.id)
    print("✓ runs-retrieve-by-id")
# :remove-end:
