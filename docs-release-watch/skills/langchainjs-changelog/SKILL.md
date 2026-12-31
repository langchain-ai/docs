---
name: langchainjs-changelog
description: Curate LangChain JS version entries for the OSS JavaScript releases changelog.
---

# LangChain JS changelog skill

Use this skill when the product is `langchainjs`
(`langchain-ai/langchainjs`, tags `langchain@...`).

Changelog only (`update_kind: changelog`). One draft PR per published
major/minor `langchain@X.Y.0` version (patch releases are not eligible).

## Sources of truth

- Releases: `langchain-ai/langchainjs` tags starting with `langchain@`
- Docs path: `src/oss/javascript/releases/changelog.mdx`
- Format: **oss-tagged** with `tags={["langchain"]}` (add `@langchain/core` only
  when the entry is primarily about that package, matching nearby entries)
- Package heading name: usually `langchain` or `@langchain/core` as appropriate
- Docs style authority: `/workspace/docs/AGENTS.md`

## Entry shape

```mdx
<Update label="Nov 11, 2026" tags={["langchain"]} rss={{ title: "Nov 11, 2026 - langchain" }}>
    ## `langchain` v1.6.0

    - **[Feature name](/oss/langchain/...)**: One or two sentences grounded in tagged source.
</Update>
```

## Workflow

1. Research via `changelog-research`.
2. Ship with `ship-changelog-update` when `needs_changelog` is true.
3. Record the tag in `/memories/agent/langchainjs-changelog.md`.
