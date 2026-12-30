# :snippet-start: deepagents-sandbox-execute-langsmith-py
from deepagents.backends.langsmith import LangSmithSandbox
from langsmith.sandbox import Sandboxes

sandboxes = Sandboxes()
ls_sandbox = sandboxes.create_sandbox()
backend = LangSmithSandbox(sandbox=ls_sandbox)

result = backend.execute("python --version")
print(result.output)
# :snippet-end:

# :remove-start:
try:
    assert result.output
    print("✓ deepagents-sandbox-execute-langsmith-py validated")
finally:
    sandboxes.delete_sandbox(ls_sandbox.name)
# :remove-end:
