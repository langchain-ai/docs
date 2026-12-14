---
type: documentation workflow
title: LangSmith Agent Documentation Workflow
description: Maps authoritative LangSmith agent documentation, runnable samples, managed-agent project inputs, OpenAPI surfaces, ownership, and validation or publication automation. Use it to choose the correct edit location and focused checks.
tags: [langsmith, agents, managed-agents, documentation, observability, automation]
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
  - id: openwiki-source-feabf694bd1c735a2cb5c3b3
    resource: repo://src/langsmith/managed-agents-deploy.mdx
  - id: openwiki-source-f0445dfb2f56235a4176383a
    resource: repo://src/langsmith/managed-agents-local-development.mdx
  - id: openwiki-source-acac7f6e4c996823f8e05690
    resource: repo://src/langsmith/managed-agents-project-structure.mdx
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
verified:
  - by: openwiki/0.4.3
    at: 2026-12-14T08:08:11.236Z
generated: { by: "openwiki/0.4.3", at: "2026-12-14T08:08:11.236Z" }
---

## Scope and source-of-truth boundaries

This page documents the repository workflow, not a replacement for the product procedures linked from the source pages. Keep product contracts separate from repository mechanics:

- **Agent identity and trace destinations** are product contracts: registry, environments, SDK routing, and OpenTelemetry addressing.
- **Agent Server** has a conceptual runtime page and a separate machine-readable platform schema.
- **Managed Agents** has separate project-structure, local-development, and hosted-deployment lifecycle boundaries.
- **Runnable examples** live in `src/code-samples/`; rendered snippets are derived output.
- **Freshness automation** has distinct paths for OpenAPI, changelogs, onboarding models, and public sample traces.

```mermaid
flowchart TD
  Product["Product source pages and API schema"] --> Build["make build"]
  Samples["Runnable code samples"] --> SampleChecks["Focused sample tests"]
  Samples --> Snippets["make code-snippets"]
  Snippets --> Build
  Build --> Publish["publish.yml publishes public/build"]
  Product --> OpenAPI["Daily OpenAPI refresh PR"]
  Changelog["Weekly Cloud and Fleet pipeline"] --> ChangelogPR["Reviewed changelog PR"]
  External["External langchainplus snippets"] --> ModelCheck["Scheduled read-only model check"]
  ModelCheck --> Issue["Standing GitHub issue"]
```

*The diagram separates the normal documentation build from generated API, changelog, external-content, and sample-snippet maintenance paths.*

### Ownership map

| Surface | Edit or generation authority | Boundary |
| --- | --- | --- |
| Agent Server overview | `src/langsmith/agent-server.mdx` | Explains runtime concepts and links to the API reference; it is not the API schema. |
| Agent Server changelog | `src/langsmith/agent-server-changelog.mdx` | CODEOWNERS assigns `/src/langsmith/agent-server-changelog*` to `@lnhsingh`; do not infer that the weekly Cloud/Fleet pipeline owns it. |
| Agent Server documentation | `/src/langsmith/agent-server*` | CODEOWNERS assigns this family to `@seanangio`, except the changelog-specific rule. |
| Platform API schema | `src/langsmith/langsmith-platform-openapi.json` | The refresh workflow fetches, filters, and proposes changes; review the generated PR rather than hand-editing routine refresh output. |
| Managed Agents | `/src/langsmith/managed-agents*` | CODEOWNERS assigns the family to `@npentrel`, including deployment, local development, project structure, and changelog pages. |
| Agent registry and routing | The platform-owned agent pages such as `create-an-agent.mdx` and `log-traces-to-agent.mdx` | CODEOWNERS assigns these pages to `@fjmorris`; do not treat them as Managed Agents implementation pages. |
| Runnable examples | `src/code-samples/` | Edit source files; `make code-snippets` generates fragments and `make test-code-samples` executes samples. |
| Onboarding model snippets | `langchain-ai/langchainplus` | This repository reads and reports stale IDs; it does not edit external snippets. |

For repository-level conventions, also see [Reference Documentation Integration](/openwiki/integrations/reference-docs.md), [Adding Pages](/openwiki/operations/adding-pages.md), [Test Overview](/openwiki/testing/test-overview.md), and [Release Watch](/openwiki/workflows/release-watch.md).

## Agent Server and OpenAPI publication

`src/langsmith/agent-server.mdx` is the conceptual Agent Server overview. It covers assistants, threads, runs, persistence, queueing, graph loading, PostgreSQL-backed resource data and persistence, Redis-backed task signaling and streaming, API-server and queue-worker roles, and run lifecycle. The platform OpenAPI source is a separate machine-readable surface; do not duplicate endpoint schemas in the overview.

The documented run boundary is: an API server accepts a run, persists and queues it, a queue worker leases and executes it, checkpoints are written, Redis publishes events, and an active `/stream` connection receives the stream. At least one worker must listen to the queue; `N_JOBS_PER_WORKER` bounds concurrent execution per worker rather than API request capacity.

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

