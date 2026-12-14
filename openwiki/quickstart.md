---
type: contributor routing guide
title: Repository Wiki Quickstart
description: Route documentation, navigation, build, integration, sample, CI, and OpenWiki changes to their durable owner and smallest meaningful verification. Use this entry point before editing authored source or generated output.
tags: [quickstart, documentation, routing, validation, automation]
sources:
  - id: openwiki-source-4d9cccca7700db7220ec055e
    resource: repo://.github/workflows/_test.yml
  - id: openwiki-source-cd8ce4cab6d5813e24c657a0
    resource: repo://.github/workflows/check-orphaned-files.yml
  - id: openwiki-source-164e2da859b5277df81c7d94
    resource: repo://.github/workflows/ci.yml
  - id: openwiki-source-6d4b4e707b8d60b6ccfa3425
    resource: repo://.github/workflows/openwiki-update.yml
  - id: openwiki-source-ab1fde575d4a62f46a1ec45c
    resource: repo://.robin/auto-approve-rules/openwiki-update.md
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
generated: { by: "openwiki/0.4.3", at: "2026-12-14T08:08:11.236Z" }
verified:
  - by: openwiki/0.4.3
    at: 2026-12-14T08:08:11.236Z
---

# Repository Wiki Quickstart

Use this page as the routing entry point. Find the durable owner first, edit authored inputs or the owning generator, then run the smallest check that proves the changed contract. `docs.langchain.com` is built from `src/` into disposable `build/` output; `reference.langchain.com` is generated outside this repository.

## Route the change

| Change | Durable owner | Read next | Smallest useful check |
| --- | --- | --- | --- |
| Page prose, frontmatter, assets, or reusable MDX | `src/` (`src/oss/`, `src/langsmith/`, `src/snippets/`) | [Adding and moving pages](/openwiki/operations/adding-pages.md) | `make lint_prose FILES="src/path/to/page.mdx"` |
| New, moved, or retired page; navigation; redirects | `src/docs.json` plus the page source | [Adding and moving pages](/openwiki/operations/adding-pages.md) and [Versioned content](/openwiki/workflows/versioned-content.md) | `make broken-links-with-anchors`; run the removed-page redirect check for moves/deletions |
| Language variants, routes, preprocessing, or builder behavior | `pipeline/` and focused tests | [Build system](/openwiki/architecture/build-system.md), [Preprocessing](/openwiki/concepts/preprocessing.md), and [Versioning](/openwiki/concepts/versioning.md) | owning focused test, then `make test`; build when output or routes change |
| Generated provider, integration, download, egress, or changelog content | metadata/input plus its generator | [Source map](/openwiki/architecture/source-map.md) and [Testing overview](/openwiki/testing/test-overview.md) | regenerate and inspect the diff; never hand-edit the generated file |
| OpenAPI or endpoint reference | committed specification or refresh workflow | [Reference docs](/openwiki/integrations/reference-docs.md) and [Mintlify](/openwiki/integrations/mintlify.md) | `make check-openapi` for the committed Agent Server input |
| Runnable sample or displayed snippet | `src/code-samples/` (derived trees are outputs) | [Code sample lifecycle](/openwiki/workflows/code-sample-lifecycle.md) and [NPM snippet overlay](/openwiki/integrations/npm-snippets.md) | execute the sample, then `make code-snippets` |
| Workflow, CI gate, preview, scheduled writer, or secret-bearing integration | `.github/workflows/`, invoked command, and focused tests | [GitHub Actions](/openwiki/integrations/github-actions.md) | reproduce the invoked local target where possible; preserve credential boundaries |
| Unused source-file cleanup | `scripts/check_orphaned_files.py`, `src/`, and exceptions data | [CLI tools](/openwiki/operations/cli-tools.md) and [GitHub Actions](/openwiki/integrations/github-actions.md) | `make check-orphans`; use `make clean-orphans` only after reviewing its deletions |
| Release coverage or evidence-driven handoff | `docs-release-watch/`, product skill, schedule, and guarded tools | [Release watch](/openwiki/workflows/release-watch.md) and [LangSmith agent documentation](/openwiki/workflows/langsmith-agent-documentation.md) | release-watch evidence tests |
| Local install, build, watch, or preview | `Makefile`, `pipeline`, and source content | [Local development](/openwiki/workflows/local-development.md) and [CLI tools](/openwiki/operations/cli-tools.md) | `make build` or `make dev` |
| OpenWiki page or claim | `openwiki/` page and cited repository evidence | [Source map](/openwiki/architecture/source-map.md) | verify cited paths and submit the complete Claim set |

```mermaid
flowchart TD
  Request["Requested change"] --> Surface{"Authored or derived surface"}
  Surface -->|"Authored"| Owner["Edit durable source"]
  Surface -->|"Derived"| Input["Find owning input or generator"]
  Owner --> Route{"Route or navigation changed"}
  Route -->|"Yes"| Navigation["Update src/docs.json and redirects"]
  Route -->|"No"| Focused["Run focused validation"]
  Navigation --> Focused
  Input --> Regenerate["Regenerate owned output"]
  Regenerate --> Focused
  Focused --> Review["Review source and emitted contract"]
```

*This flow separates durable inputs from derived artifacts before validation and review.*

## Keep ownership and output boundaries straight

