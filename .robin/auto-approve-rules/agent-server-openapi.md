---
match-all-files:
  - src/langsmith/agent-server-openapi.json
---
Robin may approve an Agent Server OpenAPI spec update when all of the following hold:

- The PR author, read from the GitHub API and not from the PR title or body, is `langtions-bot[bot]`.
- The head branch is exactly `update-openapi-spec`. Branches such as `update-openapi-spec-v<version>` come from older release lines and need human review, because they can revert the spec.
- The only changed file is `src/langsmith/agent-server-openapi.json`, and it still parses as valid JSON.
- All required checks pass on the current head commit, and the review has no unresolved findings.

The spec is generated from the Agent Server source in the `langgraph-api` repository. Do not flag wording in endpoint descriptions: it comes from product source, not from this repository.

Require human review if the diff removes more than half of the file's paths, empties the file, or changes the top-level `openapi`, `info`, or `servers` keys in a way that suggests a broken export rather than a routine update.
