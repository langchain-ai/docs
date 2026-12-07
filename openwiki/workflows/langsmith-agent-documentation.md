---
type: documentation workflow
title: LangSmith Agent Documentation Flow
description: Maps the source, generation, validation, and publication paths for LangSmith Agent Server, managed-agent, trace-routing, OpenTelemetry, examples, and changelog documentation. Highlights generated ownership boundaries and the checks to run before changing each surface.
tags: [langsmith, agent-server, managed-deep-agents, documentation, observability, changelog]
verified:
  - by: openwiki/0.4.3
    at: 2026-12-07T08:08:02.485Z
sources:
  - id: openwiki-source-1307a98427393d045f958ba3
    resource: repo://.github/CODEOWNERS
  - id: openwiki-source-5e9ca8e4c3cab7d91998bc9e
    resource: repo://.github/workflows/changelog-weekly.yml
  - id: openwiki-source-75c7744a0e664440f0552945
    resource: repo://.github/workflows/check-onboarding-models.yml
  - id: openwiki-source-f2608d0d515da097485b6ec5
    resource: repo://.github/workflows/publish.yml
  - id: openwiki-source-5153f86e64d6ee0b305f72b3
    resource: repo://.github/workflows/refresh-langsmith-openapi.yml
  - id: openwiki-source-97746d8f3662d803e625550e
    resource: repo://.github/workflows/test-code-samples.yml
  - id: openwiki-source-012f2c78e3b1446dfc35803f
    resource: repo://Makefile
  - id: openwiki-source-819e9af046c9d9b8116a3da7
    resource: repo://scripts/check_onboarding_models.py
  - id: openwiki-source-b44190969c9eb39de1c69815
    resource: repo://scripts/data/onboarding_models.yaml
  - id: openwiki-source-1c494078a5bc24c18e739845
    resource: repo://src/code-samples/langsmith/log-traces-to-agent.py
  - id: openwiki-source-649910a81a9d0d931eac8979
    resource: repo://src/code-samples/langsmith/log-traces-to-agent.ts
  - id: openwiki-source-2787d60f424ace517f93b306
    resource: repo://src/code-samples/langsmith/TraceAgentExample.java
  - id: openwiki-source-f685babda3a9a82ad6b9c98e
    resource: repo://src/langsmith/agent-environments.mdx
  - id: openwiki-source-da820a9dbbf8f16f1502a5c0
    resource: repo://src/langsmith/agent-registry.mdx
  - id: openwiki-source-6249874c74919a6b2dc7547e
    resource: repo://src/langsmith/agent-server-changelog.mdx
  - id: openwiki-source-8832c66857635a14f7dfbe34
    resource: repo://src/langsmith/agent-server.mdx
  - id: openwiki-source-efb95e7fd1324eefaec0577a
    resource: repo://src/langsmith/create-an-agent.mdx
  - id: openwiki-source-8ec333014c0f5157305fe9c8
    resource: repo://src/langsmith/langsmith-platform-openapi.json
  - id: openwiki-source-dab366a6f340489dcb3ad96d
    resource: repo://src/langsmith/log-traces-to-agent.mdx
  - id: openwiki-source-d67d5f0a5ce9fbed759bdc27
    resource: repo://src/langsmith/managed-deep-agents-deploy.mdx
  - id: openwiki-source-3e03021a4dd4632fe50b6e24
    resource: repo://src/langsmith/managed-deep-agents-local-development.mdx
  - id: openwiki-source-b4200d8c71c910e082d4d1e4
    resource: repo://src/langsmith/managed-deep-agents-project-structure.mdx
  - id: openwiki-source-24a416c8599e676dd1a4a590
    resource: repo://src/langsmith/resolve-an-agent.mdx
  - id: openwiki-source-f845dc2957bc8fe97f16df14
    resource: repo://src/langsmith/trace-with-opentelemetry.mdx
  - id: openwiki-source-6d41225f7bc7f09eb9953a9b
    resource: repo://src/snippets/langsmith/otlp-agent-addressing-note.mdx
  - id: openwiki-source-3ab2879fe946e36a8779ceaa
    resource: repo://tests/unit_tests/test_check_onboarding_models.py
  - id: openwiki-source-71e085db64c5296fd9b80141
    resource: repo://tests/unit_tests/test_otel_endpoints.py
generated: { by: "openwiki/0.4.3", at: "2026-12-07T08:08:02.485Z" }
---

## What this flow owns

