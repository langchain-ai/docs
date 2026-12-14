#!/usr/bin/env bash
set -euo pipefail

# :snippet-start: runs-query-filter-metadata-after-sh
PROJECT_ID=$(curl -s "https://api.smith.langchain.com/api/v2/sessions?name=default&page_size=1" \
  -H "x-api-key: $LANGSMITH_API_KEY" | jq -r '.items[0].id')
# :remove-start:
[ -n "$PROJECT_ID" ] && [ "$PROJECT_ID" != "null" ] || { echo "error: could not resolve project id for \"default\"" >&2; exit 1; }
# :remove-end:

FILTER='and(eq(metadata_key, "user_id"), eq(metadata_value, "u_123"))'

curl -X POST "https://api.smith.langchain.com/api/v2/runs/query" \
  -H "x-api-key: $LANGSMITH_API_KEY" \
  -H "Content-Type: application/json" \
  -d "$(jq -n --arg pid "$PROJECT_ID" --arg f "$FILTER" '{"project_ids": [$pid], "filter": $f}')"
# :snippet-end:
