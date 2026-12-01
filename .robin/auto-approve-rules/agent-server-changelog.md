---
match-all-files:
  - src/langsmith/agent-server-changelog.mdx
---
Robin may approve an Agent Server changelog update when all of the following hold:

- The PR author, read from the GitHub API and not from the PR title or body, is `langtions-bot[bot]`.
- The head branch is `changelog/agent-server`.
- The only changed file is `src/langsmith/agent-server-changelog.mdx`.
- The diff only adds new release entries. It does not edit or remove existing entries, the frontmatter, or imports.
- Every added version heading is newer than the latest version already on the page.
- All required checks pass on the current head commit, and the review has no unresolved findings.

Require human review for anything else, including edits to earlier entries.
