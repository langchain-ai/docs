"""Helpers for curated docs changelog updates."""

from __future__ import annotations

import json
import re

from langchain.tools import tool

from tools.credentials import github_token
from tools.github_prs import fetch_docs_file_content
from tools.products import get_product
from tools.releases import version_from_tag

# Reject prerelease / patch suffixes so v1.9.0 does not match v1.9.0-alpha.0.
_VERSION_BOUNDARY = r"(?![\w.-])"


def changelog_mentions_version(
    text: str,
    version: str,
    *,
    changelog_format: str = "versioned",
    package_name: str = "",
) -> bool:
    """Return True when the docs changelog already covers ``version``.

    For ``oss-tagged`` shared pages, match only the product's package heading
    (``## `{package}` v{version}``). For ``versioned`` pages, match the bare
    Update label / heading.
    """
    ver = version.strip().lstrip("v")
    if not ver:
        return False
    fmt = (changelog_format or "versioned").strip().lower()
    if fmt == "oss-tagged":
        package = package_name.strip()
        if not package:
            return False
        return (
            re.search(
                rf"## `{re.escape(package)}` v{re.escape(ver)}{_VERSION_BOUNDARY}",
                text,
            )
            is not None
        )

    if re.search(rf'<Update\s+label="{re.escape(ver)}"', text):
        return True
    if re.search(rf"## `{re.escape(ver)}`{_VERSION_BOUNDARY}", text):
        return True
    if re.search(rf"## {re.escape(ver)}{_VERSION_BOUNDARY}", text):
        return True
    return False


@tool(parse_docstring=True)
async def check_changelog_has_version(product: str, tag: str) -> str:
    """Check whether the docs changelog already has an entry for this release.

    Reads the product's ``changelog_docs_path`` from docs ``main``. Use this
    before shipping a changelog PR so you do not duplicate a version. On shared
    OSS changelog pages, matching is scoped to ``changelog_package_name``.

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
    changelog_format = str(config.get("changelog_format") or "versioned")
    package_name = str(config.get("changelog_package_name") or "")
    token = await github_token()
    content = await fetch_docs_file_content(path, token=token, ref="main")
    if content is None:
        return json.dumps(
            {
                "product": product,
                "tag": tag,
                "version": version,
                "package_name": package_name,
                "changelog_format": changelog_format,
                "changelog_docs_path": path,
                "exists": False,
                "already_documented": False,
                "reason": f"{path} is missing on docs main.",
            }
        )

    already = changelog_mentions_version(
        content,
        version,
        changelog_format=changelog_format,
        package_name=package_name,
    )
    return json.dumps(
        {
            "product": product,
            "tag": tag,
            "version": version,
            "package_name": package_name,
            "changelog_format": changelog_format,
            "changelog_docs_path": path,
            "exists": True,
            "already_documented": already,
            "reason": (
                f"Found an entry for {package_name or product} {version}."
                if already
                else f"No entry for {package_name or product} {version} yet."
            ),
        }
    )
