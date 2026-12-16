---
name: langgraph-changelog
description: Curate LangGraph Python core version entries for the OSS Python releases changelog.
---

# LangGraph Python changelog skill

Use this skill when the product is `langgraph`
(`langchain-ai/langgraph`, bare semver tags like `1.3.2`).

Changelog only (`update_kind: changelog`). Only major/minor `X.Y.0` tags are
eligible (patch releases are skipped). Ignore monorepo tags such as `cli==`,
`sdk==`, and `checkpoint*`.

## Sources of truth

- Releases: `langchain-ai/langgraph` tags matching `^\d+\.\d+\.\d+$`
- Docs path: `src/oss/python/releases/changelog.mdx`
- Format: **oss-tagged** with `tags={["langgraph"]}`
- Package heading name: `langgraph`
- Docs style authority: `/workspace/docs/AGENTS.md`

## Entry shape

```mdx
<Update label="Dec 1, 2026" tags={["langgraph"]} rss={{ title: "Dec 1, 2026 - langgraph" }}>
    ## `langgraph` v1.3.2

    - **[Feature name](/oss/langgraph/...)**: One or two sentences grounded in tagged source.
</Update>
```

## Workflow

1. Research via `changelog-research`.
2. Ship with `ship-changelog-update` when `needs_changelog` is true.
3. Record the tag in `/memories/agent/langgraph-changelog.md`.