The normal publication build is `make build`, which installs dependencies and runs `pipeline build`. `.github/workflows/publish.yml` runs it for pushes to `main` or manual dispatch, verifies `build/`, copies it to `public/build`, and force-updates the `prod` branch.

### Platform OpenAPI refresh

`.github/workflows/refresh-langsmith-openapi.yml` runs daily at 10:00 UTC or manually. It invokes `scripts/process_langsmith_openapi.py --write`, writes `src/langsmith/langsmith-platform-openapi.json`, filters fleet and internal endpoints, and adds human-readable group tags. It reuses the open `chore/refresh-langsmith-openapi` PR by appending commits; otherwise it creates a PR and enables auto-merge after required checks. Review this generated change separately from the Agent Server overview and changelog.

## Agent identity and trace-routing contract

The product documentation model is workspace-first: a workspace contains agents, each trace belongs to one agent and one of the fixed Production, Staging, Development, or Local environments, and an identifier is immutable while a display name can change. Agents may be created in Studio, connected as externally hosted agents, created through SDK or REST, or created by deployment. Studio agents cannot have a deployment; connected and SDK or API-created agents can be deployed later, and deployment performs registration. Registration requires `projects:create`, returns environment-level `tracer_session_name` and `tracer_session_id`, and returns `409` for an existing identifier. Use returned environment values rather than deriving project identifiers from an agent name.

The environment's returned `tracer_session_name` is the compatibility value for integrations that require a project name. Its `tracer_session_id`, or the resolved `session_id`, is used by APIs with `project_id` or `project_ids` fields. Read these values from the environment rather than deriving them from an agent name.

An agent address is an identifier plus an environment. Explicit code configuration takes precedence over `LANGSMITH_AGENT_ID` and `LANGSMITH_AGENT_ENVIRONMENT`; a partial variable pair warns and leaves otherwise unaddressed calls untraced. Agent destinations are exclusive of legacy project destinations: conflicting variables, `address` plus `project_name`, and mixed ingestion request fields are rejected or suppressed according to the routing contract.

Resolution maps an agent/environment address to the backing trace-storage UUID (`session_id`), which query APIs may call `project_id` or `project_ids`. It also supports experiment and workspace-evaluator addresses, returns `404` for missing or inaccessible resources, and is unsupported on BYOC (`501`).

### OpenTelemetry boundary

OpenTelemetry routing requires both `Langsmith-Agent-Id` and `Langsmith-Agent-Environment` headers. Span attributes do not select an agent. The Python exporter derives the headers from agent variables only when `OTEL_EXPORTER_OTLP_HEADERS` is unset; other exporters must set them explicitly. Partial headers, agent headers mixed with `Langsmith-Project`, and invalid address combinations produce `400` responses.

Endpoint construction is independent of agent addressing. `OTEL_EXPORTER_OTLP_ENDPOINT` is a base URL and OTLP/HTTP appends `/v1/traces`; `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` and collector `traces_endpoint` are used exactly as supplied. A generic base containing `/v1/traces` creates a duplicate path and a `404`; focused endpoint tests cover both valid forms. For procedure-level configuration, link to `src/langsmith/trace-with-opentelemetry.mdx` rather than copying installation steps here.

## Runnable examples and generated snippets

The Python, TypeScript, and Java trace-routing samples are runnable source files. They demonstrate `ls.agent_address(...)` in decorators or `tracing_context`, `AgentAddress` in TypeScript `traceable` configuration, and `AgentAddress` in a Java `TraceConfig` builder. `:remove:` regions retain executable validation outside rendered snippets.

`make code-snippets` runs `scripts/extract_code_snippets.py` and `scripts/generate_code_snippet_mdx.py`; generated fragments must not be repaired by hand. `make test-code-samples` runs selected sources. `test-code-samples.yml` gives `src/code-samples/langsmith` its own matrix leg, tests changed files on pull requests, tests all samples on scheduled or manual runs, and skips fork pull requests when provider secrets are unavailable. Sample tracing updates `src/code-samples/trace-links.json` and regenerates snippets; multi-snippet sources are skipped for public trace-link publication because no single trace unambiguously represents the source.

Focused commands for the routing examples are:

```bash
make test-code-samples FILES="src/code-samples/langsmith/log-traces-to-agent.py"
make test-code-samples FILES="src/code-samples/langsmith/log-traces-to-agent.ts"
make test-code-samples FILES="src/code-samples/langsmith/TraceAgentExample.java"
make code-snippets
```

Edit the marked source, execute it, regenerate snippets, and inspect importing MDX. The generated output is a publication artifact, not the source of truth.

## Managed Agents lifecycle

A Managed Agents project has one required root entry: Python `agent.py` exporting a named `agent` created with `define_deep_agent`, or TypeScript `agent.ts` or `agent.tsx` exporting a named `agent` created with `defineDeepAgent`; supported `.mts` and `.cts` variants are accepted. `tools/mcp` is a managed declaration, while other tools and middleware are ordinary application code. `instructions.md` and `skills/` are synchronized managed Context Hub content. `identity`, `memory`, direct children of `channels` and `schedules`, and `sandbox` enable managed capabilities. Evals runtime files under `.mda/evals/` are not included in the deployed build.

`mda dev` validates and compiles into `.mda/dev`, copies local environment values, adds local-only identity configuration when needed, creates a local Context Hub mock for instructions, skills, and memory, starts the language-specific LangGraph development server, and opens Studio. It does not create or update a hosted deployment. Local traces target the agent's Local environment and are rejected until the matching agent record exists; create it once in the UI or API, or deploy once. Studio chat still works while those traces are rejected.

Local defaults are intentionally not production semantics: identity gets a local test user, an unavailable sandbox falls back to a temporary local folder, Python schedules run locally unless `--no-schedules` is set, and the TypeScript server lists schedules but does not run them locally. Validate identity, sandbox, and schedule behavior in a development deployment before relying on it in production.

`mda deploy` crosses the hosted boundary. It compiles project source into `.mda/build`, archives that source for the hosted deployment, syncs `instructions.md` and `skills/` to Context Hub, forwards non-reserved `.env` values as hosted deployment secrets, and reconciles declared schedules after the deployment reaches `DEPLOYED`. Reserved platform variables, `.env`, and `.env.*` files are not copied into the source archive. `--no-wait` exits before the deployment is live and therefore skips schedule reconciliation for that invocation.

```mermaid
flowchart TD
  Dev["Developer"] --> Local["mda dev"]
  Local --> LocalBuild[".mda/dev and local Context Hub mock"]
  LocalBuild --> Studio["Local Agent Server and Studio"]
  Dev --> Deploy["mda deploy"]
  Deploy --> HostedSource[".mda/build source archive"]
  Deploy --> Hub["Context Hub instructions and skills"]
  Deploy --> Secrets["Hosted non-reserved secrets"]
  Deploy --> Live["Hosted Agent Server reaches DEPLOYED"]
  Live --> Schedules["Schedule reconciliation"]
  Deploy --> NoWait["--no-wait exits before live"]
```

*This flow separates local development from hosted deployment and its post-live schedule step.*

### Repository skill links

The repository's `skills` Make target creates or refreshes `.claude/skills/*` symlinks to `.agents/skills/*`; it skips an existing non-symlink and removes stale symlinks. This is repository tooling for authoring and development, distinct from a Managed Agent project's deployed `skills/` content, which is synchronized to Context Hub by `mda deploy`.

## Changelog and external freshness automation

`src/langsmith/agent-server-changelog.mdx` is an RSS-enabled Agent Server release page. CODEOWNERS assigns the `agent-server-changelog*` path to `@lnhsingh`; the weekly Cloud/Fleet pipeline does not establish ownership of this page. `.github/workflows/changelog-weekly.yml` runs Mondays or manually, reads merged `langchainplus` pull requests, writes Cloud and Fleet changelog pages, lints entries, and opens or updates a review PR. Dry runs write generated entries to the job summary instead.

The onboarding model checker is separate: `scripts/data/onboarding_models.yaml` declares the external repository, ref, paths, provider IDs, snapshots, and ignores; `scripts/check_onboarding_models.py` reads GitHub content or `--repo-dir`, reports stale IDs, and exits `0` for clean input, `1` for findings, or `2` for unreadable input. Its weekly or manual workflow uses read-only external access, publishes a report, and opens, updates, or closes a standing issue. Fix stale snippets in `langchain-ai/langchainplus`, not in this repository. Focused tests cover provider-prefix detection, dated snapshots, false positives and ignores, safe source validation, local checkouts, registry validity, and exit behavior.

## Change checklist

1. Confirm the current path and CODEOWNERS owner before changing Agent Server, Platform, Managed Agents, or changelog content.
2. For Agent Server architecture, edit `agent-server.mdx`; for platform endpoint schema, review the OpenAPI refresh PR; for release notes, use the changelog owner and its own publication path.
3. For trace routing, preserve identifier-plus-environment addressing, exclusive legacy-project behavior, paired OTLP headers, and generic-versus-signal endpoint semantics.
4. For examples, edit runnable sources, run focused samples, regenerate fragments, and never hand-edit generated output or trace-link-derived snippets.
5. For Managed Agents, validate project discovery separately from `mda dev`, `mda deploy`, Context Hub synchronization, secret routing, and schedule timing.
6. Keep repository `.agents/skills` linking separate from deployed Managed Agent `skills/` content.
7. For onboarding models, update local policy only when the external contract changes and route snippet corrections to `langchainplus`.
8. Run `make build` for publication-facing changes; `publish.yml` owns the final build and `prod` update.
