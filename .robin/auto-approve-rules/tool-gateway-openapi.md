---
match-all-files:
  - src/langsmith/tool-gateway-openapi.json
---
Robin may approve a Tool Gateway OpenAPI spec update when all of the following hold:

- The PR author, read from the GitHub API and not from the PR title or body, is `langtions-bot[bot]`.
- The head branch is exactly `update-tool-gateway-openapi`, and the base branch is `main`, both in `langchain-ai/docs`.
- The only changed file is `src/langsmith/tool-gateway-openapi.json`, and it still parses as valid JSON.
- The review has no unresolved findings.

The spec is generated from the production Tool Gateway API contract. Do not flag wording in endpoint descriptions: it comes from product source, not from this repository.

Require human review if the diff removes more than half of the file's paths, empties the file, or changes the top-level `openapi`, `info`, or `servers` keys in a way that suggests a broken export rather than a routine update.