This is a source map and change workflow, not a replacement for deployment or tracing procedures. The current documentation separates five concerns:

- **Agent Server runtime**: `src/langsmith/agent-server.mdx` is the conceptual overview; the API reference is backed by the Agent Server OpenAPI source and its generated output.
- **Agent identity and trace destinations**: registry, environments, SDK routing, and OpenTelemetry addressing are separate product contracts.
- **Managed Deep Agents (MDA)**: project discovery, local development, and hosted deployment are separate lifecycle boundaries.
- **Runnable examples**: files under `src/code-samples/` are the edit locations; generated snippets are derived output.
- **Release and freshness automation**: Agent Server changelog content, platform OpenAPI refreshes, and onboarding-model checks have different owners and automation.

```mermaid
flowchart TD
  Source["Authoritative source pages and samples"] --> Build["Documentation build"]
  Source --> Checks["Focused tests and workflow checks"]
  Build --> Publish["publish.yml builds and publishes prod"]
  AgentAPI["LangSmith Platform OpenAPI"] --> APIRefresh["Daily OpenAPI refresh PR"]
  APIRefresh --> Build
  Changelog["Weekly changelog pipeline"] --> ChangelogPR["Review PR for changelog pages"]
  ModelSource["External langchainplus snippets"] --> ModelCheck["Scheduled onboarding model check"]
  ModelCheck --> Issue["Standing GitHub issue"]
```

*The diagram distinguishes the normal documentation build from generated API, changelog, and external-content maintenance paths.*

### Ownership boundaries

| Surface | Edit or generation authority | Important boundary |
| --- | --- | --- |
| Agent Server overview | `src/langsmith/agent-server.mdx` | Explains runtime concepts, persistence, queueing, and links to the API reference; it is not the API schema. |
| Agent Server changelog | `src/langsmith/agent-server-changelog.mdx` | CODEOWNERS assigns `/src/langsmith/agent-server-changelog*` to `@lnhsingh`; do not infer that the weekly Cloud/Fleet changelog pipeline owns this page. |
| Agent Server docs and links | `/src/langsmith/agent-server*` | CODEOWNERS assigns this family to `@seanangio`, except the changelog-specific rule. |
| Platform API schema | `src/langsmith/langsmith-platform-openapi.json` | `refresh-langsmith-openapi.yml` fetches, filters, and opens a refresh PR; review generated changes rather than hand-editing the refresh result. |
| Runnable examples | `src/code-samples/` | `make code-snippets` generates fragments; `make test-code-samples` executes selected sources. |
| MDA project and deploy guidance | `src/langsmith/managed-deep-agents-project-structure.mdx`, `managed-deep-agents-local-development.mdx`, and `managed-deep-agents-deploy.mdx` | Keep local compilation and hosted deployment as distinct operations. |
| Onboarding model snippets | `langchain-ai/langchainplus` | This repository reads and reports stale IDs; it does not edit the external snippets. |

For related repository-level conventions, see [Reference Documentation Integration](/openwiki/integrations/reference-docs.md), [Changelog Publication](/openwiki/workflows/changelog-publication.md), [LangSmith OpenAPI Refresh](/openwiki/workflows/langsmith-openapi-refresh.md), and [GitHub Actions](/openwiki/integrations/github-actions.md).

## Agent Server source and publication path

`src/langsmith/agent-server.mdx` defines Agent Server as the API runtime for assistants, threads, runs, and cron jobs. It documents the application structure boundary, graph loading, PostgreSQL-backed resource data and persistence, Redis-backed task signaling and streaming, API-server/queue-worker roles, and the run lifecycle. It links users to the Agent Server API reference rather than duplicating endpoint schemas.

A run enters through an API server, is persisted and queued, is leased and executed by a queue worker, writes checkpoints, publishes events through Redis, and is streamed back to clients when a `/stream` connection exists. At least one worker must listen to the queue; `N_JOBS_PER_WORKER` bounds concurrent execution per worker, not API request capacity.

```mermaid
sequenceDiagram
  participant Client
  participant API as API server
  participant DB as PostgreSQL
  participant Redis
  participant Worker as Queue worker
  Client->>API: Create run
  API->>DB: Persist pending run
  API->>Redis: Notify queue
  Redis->>Worker: Wake worker
  Worker->>DB: Lease run and load graph
  Worker->>DB: Write checkpoints and status
  Worker->>Redis: Publish stream events
  Redis-->>API: Forward events
  API-->>Client: Server-sent events
```

