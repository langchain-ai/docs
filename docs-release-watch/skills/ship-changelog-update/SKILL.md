---
name: ship-changelog-update
description: Open one Linear DOC ticket and one draft docs PR that prepends a single curated changelog Update block for one published package version.
---

# Ship one changelog update

Use this skill in **phase 2** when the research report has
`update_kind: "changelog"` and `needs_changelog: true`.

## One version only

- One Linear issue
- One draft pull request
- One focused branch
- Exactly one new `<Update>` block for that version

Do not bundle multiple versions. Do not mix feature-docs edits into the same PR.

## Preconditions (required)

Before calling any write tool:

1. This run already has a changelog research report with `needs_changelog: true`
   and a filled `entry` plus `evidence`.
2. You called `check_changelog_has_version` (or research did) and the version is
   not already documented.
3. You called `ensure_docs_checkout` in this run so `/workspace/docs` matches
   latest `origin/main`.
4. You read `/workspace/docs/AGENTS.md` in full with the built-in filesystem
   tools. That file is the style authority. Do not confuse it with
   `/memories/agent/AGENTS.md`.
5. You prepared `evidence_json` from the research report's `evidence` object.

## Steps

1. Call `ensure_docs_checkout`.
2. Read `/workspace/docs/AGENTS.md`, then open the file at
   `changelog_docs_path` under `/workspace/docs/`.
3. Prepend one `<Update>` block at the top of the entries (after any page-level
   frontmatter / Callout / import on wrapper pages; for snippet-only files,
   prepend at the start of the file). Match the format in the product skill:
   - **versioned** (Managed Agents): `label` is the bare version;
     include `## {version}`, `**Released:** YYYY-MM-DD`, and section headings
     from `entry.sections`.
   - **oss-tagged** (OSS releases changelog): `label` is a human date;
     set `tags={...}` from `entry.mintlify_tags`; heading like
     `## \`{package}\` v{version}`; bullets from `entry.bullets`.
4. Escape MDX carefully: use `{'{'}` / `{'}'}` or other existing page patterns
   when braces would break JSX. Do not invent links; only link paths that
   already exist in docs when research named them.
5. Create the Linear issue with `create_linear_issue`:
   - `team_key="DOC"`
   - Title: `Changelog: {display_name} {version}`
   - Description: tag, why the entry is needed, path touched, acceptance
     criteria (entry present, RSS title correct, no duplicate version)
   - Pass `product`, `release_tag`, and `evidence_json`
6. Create the draft PR with `create_draft_docs_pr`:
   - Branch: `docs/changelog-{product}-{version}`
   - Title matches the issue
   - Body includes `## Linear` with `Closes [DOC-N](<issue url>)`
   - Pass the same `evidence_json`
   - Pass `changed_paths_json` with the single `changelog_docs_path` (and the
     wrapper page only if you truly edited it)
7. Record the shipped tag, Linear URL, and PR URL in the product `memory_file`.
   Also append every `skipped_versions` entry from the research report as
   `status: skipped` with the reason, so the next run does not re-triage them.
   Only treat the ship as successful when both tools returned a `url`.

## If evidence verification fails

1. Call `get_product_source_file` for the cited path at the tag.
2. Replace the bad item with a real `symbol` or exact `quote`.
3. Retry once. If you still cannot cite tagged source, skip shipping and say so.

## If `create_draft_docs_pr` fails

1. Call `ensure_docs_checkout` again.
2. Re-apply the same prepend on the fresh checkout file.
3. Retry `create_draft_docs_pr` once.
4. If it still fails, call `note_ship_failure_on_linear_issue` and leave the
   issue open.

## PR body template

```md
## Summary
- Add docs changelog entry for <product> <version>
- Triggered by release tag <tag>

## Linear
Closes [DOC-<number>](<issue url>)

## Source evidence
- Repo: `<owner>/<repo>`
- Tag: `<release tag>`
- `<path>`: `<symbol or short quote>`

## Test plan
- [ ] Preview the changelog page / RSS title
- [ ] Confirm the version is not duplicated
- [ ] Spot-check bullets against the cited source at the tag
- [ ] Run `make lint_prose FILES="<changelog path>"` when possible
```

## Do not

- Ship before a changelog research report for this run
- Ship when `already_documented` is true
- Dump raw upstream CHANGELOG or release-note markdown unchanged
- Edit Cloud / Fleet / self-hosted / agent-server generated changelogs
- Modify `docs-release-watch/` in the docs PR
- Put secrets into issues or PRs
- Mark the PR ready for review; leave it as a draft
- Claim success without tool-returned Linear and PR URLs
