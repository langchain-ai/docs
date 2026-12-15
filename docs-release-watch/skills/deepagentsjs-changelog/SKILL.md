---
name: deepagentsjs-changelog
description: Curate Deep Agents JS library version entries for the OSS JavaScript releases changelog.
---

# Deep Agents JS changelog skill

Use this skill when the product is `deepagentsjs-changelog`
(`langchain-ai/deepagentsjs`, tags `deepagents@...`).

This is the **changelog** twin of the `deepagentsjs` feature-docs product.
Do not edit library how-to pages here; only
`src/oss/javascript/releases/changelog.mdx`. Only major/minor
`deepagents@X.Y.0` tags are eligible (patch releases are skipped).

## Sources of truth

- Releases: `langchain-ai/deepagentsjs` tags starting with `deepagents@`
- Docs path: `src/oss/javascript/releases/changelog.mdx`
- Format: **oss-tagged** with `tags={["deepagents"]}`
- Package heading name: `deepagents`
- Docs style authority: `/workspace/docs/AGENTS.md`

## Entry shape

```mdx
<Update label="Dec 1, 2026" tags={["deepagents"]} rss={{ title: "Dec 1, 2026 - deepagents" }}>
    ## `deepagents` v1.14.2

    - **[Feature name](/oss/deepagents/...)**: One or two sentences grounded in tagged source.
</Update>
```

## Workflow

1. Research via `changelog-research`.
2. Ship with `ship-changelog-update` when `needs_changelog` is true.
3. Record the tag in `/memories/agent/deepagentsjs-changelog.md`.
