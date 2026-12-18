---
name: langchain-changelog
description: Curate LangChain Python version entries for the OSS Python releases changelog.
---

# LangChain Python changelog skill

Use this skill when the product is `langchain`
(`langchain-ai/langchain`, tags `langchain==...`).

Changelog only (`update_kind: changelog`). One draft PR per published
major/minor `langchain==X.Y.0` version (patch releases are not eligible).

## Sources of truth

- Releases: `langchain-ai/langchain` tags starting with `langchain==`
- Docs path: `src/oss/python/releases/changelog.mdx`
- Format: **oss-tagged** with `tags={["langchain"]}`
- Package heading name: `langchain`
- Docs style authority: `/workspace/docs/AGENTS.md`

## Entry shape

Match neighboring entries on the page. Example:

```mdx
<Update label="Dec 10, 2026" tags={["langchain"]} rss={{ title: "Dec 10, 2026 - langchain" }}>
    ## `langchain` v1.6.0

    - **[Feature name](/oss/langchain/...)**: One or two sentences grounded in tagged source.
</Update>
```

Prefer linking to existing docs pages when research names a real path. Do not
invent anchors. Skip internal refactors and dependency-only bumps.

## Workflow

1. Research via `changelog-research`.
2. Ship with `ship-changelog-update` when `needs_changelog` is true.
3. Record the tag in `/memories/agent/langchain-changelog.md`.