`AGENTS.md` is the repository-wide authoring contract: work in manually authored `src/`, keep frontmatter descriptions free of Markdown, use Tabler icons, update `src/docs.json` for new pages, and test examples. Directory placement alone does not make a page discoverable. Shared OSS content normally emits Python and JavaScript route variants; OpenWiki and Deep Agents Code are unversioned exceptions. Use [Versioned content](/openwiki/workflows/versioned-content.md) for route-family decisions.

`pipeline/` owns preprocessing and the build. `DocumentationBuilder` reconstructs `build/`, including language variants, unversioned exceptions, LangSmith and Managed Deep Agents content, shared files, and snippet components. Never patch `build/`; run `make build` or `make dev`. Mintlify creates some OpenAPI endpoint pages at deployment time, so those pages are not local editing surfaces. Follow [LangSmith OpenAPI refresh](/openwiki/workflows/langsmith-openapi-refresh.md) for the platform specification.

Generated content has the same boundary. CI regenerates `src/oss/python/integrations/providers/overview.mdx` from package metadata and `pipeline/tools/partner_pkg_table.py`; change the generator or `packages.yml`. Programs in `src/code-samples/` are executable owners, while `src/code-samples-generated/` and `src/snippets/code-samples/` are derived. External integration rows and download tables belong to their metadata and refresh workflow; see [Integration listing automation](/openwiki/workflows/integration-listing-automation.md).

Task-specific procedures live in `.agents/skills/`; `make skills` links them into `.claude/skills/` for Claude Code. Use [Agent skills and instruction layers](/openwiki/operations/agent-skills.md). Changes to a script, workflow, Make target, PR check, scheduled job, or skill also require the `docs-tooling-notion` follow-up before handoff.

## Choose proportionate verification

- **Pipeline, parser, builder, or generator:** run its focused unit test; widen to `make test` when the change crosses components. `make test` runs pytest with network sockets disabled except Unix sockets.
- **Prose or Markdown:** use `make lint_prose FILES="src/..."` or `make lint_md` as applicable; these prove style, not factual correctness.
- **Cross-references:** run `make check-cross-refs`.
- **Navigation, redirects, links, anchors, or MDX:** use `make broken-links-with-anchors` and, when relevant, `make check-mdx`. For a removed or renamed navigated page, run `python scripts/check_removed_pages_redirects.py <base_docs.json> src/docs.json`.
- **OpenAPI:** use `make check-openapi`; it validates the built Agent Server specification, not every deployment-generated API page.
- **Samples and snippets:** run `make test-code-samples FILES="src/code-samples/..."`, then `make code-snippets`. Credentialed CI may provide services unavailable locally.
- **Generated files:** regenerate from the owning input and review the diff. CI rejects provider-overview drift except for documented automation bypasses.
- **Orphan candidates:** start with `make check-orphans`, which reports unused non-page files. `make clean-orphans` applies the safe deletions; inspect the report and retain externally linked files through `scripts/data/orphan_exceptions.txt` when needed.

Core CI runs on pushes to `main`, pull requests, and manual dispatch. It invokes reusable test, lint, and documentation-link jobs and separately checks conflict markers, source cross-references, integration URL schemes, and generated provider-overview drift. The separate orphan-cleanup workflow is manual-only, defaults to a dry run, uploads its report, and can force-update a standing cleanup PR only after a non-dry-run on `main` finds changes. [Testing overview](/openwiki/testing/test-overview.md) maps checks to failure boundaries; [GitHub Actions](/openwiki/integrations/github-actions.md) explains triggers, secrets, previews, scheduled writers, and cleanup boundaries.

For the normal local loop, use `make install`, `make build`, and `make dev`; `make dev` builds, watches `src/`, and serves `build/` through Mintlify. The Python `docs` CLI is declared as `docs = "pipeline.cli:main"`; Make's site checks invoke the separate Mintlify `mint` CLI. A full build is safer after navigation, deletion, shared-file, package, or cross-file changes because incremental watching has narrower output coverage.

## OpenWiki maintenance

Keep this page as a routing map: link to durable owner pages instead of copying their procedures. When ownership, navigation, workflows, commands, or the planned wiki hierarchy changes, refresh the map and verify every link and cited path. The OpenWiki update workflow runs weekly on Monday or by manual dispatch, checks out full history, executes `openwiki code --update --print`, and proposes changes through the `openwiki/update` pull request. Robin may auto-approve only when the author, branch, changed-file scope, completion state, and secret scan all match the rule; otherwise require human review. OpenWiki pages are an evidence index for agents, not published docs, and generated state under `openwiki/.claims/` is not a review surface beyond secret checks.

## Continue by domain

- [Repository source map](/openwiki/architecture/source-map.md) — ownership and source-to-output boundaries.
- [Build system](/openwiki/architecture/build-system.md) — builder control flow and route selection.
- [Preprocessing](/openwiki/concepts/preprocessing.md) — language-sensitive transformation and references.
- [Versioning](/openwiki/concepts/versioning.md) — route families, redirects, and exceptions.
- [Mintlify integration](/openwiki/integrations/mintlify.md) — navigation, deployment, and site checks.
- [Reference docs](/openwiki/integrations/reference-docs.md) — OpenAPI inputs and external reference ownership.
- [Testing overview](/openwiki/testing/test-overview.md) — focused, generated-site, sample, and CI checks.
- [Local development](/openwiki/workflows/local-development.md) — install, build, watch, and preview lifecycle.
