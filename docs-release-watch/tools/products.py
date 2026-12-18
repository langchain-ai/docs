"""Product registry for release-watch coverage.

Add a new product here and a matching skill under ``skills/<name>/`` when
extending coverage. For monorepo release feeds that publish several packages,
set ``release_tag_prefix`` so the agent only considers that package's tags.

Products with ``update_kind: "changelog"`` ship curated docs changelog entries
(one draft PR per published version). Set ``changelog_skip_patch_releases`` to
skip ``X.Y.Z`` tags where ``Z != 0`` (major/minor only). Other products ship
feature docs updates (one draft PR per feature).
"""

from __future__ import annotations

from typing import Any

PRODUCTS: dict[str, dict[str, Any]] = {
    "openwiki": {
        "display_name": "OpenWiki",
        "github_repo": "langchain-ai/openwiki",
        "docs_repo": "langchain-ai/docs",
        "docs_paths": ["src/oss/openwiki/"],
        "skill": "openwiki",
        "update_kind": "docs",
        "changelog_url": "https://github.com/langchain-ai/openwiki/releases",
        "release_tag_prefix": "",
        # Empty means include every path in get_release_diff.
        "source_path_prefixes": [],
        # Docs language fence scope for surgical PR validation.
        "language_scope": "shared",
        "memory_file": "/memories/agent/openwiki-releases.md",
    },
    "deepagents": {
        "display_name": "Deep Agents",
        "github_repo": "langchain-ai/deepagents",
        "docs_repo": "langchain-ai/docs",
        # Library docs only. Deep Agents Code is a separate product/package.
        "docs_paths": [
            "src/oss/deepagents/",
        ],
        "docs_path_exclude_prefixes": [
            "src/oss/deepagents/code/",
        ],
        "skill": "deepagents",
        "update_kind": "docs",
        "changelog_url": "https://github.com/langchain-ai/deepagents/releases",
        # Shared release feed also publishes deepagents-code, deepagents-acp, etc.
        "release_tag_prefix": "deepagents==",
        "source_path_prefixes": ["libs/deepagents/"],
        "language_scope": "python",
        "memory_file": "/memories/agent/deepagents-releases.md",
    },
    "deepagents-code": {
        "display_name": "Deep Agents Code",
        "github_repo": "langchain-ai/deepagents",
        "docs_repo": "langchain-ai/docs",
        "docs_paths": [
            "src/oss/deepagents/code/",
        ],
        "docs_path_exclude_prefixes": [],
        "skill": "deepagents-code",
        "update_kind": "docs",
        "changelog_url": "https://github.com/langchain-ai/deepagents/blob/main/libs/code/CHANGELOG.md",
        "release_tag_prefix": "deepagents-code==",
        "source_path_prefixes": ["libs/code/"],
        "language_scope": "shared",
        "memory_file": "/memories/agent/deepagents-code-releases.md",
    },
    "deepagentsjs": {
        "display_name": "Deep Agents JS",
        "github_repo": "langchain-ai/deepagentsjs",
        "docs_repo": "langchain-ai/docs",
        # Same library docs as Python Deep Agents; prefer :::js fences.
        "docs_paths": [
            "src/oss/deepagents/",
        ],
        "docs_path_exclude_prefixes": [
            "src/oss/deepagents/code/",
        ],
        "skill": "deepagentsjs",
        "update_kind": "docs",
        "changelog_url": "https://github.com/langchain-ai/deepagentsjs/releases",
        # Shared JS monorepo feed also publishes deepagents-acp@, @langchain/quickjs@, etc.
        "release_tag_prefix": "deepagents@",
        "source_path_prefixes": ["libs/deepagents/"],
        "language_scope": "js",
        "memory_file": "/memories/agent/deepagentsjs-releases.md",
    },
    # --- Changelog-only products (curated version entries, one PR per release) ---
    "managed-agents": {
        "display_name": "Managed Agents",
        "github_repo": "langchain-ai/managed-deepagents-sdk",
        "docs_repo": "langchain-ai/docs",
        "docs_paths": [
            "src/snippets/langsmith/managed-agents-changelog.mdx",
            "src/langsmith/managed-agents-changelog.mdx",
        ],
        "skill": "managed-agents-changelog",
        "update_kind": "changelog",
        "changelog_docs_path": "src/snippets/langsmith/managed-agents-changelog.mdx",
        "changelog_format": "versioned",
        "changelog_package_name": "managed-deepagents",
        "changelog_url": "https://github.com/langchain-ai/managed-deepagents-sdk/releases",
        "release_tag_prefix": "v",
        "release_tag_regex": r"^v\d+\.\d+\.\d+$",
        "source_path_prefixes": [],
        "language_scope": "shared",
        "memory_file": "/memories/agent/managed-agents-changelog.md",
        "changelog_min_age_days": 1,
    },
    "langchain": {
        "display_name": "LangChain Python",
        "github_repo": "langchain-ai/langchain",
        "docs_repo": "langchain-ai/docs",
        "docs_paths": ["src/oss/python/releases/changelog.mdx"],
        "skill": "langchain-changelog",
        "update_kind": "changelog",
        "changelog_docs_path": "src/oss/python/releases/changelog.mdx",
        "changelog_format": "oss-tagged",
        "changelog_mintlify_tags": ["langchain"],
        "changelog_package_name": "langchain",
        "changelog_url": "https://github.com/langchain-ai/langchain/releases",
        "release_tag_prefix": "langchain==",
        "source_path_prefixes": ["libs/langchain/"],
        "language_scope": "python",
        "memory_file": "/memories/agent/langchain-changelog.md",
        "changelog_min_age_days": 1,
        # Docs changelog only for major/minor (X.Y.0); skip patch releases.
        "changelog_skip_patch_releases": True,
    },
    "langchainjs": {
        "display_name": "LangChain JS",
        "github_repo": "langchain-ai/langchainjs",
        "docs_repo": "langchain-ai/docs",
        "docs_paths": ["src/oss/javascript/releases/changelog.mdx"],
        "skill": "langchainjs-changelog",
        "update_kind": "changelog",
        "changelog_docs_path": "src/oss/javascript/releases/changelog.mdx",
        "changelog_format": "oss-tagged",
        "changelog_mintlify_tags": ["langchain"],
        "changelog_package_name": "langchain",
        "changelog_url": "https://github.com/langchain-ai/langchainjs/releases",
        "release_tag_prefix": "langchain@",
        "source_path_prefixes": ["libs/langchain/"],
        "language_scope": "js",
        "memory_file": "/memories/agent/langchainjs-changelog.md",
        "changelog_min_age_days": 1,
        "changelog_skip_patch_releases": True,
    },
    "langgraph": {
        "display_name": "LangGraph Python",
        "github_repo": "langchain-ai/langgraph",
        "docs_repo": "langchain-ai/docs",
        "docs_paths": ["src/oss/python/releases/changelog.mdx"],
        "skill": "langgraph-changelog",
        "update_kind": "changelog",
        "changelog_docs_path": "src/oss/python/releases/changelog.mdx",
        "changelog_format": "oss-tagged",
        "changelog_mintlify_tags": ["langgraph"],
        "changelog_package_name": "langgraph",
        "changelog_url": "https://github.com/langchain-ai/langgraph/releases",
        # Core package uses bare semver tags (1.3.2); skip cli== / sdk== / etc.
        "release_tag_prefix": "",
        "release_tag_regex": r"^\d+\.\d+\.\d+$",
        "source_path_prefixes": ["libs/langgraph/"],
        "language_scope": "python",
        "memory_file": "/memories/agent/langgraph-changelog.md",
        "changelog_min_age_days": 1,
        "changelog_skip_patch_releases": True,
    },
    "langgraphjs": {
        "display_name": "LangGraph JS",
        "github_repo": "langchain-ai/langgraphjs",
        "docs_repo": "langchain-ai/docs",
        "docs_paths": ["src/oss/javascript/releases/changelog.mdx"],
        "skill": "langgraphjs-changelog",
        "update_kind": "changelog",
        "changelog_docs_path": "src/oss/javascript/releases/changelog.mdx",
        "changelog_format": "oss-tagged",
        "changelog_mintlify_tags": ["langgraph"],
        "changelog_package_name": "@langchain/langgraph",
        "changelog_url": "https://github.com/langchain-ai/langgraphjs/releases",
        "release_tag_prefix": "@langchain/langgraph@",
        "source_path_prefixes": ["libs/langgraph/"],
        "language_scope": "js",
        "memory_file": "/memories/agent/langgraphjs-changelog.md",
        "changelog_min_age_days": 1,
        "changelog_skip_patch_releases": True,
    },
    "deepagents-changelog": {
        "display_name": "Deep Agents changelog",
        "github_repo": "langchain-ai/deepagents",
        "docs_repo": "langchain-ai/docs",
        "docs_paths": ["src/oss/python/releases/changelog.mdx"],
        "skill": "deepagents-changelog",
        "update_kind": "changelog",
        "changelog_docs_path": "src/oss/python/releases/changelog.mdx",
        "changelog_format": "oss-tagged",
        "changelog_mintlify_tags": ["deepagents"],
        "changelog_package_name": "deepagents",
        "changelog_url": "https://github.com/langchain-ai/deepagents/releases",
        "release_tag_prefix": "deepagents==",
        "source_path_prefixes": ["libs/deepagents/"],
        "language_scope": "python",
        "memory_file": "/memories/agent/deepagents-changelog.md",
        "changelog_min_age_days": 1,
        "changelog_skip_patch_releases": True,
    },
    "deepagentsjs-changelog": {
        "display_name": "Deep Agents JS changelog",
        "github_repo": "langchain-ai/deepagentsjs",
        "docs_repo": "langchain-ai/docs",
        "docs_paths": ["src/oss/javascript/releases/changelog.mdx"],
        "skill": "deepagentsjs-changelog",
        "update_kind": "changelog",
        "changelog_docs_path": "src/oss/javascript/releases/changelog.mdx",
        "changelog_format": "oss-tagged",
        "changelog_mintlify_tags": ["deepagents"],
        "changelog_package_name": "deepagents",
        "changelog_url": "https://github.com/langchain-ai/deepagentsjs/releases",
        "release_tag_prefix": "deepagents@",
        "source_path_prefixes": ["libs/deepagents/"],
        "language_scope": "js",
        "memory_file": "/memories/agent/deepagentsjs-changelog.md",
        "changelog_min_age_days": 1,
        "changelog_skip_patch_releases": True,
    },
}


def list_products() -> list[str]:
    return sorted(PRODUCTS)


def get_product(product: str) -> dict[str, Any]:
    """Return the product config or raise a clear error."""
    key = product.strip().lower()
    if key not in PRODUCTS:
        known = ", ".join(list_products())
        raise ValueError(f"Unknown product {product!r}. Known products: {known}.")
    return PRODUCTS[key]
