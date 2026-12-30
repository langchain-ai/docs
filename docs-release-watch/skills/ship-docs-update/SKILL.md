---
name: ship-docs-update
description: Open one Linear DOC ticket and one draft docs PR for a single documentation feature, grounded in product-source evidence.
---

# Ship one docs update

Use this skill in **phase 2** when you are ready to create tracking and a draft PR for exactly one feature from a `release-research` report.

## One feature only

- One Linear issue
- One draft pull request
- One focused branch
- No unrelated edits in the same PR

If the research report lists multiple features, call this workflow once per feature. Do not invent features that research did not list. If you notice unrelated changes that should be made, leave them for a later research pass instead of shipping them now.

## Preconditions (required)

Before calling any write tool:

1. This run already has a `release-research` JSON report, and this feature appears there with `needs_docs: true`.
2. You called `ensure_docs_checkout` in this run (or since the last successful ship in this run). That clones or resets `/workspace/docs` to the latest `origin/main`.
3. You read `/workspace/docs/AGENTS.md` in full with the built-in filesystem tools (or `get_docs_file` as a fallback). That file is the style and structure authority for the PR. Do not confuse it with `/memories/agent/AGENTS.md` (hot memory status only).
4. You prepared `evidence_json` from the research report's `evidence` object (the write tools re-fetch each path at the tag and refuse if the citation is missing):

```json
{
  "source_repo": "langchain-ai/deepagentsjs",
  "source_tag": "deepagents@1.14.2",
  "items": [
    {
      "path": "libs/deepagents/src/middleware/foo.ts",
      "symbol": "offloadBinaryContent"
    }
  ]
}
```

Each item needs `path` plus `symbol` or `quote`. Empty evidence is rejected. Prefer `symbol`. If you use `quote`, it must be an exact contiguous substring from `get_product_source_file` for that path at the tag. Paraphrases of issues, release notes, or diffs fail verification.

## Steps

1. Call `ensure_docs_checkout` so `/workspace/docs` matches latest `main`.
2. Read `/workspace/docs/AGENTS.md`, then read every page you will change under `/workspace/docs/` (for example `/workspace/docs/src/oss/deepagents/customization.mdx`).
3. Edit surgically with the built-in `edit_file` (or equivalent) tools on those absolute checkout paths, following the docs repo `AGENTS.md` (frontmatter, voice, no markdown in `description`, Tabler icons, sentence-case headings, no contractions, no first person, language fences, navigation rules, and the rest of that file). Change only the sections needed for this feature. Do not rewrite the rest of the page. Do not invent content for the other language fence.
4. Create the Linear issue with `create_linear_issue`:
   - `team_key="DOC"`
   - Title: concise, feature-scoped (for example "Document OpenWiki Copilot CLI integration")
   - Description: release tag, why docs must change, files to touch, acceptance criteria
   - Pass `product`, `release_tag`, and `evidence_json`
   - The tool assigns the issue to the Linear API key owner (Naomi) automatically
5. Create the draft PR with `create_draft_docs_pr`:
   - Branch: `docs/<product>-<version>-<feature-slug>`
   - Title matches the issue scope
   - Body must include a `## Linear` section with `Closes [DOC-N](<issue url>)` (markdown hyperlink). The tool labels the PR `release-watch-agent`. A GitHub Action runs only on that label and syncs Linear status from the Closes line (draft open → In Progress, ready for review → In Review, merged → Done, closed unmerged → Canceled), so the `Closes DOC-N` link is required.
   - Pass the same `evidence_json`
   - Pass `changed_paths_json`: a JSON array of docs-relative paths you edited (for example `["src/oss/deepagents/customization.mdx"]`). The tool reads `old_content` from checkout `HEAD` and `new_content` from the working tree. Do not pass full page text as `files_json` unless the checkout path is unavailable.
6. Record the Linear URL and PR URL in product memory before starting the next feature. Call `ensure_docs_checkout` again before the next feature so the working tree is clean. Only treat the ship as successful when both tools returned a `url`.

## If evidence verification fails

When `create_linear_issue` or `create_draft_docs_pr` raises that a symbol/quote was not found:

1. Call `get_product_source_file` for the cited path at the release tag (or the correct path from the research report / diff).
2. Replace the bad item with a `symbol` that appears in that file, or a short exact `quote` copied from the tool output.
3. Retry the write tool once with the corrected `evidence_json`.
4. If you still cannot find a real citation in tagged source, skip shipping that feature and say so. Do not invent a quote.

## If `create_draft_docs_pr` fails

The tool rebases checkout edits onto live `main` when the changed hunks still apply. When it still fails (for example could not be rebased):

1. Call `ensure_docs_checkout` again (resets to latest `main`).
2. Re-apply the same surgical edit on the fresh checkout files.
3. Retry `create_draft_docs_pr` once with the same `changed_paths_json`.
4. If the retry also fails, call `note_ship_failure_on_linear_issue` with the DOC identifier and a short reason. That appends a **Ship failure** section (and the LangSmith run URL when available) to the issue so a human can debug. Leave the issue open. Do not claim the feature shipped.

## PR body template

```md
## Summary
- <one sentence on the docs change>
- Triggered by <product> <release tag>

## Linear
Closes [DOC-<number>](<issue url>)

## Source evidence
- Repo: `<owner>/<repo>`
- Tag: `<release tag>`
- `<path>`: `<symbol or short quote>`

## Test plan
- [ ] Preview the changed pages
- [ ] Confirm claims against the cited product source at the tag
- [ ] Run `make lint_prose FILES="<changed mdx paths>"` when possible
```

The write tools append a Source evidence section when the body omits one. Prefer writing it yourself so the citations stay next to the summary.

## Do not

- Bundle multiple features into one issue or PR
- Ship before calling the `release-research` subagent in this run
- Ship a feature that is not in the research report
- Draft docs without reading the docs repo `AGENTS.md` in this run
- Draft from release notes without reading product source at the tag
- Pass full page contents through `files_json` when the checkout is available (use `changed_paths_json` instead)
- Ship without `evidence_json` that points at product source at the tag
- Modify `docs-release-watch/` in the docs PR
- Put secrets, tokens, or `.env` contents into issues or PRs
- Mark the PR ready for review; leave it as a draft
- Edit `:::python` sections for a JS-only feature, or `:::js` for a Python-only feature
- Claim success without a tool-returned Linear URL and PR URL
