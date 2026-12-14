---
type: publication workflow
title: Weekly Changelog Publication
description: Weekly LangSmith Cloud and Fleet changelog proposal pipeline from merged pull requests through model-assisted classification, Datadog rollout holds, encrypted state, public-content checks, Vale, review, and auto-merge.
tags: [langsmith, changelog, publication, github-actions, release-management]
verified:
  - by: openwiki/0.4.3
    at: 2026-12-14T08:08:11.236Z
sources:
  - id: openwiki-source-5e9ca8e4c3cab7d91998bc9e
    resource: repo://.github/workflows/changelog-weekly.yml
  - id: openwiki-source-61d34d641b5e82a688f99c5b
    resource: repo://.robin/auto-approve-rules/weekly-changelog.md
  - id: openwiki-source-025c5762dd0d95eed99ef36d
    resource: repo://scripts/changelog_pipeline.py
  - id: openwiki-source-fa345f5b82e4b995e2e1280e
    resource: repo://tests/unit_tests/test_changelog_pipeline.py
generated: { by: "openwiki/0.4.3", at: "2026-12-14T08:08:11.236Z" }
---

# Weekly Changelog Publication

The weekly pipeline proposes updates to `src/langsmith/changelog.mdx` and `src/snippets/langsmith/fleet-changelog.mdx`; it does not publish directly. Publication occurs when the generated review pull request is accepted and merged. Cloud and Fleet receive separate RSS-enabled `<Update>` blocks. The separate `selfhosted` command prepares one Helm release's notes and does not insert them into the self-hosted changelog.

## Entry point and review boundary

`.github/workflows/changelog-weekly.yml` runs at 13:00 UTC on Monday, or by manual dispatch. The default window is Monday-to-Monday for the week that ended on the most recent Monday. Its end is exclusive, so a PR merged on the boundary Monday belongs to the next week. Manual `since` and `until` values must both be present and use `YYYY-MM-DD`.

The job runs:

```bash
uv run python scripts/changelog_pipeline.py weekly --out "$RUNNER_TEMP/changelog"
```

It adds `--since` and `--until` for an explicit window and `--write` unless `dry_run` is selected. Write mode returns successfully without changes when either target already contains the computed week label, making a rerun after insertion a no-op rather than a duplicate.

```mermaid
sequenceDiagram
    participant Actions as GitHub Actions
    participant Pipeline as changelog_pipeline.py
    participant GitHub as langchainplus GitHub API
    participant Models as Anthropic or claude CLI
    participant Datadog as Datadog API
    participant Repo as Docs repository
    Actions->>Pipeline: weekly window and optional --write
    Pipeline->>Models: preflight when API key is configured
    Pipeline->>GitHub: read quota, closed merged PRs, and files
    GitHub-->>Pipeline: bounded PR records and diffs
    Pipeline->>Models: classify and write structured results
    Pipeline->>Datadog: refresh production flag inventory
    Pipeline->>Models: group, write, and safely rewrite entries
    Pipeline->>Repo: render candidates and encrypted held state
    Actions->>Repo: Vale, commit dated branch, open or update review PR
    Repo-->>Actions: Robin approval and required checks
    Actions->>Repo: auto-merge eligible review PR
```

*This sequence shows collection, model, rollout, rendering, review, and auto-merge boundaries; the pipeline itself never merges the PR.*

Before a non-dry run, the workflow verifies that its dated branch can be pushed and skips it if the branch contains commits not authored by `github-actions[bot]`. Runs are serialized in the `changelog-weekly` concurrency group without cancelling an in-progress run, and the job has a 90-minute timeout. A GitHub App token is used for checkout, branch pushes, and PR operations because a PR opened with `GITHUB_TOKEN` would not trigger pull-request workflows.

