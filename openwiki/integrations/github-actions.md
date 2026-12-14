---
type: CI automation guide
title: GitHub Actions and CI/CD
description: Maps the repository’s validation, labeling, contribution-classification, cleanup, sample, scheduled-refresh, integration, preview, and publication workflows. Explains triggers, credentials, write boundaries, generated artifacts, PR reuse, and failure behavior.
tags: [github-actions, ci, automation, documentation, security]
sources:
  - id: openwiki-source-1307a98427393d045f958ba3
    resource: repo://.github/CODEOWNERS
  - id: openwiki-source-dea5cd08ee99ad0f836ba18b
    resource: repo://.github/labeler.yml
  - id: openwiki-source-1e075575622e1a77a3dc46e6
    resource: repo://.github/pull_request_template.md
  - id: openwiki-source-5c124605ed6e394bffee862c
    resource: repo://.github/workflows/_check-links.yml
  - id: openwiki-source-f35e7c44cc1805709393a581
    resource: repo://.github/workflows/_lint.yml
  - id: openwiki-source-4d9cccca7700db7220ec055e
    resource: repo://.github/workflows/_test.yml
  - id: openwiki-source-5e9ca8e4c3cab7d91998bc9e
    resource: repo://.github/workflows/changelog-weekly.yml
  - id: openwiki-source-1bf310cf2d4f8606635de732
    resource: repo://.github/workflows/check-external-doc-links.yml
  - id: openwiki-source-cd8ce4cab6d5813e24c657a0
    resource: repo://.github/workflows/check-orphaned-files.yml
  - id: openwiki-source-164e2da859b5277df81c7d94
    resource: repo://.github/workflows/ci.yml
  - id: openwiki-source-7346220ed051a41471043c07
    resource: repo://.github/workflows/create-preview-branch.yml
  - id: openwiki-source-1ca506cf29eca9b87a087220
    resource: repo://.github/workflows/external-integration-pr-comment.yml
  - id: openwiki-source-1db901655f02af312133801d
    resource: repo://.github/workflows/integration-submission.yml
  - id: openwiki-source-ef56860c50d9dcbe676ff21e
    resource: repo://.github/workflows/labeler.yml
  - id: openwiki-source-9db08afb765c73035414b518
    resource: repo://.github/workflows/lint-prose.yml
  - id: openwiki-source-6d4b4e707b8d60b6ccfa3425
    resource: repo://.github/workflows/openwiki-update.yml
  - id: openwiki-source-f2608d0d515da097485b6ec5
    resource: repo://.github/workflows/publish.yml
  - id: openwiki-source-0976291f8216a4c7151f20a7
    resource: repo://.github/workflows/refresh-external-versions.yml
  - id: openwiki-source-5153f86e64d6ee0b305f72b3
    resource: repo://.github/workflows/refresh-langsmith-openapi.yml
  - id: openwiki-source-3f16e8fe8ebdb175a9e24334
    resource: repo://.github/workflows/tag-external-contributions.yml
  - id: openwiki-source-97746d8f3662d803e625550e
    resource: repo://.github/workflows/test-code-samples.yml
  - id: openwiki-source-4de47c60d7e3210385c34d35
    resource: repo://.github/workflows/update-package-downloads.yml
  - id: openwiki-source-79442ab91a322ea32d40eebf
    resource: repo://.robin/auto-approve-rules/integration-listings.md
  - id: openwiki-source-ab1fde575d4a62f46a1ec45c
    resource: repo://.robin/auto-approve-rules/openwiki-update.md
  - id: openwiki-source-61d34d641b5e82a688f99c5b
    resource: repo://.robin/auto-approve-rules/weekly-changelog.md
  - id: openwiki-source-012f2c78e3b1446dfc35803f
    resource: repo://Makefile
  - id: openwiki-source-697851c98229599f97376bfb
    resource: repo://scripts/process_langsmith_openapi.py
generated: { by: "openwiki/0.4.3", at: "2026-12-14T08:08:11.236Z" }
verified:
  - by: openwiki/0.4.3
    at: 2026-12-14T08:08:11.236Z
---

## Operating model

GitHub Actions separates read-only validation from jobs that can write branches, pull requests, comments, or issues. Most generated changes are proposed on a branch and reviewed or auto-merged through repository policy rather than pushed directly to `main`.

- `ci.yml` is the core test, lint, documentation, and repository-integrity gate.
- `test-code-samples.yml` runs product-specific examples and may refresh public trace links.
- `create-preview-branch.yml` builds pull-request documentation into a stable preview branch.
- `publish.yml` publishes `main`’s build to `prod`.
- `integration-submission.yml` turns a maintainer-authorized issue into a review PR.
- Scheduled writers refresh changelogs, mirrored versions, package-download data, LangSmith OpenAPI, and OpenWiki.

