"""Checkout the docs repo in the sandbox so shipping edits against live main.

Phase 2 calls ``ensure_docs_checkout`` before editing. ``create_draft_docs_pr``
then reads ``old_content`` from ``HEAD`` and ``new_content`` from the working
tree, so the model does not round-trip full page text through tool arguments.
"""

from __future__ import annotations

import json
import re
from pathlib import PurePosixPath
from typing import Any

from langchain.tools import tool
from managed_deepagents import ManagedDeepAgentRuntime

DOCS_REPO = "langchain-ai/docs"
DOCS_CHECKOUT_PATH = "/workspace/docs"
DEFAULT_BRANCH = "main"
_CLONE_URL = f"https://github.com/{DOCS_REPO}.git"

# Repo-relative paths used for shipping edits.
_REL_PATH_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]*$")


def normalize_docs_rel_path(path: str) -> str:
    """Return a safe docs-repo-relative path or raise ValueError."""
    raw = (path or "").strip().lstrip("/")
    if not raw:
        raise ValueError("path must be a non-empty docs-relative path.")
    if raw.startswith("docs-release-watch/"):
        raise ValueError("Do not modify the agent project from a docs PR.")
    if not _REL_PATH_RE.fullmatch(raw):
        raise ValueError(
            f"Unsafe docs path {path!r}. Use a repo-relative path such as "
            "src/oss/deepagents/customization.mdx."
        )
    parts = PurePosixPath(raw).parts
    if any(part in {"", ".", ".."} for part in parts):
        raise ValueError(f"Docs path must not contain '.' or '..': {path!r}.")
    # Resolve against the checkout root without touching the host filesystem.
    resolved = PurePosixPath(DOCS_CHECKOUT_PATH, *parts)
    try:
        resolved.relative_to(DOCS_CHECKOUT_PATH)
    except ValueError as exc:
        raise ValueError(f"Docs path escapes checkout root: {path!r}.") from exc
    return raw


def checkout_abs_path(rel_path: str) -> str:
    """Absolute sandbox path for a validated docs-relative path."""
    clean = normalize_docs_rel_path(rel_path)
    return f"{DOCS_CHECKOUT_PATH}/{clean}"


def parse_changed_paths_json(changed_paths_json: str) -> list[str]:
    """Parse a JSON array of docs-relative paths."""
    raw = (changed_paths_json or "").strip()
    if not raw:
        return []
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"changed_paths_json must be valid JSON: {exc}") from exc
    if not isinstance(payload, list):
        raise ValueError("changed_paths_json must be a JSON array of paths.")
    paths: list[str] = []
    for index, item in enumerate(payload):
        if not isinstance(item, str):
            raise ValueError(f"changed_paths_json[{index}] must be a string path.")
        clean = normalize_docs_rel_path(item)
        if clean not in paths:
            paths.append(clean)
    return paths


def _require_backend(runtime: ManagedDeepAgentRuntime) -> Any:
    backend = getattr(runtime, "backend", None)
    if backend is None:
        raise RuntimeError(
            "ensure_docs_checkout / checkout-based shipping requires a sandbox "
            "(runtime.backend). Confirm sandbox/ is present and managed-deepagents "
            "is 0.8.0 or later."
        )
    return backend


async def _aexecute(backend: Any, command: str, *, timeout: int = 180) -> str:
    """Run a sandbox shell command and raise on non-zero exit."""
    aexecute = getattr(backend, "aexecute", None)
    if aexecute is None:
        raise RuntimeError("Sandbox backend does not support aexecute.")
    result = await aexecute(command, timeout=timeout)
    exit_code = getattr(result, "exit_code", None)
    output = getattr(result, "output", "") or ""
    if exit_code not in (0, None):
        raise RuntimeError(
            f"Sandbox command failed (exit {exit_code}): {command}\n{output}"
        )
    return output


async def _checkout_exists(backend: Any) -> bool:
    result = await backend.aexecute(
        f"test -d {DOCS_CHECKOUT_PATH}/.git && echo yes || echo no",
        timeout=30,
    )
    return "yes" in ((getattr(result, "output", "") or ""))


