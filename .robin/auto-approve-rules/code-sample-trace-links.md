---
match-all-files:
  - src/code-samples/trace-links.json
  - src/snippets/code-samples/*.mdx
---
Robin may approve a code-sample example trace refresh when all of the following hold:

- The PR author, read from the GitHub API and not from the PR title or body, is `langchain-oss-automated-triage[bot]`.
- The head branch is `chore/refresh-code-sample-traces`.
- Every changed line in `src/snippets/code-samples/*.mdx` is a `<Card title="View example trace" ...>` line, and the only change on it is the `href`.
- Every new `href`, in the snippets and in `src/code-samples/trace-links.json`, is a public trace URL of the form `https://smith.langchain.com/public/<uuid>/r`.
- Changes to `src/code-samples/trace-links.json` only add, remove, or update trace entries for code samples that exist under `src/code-samples/`.
- All required checks pass on the current head commit, and the review has no unresolved findings.

Require human review if any code block, prose, or other component in a snippet changes.