`.github/CODEOWNERS` makes `@lnhsingh` the default owner for tooling, workflows, docs infrastructure, and otherwise unowned files. Product-area rules assign LangChain, LangGraph, Deep Agents, LangSmith, deployments, evaluations, and other areas to their current owners; integration listings and selected OSS material go to `@npentrel`, and `/src/oss/deepagents/code/` additionally includes `@mdrxy`. More-specific rules come later, and GitHub’s last-matching-rule behavior therefore matters. Branch protection is expected to require Code Owner review. The pull-request template asks for the problem, changes, review notes, related references, and checks for documentation, preview, examples, prose lint, links, and navigation.

## Labels and contribution classification

`labeler.yml` runs on `pull_request_target` for opened, synchronized, reopened, and ready-for-review pull requests. It grants only `contents: read` and `pull-requests: write`, then passes `GITHUB_TOKEN` to `fuxingloh/multi-labeler@v5`. The path rules synchronously add or remove product, language, `ci`, `docs-infra`, `integration`, `tests`, and related labels. The `internal` and `external` labels are protected with `sync: false`, so this path matcher cannot remove classification labels managed by the dedicated workflow.

`tag-external-contributions.yml` classifies newly opened issues and pull requests. It mints a GitHub App token from `ORG_MEMBERSHIP_APP_ID` and `ORG_MEMBERSHIP_APP_PRIVATE_KEY` to query active membership in `langchain-ai`; known internal bots are treated as internal, pending or missing membership is external, and API errors fail safe to external. It then uses the workflow `GITHUB_TOKEN` to add exactly one of the `external` or `internal` labels with issue or pull-request write permission. The App must have repository Issues and Pull requests write plus organization Members read access; these are requirements documented in the workflow, not additional credentials assumed by the page.

```mermaid
flowchart TD
  Open["New issue or pull request"] --> Bot{"Known internal bot"}
  Bot -->|"yes"| Internal["Classify as internal"]
  Bot -->|"no"| Membership["GitHub App checks active organization membership"]
  Membership -->|"active"| Internal
  Membership -->|"pending missing or API error"| External["Classify as external"]
  Internal --> Label["GITHUB_TOKEN adds internal label"]
  External --> LabelExternal["GITHUB_TOKEN adds external label"]
```

*Contribution classification separates organization-membership lookup credentials from the token that writes labels.*

## Core CI and reusable workflows

`ci.yml` runs on pushes to `main`, pull requests, and manual dispatch; its workflow/ref concurrency group cancels superseded runs. It calls `_test.yml`, `_lint.yml`, and `_check-links.yml` with Python 3.13 and read-only repository checks for merge markers, cross-references, external documentation URL schemes, and generated-file drift.

```mermaid
flowchart TD
  Event["Push to main pull request or manual dispatch"] --> CI["ci.yml"]
  CI --> Test["_test.yml"]
  CI --> Lint["_lint.yml"]
  CI --> Docs["_check-links.yml"]
  CI --> Repo["Read-only repository checks"]
  Test --> TestResult["make test"]
  Lint --> LintResult["make lint"]
  Docs --> DocsResult["Links MDX and OpenAPI"]
  Repo --> Merge["Merge markers"]
  Repo --> Cross["Cross references"]
  Repo --> URLs["External docs URL schemes"]
  Repo --> Generated["Generated overview drift"]
```

*The core workflow fans out into reusable validation contracts and independent repository checks.*

The reusable test and lint workflows accept caller-supplied `python-version` and `working-directory`, install the `test` dependency group with uv, and run `make test` or `make lint`; `_test.yml` additionally runs `make test_integration` for `./libs/server`. `_check-links.yml` has `contents: read`, a 20-minute timeout, Mintlify CLI `4.2.1181`, and runs `make broken-links-with-anchors`, `make check-mdx`, and `make check-openapi`. The generated provider overview must be regenerated by `pipeline/tools/partner_pkg_table.py` or changed through package metadata, not edited manually. Repository checks can be bypassed for the package-download bot PR or a `bypass-auto-check` label.

Documentation-specific PR checks complement core CI: `lint-prose.yml` runs the pinned Vale installation only on changed Markdown/MDX under `src/`, while `check-external-doc-links.yml` rejects links to retired documentation sites. Other focused gates include parsing changed Python, JavaScript, and TypeScript code blocks, validating package versions named by changed MDX, and checking import mappings. These validation jobs use read-only contents permissions and do not execute fork pull-request code with write credentials.