async def sync_docs_checkout(runtime: ManagedDeepAgentRuntime) -> dict[str, str]:
    """Clone or hard-reset ``/workspace/docs`` to origin/main. No credentials."""
    backend = _require_backend(runtime)
    if await _checkout_exists(backend):
        await _aexecute(
            backend,
            (
                f"git -C {DOCS_CHECKOUT_PATH} remote set-url origin {_CLONE_URL} && "
                f"git -C {DOCS_CHECKOUT_PATH} fetch --depth 1 origin {DEFAULT_BRANCH} && "
                f"git -C {DOCS_CHECKOUT_PATH} checkout -B {DEFAULT_BRANCH} "
                f"FETCH_HEAD && "
                f"git -C {DOCS_CHECKOUT_PATH} reset --hard FETCH_HEAD && "
                f"git -C {DOCS_CHECKOUT_PATH} clean -fd"
            ),
            timeout=300,
        )
        action = "updated"
    else:
        await _aexecute(
            backend,
            (
                f"rm -rf {DOCS_CHECKOUT_PATH} && "
                f"git clone --depth 1 --branch {DEFAULT_BRANCH} "
                f"{_CLONE_URL} {DOCS_CHECKOUT_PATH}"
            ),
            timeout=300,
        )
        action = "cloned"

    head = (
        await _aexecute(
            backend,
            f"git -C {DOCS_CHECKOUT_PATH} rev-parse HEAD",
            timeout=30,
        )
    ).strip()
    return {
        "path": DOCS_CHECKOUT_PATH,
        "branch": DEFAULT_BRANCH,
        "head_sha": head,
        "action": action,
        "clone_url": _CLONE_URL,
    }


async def read_head_file(backend: Any, rel_path: str) -> str | None:
    """Return ``HEAD`` file text, or None when the path is not in HEAD."""
    clean = normalize_docs_rel_path(rel_path)
    # Avoid shell injection: path already allowlisted; still quote for safety.
    quoted = clean.replace("'", "'\"'\"'")
    result = await backend.aexecute(
        f"git -C {DOCS_CHECKOUT_PATH} show HEAD:'{quoted}'",
        timeout=60,
    )
    exit_code = getattr(result, "exit_code", None)
    output = getattr(result, "output", "") or ""
    if exit_code not in (0, None):
        # Missing path on HEAD (new file) or other git error.
        if "does not exist" in output or "exists on disk" in output or exit_code == 128:
            return None
        raise RuntimeError(
            f"git show HEAD:{clean} failed (exit {exit_code}): {output}"
        )
    return output.replace("\r\n", "\n").replace("\r", "\n")


async def read_working_tree_file(backend: Any, rel_path: str) -> str | None:
    """Return working-tree file bytes decoded as UTF-8, or None if missing."""
    abs_path = checkout_abs_path(rel_path)
    downloads = await backend.adownload_files([abs_path])
    if not downloads:
        return None
    item = downloads[0]
    if getattr(item, "error", None):
        error = str(item.error)
        if error in {"file_not_found", "not_found"} or "not found" in error.lower():
            return None
        raise RuntimeError(f"Failed to read {abs_path}: {error}")
    content = getattr(item, "content", None)
    if content is None:
        return None
    if isinstance(content, bytes):
        return content.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    return str(content).replace("\r\n", "\n").replace("\r", "\n")


async def files_from_checkout_paths(
    runtime: ManagedDeepAgentRuntime,
    paths: list[str],
) -> list[dict[str, str]]:
    """Build ``{path, old_content, new_content}`` from the sandbox checkout."""
    backend = _require_backend(runtime)
    if not paths:
        raise ValueError("changed_paths_json must list at least one edited path.")
    if not await _checkout_exists(backend):
        raise RuntimeError(
            f"No docs checkout at {DOCS_CHECKOUT_PATH}. "
            "Call ensure_docs_checkout before editing and creating the PR."
        )

    files: list[dict[str, str]] = []
    for rel_path in paths:
        clean = normalize_docs_rel_path(rel_path)
        old_content = await read_head_file(backend, clean)
        new_content = await read_working_tree_file(backend, clean)
        if new_content is None:
            raise ValueError(
                f"{clean}: working tree file is missing. Edit it under "
                f"{DOCS_CHECKOUT_PATH}/ after ensure_docs_checkout."
            )
        if old_content is None:
            old_for_pr = ""
        else:
            old_for_pr = old_content
        if old_for_pr == new_content:
            raise ValueError(
                f"{clean}: working tree matches HEAD; omit unchanged paths."
            )
        files.append(
            {
                "path": clean,
                "old_content": old_for_pr,
                "new_content": new_content,
            }
        )
    return files


@tool(parse_docstring=True)
async def ensure_docs_checkout(runtime: ManagedDeepAgentRuntime) -> str:
    """Clone or update /workspace/docs to the latest origin/main.

    Call this at the start of phase 2 (shipping) before reading or editing docs
    pages. Then edit files under /workspace/docs with the built-in filesystem
    tools. create_draft_docs_pr reads those working-tree changes by path.
    """
    info = await sync_docs_checkout(runtime)
    return json.dumps(info)