*This sequence shows the Agent Server request, durable execution, and streaming boundary.*

The public documentation build is `make build`, which installs dependencies and runs `pipeline build`. `.github/workflows/publish.yml` runs that target on pushes to `main` or manual dispatch, verifies `build/`, copies it under `public/build`, and force-updates the `prod` branch. Changes to the conceptual overview therefore publish through the normal documentation build; they do not require editing generated API output.

### API schema refresh

`.github/workflows/refresh-langsmith-openapi.yml` runs daily at 10:00 UTC or by manual dispatch. It invokes `scripts/process_langsmith_openapi.py --write`, writes `src/langsmith/langsmith-platform-openapi.json`, and opens or updates the standing `chore/refresh-langsmith-openapi` PR. The processor hides fleet/internal endpoints and adds human-readable group tags. The workflow appends later refreshes to an existing open PR, so schema changes receive the normal PR checks and review before publication.

Do not conflate this platform OpenAPI refresh with the Agent Server overview or the Agent Server changelog. The overview owns architecture and links; the OpenAPI file owns machine-readable platform schema; the changelog records release notes. The current workflow evidence does not show an automated generator for `agent-server-changelog.mdx`, so treat its content as its own owned documentation surface.

## Agent identity and trace-routing contract

The documentation model is workspace-first: a workspace contains agents, each trace belongs to one agent and one of the fixed Production, Staging, Development, or Local environments, and an identifier is immutable while a display name can change. Registration is a setup operation requiring `projects:create`; it returns environment-level `tracer_session_name` and `tracer_session_id`, while an existing identifier returns `409`. Use those returned values rather than deriving project identifiers from an agent name.

An agent address is an identifier plus an environment. Explicit code configuration wins over `LANGSMITH_AGENT_ID` and `LANGSMITH_AGENT_ENVIRONMENT`; a partial variable pair warns and leaves otherwise unaddressed calls untraced. Agent destinations must remain exclusive of legacy project destinations: mixed variables, `address` plus `project_name`, and mixed ingestion request fields are rejected or suppressed according to the routing contract.

Resolution maps an agent/environment address to the backing trace-storage UUID (`session_id`), which query APIs may call `project_id` or `project_ids`. It also supports experiment and workspace-evaluator addresses, returns `404` for missing or inaccessible resources, and is unsupported on BYOC (`501`). These are routing invariants, not instructions to duplicate on every deployment page.

### OpenTelemetry boundary

OpenTelemetry routing is carried in both `Langsmith-Agent-Id` and `Langsmith-Agent-Environment` headers. Span attributes do not select an agent. The Python exporter derives the headers from agent variables only when `OTEL_EXPORTER_OTLP_HEADERS` is unset; other exporters must set them explicitly. Partial headers, agent headers mixed with `Langsmith-Project`, and invalid address combinations produce `400` responses.

Endpoint construction is independent of agent addressing. `OTEL_EXPORTER_OTLP_ENDPOINT` is a base URL and OTLP/HTTP appends `/v1/traces`; `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` and collector `traces_endpoint` are used exactly as supplied. Putting `/v1/traces` in the generic base creates a duplicate path and a `404`; the focused endpoint tests cover both valid forms.

For procedure-level configuration, link to `src/langsmith/trace-with-opentelemetry.mdx` rather than copying its installation steps into this workflow page.

## Runnable examples and generated fragments

The Python, TypeScript, and Java trace-routing samples are runnable source files. They demonstrate `ls.agent_address(...)` in decorators or `tracing_context`, `AgentAddress` in TypeScript `traceable` configuration, and `AgentAddress` in a Java `TraceConfig` builder. `:remove:` regions retain executable validation outside the rendered snippet.

`make code-snippets` runs `scripts/extract_code_snippets.py` and `scripts/generate_code_snippet_mdx.py`; generated fragments must not be repaired by hand. `make test-code-samples` runs selected samples, and the GitHub workflow tests the `langsmith` sample directory as its own matrix leg. Pull requests run on changed sample files, while scheduled or manual runs test all samples; fork pull requests are skipped when provider secrets are required. Sources containing multiple snippets are intentionally excluded from public trace-link publication because no single trace unambiguously represents the source.

Use focused checks when changing these examples:

```bash
make test-code-samples FILES="src/code-samples/langsmith/log-traces-to-agent.py"
make test-code-samples FILES="src/code-samples/langsmith/log-traces-to-agent.ts"
make test-code-samples FILES="src/code-samples/langsmith/TraceAgentExample.java"
make code-snippets
```

Edit the marked source, execute it, regenerate snippets, and inspect the importing MDX. The generated output is a publication artifact, not the source of truth.

## Managed Deep Agents lifecycle

An MDA project has one required root entry: Python `agent.py` exporting a named `agent` created with `define_deep_agent`, or TypeScript `agent.ts`/`agent.tsx` exporting a named `agent` created with `defineDeepAgent`; supported `.mts` and `.cts` variants are accepted. `tools/mcp` is a managed declaration, while other tools and middleware are ordinary application code. `instructions.md` and `skills/` are synchronized managed Context Hub content. Paths such as identity, memory, direct children of channels and schedules, and sandbox enable managed capabilities.

`mda dev` compiles locally, creates a local Context Hub mock, starts the language-specific LangGraph development server, and opens Studio. It does not create a hosted deployment. Local identity, temporary sandbox fallback, non-provisioned schedules, and Local-environment traces are development defaults; in an agent-based workspace, Local traces are rejected until the matching agent record exists.

`mda deploy` crosses the hosted boundary: project source is archived from `.mda/build`, `instructions.md` and `skills/` go to Context Hub, non-reserved environment values become hosted secrets, and schedules reconcile only after the deployment is live. `--no-wait` exits before that state and skips schedule reconciliation. Region, BYOC, Agent Server type, Python version, and reserved-secret behavior belong to the deploy page and CLI reference; do not infer them from local-development guidance.

```mermaid
flowchart TD
  Dev["Developer"] --> Local["mda dev"]
  Local --> BuildLocal["Local compile and Context Hub mock"]
  BuildLocal --> Studio["Local LangGraph server and Studio"]
  Dev --> Deploy["mda deploy"]
  Deploy --> BuildHosted[".mda/build source archive"]
  Deploy --> Hub["Context Hub instructions and skills"]
  Deploy --> Secrets["Hosted non-reserved secrets"]
  Deploy --> Live["Hosted Agent Server live"]
  Live --> Schedules["Schedule reconciliation"]
  Deploy --> NoWait["--no-wait exits early"]
```

*This flow separates local development from the hosted deployment and its post-live schedule step.*

## Changelog and external freshness automation

`src/langsmith/agent-server-changelog.mdx` is an RSS-enabled release page describing Agent Server release streams and changes. Its ownership is explicit in `.github/CODEOWNERS`; do not claim that the weekly Cloud/Fleet pipeline generates it merely because both are changelog surfaces.

`.github/workflows/changelog-weekly.yml` runs Mondays or manually, reads merged `langchainplus` pull requests through the weekly pipeline, writes the Cloud and Fleet changelog pages, lints the entries, and opens or updates a review PR. It uses a GitHub App token because a bot-created PR must trigger normal pull-request checks. Dry runs put generated entries in the job summary instead of opening a PR.

Onboarding model freshness is different again. `scripts/data/onboarding_models.yaml` declares the external repository, ref, paths, current and preferred provider IDs, dated snapshots, and ignores. `scripts/check_onboarding_models.py` validates the registry, safely reads GitHub content or `--repo-dir`, reports stale IDs, and exits `0` for clean input, `1` for findings, or `2` for unreadable input. `.github/workflows/check-onboarding-models.yml` runs weekly or manually with read-only external access, publishes the report, and opens, updates, or closes a standing issue. Fix stale snippets in `langchain-ai/langchainplus`, not in this repository.

Focused onboarding tests cover provider-prefix detection, dated snapshots, false positives and ignores, safe source validation, local checkouts, registry validity, and exit behavior.

## Change checklist

1. Confirm the current page name and CODEOWNERS owner before changing Agent Server or changelog content.
2. For Agent Server architecture, edit `agent-server.mdx`; for endpoint schema, review the OpenAPI refresh PR; for release notes, use the changelog owner and its publication path.
3. For trace routing, preserve identifier-plus-environment addressing, exclusive legacy-project behavior, OTLP header pairing, and generic-versus-signal endpoint semantics.
4. For examples, edit runnable sources, run focused samples, regenerate fragments, and never hand-edit generated output.
5. For MDA, validate project discovery separately from `mda dev`, `mda deploy`, Context Hub, secrets, and schedule timing.
6. For onboarding models, update local policy only when the external contract changes and route snippet corrections to `langchainplus`.
7. Run `make build` for publication-facing changes; the publish workflow owns the final build and `prod` update.
