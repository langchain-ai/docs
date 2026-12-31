# :snippet-start: run-status-end-py
# :codegroup-tab: Python
from langsmith import RunTree

run = RunTree(name="my_run", run_type="chain", inputs={"question": "..."})
run.post()
# The user stopped the run.
run.end(error="Stopped by user", status="cancelled")
# Or: the run is waiting for human input.
# run.end(error="Waiting for approval", status="interrupted")
run.patch()
# :snippet-end:

# :remove-start:
assert run.status == "cancelled", run.status
assert run.error == "Stopped by user", run.error
print("✓ run-status-end validated")
# :remove-end:
