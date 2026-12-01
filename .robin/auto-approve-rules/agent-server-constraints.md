---
match-all-files:
  - src/langsmith/setup-app-requirements-txt.mdx
  - src/langsmith/setup-pyproject.mdx
---
Robin may approve an Agent Server dependency constraints update when all of the following hold:

- The PR author, read from the GitHub API and not from the PR title or body, is `langtions-bot[bot]`.
- The head branch is exactly `update-constraints`. Branches such as `update-constraints-v<version>` come from patch releases of older lines and need human review.
- Every changed line is a package requirement inside the dependency list code block (for example `langgraph>=1.2.6,<2`). Only the version specifier changes; the package name stays the same.
- No changed specifier lowers an existing lower or upper bound.
- Both files receive the same constraint changes.
- Each new specifier is a valid PEP 440 version specifier, and every version it names exists on PyPI for that package.
- All required checks pass on the current head commit, and the review has no unresolved findings.

Require human review if the diff lowers a bound, adds or removes a package, changes prose or frontmatter, or makes the two files disagree.