## Sample execution and trace refresh

`test-code-samples.yml` runs for pull requests changing `src/code-samples/**` or the workflow, manual dispatch, and a monthly schedule at `00:00 UTC` on the first day. Its `oss` and `langsmith` matrix legs have `fail-fast: false`; OSS covers `langchain`, `langgraph`, and `deepagents`, while LangSmith covers `langsmith`. A coverage guard fails if a new sample directory belongs to neither leg. Fork pull requests skip the credential-dependent job because repository secrets are unavailable to them.

Scheduled and manual runs test all samples; PR runs select changed supported source files. Each leg provisions PostgreSQL with `pgvector`, Python 3.13/uv, Node 22, Java 21/JBang, and Go from `src/code-samples/go.mod`. The sample step is `continue-on-error` so trace collection can finish, but the final step fails the job when samples failed. Provider access is supplied through named secrets such as `DOCS_CI_GATEWAY_KEY`, `LANGSMITH_API_KEY`, `TAVILY_API_KEY`, `DAYTONA_API_KEY`, and `DAYTONA_API_URL`; this page records names and routing, never secret values.

On scheduled or manual OSS runs, tracing is enabled. If the run was not cancelled, fewer than 20 samples failed, and traces changed, the workflow runs `make code-snippets`, then uses an organization GitHub App token to create or update `chore/refresh-code-sample-traces`. The workflow appends to an open repository PR, dismisses stale approvals after new commits, and enables auto-merge on a newly created PR.

```mermaid
flowchart TD
  SampleEvent["Sample PR manual dispatch or monthly schedule"] --> Fork{"Fork pull request"}
  Fork -->|"yes"| SampleSkip["Skip credential-dependent job"]
  Fork -->|"no"| Matrix["OSS and LangSmith matrix legs"]
  Matrix --> Select["Select all samples or changed files"]
  Select --> RunSamples["make test-code-samples"]
  RunSamples --> TraceGate{"OSS full run with fewer than 20 failures and changed traces"}
  TraceGate -->|"no"| Result["Fail job if sample step failed"]
  TraceGate -->|"yes"| Regenerate["make code-snippets"]
  Regenerate --> App["Mint App token"]
  App --> TracePR["Reuse or create trace refresh PR"]
  TracePR --> Result
```

*Sample execution is isolated by product and trace publication is bounded by an explicit failure threshold.*

## Orphan cleanup and scheduled generated-content writers

`check-orphaned-files.yml` is deliberately manual-only: it exposes a `dry_run` input that defaults to true, uses a non-canceling ref concurrency group, and runs `make clean-orphans` against `src/` with a 15-minute limit. Every run uploads the report and changed-file list for 14 days. The command requires both its reference walk and an independent plain-text search to find no use; local execution therefore previews the same candidate set before review.

The workflow is read-only until all write conditions hold: a non-dry-run dispatch from `main` with a nonzero change count. Only then does it mint an App token using `ORG_MEMBERSHIP_APP_ID` and `ORG_MEMBERSHIP_APP_PRIVATE_KEY`, rebuild `chore/orphaned-files-cleanup` from `main`, force-push it, and create or update the standing cleanup PR. It does not push with the default token. The PR body points maintainers to `scripts/data/orphan_exceptions.txt` for files that have an external dependency not visible to the repository scan.

```mermaid
flowchart TD
  Dispatch["Manual dispatch"] --> Dry{"dry_run or not main or no changes"}
  Dry -->|"yes"| Report["Report and upload artifacts"]
  Dry -->|"no"| AppToken["Mint GitHub App token"]
  AppToken --> Branch["Rebuild and force-push cleanup branch"]
  Branch --> CleanupPR["Create or update cleanup PR"]
```

*Orphan cleanup keeps discovery read-only and reserves App credentials for the reviewed PR boundary.*

### Changelog publication

`changelog-weekly.yml` runs Mondays at `13:00 UTC` or manually, with optional `since`, `until`, and `dry_run` inputs. It uses `scripts/changelog_pipeline.py weekly` to derive the LangSmith Cloud and Fleet changelog from merged `langchainplus` PRs. Read-only access uses `LANGCHAINPLUS_READ_TOKEN`; model, Datadog, and encrypted held-list access use the named credentials `DOCS_CI_GATEWAY_KEY`, `CHANGELOG_DD_API_KEY`, `CHANGELOG_DD_APP_KEY`, and `CHANGELOG_STATE_KEY`.

