---
type: integration boundary
title: Reference Documentation Integration
description: Maps ownership and lifecycle for the Agent Server, LangSmith REST, Tool Gateway, and Control Plane OpenAPI inputs. It also explains Mintlify navigation, deployment-generated pages, refresh entrypoints, and the limits of local validation.
tags: [api-reference, openapi, mintlify, langsmith, documentation-operations]
sources:
  - id: openwiki-source-5c124605ed6e394bffee862c
    resource: repo://.github/workflows/_check-links.yml
  - id: openwiki-source-5153f86e64d6ee0b305f72b3
    resource: repo://.github/workflows/refresh-langsmith-openapi.yml
  - id: openwiki-source-50be11a1bca7bd8d019d93c7
    resource: repo://.robin/auto-approve-rules/agent-server-openapi.md
  - id: openwiki-source-8037e2358a2c4f9b2c722a11
    resource: repo://AGENTS.md
  - id: openwiki-source-012f2c78e3b1446dfc35803f
    resource: repo://Makefile
  - id: openwiki-source-e52f38a56cc76188818237f7
    resource: repo://packages.yml
  - id: openwiki-source-dca59d03b9433eea9242c2e4
    resource: repo://pipeline/preprocessors/link_map.py
  - id: openwiki-source-0539c4d1a36abb10d1ed2fa9
    resource: repo://pipeline/tools/partner_pkg_table.py
  - id: openwiki-source-23775c3de52f3ab95a13cb8b
    resource: repo://README.md
  - id: openwiki-source-49f717adb7cc59501f5c17ac
    resource: repo://scripts/filter_mint_broken_links.py
  - id: openwiki-source-697851c98229599f97376bfb
    resource: repo://scripts/process_langsmith_openapi.py
  - id: openwiki-source-a9a8730b7e43a5ad2d0af4f1
    resource: repo://src/docs.json
  - id: openwiki-source-442324215d9c8d8250c31dd9
    resource: repo://src/langsmith/api-ref-control-plane.mdx
  - id: openwiki-source-e4b6d36053d63f016f9dd93d
    resource: repo://src/langsmith/server-api-ref.mdx
  - id: openwiki-source-11cb186ad15806b001231824
    resource: repo://src/langsmith/smith-api-ref.mdx
  - id: openwiki-source-e4f64bb0a31ff2d8ed6232cc
    resource: repo://src/langsmith/tool-gateway-openapi.json
  - id: openwiki-source-c2764a7369c8fbf3e49da6f8
    resource: repo://tests/unit_tests/test_check_cross_refs.py
  - id: openwiki-source-38d325b9c51f3c8dfd528917
    resource: repo://tests/unit_tests/test_filter_mint_broken_links.py
  - id: openwiki-source-a705099c7a4f6266d1ac4bb2
    resource: repo://tests/unit_tests/test_process_langsmith_openapi.py
generated: { by: "openwiki/0.4.3", at: "2026-12-14T08:08:11.236Z" }
verified:
  - by: openwiki/0.4.3
    at: 2026-12-14T08:08:11.236Z
---

# Reference Documentation Integration

This repository builds the authored `docs.langchain.com` site. It does **not** build [reference.langchain.com](https://reference.langchain.com/python/): generated API reference for LangChain, LangGraph, LangSmith, and integrations is built and deployed elsewhere as separate [Python](https://reference.langchain.com/python/) and [JavaScript/TypeScript](https://reference.langchain.com/javascript/) sites.

The repository has three distinct reference boundaries:

1. Authored Markdown and MDX use semantic `@[symbol]` markers that preprocess into links to the external SDK reference site.
2. `src/docs.json` declares OpenAPI inputs that Mintlify turns into endpoint pages at deployment.
3. `packages.yml` supplies package metadata used by the generated integration listing to choose a hosted reference URL or a PyPI fallback. It is routing metadata, not a generator for package reference pages.

```mermaid
flowchart TD
  Authored["Authored MDX semantic reference"] --> Preprocess["Documentation preprocessor"]
  Preprocess --> Map["Scoped link map"]
  Map --> External["reference.langchain.com"]
  Packages["packages.yml metadata"] --> Listing["Generated integration listing"]
  Listing --> PackageDest["Hosted reference URL or PyPI"]
  Spec["OpenAPI input"] --> Config["docs.json declaration"]
  Config --> Deploy["Mintlify deployment"]
  Deploy --> Endpoints["Generated endpoint pages"]
```

*This separates SDK links, package destination selection, and deployment-time OpenAPI publication.*

## Semantic links and package destinations

Use semantic markers rather than hard-coded SDK-reference URLs:

```markdown
@[StateGraph]
@[Build a graph][StateGraph]
@[`StateGraph`]
```

The preprocessor resolves these forms through `SCOPE_LINK_MAPS`, assembled from scoped `LINK_MAPS` entries in `pipeline/preprocessors/link_map.py`. Python and JavaScript maps associate symbol names with `reference.langchain.com` URLs; some LangSmith entries resolve to local `docs.langchain.com` routes for this repository's OpenAPI-generated surface. Add or correct a map entry when a symbol must be linkable; do not duplicate the destination in authored pages.

Autolinking starts in the page's default scope, switches inside `:::python` or `:::js` fences, and resets at a bare `:::`. Ordinary fenced code is unchanged. An escaped marker such as `\\@[StateGraph]` is emitted as literal text after the escape is removed. An unknown name logs an informational warning and remains unchanged; the `global` scope logs an error and falls back to Python.

`make check-cross-refs` scans Markdown and MDX under `src/`, ignoring ordinary code fences, escaped markers, `snippets/code-samples/`, and `node_modules`. `oss/python/` defaults to Python, `oss/javascript/` to JavaScript, shared `oss/` files to both, and non-OSS content to Python. This establishes local map membership; it does not prove that a rendered route, redirect, anchor, or external destination is reachable.

`packages.yml` describes package identity and publication metadata, including `repo`, optional `path`, integration visibility, JavaScript package names, download data, provider-page overrides, and `has_reference_docs`. The latter opts eligible third-party packages into hosted reference documentation; without it, the package URL falls back to PyPI. `pipeline/tools/partner_pkg_table.py` generates the provider overview: monorepo and `langchain-ai` packages use `reference.langchain.com`, eligible third-party packages require `has_reference_docs`, and integration links use the canonical top-level `/python/<package>` path. Change `packages.yml` or table policy, then regenerate; do not hand-edit generated output.

## OpenAPI ownership and lifecycle matrix

Mintlify generates endpoint pages at deployment from declarations in `src/docs.json`. Those pages are not repository-authored Markdown or MDX and are absent from the local `build/` output. Do not create placeholder endpoint pages or patch generated routes locally.

| API section | Repository input | Ownership and lifecycle | Navigation and generated route |
| --- | --- | --- | --- |
| Agent Server API | `src/langsmith/agent-server-openapi.json` | Committed here, but synchronized by the private `langchainplus` monorepo's `langgraph-api-sync-openapi.yml`, which copies `langgraph-api/api/openapi.json` into update PRs. The standalone `langgraph-api` repository is archived. | Deploy → Get started → Reference; `langsmith/agent-server-api/` |
| Control Plane API | No local file; `https://api.host.langchain.com/openapi.json` | Fetched by Mintlify at deployment. Correct the service-owned remote source rather than committing a copy. | Deploy → Get started → Reference; `/api-reference/` |
| LangSmith REST API | `src/langsmith/langsmith-platform-openapi.json` | Committed derived input, refreshed by `.github/workflows/refresh-langsmith-openapi.yml` from `https://api.smith.langchain.com/openapi.json` after repository policy processing. Do not edit by hand. | Monitor → Reference; `langsmith/smith-api/` |
| Tool Gateway API | `src/langsmith/tool-gateway-openapi.json` | Committed specification owned in this repository; it is outside the scheduled LangSmith REST refresh workflow, so changes require an explicit repository update rather than the LangSmith refresh job. | Agent Governance → Tool Gateway → Reference; `langsmith/tool-gateway-api/` |

```mermaid
flowchart LR
  Agent["Committed Agent Server JSON"] --> Config["docs.json"]
  Control["Control Plane remote URL"] --> Config
  Rest["Committed LangSmith REST JSON"] --> Config
  Gateway["Committed Tool Gateway JSON"] --> Config
  Config --> Mint["Mintlify deployment"]
  Mint --> Routes["Hosted endpoint pages"]
```

*The repository owns declarations and selected inputs; Mintlify owns the endpoint-page generation step.*

The committed overview pages sit beside their generated sections: `langsmith/server-api-ref.mdx`, `langsmith/api-ref-control-plane.mdx`, `langsmith/smith-api-ref.mdx`, and `langsmith/tool-gateway-api-ref.mdx` provide authored context, while the OpenAPI declarations produce endpoint reference pages. Current `docs.json` entries pair the first two in the Deploy → Get started → Reference group, place LangSmith REST under Monitor → Reference, and place Tool Gateway under Agent Governance → Tool Gateway → Reference.

## Update and validate each input

### Agent Server

The external synchronization PR is titled `Update Agent ServerOpenAPI spec for API version X.Y.Z` and copies `langgraph-api/api/openapi.json`. Do not edit `src/langsmith/agent-server-openapi.json` by hand. The committed Robin rule permits automatic approval only when the GitHub API reports author `langtions-bot[bot]`, the head branch is exactly `update-openapi-spec`, the only changed file is this valid JSON spec, and there are no unresolved findings. Older version-suffixed branches require human review; large path removals or suspicious top-level `openapi`, `info`, or `servers` changes also require review.

`make check-openapi` builds the docs and runs `mint openapi-check langsmith/agent-server-openapi.json` from `build/`. Despite its name, the target currently checks the Agent Server specification only. CI invokes it through the link-check workflow; it does not validate the deployment-fetched Control Plane API, LangSmith REST API, or Tool Gateway API.

### LangSmith REST

The scheduled workflow runs daily at 10:00 UTC and on demand:

```bash
uv run python scripts/process_langsmith_openapi.py --write
```

By default the processor fetches `https://api.smith.langchain.com/openapi.json`, rejects other hosts, and uses a 30-second timeout. `--input` supplies controlled local JSON; `--output` selects a destination, but writing occurs only with `--write`. Without `--write`, transformed JSON is printed to standard output.

The processor hides configured Fleet, feedback, internal, infrastructure, metrics, health, and selected system operations; groups and orders tags; and normalizes operation titles. Visible non-sandbox v2 operations receive `(v2)` labels. Existing Beta and v2 markers are removed before normalized markers are reapplied, making repeated processing idempotent. Policy belongs in `scripts/process_langsmith_openapi.py`, not in the generated JSON.

The workflow uses a GitHub App token, stages only `src/langsmith/langsmith-platform-openapi.json`, reuses an open `chore/refresh-langsmith-openapi` PR when available, and makes no commit when the generated file is unchanged. A changed file is committed to the standing branch; approvals are dismissed after new commits, and a newly created refresh PR is configured for auto-merge after its required checks and approval rule pass. Treat the PR and its merge as the publication boundary for externally sourced reference changes.

## Validation limits and failure boundaries

`make broken-links` and `make broken-links-with-anchors` build first, run Mintlify from `build/` with redirect validation, filter through `scripts/filter_mint_broken_links.py`, and fail when filtered output still contains an indented link report. The anchor-aware command additionally checks anchors and is used by CI.

The filter excludes reports for the four deployment-generated destinations—`/langsmith/agent-server-api/`, `/langsmith/smith-api`, `/langsmith/tool-gateway-api/`, and `/api-reference/`—because those routes are absent locally. It also removes complete standalone `snippets/` sections and selected legacy false positives. Anchor mode removes only the named SmithDB migration, feedback annotation-queue, and `env-var-cloud` exemptions; other broken links and anchors remain failures. A passing local check therefore does not prove a hosted OpenAPI route or excluded anchor.

Focused tests cover Python and JavaScript scope selection, shared-file validation, unresolved/custom-title/backtick/multiple references, and code-block, escaped-reference, and code-sample exclusions. Filter tests preserve genuine failures and non-exempt anchors while checking the OpenAPI and snippet exclusions. The processor tests protect exact-path hiding behavior, including keeping `/v2/sql/query/stats` and `/v2/runs/query` visible when `/v2/sql/query` is hidden; they do not render endpoint pages or exercise network fetching, CLI writes, GitHub automation, or deployment.

## Route issues to the owning system

For missing pages, broken links, or incorrect signatures on `reference.langchain.com`, open the [Reference Documentation issue](https://github.com/langchain-ai/docs/issues/new?template=04-reference-docs.yml). The template requires an issue type, language, and detailed description and collects a product plus an optional reference-page URL. Fixes belong in external reference-generation tooling, not this repository.

Change this repository for authored markers and map entries, preprocessing or source-check behavior, package metadata or listing policy, `docs.json` declarations, Agent Server synchronization inputs through their owning workflow, or a reviewed LangSmith REST refresh. Preserve the boundary: external SDK reference is owned elsewhere, committed OpenAPI inputs retain their own update policy, remote inputs stay remote, and Mintlify—not hand-authored endpoint MDX—creates endpoint documentation.

## Related documentation

- [Repository Source Map](/openwiki/architecture/source-map.md) — ownership and generated-artifact boundaries.
- [Mintlify Integration](/openwiki/integrations/mintlify.md) — deployment, previews, hosted artifacts, and rendered-site checks.
- [Testing overview](/openwiki/testing/test-overview.md) — repository validation patterns.
- [LangSmith OpenAPI Refresh](/openwiki/workflows/langsmith-openapi-refresh.md) — processor policy and refresh-PR lifecycle.
