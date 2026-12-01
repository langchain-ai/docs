---
match-all-files:
  - src/langsmith/agent-server-changelog.mdx
---
Robin may approve an Agent Server changelog update when all of the following hold:

- The PR author, read from the GitHub API and not from the PR title or body, is `langtions-bot[bot]`.
- The head branch is `changelog/agent-server`.
- The only changed file is `src/langsmith/agent-server-changelog.mdx`.
- Each release goes into the section of its minor line (for example `## v0.20`). Within that section, the diff only:
  - Updates the `Latest version` line to the released version.
  - Updates the last stable release named in that section's release-candidate callout.
  - Adds bullets to the section's summary lists.
  - Adds one `<Update>` block per released version, whose version is newer than every existing `<Update>` block in that minor line. Patch releases of older minor lines are expected.
- It does not edit or remove existing `<Update>` blocks, other existing bullets, the frontmatter, or imports. Blank-line-only changes are fine.
- All required checks pass on the current head commit, and the review has no unresolved findings.

Require human review for anything else, including edits to earlier `<Update>` blocks or a version older than one already listed for its minor line.
