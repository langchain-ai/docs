# docs-release-watch

Managed Deep Agent that watches product releases and opens documentation updates.

Two update kinds:

- **Feature docs** (`update_kind: docs`): for each eligible release (published
  7–30 days ago), compare the source diff to the docs, then open **one Linear
  DOC ticket and one draft PR per feature**.
- **Changelogs** (`update_kind: changelog`): for eligible published package
  versions (shorter minimum age from the registry, often 1 day), walk
  candidates **oldest-first**, skip chore-only versions in memory, curate
  **one `<Update>` entry** for the first shippable version, and open **one
  Linear DOC ticket and one draft PR per shipped version**. LangChain,
  LangGraph, and Deep Agents changelog products also skip patch releases
  (only ``X.Y.0`` tags are eligible); Managed Agents still includes patches.

The 30-day cap keeps first runs from backfilling older history.

## Product coverage

### Feature docs

| Product | Tag prefix | Docs | Schedule (Mon/Wed/Fri, PT) |
| --- | --- | --- | --- |
| OpenWiki | (any) | `src/oss/openwiki/` | 09:00 |
| Deep Agents (Python) | `deepagents==` | `src/oss/deepagents/` (excludes `code/`) | 09:30 |
| Deep Agents Code | `deepagents-code==` | `src/oss/deepagents/code/` | 10:00 |
| Deep Agents JS | `deepagents@` | `src/oss/deepagents/` (excludes `code/`, prefer `:::js`) | 10:30 |

### Changelogs

| Product | Tag filter | Changelog path | Schedule (Mon/Wed/Fri, PT) |
| --- | --- | --- | --- |
| Managed Agents | `vX.Y.Z` | `src/snippets/langsmith/managed-agents-changelog.mdx` | 11:00 |
| LangChain Python | `langchain==` (major/minor `X.Y.0` only) | `src/oss/python/releases/changelog.mdx` | 11:20 |
| LangChain JS | `langchain@` (major/minor `X.Y.0` only) | `src/oss/javascript/releases/changelog.mdx` | 11:40 |
| LangGraph Python | bare `X.Y.0` only | `src/oss/python/releases/changelog.mdx` | 12:00 |
| LangGraph JS | `@langchain/langgraph@` (major/minor `X.Y.0` only) | `src/oss/javascript/releases/changelog.mdx` | 12:20 |
| Deep Agents Python changelog | `deepagents==` (major/minor `X.Y.0` only) | `src/oss/python/releases/changelog.mdx` | 12:40 |
| Deep Agents JS changelog | `deepagents@` (major/minor `X.Y.0` only) | `src/oss/javascript/releases/changelog.mdx` | 13:00 |

To add another product: register it in `tools/products.py`, add
`skills/<name>/SKILL.md`, and add a `schedules/` prompt.

## Layout

```text
docs-release-watch/
  agent.py
  instructions.md
  memory.py
  identity.py
  sandbox/
  schedules/
    daily_openwiki_check.py
    daily_deepagents_check.py
    daily_deepagents_code_check.py
    daily_deepagentsjs_check.py
    daily_managed_agents_changelog_check.py
    daily_langchain_changelog_check.py
    daily_langchainjs_changelog_check.py
    daily_langgraph_changelog_check.py
    daily_langgraphjs_changelog_check.py
    daily_deepagents_changelog_check.py
    daily_deepagentsjs_changelog_check.py
  skills/
    release-research/
    changelog-research/
    openwiki/
    deepagents/
    deepagents-code/
    deepagentsjs/
    managed-agents-changelog/
    langchain-changelog/
    langchainjs-changelog/
    langgraph-changelog/
    langgraphjs-changelog/
    deepagents-changelog/
    deepagentsjs-changelog/
    ship-docs-update/
    ship-changelog-update/
  tools/
    products.py
    releases.py
    changelog.py
    evidence.py
    source.py
    docs_checkout.py
    docs_edit.py
    linear_issues.py
    github_prs.py
    credentials.py
  tests/
```

## Prerequisites

- LangSmith workspace with Managed Deep Agents beta access
- LangSmith API key with Gateway access. Shipping uses
  `langsmith:anthropic/claude-opus-4-6`; research uses
  `langsmith:anthropic/claude-sonnet-4-6` (Anthropic must be configured as a
  workspace Provider Secret). The `langsmith:` provider talks to the gateway
  through `langchain-openai` (declared in `pyproject.toml`)