A dry run writes generated entries to the run summary. A normal run writes `src/langsmith/changelog.mdx`, `src/snippets/langsmith/fleet-changelog.mdx`, and held-list state, runs Vale without making lint failure fatal, and opens or updates `changelog/weekly-<UTC-date>`. The job refuses to overwrite a same-day branch containing commits from another author, dismisses stale approvals when updating a PR, and enables auto-merge only for a newly created PR.

### Mirrored versions and download data

`refresh-external-versions.yml` runs Mondays at `08:00 UTC` or manually. Its write job runs `scripts/check_external_versions.py --write`, reuses `chore/refresh-external-versions` while its PR is open, and otherwise creates a new PR; its read-only sweep checks all pages with `scripts/check_version_claims.py --advisory-only`. The PR gate `check-version-claims.yml` runs only for relevant changed MDX or checker files and blocks a version that was never published, while old floors are advisory.

`update-package-downloads.yml` runs Sundays at `23:59 UTC` or manually. A read-only generation job updates package counts, partner and integration tables, and optionally creates deduplicated Linear candidates for hosted documentation. It uploads the generated files as a short-lived artifact; a separate write job creates a timestamped PR and enables auto-merge. Core CI’s generated-file check intentionally exempts the package-download bot PR.

## OpenAPI and OpenWiki refreshes

`refresh-langsmith-openapi.yml` runs daily at `10:00 UTC` or manually, with a 15-minute timeout. It mints the organization GitHub App token before checkout so the token can push and create PRs. `scripts/process_langsmith_openapi.py --write` fetches only `https://api.smith.langchain.com/openapi.json`, rejects other network hosts, hides fleet/internal and low-value endpoints, adds human-readable groups and v2 labels, and writes `src/langsmith/langsmith-platform-openapi.json`. Unchanged output exits without a commit. A changed output reuses the open `chore/refresh-langsmith-openapi` PR, appending a commit, or force-pushes a new branch and opens one PR; new PRs are configured for auto-merge.

`openwiki-update.yml` runs Mondays at `08:00 UTC` or manually. It grants `contents: write` and `pull-requests: write`, checks out full history, installs OpenWiki `0.4.3` with Mermaid and jsdom validation, and runs `openwiki code --update --print`. Documentation calls use `DOCS_CI_GATEWAY_KEY` through the OpenAI gateway; LangSmith tracing is optional through `LANGSMITH_API_KEY`. Only after generation does it mint the App token and create or update `openwiki/update`, limited to `openwiki`, `AGENTS.md`, and the workflow file. New PRs are auto-merged when the OpenWiki Robin rule and required checks pass; updated PRs have stale approvals dismissed. The Robin rule also rejects secrets, incomplete update state, or suspiciously destructive diffs.

```mermaid
flowchart TD
  Schedule["Scheduled or manual refresh"] --> Kind{"Refresh type"}
  Kind -->|"OpenAPI"| Fetch["Fetch allowed LangSmith spec"]
  Kind -->|"OpenWiki"| Update["Run openwiki code --update --print"]
  Fetch --> Filter["Filter and group public API operations"]
  Filter --> SpecDiff{"Spec changed"}
  SpecDiff -->|"no"| Stop["Exit without commit"]
  SpecDiff -->|"yes"| OpenAPIPr["Reuse or create OpenAPI PR"]
  Update --> WikiPr["Create or update openwiki/update PR"]
```

*Generated documentation changes remain reviewable PRs, with App credentials reserved for branch and PR operations.*

## Previews and publication

`create-preview-branch.yml` handles `opened`, `synchronize`, `reopened`, and `closed` pull-request events plus manual dispatch. Defaults are `contents: read` and `actions: read`; only preview creation and cleanup receive `contents: write`, and only the comment job receives `pull-requests: write`. Fork pull requests skip preview creation. Eligible runs validate the branch, build with Python 3.13, and create `preview-<slug>-<sha256-prefix>` from the source branch; updates use `--force-with-lease`. Closing a PR recomputes the deterministic and legacy names, deletes matching branches only, and refuses any candidate not beginning with `preview-`.

After a successful build, the comment job requires `MINTLIFY_API_KEY` and `MINTLIFY_PROJECT_ID`, calls Mintlify’s preview API, removes prior bot preview comments, and lists at most five changed routable Markdown/MDX pages, excluding code samples and snippets. Missing credentials, branch output, or a malformed API response fails the comment job.

`publish.yml` runs on pushes to `main` or manual dispatch. With `contents: write`, it builds using Python 3.13, verifies `build/`, copies it under `public/build`, and uses `peaceiris/actions-gh-pages@v4` with `GITHUB_TOKEN` to force-update `prod`. Its publication boundary is generated content under `/build` on `prod`.