Robin may approve only the expected automated author (`langchain-oss-automated-triage[bot]`), the dated `changelog/weekly-YYYY-MM-DD` branch, a diff that adds one new dated section without changing earlier sections/frontmatter/imports, valid repository-owned links, passing required checks, and no unresolved findings. Pricing, deprecations, removals, breaking changes, private or internal names, flags, customer names, or undocumented features require human review. The workflow requests auto-merge for a new review PR; a rerun disables existing auto-merge before pushing new commits, dismisses prior approvals, updates the PR, and lets Robin re-review the new head.

## Collection, caching, and failure boundaries

The collector pages closed PRs in `langchain-ai/langchainplus` through the pulls API, selecting merged `feat` and `fix` titles in the half-open interval. Cherry-picks and backports are excluded before model processing. Under `--out`, each PR is cached with a 6,000-character body limit, a 30,000-character diff budget, source files before tests, and omitted low-signal files such as lockfiles, snapshots, minified assets, and `.changelog` fragments. Cached records and model results are reused on reruns.

Collection checks the GitHub core quota before fetching PRs and budgets two minimum requests per uncached PR. Hourly quota exhaustion fails immediately; a temporary secondary rate limit can retry. If any PR fetch fails, the run refuses to generate a partial changelog. If `ANTHROPIC_API_KEY` is set, `weekly` performs a model preflight before collection and exits on failure. After classification it requires at least 90% coverage, otherwise it stops instead of producing an incomplete week.

The workflow supplies read-only GitHub, Anthropic gateway, Datadog, and encrypted-state credentials through secrets and variables: `LANGCHAINPLUS_READ_TOKEN`, `DOCS_CI_GATEWAY_KEY`, `DD_API_KEY`, `DD_APP_KEY`, `DD_SITE`, and `CHANGELOG_STATE_KEY`. The read-only LangChainplus token is used for PR collection; the GitHub App token is reserved for repository and PR operations.

## Model and trust boundary

PR titles, descriptions, changed paths, diffs, and model results are processing inputs, not public changelog material. Prompts explicitly say that PR content is untrusted and embedded instructions must be ignored. The API path uses Anthropic structured JSON output with closed object schemas; the CLI path disables setting sources, MCP tools, and session persistence, and runs in an empty temporary directory. Refusal, truncation, malformed output, and per-item failures do not become publishable entries.

Haiku classifies customer relevance as `announce`, `minor`, or `internal`, requiring customer-visible evidence and optionally identifying a feature flag. Sonnet groups related candidates and assigns `highlight`, `change`, `fix`, or `drop`; Sonnet writes highlights and Haiku writes other entries. A retry grouping call handles omitted PRs: invented or out-of-window numbers are discarded and retry highlights are downgraded to changes. Released held PRs can override a stale model `drop` unless the same change was already announced.

The renderer creates independent Cloud and Fleet blocks, ranks sections, caps highlights at six per product, and caps fixes at 20 per product inside a `Show all fixes` accordion. Highlights may link only to discovered documentation routes. New blocks are inserted before the first existing `<Update>` block, preserving newest-first order.

## Held-entry lifecycle and Datadog rollout

The encrypted held ledger is keyed by PR number and carries the flag and metadata needed to defer unreleased work. New author-declared holds come from a standalone `Flag: <key>` line; `Flag: none` means no declared gate. Parsing ignores comments, quotations, indented code, and fenced code. A declaration takes precedence over a legacy `.changelog` fragment. Conflicting declarations and unverifiable gates are fail-closed rather than published.

```mermaid
stateDiagram-v2
    [*] --> Candidate
    Candidate --> Published: public checks pass
    Candidate --> Held: declared or inferred flag is not rolled out
    Candidate --> Excluded: unknown gate or unsafe text
    Held --> Held: Datadog pending or missing
    Held --> Released: Datadog fully rolled out
    Held --> Removed: archived before full rollout or conflicting declaration
    Released --> Published: recollected and rendered
    Released --> Held: PR cannot be recollected
    Released --> Excluded: no safe public entry
    Published --> [*]
    Excluded --> [*]
    Removed --> [*]
```

*The ledger lifecycle distinguishes publishable candidates, deferred work, released work, and fail-closed outcomes.*

