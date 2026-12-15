---
name: deepagents-changelog
description: Curate Deep Agents Python library version entries for the OSS Python releases changelog.
---

# Deep Agents Python changelog skill

Use this skill when the product is `deepagents-changelog`
(`langchain-ai/deepagents`, tags `deepagents==...`).

This is the **changelog** twin of the `deepagents` feature-docs product.
Do not edit library how-to pages here; only
`src/oss/python/releases/changelog.mdx`. Only major/minor `deepagents==X.Y.0`
tags are eligible (patch releases are skipped).

## Sources of truth

- Releases: `langchain-ai/deepagents` tags starting with `deepagents==`
  (not `deepagents-code==` or other packages)
- Docs path: `src/oss/python/releases/changelog.mdx`
- Format: **oss-tagged** with `tags={["deepagents"]}`
- Package heading name: `deepagents`
- Docs style authority: `/workspace/docs/AGENTS.md`

## Entry shape

```mdx
<Update label="Dec 1, 2026" tags={["deepagents"]} rss={{ title: "Dec 1, 2026 - deepagents" }}>
    ## `deepagents` v0.7.24

    - **[Feature name](/oss/deepagents/...)**: One or two sentences grounded in tagged source.
</Update>
```

## Workflow

1. Research via `changelog-research`.
2. Ship with `ship-changelog-update` when `needs_changelog` is true.
3. Record the tag in `/memories/agent/deepagents-changelog.md`.
