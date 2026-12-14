"""Code sample: sql-agent-download-chinook-py."""

# :snippet-start: sql-agent-download-chinook-py
import pathlib

import requests

url = "https://storage.googleapis.com/benchmarks-artifacts/chinook/Chinook.db"
local_path = pathlib.Path("Chinook.db")

if local_path.exists():
    print(f"{local_path} already exists, skipping download.")
else:
    response = requests.get(url, timeout=60)
    if response.status_code == 200:
        local_path.write_bytes(response.content)
        print(f"File downloaded and saved as {local_path}")
    else:
        print(f"Failed to download the file. Status code: {response.status_code}")
# :snippet-end:

# :remove-start:
if __name__ == "__main__":
    print("✓ sql-agent-download-chinook-py")
# :remove-end:
