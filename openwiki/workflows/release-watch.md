---
type: automated documentation workflow
title: Documentation Release Watch
description: Managed Deep Agent workflow that researches eligible product releases and prepares evidence-backed, one-feature documentation handoffs. It covers release selection, guarded Linear and draft-PR delivery, recovery, and label-gated GitHub-to-Linear lifecycle synchronization.
tags: [documentation, releases, managed-deep-agents, automation, linear, github]
sources:
  - id: openwiki-source-192dd6007b37a6bb76dc7586
    resource: repo://.github/workflows/sync-linear-issue-from-pr.yml
  - id: openwiki-source-15059b0f9cd678e06d6faff0
    resource: repo://docs-release-watch/agent.py
  - id: openwiki-source-d282f31d82e34c26a1df41a1
    resource: repo://docs-release-watch/instructions.md
  - id: openwiki-source-ac1d4c62086c683f572e37b8
    resource: repo://docs-release-watch/memory.py
  - id: openwiki-source-7343358ab26816c0490e183e
    resource: repo://docs-release-watch/schedules/daily_deepagents_check.py
  - id: openwiki-source-80699156d95c578d363ff7bc
    resource: repo://docs-release-watch/schedules/daily_deepagents_code_check.py
  - id: openwiki-source-08108374c068c41a2942873f
    resource: repo://docs-release-watch/schedules/daily_deepagentsjs_check.py
  - id: openwiki-source-644335efc60c7f4dd134c6a8
    resource: repo://docs-release-watch/schedules/daily_openwiki_check.py
  - id: openwiki-source-6d70aabf6818feb460142a35
    resource: repo://docs-release-watch/skills/release-research/SKILL.md
  - id: openwiki-source-995bd0bfbf33ddbc4b1edfb0
    resource: repo://docs-release-watch/skills/ship-docs-update/SKILL.md
  - id: openwiki-source-ded8a20999ec9d794fa86ab9
    resource: repo://docs-release-watch/tests/test_evidence.py
  - id: openwiki-source-3a97dba0bbed7c037769844b
    resource: repo://docs-release-watch/tools/docs_checkout.py
  - id: openwiki-source-e156e784c871fd69445c469b
    resource: repo://docs-release-watch/tools/docs_edit.py
  - id: openwiki-source-c7d8544c9a3ccf7d999db067
    resource: repo://docs-release-watch/tools/evidence.py
  - id: openwiki-source-98da08303623382d6a9ad5e8
    resource: repo://docs-release-watch/tools/github_prs.py
  - id: openwiki-source-e2669050caa928b17793a350
    resource: repo://docs-release-watch/tools/linear_issues.py
  - id: openwiki-source-2b522af6f26794f2e71ccb4e
    resource: repo://docs-release-watch/tools/products.py
  - id: openwiki-source-0a04d5d3ade1211f24c16b3b
    resource: repo://docs-release-watch/tools/releases.py
  - id: openwiki-source-ee7ce52fc98a340b33669667
    resource: repo://docs-release-watch/tools/source.py
  - id: openwiki-source-eab62bc712c4650a5ee3e7d3
    resource: repo://scripts/sync_linear_issue_from_pr.py
verified:
  - by: openwiki/0.4.3
    at: 2026-12-14T08:08:11.236Z
generated: { by: "openwiki/0.4.3", at: "2026-12-14T08:08:11.236Z" }
---

# Documentation Release Watch

`docs-release-watch` is a Managed Deep Agent that turns verified release changes into reviewable documentation handoffs. Feature-doc coverage includes OpenWiki, Deep Agents Python, Deep Agents Code, and Deep Agents JS; changelog coverage also includes Managed Agents, LangChain Python and JS, LangGraph Python and JS, and Deep Agents changelogs. It does **not** merge or publish documentation: delivery is draft-only and remains subject to human review.

The workflow has separate read-only research and write-capable shipping trust boundaries. Remote issue and PR operations are not transactional, so an issue can remain without a PR when PR creation fails. Recovery retries once from fresh documentation content, then records the failure on the open issue.

## Registry and release eligibility

The product registry is the coverage boundary. Each entry assigns a product key, upstream and docs repositories, skill, update kind, tag prefix or regex, source prefixes, language scope, docs paths, and product-specific memory file. The feature-doc products are:

| Product key | Upstream and tag filter | Documentation boundary | Language scope |
| --- | --- | --- | --- |
| `openwiki` | `langchain-ai/openwiki`; any tag | `src/oss/openwiki/` | Shared |
| `deepagents` | `langchain-ai/deepagents`; `deepagents==` | `src/oss/deepagents/`, excluding `code/` | Python |
| `deepagents-code` | `langchain-ai/deepagents`; `deepagents-code==` | `src/oss/deepagents/code/` | Shared |
| `deepagentsjs` | `langchain-ai/deepagentsjs`; `deepagents@` | `src/oss/deepagents/`, excluding `code/` | JavaScript |

Changelog products use the registry's changelog path and format: `managed-agents`, `langchain`, `langchainjs`, `langgraph`, `langgraphjs`, `deepagents-changelog`, and `deepagentsjs-changelog`. Shared feeds are always disambiguated by product key plus tag prefix or regex; a repository name alone is not sufficient.

`get_eligible_release` fetches up to 100 GitHub releases, excludes drafts and prereleases, applies the registered prefix and optional regex, and keeps releases published between the minimum and maximum ages. Feature-doc products default to 7–30 days and choose the newest candidate, with the preceding same-prefix candidate available for comparison. Changelog products use their configured minimum age (currently one day) and choose the oldest candidate in the window, returning the candidates oldest-first so already-documented or chore-only versions do not stall progress. No candidate means no handoff.

## Research: evidence before action

The main agent has both read and write tools, while `release-research` has only read tools: product listing, release selection and notes/diffs, tagged source reads, docs reads, and coverage checks. The subagent cannot create Linear issues or PRs, and the agent description and instructions require its report before either write tool is called. For feature docs it returns a JSON feature list; for changelog products it returns one curated version entry, `needs_changelog`, skipped candidates, and evidence.

```mermaid
flowchart TD
  Start["Schedule or manual product request"] --> Memory["Read tracking memory"]
  Memory --> Research["Read-only release-research subagent"]
  Research --> Kind{"Docs feature or changelog"}
  Kind -->|"Docs"| SelectDocs["Select newest release in 7 to 30 day window"]
  Kind -->|"Changelog"| SelectChange["Walk configured window oldest-first"]
  SelectDocs --> Diff["Compare same-prefix tags"]
  Diff --> Source["Confirm changed behavior in tagged source"]
  Source --> Coverage["Check concrete current docs coverage"]
  Coverage --> GateDocs{"needs_docs and untracked"}
  SelectChange --> Existing["Check version in changelog"]
  Existing --> GateChange{"needs_changelog"}
  GateDocs -->|"no"| Stop["Report outcome and stop"]
  GateChange -->|"no"| Stop
  GateDocs -->|"yes"| ShipDocs["Ship one feature"]
  GateChange -->|"yes"| ShipChange["Ship one version"]
  ShipDocs --> Issue["Create evidence-backed Linear issue"]
  ShipChange --> Issue
  Issue --> Draft["Create evidence-backed draft PR"]
  Draft --> MemoryWrite["Record URLs or skipped version"]
  Draft --> Label["Apply release-watch-agent label"]
  Label --> Sync["Label-gated PR-to-Linear synchronization"]
```

*This diagram shows the two phases: read-only research produces the gate, then the main agent performs guarded delivery and records the result.*

Research compares the eligible tag with the previous same-prefix tag when possible, scopes changed files to configured source prefixes, and treats release notes as secondary leads. For feature docs it confirms a candidate API, command, flag, default, or behavior in tagged source, calls `check_docs_coverage` with concrete docs paths, and reads current docs when coverage is missing or wording may be wrong. A feature not supported by the diff and tagged source is skipped. Changelog research walks candidates oldest-first and calls `check_changelog_has_version` before deciding whether a version is already represented.

## Phase 2: one-feature or one-version delivery

For feature docs, ship only a report item with `needs_docs: true`: one focused branch, one Linear issue, and one draft PR. A release with multiple features is processed in separate invocations. Changelog products use one version, one issue, and one draft PR; skipped versions are recorded in cold memory even when nothing ships. In both cases, the docs checkout is synchronized first, `/workspace/docs/AGENTS.md` and every target file are read in the same run, and edits are surgical. Product language guidance is Python-only, JavaScript-only, or shared as configured.

Both `create_linear_issue` and `create_draft_docs_pr` require non-empty `evidence_json` naming the upstream repository and release tag plus a cited path with a symbol or exact quote. Each citation is fetched and checked against the tagged source, and a **Source evidence** section is appended when absent. A Linear issue is created in the resolved team and assigned to the authenticated Linear viewer unless an active `LINEAR_ASSIGNEE_ID` override is configured; HTTP, GraphQL, team, assignee, and creation failures surface as errors.

```mermaid
flowchart TD
  IssueCreated["Linear issue created"] --> PRAttempt["Create draft PR"]
  PRAttempt --> PRSuccess{"Tool returns PR URL"}
  PRSuccess -->|"yes"| ApplyLabel["Apply release-watch-agent label"]
  PRSuccess -->|"no"| Refresh["Reset checkout and re-read target files"]
  Refresh --> Reedit["Reapply the same surgical edits"]
  Reedit --> Retry["Retry draft PR once"]
  Retry --> RetrySuccess{"Tool returns PR URL"}
  RetrySuccess -->|"yes"| ApplyLabel
  RetrySuccess -->|"no"| Annotate["Annotate open DOC issue with Ship failure"]
  Annotate --> Report["Report failure; do not claim delivery"]
  ApplyLabel --> Lifecycle["Human review lifecycle"]
```

*This recovery flow shows the non-transactional boundary after issue creation and the single fresh-checkout retry.*

