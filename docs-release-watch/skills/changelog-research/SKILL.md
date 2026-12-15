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
   When `changelog_skip_patch_releases` is true, only major/minor `X.Y.0`
   versions are eligible (patches are omitted). Stop if the list is empty.
3. Walk `candidates_in_window` from oldest to newest until you find **one**
   shippable version (or exhaust the list). For each tag:
   - If product memory already tracks that tag (shipped **or** skipped),
     continue to the next tag.
   - Call `check_changelog_has_version` for that product and tag. If
     `already_documented` is true, continue to the next tag.
   - Triage whether the release has user-facing items worth a docs entry:
     call `get_release_diff` (omit `base_tag`) and use `get_release_notes` only
     as leads. Pure refactors, dependency-only bumps, and chore-only patches
     are **not** shippable.
   - If not shippable, append `{ "tag", "version", "reason" }` to
     `skipped_versions` and **continue** to the next candidate. Do not stop the
     walk on a rejected version (that would stall newer releases).
   - If shippable, that tag is the version to curate this run. Stop the walk.
     Later schedules pick up further undocumented candidates.
4. If no shippable candidate remains, return `needs_changelog: false` with the
   full `skipped_versions` list (so the main agent can record them in memory)
   and stop.
5. For the chosen shippable tag, confirm important claims with
   `get_product_source_file` at the head tag. Build `evidence` that will pass
   the write-tool verification gate.
6. Load the matching product skill for format rules (`versioned` vs
   `oss-tagged`, section names, mintlify tags).
7. Return one JSON research report. Include every tag you rejected this run
   under `skipped_versions`. Do not call Linear or PR tools.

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
  "skipped_versions": [
    {
      "tag": "v0.11.0",
      "version": "0.11.0",
      "reason": "Dependency-only bump; no user-facing docs impact."
    }
  ],
  "skipped": [
    {
      "name": "chore: bump deps",
      "reason": "No user-facing docs impact."
    }
  ]
}
```

`skipped_versions` is required whenever you reject one or more tags during the
walk (including when `needs_changelog` is false). The main agent records those
tags in product memory as skipped so the next run does not stall on them.

For `oss-tagged` products, put user-facing items in `entry.bullets` (and leave
`sections` empty or omit it). Set `mintlify_tags` from the product registry
(`changelog_mintlify_tags`). Use a human date label matching neighboring
entries on that page (for example `Dec 10, 2026`).

### Evidence rules

Same as feature docs: prefer `symbol` over `quote`. Quotes must be exact
substrings from `get_product_source_file`. Never paraphrase release notes into
`quote`.

Set `needs_changelog` to false only when every candidate in the window is
already documented, already tracked in memory, or was added to
`skipped_versions` as not worth an entry. Never stop after rejecting a single
chore-only version while newer candidates remain.

Still recommend no entry for pure refactors or dependency-only bumps; put those
tags in `skipped_versions` and keep walking.

## Do not

- Open Linear issues or draft PRs
- Invent APIs, flags, or behavior that are not in tagged source or the diff
- Dump the raw GitHub release body into the docs entry
- Bundle multiple shippable versions into one report (one shippable version per
  run; skipped versions may be many)
- Stall the oldest-first walk on a version you judged not worth documenting
- Recommend a changelog entry for pure refactors or dependency-only bumps
