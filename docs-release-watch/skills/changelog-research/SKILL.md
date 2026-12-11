---
name: changelog-research
description: Investigate an eligible package release and draft one curated docs changelog entry. Read-only. Returns a changelog research report; does not open tickets or PRs.
---

# Changelog research (read-only)

Use this skill inside the `release-research` subagent when the product's
`update_kind` is `changelog`. You investigate. You do not ship.

## Goal

For one changelog product, decide whether the eligible published version needs
a new docs changelog entry, and draft that single entry with citations from the
product repo at the release tag.

One version = one entry. Do not split a release into multiple features for
separate PRs.

## Steps

1. Call `list_watched_products` or use the product key from the prompt. Confirm
   `update_kind` is `changelog`.
2. Call `get_eligible_release` for the product with defaults. Changelog products
   use `changelog_min_age_days` from the registry and return
   `candidates_in_window` **oldest-first** (`selection_policy: oldest_first`).
   Stop if the list is empty.
3. Walk `candidates_in_window` from oldest to newest. For each tag:
   - Skip if product memory already tracks that tag as shipped.
   - Call `check_changelog_has_version` for that product and tag. Skip when
     `already_documented` is true.
   - The first remaining tag is the version to curate this run. Ship only that
     one version (later schedules pick up the next undocumented candidate).
4. If every candidate is documented or tracked, return
   `needs_changelog: false` and stop.
5. Call `get_release_diff` for the chosen tag (omit `base_tag`). Treat commits
   and changed files as the primary signal.
6. Call `get_release_notes` as secondary context. Notes are leads, not ground
   truth. Prefer user-facing Features / Fixes / Breaking changes; drop chores,
   dependency bumps, and internal-only noise unless they change documented
   behavior.
7. Confirm important claims with `get_product_source_file` at the head tag.
   Build `evidence` that will pass the write-tool verification gate.
8. Load the matching product skill for format rules (`versioned` vs
   `oss-tagged`, section names, mintlify tags).
9. Return one JSON research report. Do not call Linear or PR tools.

## Research report format

```json
{
  "product": "managed-agents",
  "update_kind": "changelog",
  "head_tag": "v0.11.1",
  "version": "0.11.1",
  "base_tag": "v0.11.0",
  "already_documented": false,
  "needs_changelog": true,
  "changelog_docs_path": "src/snippets/langsmith/managed-agents-changelog.mdx",
  "changelog_format": "versioned",
  "entry": {
    "label": "0.11.1",
    "rss_title": "2026-12-11 - Managed Agents 0.11.1",
    "released": "2026-12-11",
    "mintlify_tags": [],
    "heading": "0.11.1",
    "sections": {
      "Features": [
        "**mda**: Link to Studio chat after deploy"
      ],
      "Fixes": [
        "**mda**: Stage files from forwarded Slack messages"
      ]
    },
    "bullets": []
  },
  "evidence": {
    "source_repo": "langchain-ai/managed-deepagents-sdk",
    "source_tag": "v0.11.1",
    "items": [
      {
        "path": "README.md",
        "quote": "exact contiguous substring from get_product_source_file"
      }
    ]
  },
  "skipped": [
    {
      "name": "chore: bump deps",
      "reason": "No user-facing docs impact."
    }
  ]
}
```

For `oss-tagged` products, put user-facing items in `entry.bullets` (and leave
`sections` empty or omit it). Set `mintlify_tags` from the product registry
(`changelog_mintlify_tags`). Use a human date label matching neighboring
entries on that page (for example `Dec 10, 2026`).

### Evidence rules

Same as feature docs: prefer `symbol` over `quote`. Quotes must be exact
substrings from `get_product_source_file`. Never paraphrase release notes into
`quote`.

Set `needs_changelog` to false when the version is already on the docs page,
when memory shows it shipped, or when the release has no user-facing items
worth documenting.

## Do not

- Open Linear issues or draft PRs
- Invent APIs, flags, or behavior that are not in tagged source or the diff
- Dump the raw GitHub release body into the docs entry
- Bundle multiple versions into one report
- Recommend a changelog entry for pure refactors or dependency-only bumps
