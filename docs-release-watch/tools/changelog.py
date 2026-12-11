"""Helpers for curated docs changelog updates."""

from __future__ import annotations

import json
import re

from langchain.tools import tool

from tools.credentials import github_token
from tools.github_prs import fetch_docs_file_content
from tools.products import get_product
from tools.releases import version_from_tag


def changelog_mentions_version(text: str, version: str) -> bool:
    """Return True when the docs changelog already covers ``version``."""
    ver = version.strip().lstrip("v")
    if not ver:
        return False
    if re.search(rf'<Update\s+label="{re.escape(ver)}"', text):
        return True
    if re.search(rf"## `{re.escape(ver)}`", text):
        return True
    if re.search(rf"## {re.escape(ver)}\b", text):
        return True
    # OSS releases changelog headings: ## `langchain` v1.6.0
    if re.search(rf"## `[^\n`]+` v{re.escape(ver)}\b", text):
        return True
    return False


@tool(parse_docstring=True)
async def check_changelog_has_version(product: str, tag: str) -> str:
    """Check whether the docs changelog already has an entry for this release.

    Reads the product's ``changelog_docs_path`` from docs ``main``. Use this
    before shipping a changelog PR so you do not duplicate a version.

    Args:
        product: Product key with ``update_kind: "changelog"``.
        tag: GitHub release tag (for example ``v0.11.1`` or ``langchain==1.6.0``).
    """
    config = get_product(product)
    if config.get("update_kind") != "changelog":
        raise ValueError(
            f"Product {product!r} is not a changelog product "
            f"(update_kind={config.get('update_kind')!r})."
        )
    path = str(config.get("changelog_docs_path") or "").strip()
    if not path:
        raise ValueError(f"Product {product!r} has no changelog_docs_path.")

    version = version_from_tag(tag, config)
    token = await github_token()
    content = await fetch_docs_file_content(path, token=token, ref="main")
    if content is None:
        return json.dumps(
            {
                "product": product,
                "tag": tag,
                "version": version,
                "changelog_docs_path": path,
                "exists": False,
                "already_documented": False,
                "reason": f"{path} is missing on docs main.",
            }
        )

    already = changelog_mentions_version(content, version)
    return json.dumps(
        {
            "product": product,
            "tag": tag,
            "version": version,
            "changelog_docs_path": path,
            "exists": True,
            "already_documented": already,
            "reason": (
                f"Found an entry for {version}."
                if already
                else f"No entry for {version} yet."
            ),
        }
    )