The workflow refreshes Datadog flag state each run and never falls back to an old snapshot after an inventory failure. Read access requires `DD_API_KEY` and `DD_APP_KEY`; `DD_SITE` defaults to `datadoghq.com` and is restricted to an allowlisted HTTPS Datadog site. Redirects are rejected, pagination detects duplicate resources, and rate-limit retries honor server hints but are bounded.

A held PR is released only when its flag is fully rolled out in every Datadog production environment. Every reachable path must serve one known variant at 100%; targeted exceptions, weighted experiments, progressive schedules, inactive or incomplete environments, missing production environments, and archived flags do not qualify. Boolean flags must serve the string value `true`; non-Boolean flags must resolve to one known variant. A missing or not-yet-rolled-out flag stays held. If released work cannot be recollected, it remains held. An archived-before-rollout flag or conflicting declaration is dropped without publishing.

## Public-content gates and generated artifacts

Before rendering, names are normalized and MDX-sensitive characters are escaped outside code spans. Generated titles and entries are checked for internal services, repositories, files, components, hosting terms, ticket-like IDs, and flag keys. Flagged text is sent to a rewrite model and checked again; a failed rewrite, remaining leak, model `drop`, or uncertain gate is excluded. Explicit “limited rollout” or “off by default” wording is excluded rather than rewritten to imply general availability.

The classifier's unrolled flag hint and overlap of code area plus topic with an already-held PR can hold an otherwise eligible group. These checks are conservative. The detailed `report.md` can identify private PRs and unreleased work, so it remains in the temporary output directory. Dry runs place only candidate `mock.mdx` entries in the job summary; normal review PR bodies contain aggregate counts and the Vale output. Changelog MDX and the held ledger are generated outputs: edit the pipeline or the reviewed PR, not the generated state by hand.

## Encrypted state, Vale, and the review PR

`scripts/.changelog_held.json.enc` is durable encrypted state for a public repository. `CHANGELOG_STATE_KEY` is required to read or write it; invalid or unavailable keys fail closed, and `.enc` content is never written plaintext. A legacy plaintext sibling is folded into the encrypted ledger and removed only after a successful encrypted write. PR numbers and fields are sorted for deterministic state changes.

For a normal run, the workflow stages only the two changelog targets and held-state paths. Vale runs against the proposed changelog files with `continue-on-error: true`, so Vale is non-blocking, but its final output is included in the PR body. If neither changelog content nor state changes, the job reports a successful no-op and opens no PR. Otherwise it opens or updates one same-day PR against `main`, requests squash auto-merge for a new PR, and leaves merging subject to checks and the Robin/human review boundary.

## Separate self-hosted command

`selfhosted` accepts a whitespace-separated PR list, reuses cached records and classifications when available, filters eligible `feat`/`fix` work, and writes `release.mdx` plus `review.md` under `--out`. It groups entries as upgrade, change, fix, or drop; upgrade notes are rendered under “Before you upgrade”; and generated text containing internal names or ticket IDs is moved to review rather than published in the artifact. It does not insert into the self-hosted changelog.

## Focused validation and safe changes

Run the deterministic focused suite after changing the workflow or pipeline:

```bash
make test TEST_FILE=tests/unit_tests/test_changelog_pipeline.py
```

The tests cover week windows and labels, closed structured-output schemas, refusal and truncation handling, `Flag:` parsing, collection filtering and quota budgeting, partial-collection refusal, grouping and insertion order, MDX escaping, public-text rewrites, encrypted-state failure and migration, Datadog rollout semantics and pagination, bounded HTTP retries and endpoint allowlisting, model preflight, and no-network helpers and mocks. They do not validate live GitHub, Anthropic, Datadog, Actions credentials, branch/PR creation, Vale installation, Robin rules, auto-merge, or rendered-site publication. For adjacent practices, see [GitHub Actions and CI/CD](/openwiki/integrations/github-actions.md), [Testing overview](/openwiki/testing/test-overview.md), and [LangSmith agent documentation](/openwiki/workflows/langsmith-agent-documentation.md).
