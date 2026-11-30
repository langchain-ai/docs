---
type: contributor routing guide
title: Repository Wiki Quickstart
description: Route documentation, navigation, generator, integration, sample, CI, or OpenWiki changes to their durable owner and smallest meaningful check. Use this entry point before editing authored source or derived output.
tags: [quickstart, documentation, routing, validation, automation]
verified:
  - by: openwiki/0.4.3
    at: 2026-11-30T08:08:22.575Z
sources:
  - id: openwiki-source-4d9cccca7700db7220ec055e
    resource: repo://.github/workflows/_test.yml
  - id: openwiki-source-164e2da859b5277df81c7d94
    resource: repo://.github/workflows/ci.yml
  - id: openwiki-source-6d4b4e707b8d60b6ccfa3425
    resource: repo://.github/workflows/openwiki-update.yml
  - id: openwiki-source-8037e2358a2c4f9b2c722a11
    resource: repo://AGENTS.md
  - id: openwiki-source-012f2c78e3b1446dfc35803f
    resource: repo://Makefile
  - id: openwiki-source-d0cdf44431684bdedf34705a
    resource: repo://pipeline/core/builder.py
  - id: openwiki-source-05ccef8d4cf1698187f20464
    resource: repo://pyproject.toml
  - id: openwiki-source-23775c3de52f3ab95a13cb8b
    resource: repo://README.md
  - id: openwiki-source-560bf24db9566b97ee19e383
    resource: repo://scripts/generate_code_snippet_mdx.py
generated: { by: "openwiki/0.4.3", at: "2026-11-30T08:08:22.575Z" }
---

# Repository Wiki Quickstart

This repository builds the Mintlify site [docs.langchain.com](https://docs.langchain.com) from authored inputs under `src/`. Start with the durable owner, not the rendered result: `build/`, preview branches, deployment-created endpoint pages, and other generated views are inspection or deployment artifacts. The API reference at [reference.langchain.com](https://reference.langchain.com) is generated outside this repository; report defects through the repository's reference-documentation issue template.

## Route the change

| Change | Durable owner | Start here | First meaningful check |
| --- | --- | --- | --- |
| Page prose, frontmatter, assets, or reusable MDX | `src/`, usually `src/oss/`, `src/langsmith/`, or `src/snippets/` | [Adding and moving pages](/openwiki/operations/adding-pages.md) | `make lint_prose FILES="src/path/to/page.mdx"`, then route/link checks as needed |
| New, moved, or retired route; redirects; site settings | `src/docs.json` | [Versioning and navigation](/openwiki/concepts/versioning.md) and [Adding and moving pages](/openwiki/operations/adding-pages.md) | `make broken-links-with-anchors`; run the removed-page redirect check for deletions or moves |
| Language/version output or preprocessing | `pipeline/` plus focused tests | [Build and preprocessing architecture](/openwiki/architecture/build-system.md) | focused unit test, then `make test` and a full build when routes change |
| Provider overview or another generated file | Its metadata and generator, never the output | [Testing and validation overview](/openwiki/testing/test-overview.md) | regenerate and inspect the diff |
| OpenAPI input or endpoint reference | Owning specification and refresh workflow | [Reference documentation integration](/openwiki/integrations/reference-docs.md) | `make check-openapi` for the committed Agent Server input |
| Runnable sample or displayed snippet | Program in `src/code-samples/`; derived trees are outputs | [Code sample lifecycle](/openwiki/workflows/code-sample-lifecycle.md) | execute the sample, then `make code-snippets` |
| Workflow, CI gate, preview, scheduled writer, or secret-bearing integration | `.github/workflows/`, invoked command, and focused tests | [GitHub Actions and CI automation](/openwiki/integrations/github-actions.md) | reproduce the invoked local target where possible; respect credential boundaries |
| Release coverage or evidence-driven documentation handoff | `docs-release-watch/` registry, product skill, schedule, and guarded tools | [Langsmith agent documentation](/openwiki/workflows/langsmith-agent-documentation.md) | release-watch evidence tests |
| Local install, build, watch, or preview | `Makefile`, `pipeline`, and source content | [Local development](/openwiki/workflows/local-development.md) and [CLI tools](/openwiki/operations/cli-tools.md) | `make build` or `make dev`, depending on the change |
| OpenWiki page or claim | `openwiki/` page and evidence-backed claims | [Repository source map](/openwiki/architecture/source-map.md) | verify cited source paths and submit the complete Claim set |

```mermaid
flowchart TD
  Request["Requested change"] --> Surface{"Authored or derived surface"}
  Surface -->|"Authored"| Owner["Edit durable source"]
  Surface -->|"Derived"| Upstream["Find upstream input or generator"]
  Owner --> Route{"Route or navigation changed"}
  Route -->|"Yes"| DocsJSON["Update src/docs.json and redirects"]
  Route -->|"No"| Focused["Run focused validation"]
  DocsJSON --> Focused
  Upstream --> Regenerate["Regenerate owned output"]
  Regenerate --> Focused
  Focused --> Review["Review source and emitted contract"]
```

*This flow separates authored inputs from derived artifacts before validation and review.*

## Keep the ownership model straight

`AGENTS.md` is the repository-wide authoring contract. Work in manually authored `src/` content, keep frontmatter descriptions free of Markdown, use Tabler icons, update `src/docs.json` when adding pages, and test examples. `src/docs.json` is the Mintlify navigation and site-configuration source of truth; directory placement alone does not make a page discoverable. Shared OSS content normally emits Python and JavaScript routes, while OpenWiki and Deep Agents Code are unversioned exceptions. Use [Versioned content workflow](/openwiki/workflows/versioned-content.md) for route-family decisions rather than duplicating its procedure here.

`pipeline/` owns preprocessing and build output. `DocumentationBuilder` reconstructs `build/`, including language variants, unversioned exceptions, LangSmith and Managed Deep Agents content, shared files, and snippet components. Do not patch `build/`. The committed Agent Server OpenAPI input is checked locally; Mintlify creates several endpoint page families at deployment time, so those generated pages are not local editing surfaces. The platform OpenAPI specification has its own refresh lifecycle; follow [LangSmith OpenAPI refresh](/openwiki/workflows/langsmith-openapi-refresh.md).

Generated integration and sample content has the same boundary. CI regenerates `src/oss/python/integrations/providers/overview.mdx` from package metadata and `pipeline/tools/partner_pkg_table.py`; change the generator or `packages.yml`. Programs in `src/code-samples/` are executed separately, while `src/code-samples-generated/` and `src/snippets/code-samples/` are extracted/generated outputs. External integration rows and download tables are owned by their metadata and refresh workflow; see [Integration listing automation](/openwiki/workflows/integration-listing-automation.md).

Task-specific procedures live in `.agents/skills/`; `make skills` links that tree into Claude Code's `.claude/skills/`. Use [Agent skills and authoring instructions](/openwiki/operations/agent-skills.md) for the instruction hierarchy. A change to a script, workflow, Make target, PR check, scheduled job, or skill also requires the `docs-tooling-notion` follow-up before handoff.

## Choose proportionate validation

- **Pipeline, parser, builder, or generator:** run its focused test, then `make test` when the change crosses components. `make test` runs pytest with network sockets disabled except Unix sockets.
- **Prose:** use `make lint_prose`; this proves style, not factual correctness.
- **Cross-references:** run `make check-cross-refs`.
- **Navigation, redirects, links, anchors, or MDX:** use `make broken-links-with-anchors` and, when relevant, `make check-mdx`.
- **OpenAPI:** use `make check-openapi`; it validates the built Agent Server specification, not every deployment-generated API page.
- **Samples and snippets:** execute the selected sample with `make test-code-samples FILES="src/code-samples/..."`, then regenerate with `make code-snippets`. The runner supports product/path filters and concurrent execution; credentialed CI may provide services unavailable locally.
- **Generated files:** regenerate from the owning input and review the diff. CI rejects provider-overview drift except for its documented automation bypasses.

Core CI runs on pushes to `main`, pull requests, and manual dispatch. It invokes reusable test, lint, and link jobs and separately checks conflict markers, source cross-references, integration URL schemes, and generated provider-overview drift. [Testing and validation overview](/openwiki/testing/test-overview.md) maps checks to their boundaries; [GitHub Actions and CI automation](/openwiki/integrations/github-actions.md) explains triggers, secrets, previews, and scheduled jobs.

For the normal local loop, use `make install`, `make build`, and `make dev`; the latter builds, watches `src/`, and serves `build/` through Mintlify. The Python `docs` CLI comes from `docs = "pipeline.cli:main"`; Make's site checks invoke the separate Mintlify `mint` CLI. A full build is safer after navigation, deletion, shared-file, package, or cross-file changes because incremental watching has narrower output coverage.

## OpenWiki maintenance

Keep this page as the routing entry point: link to the detailed owner page instead of copying its procedure. When source ownership, navigation, workflows, commands, or the planned wiki hierarchy changes, update this map and verify every link and cited path. The scheduled OpenWiki workflow runs `openwiki code --update --print` weekly or manually, with full git history, and opens an update PR for `openwiki`, `AGENTS.md`, and the workflow; it does not make those generated updates an excuse to edit source artifacts directly.

## Continue by domain

- [Repository source map](/openwiki/architecture/source-map.md) — durable ownership and source-to-output boundaries.
- [Build and preprocessing architecture](/openwiki/architecture/build-system.md) — builder control flow and route selection.
- [Preprocessing and cross-reference resolution](/openwiki/concepts/preprocessing.md) — language-sensitive links and references.
- [Versioning and navigation](/openwiki/concepts/versioning.md) — route families, redirects, and unversioned exceptions.
- [Mintlify integration](/openwiki/integrations/mintlify.md) — navigation, generated build output, deployment boundaries, and site checks.
- [Reference documentation integration](/openwiki/integrations/reference-docs.md) — OpenAPI inputs and external reference ownership.
- [Testing and validation overview](/openwiki/testing/test-overview.md) — focused, generated-site, sample, and CI checks.
- [Local documentation development](/openwiki/workflows/local-development.md) — install, build, watch, and preview lifecycle.