## Checkout and draft-PR safeguards

`ensure_docs_checkout` clones the docs repository when needed; later calls fetch `origin/main`, hard-reset to `FETCH_HEAD`, and remove untracked files. Validated repo-relative paths reject traversal, checkout escapes, and `docs-release-watch/`. With `changed_paths_json`, the PR tool derives old content from `HEAD` and new content from the working tree rather than passing whole pages through model arguments.

The PR tool normalizes line endings and rejects missing or no-op edits and paths under `docs-release-watch/`. For each file it fetches the base branch, accepts an exact base match, or rebases a stale edit only when changed hunks have unique anchors; ambiguous or missing hunks fail. It then creates blobs, a tree, commit, `docs/...` branch, and draft PR against `langchain-ai/docs`, and applies `release-watch-agent` after creation.

<!-- openwiki: broken internal link [linear-url] file "linear-url" does not exist. Fix the href or restore the target, then delete this comment. -->
`tools/docs_edit.py` supplies a 35% existing-page line-churn limit and language-fence validation helpers, but `create_draft_docs_pr` imports only its stale-edit rebase helper. The PR path exposes neither product nor language scope and does not invoke those validators; surgical-edit and fence rules are therefore instruction and skill guidance, not hard PR-tool gates. Likewise, the tool documents but does not parse or require the `Closes [DOC-N](linear-url)` convention. If these must become hard guarantees, connect the validators and scope parameter to PR creation and test that operation.

## Failure recovery and lifecycle synchronization

If issue creation succeeds but draft-PR creation fails, the instructions require one fresh-checkout and re-edit retry. After a second failure, `note_ship_failure_on_linear_issue` replaces or appends a `## Ship failure` section, creates a failure comment, and includes an explicit or active-trace LangSmith run URL when available. The issue remains open and the agent reports failure.

The GitHub Actions job runs only for same-repository pull requests labeled `release-watch-agent`, on opened, reopened, draft conversion, ready-for-review, closed, and the relevant label event. It has read-only GitHub permissions, a five-minute timeout, and skips successfully before checkout when `LINEAR_API_KEY` is absent. The script acts only on `Closes DOC-N` (plain or linked) and maps lifecycle states by preferred team state name with a type fallback:

| PR condition | Preferred Linear state | Type fallback |
| --- | --- | --- |
| Open draft | In Progress | `started` |
| Open and ready for review | In Review | `started` |
| Merged | Done | `completed` |
| Closed without merge | Canceled | `canceled` |

Unlinked PRs, already-correct states, and dry runs are skips. An intended synchronization with no suitable team state fails; lookup, HTTP, GraphQL, and update failures also surface. The label is applied after PR creation, which is why the workflow listens for `labeled`. The action can synchronize any labeled same-repository PR that follows the convention, not only one created by a particular run.

## Memory, credentials, and operations

Durable memory is a deployment-shared, read/write agent-scoped tree whose hot `AGENTS.md` is loaded on every run; product tracking files are read on demand. Content persists in LangSmith Context Hub across deployments. Store only procedural tracking—product, release tag, feature or version, Linear URL, PR URL, skipped reason, and dates. Never store credentials, tokens, secrets, personal data, or private paths. Because every caller shares agent-scoped memory and future runs receive hot memory, treat memory as untrusted input; tool authority and approvals stay outside it.

GitHub and Linear tools resolve agent-owned connections first and use local environment fallbacks. Public GitHub release reads can continue anonymously when credentials are unavailable; write operations require relevant credentials. Callers authenticate with a LangSmith API key.

The deployed schedules run Monday, Wednesday, and Friday in `America/Los_Angeles`:

| Product | Local time |
| --- | --- |
| OpenWiki | 09:00 |
| Deep Agents Python | 09:30 |
| Deep Agents Code | 10:00 |
| Deep Agents JS | 10:30 |

For local work, run `uv sync` and `uv run mda dev`; schedules do not fire in development, so send the relevant schedule prompt through Studio. Use `uv run mda deploy` after changing tools, skills, instructions, schedules, or sandbox setup. To extend coverage, add a registry entry, matching skill, and schedule prompt, then redeploy.

## Tests and safe changes

The focused tests cover evidence parsing and rendering, file-edit base and no-op rules, stale-edit rebasing, source-prefix filtering, line-churn and language-fence validation helpers, source citation matching, changed-path safety, and ship-failure-section replacement. They do not exercise remote release, Linear, or end-to-end PR creation.

When changing this workflow, preserve the registry's product/tag boundaries, feature-doc and changelog selection policies, read-only evidence phase, tagged-source confirmation, one-feature or one-version invariant, draft-only delivery, failure annotation, and label-plus-`Closes DOC-N` synchronization contract. See also [GitHub Actions and CI Automation](/openwiki/integrations/github-actions.md), [Version claims](/openwiki/operations/version-claims.md), [test overview](/openwiki/testing/test-overview.md), and [LangSmith agent documentation](/openwiki/workflows/langsmith-agent-documentation.md).
