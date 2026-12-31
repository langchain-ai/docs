---
name: managed-agents-changelog
description: Curate Managed Agents version entries for the docs Managed Agents changelog when managed-deepagents publishes to PyPI and npm.
---

# Managed Agents changelog skill

Use this skill when the product is `managed-agents`
(`langchain-ai/managed-deepagents-sdk`, tags matching `^v\d+\.\d+\.\d+$`).

This product ships **changelog** updates only (`update_kind: changelog`), not
feature-docs PRs. Entries land when a version is published, not when a PR merges.

## Sources of truth

- Releases: GitHub `langchain-ai/managed-deepagents-sdk` via
  `get_eligible_release` / `get_release_notes` / `get_release_diff`
- Docs path to edit: `src/snippets/langsmith/managed-agents-changelog.mdx`
- Wrapper page (usually leave alone): `src/langsmith/managed-agents-changelog.mdx`
- Format: **versioned** (`changelog_format: versioned`)
- Docs style authority: `/workspace/docs/AGENTS.md`

## Entry shape

Prepend at the top of the snippet:

```mdx
<Update label="0.11.1" rss={{ title: "2026-12-11 - Managed Agents 0.11.1" }}>
## 0.11.1

**Released:** 2026-12-11

## Features

- **mda**: Short user-facing summary

## Fixes

- **mda**: Short user-facing summary

</Update>
```

Use only sections that have items (Features, Fixes, Performance, Breaking,
Experimental, and so on). Keep area prefixes (`**mda**:`, `**sandbox**:`) when
the upstream notes use them. Drop chores and dependency-only noise.

## Workflow

1. Research via `changelog-research` (through the `release-research` subagent).
2. If `needs_changelog` is false, stop.
3. Load `ship-changelog-update` and ship the single version entry.
4. Append the tag, Linear URL, and PR URL to
   `/memories/agent/managed-agents-changelog.md`.

## Memory format

```md
# Managed Agents changelog tracking

## v0.11.0
- status: skipped
- reason: Dependency-only bump; no user-facing docs impact.

## v0.11.1
- status: shipped
- linear: https://linear.app/...
- pr: https://github.com/langchain-ai/docs/pull/...
```