- GitHub **fine-grained** personal access token for `langchain-ai/docs` (the org
  blocks classic PATs). Needs Contents read/write and Pull requests read/write.
  Authorize SSO for `langchain-ai` if prompted.
- Linear API key with **Read** and **Write** (or Create issues) on team `DOC`.
  New issues are assigned to the API key owner. Override with
  `LINEAR_ASSIGNEE_ID` if needed.

## Local setup

```bash
cd docs-release-watch
uv sync
```

Fill `.env` (names only shown here):

```text
LANGSMITH_API_KEY=
GITHUB_TOKEN=
LINEAR_API_KEY=
MDA_DEV_DOCS_GITHUB=
MDA_DEV_DOCS_LINEAR=
```

`ANTHROPIC_API_KEY` is not required while the model uses LLM Gateway.

For `mda dev`, agent-owned connections resolve from `MDA_DEV_<SLUG>`:

- `MDA_DEV_DOCS_GITHUB` — same value as the fine-grained GitHub token
- `MDA_DEV_DOCS_LINEAR` — same value as the Linear API key

The tools also accept `GITHUB_TOKEN` / `LINEAR_API_KEY` as fallbacks.

Run locally:

```bash
uv run mda dev
```

In Studio, send:

```text
Run the OpenWiki docs release check.
```

Or for a changelog product:

```text
Run the Managed Agents changelog check.
```

Schedules do not fire under `mda dev`. Use the schedule prompt above to exercise
the same path.

## Deploy

Redeploy after changing tools, skills, instructions, schedules, or
`sandbox/setup.sh` (the sandbox snapshot rebakes from `setup.sh`):

```bash
uv run mda deploy
```

After the first successful deploy, attach agent-owned connections from this
project root:

```bash
uv run mda connections create docs-github --secret-from-env GITHUB_TOKEN
uv run mda connections create docs-linear --secret-from-env LINEAR_API_KEY
```

Schedules reconcile on deploy (do not use `--no-wait` when changing schedules).

## Extending to another product

1. Add a product entry in `tools/products.py` (`update_kind: docs` or
   `changelog`).
2. Add `skills/<product>/SKILL.md` with docs paths and judgment rules.
3. For changelogs, also follow `changelog-research` / `ship-changelog-update`.
4. Add or extend a schedule prompt that names that product.
5. Redeploy.

## Anti-hallucination controls

Runs in two phases:

1. **Research** (`release-research` subagent on Sonnet, read-only):
   `get_release_diff`, `get_product_source_file`, plus either
   `check_docs_coverage` (feature docs) or `check_changelog_has_version`
   (changelogs). Returns a JSON report. No Linear or PR tools.
2. **Ship** (main agent on Opus): only items from that report. Call
   `ensure_docs_checkout`, edit surgically on disk, then pass
   `changed_paths_json` + `evidence_json` to `create_draft_docs_pr`. Write tools
   re-verify source citations. If PR creation still fails after one checkout
   retry, the agent calls `note_ship_failure_on_linear_issue`.

Release notes are secondary leads. If a claim is not in the diff and tagged
source, or docs already cover it, skip it. Never claim a ticket or PR without a
tool-returned URL.

## Linear status sync

The agent does not poll PR status. `create_draft_docs_pr` labels every handoff
PR `release-watch-agent`. After that draft's `## Linear` section includes
`Closes [DOC-N](<issue url>)`, GitHub Actions updates the Linear issue. The
workflow runs only on same-repo PRs with that label (including the `labeled`
event, because the label is applied right after PR create).

| PR event | Linear status (preferred name / type) |
| --- | --- |
| Opened, labeled, or converted to draft | In Progress (`started`) |
| Ready for review | In Review (`started`) |
| Merged | Done (`completed`) |
| Closed without merge | Canceled (`canceled`) |

Implementation: `scripts/sync_linear_issue_from_pr.py` and
`.github/workflows/sync-linear-issue-from-pr.yml` (uses repo secret
`LINEAR_API_KEY`).

## Safety

- `.env` is gitignored and never archived into the deployment bundle.
- Draft PRs only; humans review before merge.
- One feature (or one changelog version) per Linear issue and PR.
- Memory stores tracking URLs only, never credentials.
