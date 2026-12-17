# :snippet-start: deepagents-sandbox-upload-langsmith-py
from deepagents.backends.langsmith import LangSmithSandbox
from langsmith.sandbox import Sandboxes

sandboxes = Sandboxes()
ls_sandbox = sandboxes.create_sandbox()
backend = LangSmithSandbox(sandbox=ls_sandbox)

backend.upload_files(
    [
        ("/src/index.py", b"print('Hello')\n"),
        ("/pyproject.toml", b"[project]\nname = 'my-app'\n"),
    ]
)
# :snippet-end:

# :remove-start:
try:
    print("✓ deepagents-sandbox-upload-langsmith-py validated")
finally:
    sandboxes.delete_sandbox(ls_sandbox.name)
# :remove-end:
