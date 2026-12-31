"""Data analysis tutorial: LangSmith sandbox backend."""

# :snippet-start: data-analysis-backend-langsmith-py
from deepagents.backends.langsmith import LangSmithSandbox
from langsmith.sandbox import Sandboxes

sandboxes = Sandboxes()
ls_sandbox = sandboxes.create_sandbox()
backend = LangSmithSandbox(sandbox=ls_sandbox)
# :snippet-end:

# :remove-start:
try:
    assert backend is not None
    print("✓ data-analysis-backend-langsmith sample validated")
finally:
    sandboxes.delete_sandbox(ls_sandbox.name)
# :remove-end:
