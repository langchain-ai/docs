---
name: langgraphjs-changelog
description: Curate LangGraph JS version entries for the OSS JavaScript releases changelog.
---

# LangGraph JS changelog skill

Use this skill when the product is `langgraphjs`
(`langchain-ai/langgraphjs`, tags `@langchain/langgraph@...`).

Changelog only (`update_kind: changelog`). One draft PR per published
major/minor `@langchain/langgraph@X.Y.0` version (patch releases are not
eligible). Ignore sibling packages in the same feed.

## Sources of truth

- Releases: `langchain-ai/langgraphjs` tags starting with `@langchain/langgraph@`
- Docs path: `src/oss/javascript/releases/changelog.mdx`
- Format: **oss-tagged** with `tags={["langgraph"]}`
- Package heading name: `@langchain/langgraph`
- Docs style authority: `/workspace/docs/AGENTS.md`

## Entry shape

```mdx
<Update label="Dec 1, 2026" tags={["langgraph"]} rss={{ title: "Dec 1, 2026 - @langchain/langgraph" }}>
    ## `@langchain/langgraph` v1.7.10

    - **[Feature name](/oss/langgraph/...)**: One or two sentences grounded in tagged source.
</Update>
```

## Workflow

1. Research via `changelog-research`.
2. Ship with `ship-changelog-update` when `needs_changelog` is true.
3. Record the tag in `/memories/agent/langgraphjs-changelog.md`.