## Privileged integration automation

`integration-submission.yml` starts only from manual dispatch or an `issues.labeled` event whose added label is `integration-run`. It uses a per-issue concurrency group without cancellation and grants contents, pull-request, and issue write permissions. Before processing, it checks the triggering actor through the GitHub API and accepts only `admin`, `maintain`, or `write` collaborator permission; an unauthorized label is removed and the issue is informed.

```mermaid
flowchart TD
  Start["integration-run label or manual dispatch"] --> Authorize{"Actor has admin maintain or write"}
  Authorize -->|"no"| Remove["Remove label and comment"]
  Authorize -->|"yes"| ReadIssue["Read issue metadata and body"]
  ReadIssue --> Already{"integration-automation present"}
  Already -->|"yes"| Skip["Skip duplicate run"]
  Already -->|"no"| Parse["Parse structured issue fields"]
  Parse -->|"invalid"| ParseComment["Comment parse errors"]
  Parse -->|"valid"| Mark["Mark automation in progress"]
  Mark --> Agent["Deep Agents edits uncommitted working tree"]
  Agent --> Outcome{"Blocker failure no changes or edits"}
  Outcome -->|"blocker"| Blocked["Comment blocker"]
  Outcome -->|"failure"| Failed["Comment failure and retry instructions"]
  Outcome -->|"no changes"| NoChange["Comment no changes"]
  Outcome -->|"edits"| App["Mint App token after agent"]
  App --> PR["Create or update review PR"]
  PR --> IssueComment["Comment PR link on source issue"]
```

*The maintainer gate and post-agent token boundary keep issue metadata and agent execution from becoming an uncontrolled write path.*

The workflow parses structured fields with `scripts/parse_integration_submission_issue.py` before invoking Deep Agents. Parsed values are untrusted metadata, passed as listing data rather than workflow instructions. The agent is told not to commit, push, open a PR, or comment; its step is `continue-on-error`. A blocker file, unsuccessful agent, no-change result, and real edits produce distinct issue outcomes. Only real edits cause the App token to be minted. `peter-evans/create-pull-request` then creates or updates `integration/issue-<number>`, labels it `integration`, assigns `npentrel`, and comments the PR link on the issue. New plain listing PRs may be auto-merged under `.robin/auto-approve-rules/integration-listings.md`; hosted-guide additions require human review. The workflow does not itself merge arbitrary agent output.

## External-contributor boundary

`external-integration-pr-comment.yml` uses `pull_request_target` so it can label, comment on, and close fork PRs. It grants `contents: read`, `issues: read`, and `pull-requests: write`, and uses GitHub APIs to inspect changed files and fork-head content without checking out or executing untrusted code. It labels qualifying external additions under `src/oss/python/integrations/`, `src/oss/javascript/integrations/`, or `scripts/data/integration_external_docs.yaml`, excluding `TEMPLATE.mdx` and internal authors.

Featured pages or packages with at least 50,000 monthly downloads remain open. Download lookup failures throw rather than guessing. Other external additions receive an idempotent redirect to the integration issue form and are closed. A `langchain-ai` maintainer reopening the PR is an explicit keep-open override honored on later synchronize events.

## Safe-change checklist

1. Keep validation read-only and scope write permissions to the job that needs them.
2. Never move fork-controlled data into privileged execution; `pull_request_target` jobs must continue using API inspection only.
3. Preserve maintainer authorization, duplicate-run markers, parse-before-agent ordering, and post-agent App-token minting.
4. Preserve deterministic preview names, branch validation, `--force-with-lease`, and the `preview-` deletion guard.
5. Treat provider overviews, download tables, OpenAPI output, snippets, and changelogs as generated products; modify their generators or inputs rather than hand-editing output.
6. Use the pull-request template and route ownership changes through `.github/CODEOWNERS`; the last matching rule wins.

## Related pages

- [Agent Skills](/openwiki/operations/agent-skills.md)
- [Testing and Validation Overview](/openwiki/testing/test-overview.md)
- [Changelog Publication](/openwiki/workflows/changelog-publication.md)
- [Release Watch](/openwiki/workflows/release-watch.md)
- [Code Sample Lifecycle](/openwiki/workflows/code-sample-lifecycle.md)
- [Integration Listing Automation](/openwiki/workflows/integration-listing-automation.md)
- [LangSmith OpenAPI Refresh](/openwiki/workflows/langsmith-openapi-refresh.md)
- [Version Claims](/openwiki/operations/version-claims.md)
