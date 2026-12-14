---
type: concept
title: Repository Source Map
description: Maps the ownership boundaries for authored MDX, navigation, preprocessing, generated documentation, package metadata, release automation, code samples, and external API references. Use it to find the durable source before editing or regenerating an artifact.
tags: [documentation, build, automation, repository]
sources:
  - id: openwiki-source-2ff9d7e39bfac05172340de7
    resource: repo://.github/workflows/check-removed-pages-redirects.yml
  - id: openwiki-source-7346220ed051a41471043c07
    resource: repo://.github/workflows/create-preview-branch.yml
  - id: openwiki-source-f2608d0d515da097485b6ec5
    resource: repo://.github/workflows/publish.yml
  - id: openwiki-source-5153f86e64d6ee0b305f72b3
    resource: repo://.github/workflows/refresh-langsmith-openapi.yml
  - id: openwiki-source-8037e2358a2c4f9b2c722a11
    resource: repo://AGENTS.md
  - id: openwiki-source-12c8fb32a02de9dce773720f
    resource: repo://docs-release-watch/README.md
  - id: openwiki-source-2b522af6f26794f2e71ccb4e
    resource: repo://docs-release-watch/tools/products.py
  - id: openwiki-source-012f2c78e3b1446dfc35803f
    resource: repo://Makefile
  - id: openwiki-source-d0cdf44431684bdedf34705a
    resource: repo://pipeline/core/builder.py
  - id: openwiki-source-dca59d03b9433eea9242c2e4
    resource: repo://pipeline/preprocessors/link_map.py
  - id: openwiki-source-05ccef8d4cf1698187f20464
    resource: repo://pyproject.toml
  - id: openwiki-source-23775c3de52f3ab95a13cb8b
    resource: repo://README.md
  - id: openwiki-source-0a0a6c8d7a88288e6b6b9b5b
    resource: repo://scripts/check_cross_refs.py
  - id: openwiki-source-0d19fa2f26e6485d05a6b929
    resource: repo://scripts/data/integration_external_docs.yaml
  - id: openwiki-source-fd0cb9d6fca56bf4963559e9
    resource: repo://scripts/extract_code_snippets.py
  - id: openwiki-source-560bf24db9566b97ee19e383
    resource: repo://scripts/generate_code_snippet_mdx.py
  - id: openwiki-source-63d8ba810a7c0181c548a307
    resource: repo://scripts/refresh_integration_downloads.py
  - id: openwiki-source-4676455906eb0588a9444974
    resource: repo://src/code-samples/trace-links.json
  - id: openwiki-source-a9a8730b7e43a5ad2d0af4f1
    resource: repo://src/docs.json
  - id: openwiki-source-25202de657334ecb6b8e69ec
    resource: repo://src/langsmith/agent-server-openapi.json
generated: { by: "openwiki/0.4.3", at: "2026-12-14T08:08:11.236Z" }
verified:
  - by: openwiki/0.4.3
    at: 2026-12-14T08:08:11.236Z
---

This repository owns the authored source and build pipeline for `docs.langchain.com`, hosted by Mintlify. It does **not** build `reference.langchain.com`: that API reference site is generated and deployed outside this repository. The safe-change rule is to identify the durable owner first: `src/`, configuration, metadata, and committed inputs are sources; `build/` and explicitly generated documentation are outputs or publication views.

## Source-to-build control flow

```mermaid
flowchart TD
    Authored["Authored MDX and assets in src"] --> Builder["DocumentationBuilder build_all"]
    Navigation["src/docs.json settings and navigation"] --> Builder
    Preprocess["pipeline preprocessors"] --> Builder
    RefMap["link_map.py reference mappings"] --> Preprocess
    CrossCheck["check_cross_refs.py"] --> RefMap
    CrossCheck --> Authored
    Builder --> Build["Disposable build output"]
    Build --> Mintlify["Mintlify deployment to docs.langchain.com"]
    ExternalRef["External reference generation service"] -.-> Reference["reference.langchain.com"]
```

Caption: Durable source and navigation inputs flow through local preprocessing into disposable Mintlify output, while API reference remains an external deployment boundary.

This flow distinguishes the local deployment artifact from the separately owned API-reference site. The builder deletes and recreates `build/`, creates versioned Python and JavaScript OSS routes, emits unversioned Deep Agents Code and OpenWiki content, builds LangSmith and Managed Deep Agents variants, and copies shared files plus npm snippet components. The root `pyproject.toml` provides the `docs` console entrypoint (`pipeline.cli:main`), requires Python 3.13 or newer, and defines the repository's runtime and test dependency groups.

Use repository entrypoints rather than editing a generated route directly:

```bash
make build
make dev
make test
make broken-links-with-anchors
make check-cross-refs
```

The Makefile runs link validation from `build/` with redirect and anchor checks, and runs the Python suite with network sockets disabled except Unix sockets. The publication workflow builds on `main`, verifies that `build/` exists, stages it below `public/build`, and publishes that directory to the `prod` branch. Preview automation also builds and force-adds `build/` to preview branches, which does not change its ownership: `build/` is a reproducible deployment artifact, not an editing surface.

## Durable ownership boundaries

| Concern | Durable owner | Safe change boundary |
| --- | --- | --- |
| Documentation prose, frontmatter, reusable MDX, assets, and executable examples | `src/` | Edit the owning source. `src/langsmith/` owns LangSmith material, `src/oss/` owns open-source material, `src/snippets/` owns reusable MDX, and `src/code-samples/` owns executable examples. |
| Site settings, navigation, and redirects | `src/docs.json` | Add or move a page deliberately in the reader-facing navigation; directory layout alone does not make a page discoverable. |
| Package registry and integration presentation inputs | `packages.yml`, `scripts/data/integration_external_docs.yaml`, plus their consumers | Change metadata at the owning registry, then regenerate download, partner-package, and integration outputs. External integration rows link to partner or repository documentation rather than claiming a hosted guide. |
| Route shaping, language variants, preprocessing, and copied build content | `pipeline/` | Change implementation and focused tests together, then rebuild. |
| Deployment output | `build/` | Regenerate with `make build` or `make dev`; never patch it. |
| Always-applicable authoring rules | `AGENTS.md` | Keep the instruction copies named there synchronized when their mirrored sections change. |
| Task-specific agent procedures | `.agents/skills/<name>/SKILL.md` | Edit the canonical skill; run `make skills` to refresh Claude Code's local symlink view. |
| Automation and maintenance checks | `scripts/`, `Makefile`, `.github/workflows/`, and focused tests | Treat workflow, script, input data, and test as one operational contract. |
| Release-watch service | `docs-release-watch/` | Deploy independently with `uv run mda deploy`; it is not a Mintlify build input. |
| External API reference | Upstream reference generation service | Report defects through the repository's reference-docs issue template; there is no local reference build output to edit. |

`src/docs.json` independently owns Mintlify settings and reader-facing product/menu navigation. Its product labels do not mirror source directories: lifecycle menus can combine `src/oss/` and `src/langsmith/`. `src/index.mdx` is the home page, while `navigation.products` determines placement. Adding an MDX file without registering it in `docs.json` does not make it discoverable. This is an authoring rule in `AGENTS.md`, not an automatic consequence of the directory tree.

## Preprocessing and cross-references

`pipeline/preprocessors/link_map.py` is the durable map for `@[name]` references. It assembles Python and JavaScript scopes, prefixes relative targets with the corresponding external reference host, and preserves absolute URLs. `handle_auto_links.py` converts resolved entries to Markdown links, logs unknown names, and falls back from the special `global` scope to Python with an error log. `scripts/check_cross_refs.py` chooses defaults from source paths, changes scope inside `:::python` and `:::js` fences, and requires shared references to resolve in every applicable scope.

Change the map and focused preprocessing/check tests together. The map is not generated from `reference.langchain.com`; that site is an external boundary.

## Generated-artifact control flow

```mermaid
flowchart TD
    Samples["Runnable programs in src/code-samples"] --> Extract["extract_code_snippets.py"]
    Extract --> Intermediate["Ignored src/code-samples-generated"]
    Intermediate --> SnippetMDX["generate_code_snippet_mdx.py"]
    SnippetMDX --> Snippets["Committed src/snippets/code-samples"]
    Inventory["src/langsmith/egress-ip-addresses.json"] --> Egress["generate_egress_ip_tables.py"]
    Egress --> Tables["Marked generated blocks in cloud.mdx and cloud-platform-features.mdx"]
    Packages["packages.yml"] --> Downloads["download and partner-table generators"]
    ExternalRows["integration_external_docs.yaml"] --> Downloads
    Downloads --> PackageMDX["Committed integration and provider MDX"]
    AgentSpec["src/langsmith/agent-server-openapi.json"] --> OpenAPICheck["mint openapi-check after build"]
    PlatformSpec["langsmith-platform-openapi.json"] --> MintAPI["Mintlify deployment endpoint pages"]
```

Caption: Committed registries and specifications feed generators or deployment checks; generated tables, snippets, and endpoint pages are views rather than primary inputs.

This flow shows which committed files are generated views and which inputs must be changed instead. It also separates the locally checked Agent Server specification from the platform OpenAPI input that is refreshed by automation and consumed by Mintlify.

### Runnable examples and snippets

`src/code-samples/` is the executable owner. `make test-code-samples` runs samples; `make code-snippets` extracts marked regions to the ignored `src/code-samples-generated/` intermediate and renders committed MDX under `src/snippets/code-samples/`. The extractor supports Python, TypeScript, Java, Kotlin, Go, and shell markers, including removal markers and code-group metadata, and fails on unclosed markers rather than emitting a partial example. Edit and test the program, regenerate the display snippets, and commit the rendered MDX—not the intermediate.

The sample harness is operationally separate from rendering. It supports `FILES`, `CODE_SAMPLE_PATHS`, four workers by default, opt-in `CODE_SAMPLE_TRACING=1`, bounded timeouts and rate-limit retries, and ordered serial chains for samples sharing datasets, experiments, or hub prompts. Trace collection is locked so parallel samples do not clobber the shared manifest. `src/code-samples/trace-links.json` is the committed public trace-link manifest: the tracing run updates it, and `make update-code-sample-traces` regenerates snippet MDX so eligible single-snippet examples expose their trace links. Multi-snippet source files are recorded as skipped until they are split, so the manifest is not a generated build artifact or a substitute for the executable samples.

### Egress inventory and public JSON

`src/langsmith/egress-ip-addresses.json` is the durable inventory for two generated documentation tables and the public JSON artifact. The generator accepts only schema version 1 with distinct global IPv4 `/32` records and the closed `service`, `cloud`, `region`, and `cidr` fields. It computes a SHA-256 version from canonical addresses, replaces exactly one marked block in each owning page, and makes `--check` fail on inventory-version or table drift. The builder copies the JSON bytes to the unversioned `build/langsmith/egress-ip-addresses.json`; that published file is a view, not a second data store.

```bash
uv run python scripts/generate_egress_ip_tables.py
uv run python scripts/generate_egress_ip_tables.py --check
```

Change the JSON inventory and regenerate both pages together. Do not hand-edit the tables or the build artifact.

### Package metadata and integration tables

`packages.yml` is a package metadata registry, not an API-reference source. Rows carry package identity, repositories, provider-page and JavaScript mappings, integration/highlighting/reference-doc policy, and machine-maintained download timestamps. `scripts/data/integration_external_docs.yaml` supplies third-party rows that do not yet qualify for hosted guides; the integration refresh script keeps them in the same component tables but links their names to `docs_url` (partner docs, then GitHub, then PyPI/npm). Validate those URLs with `uv run python scripts/refresh_integration_downloads.py --check-docs-urls`.

The scheduled download workflow refreshes stale counts, generates the partner package table and integration download snippets, flags qualifying external integrations, and uploads the changed YAML and MDX as an artifact before creating a PR. Candidate flagging is a separate policy step with component-specific thresholds; the integration generator then renders the registry and external rows into committed MDX. Change the registry or generator policy, then review regenerated MDX.

### OpenAPI specifications and endpoint pages

There are two different OpenAPI boundaries. The committed `src/langsmith/agent-server-openapi.json` is the Agent Server specification copied into `build/langsmith/` and checked with `mint openapi-check` by `make check-openapi`. The committed LangSmith platform specification, `src/langsmith/langsmith-platform-openapi.json`, is refreshed daily by a workflow running `process_langsmith_openapi.py`; it fetches the platform specification, filters fleet/internal endpoints, applies public-documentation processing, and opens or updates a refresh PR. Mintlify generates endpoint pages from OpenAPI declarations at deployment time. Change the relevant input or processing policy; never edit generated endpoint pages.

## Agent instructions and release watch

`AGENTS.md` owns always-applicable rules: do not edit `build/`, update `src/docs.json` for new pages, use valid frontmatter and supported icons, and test examples. It also identifies instruction files that must be synchronized. `.agents/skills/` supplies opt-in task procedures; most agents read it directly, while Claude Code uses the symlinks created by `make skills`. Skills should link to `AGENTS.md` rather than duplicate global invariants. The `verify-against-source` skill adds a verification procedure and repository-ownership map; it does not replace the global authoring rules.

`docs-release-watch/` is a separately deployed Managed Deep Agent. Its product registry scopes OpenWiki, Deep Agents Python, Deep Agents Code, and Deep Agents JS by upstream repository, release tag prefix, source path, documentation path, language scope, and memory file. For releases 7–30 days old, the read-only Sonnet research phase uses release diffs, tagged source files, and docs coverage checks. The Opus shipping agent can then create one Linear DOC issue and one draft documentation PR per evidenced feature. Write tools re-verify citations and surgical edits; humans review draft PRs. Extending coverage means changing the product registry, matching product skill, and schedule prompt, then redeploying.

## Automation boundaries and operational entrypoints

`.github/workflows/` is orchestration, not a second documentation source tree. Reusable link, lint, and test workflows invoke the Makefile; `publish.yml` owns the production handoff; `create-preview-branch.yml` builds an isolated preview branch; and `check-removed-pages-redirects.yml` compares navigation across a pull request to ensure removed routes retain redirects. The workflow, the script or Make target it invokes, its input data, and its focused tests form one change boundary.

The repository's local command boundary is the `docs` CLI declared in `pyproject.toml` and the Makefile targets that wrap it. Use `make build` or `make dev` for the site, `make check-cross-refs` for `@[name]` references, `make check-openapi` for the local Agent Server spec, and `make test` for the Python test suite. `make skills` creates `.claude/skills/` symlinks to `.agents/skills/`; the canonical procedures remain under `.agents/skills/`, while `AGENTS.md` supplies rules that apply to every edit. Do not treat generated symlinks or workflow artifacts as authoring inputs.

The independently deployed `docs-release-watch/` service is another boundary. Its product registry, product-specific skills, schedule prompt, tools, and sandbox snapshot drive a Managed Deep Agent that researches upstream release diffs, files evidence-backed Linear work, and prepares draft documentation PRs. It is not a Mintlify build input. Local operation is `uv run mda dev`; deployment after changing tools, skills, instructions, schedules, or sandbox setup is `uv run mda deploy`. Extending product coverage requires the registry, matching skill, schedule, and redeployment together.

## External version checks and focused verification

`scripts/check_version_claims.py` resolves MDX package specifiers to PyPI or npm using syntax, nearby labels, conditional fences, and page-language defaults. Registry failures are unresolved; non-advisory runs fail only when a successfully fetched release set proves that a version is absent. The pull-request workflow checks only changed `src` MDX files selected from the merge base. The scheduled sweep checks all pages with `--advisory-only`, publishes its report, and does not fail the job for stale text or unavailable registries.

Focused tests under `tests/unit_tests/` protect builder transformations and maintenance invariants, including version claims, egress validation, and generated artifact convergence. Add or update a focused test when changing a generator, validator, or preprocessing rule.

## Safe-change checklist

1. **Page or route:** edit the owner in `src/`, update `src/docs.json`, and preserve redirects.
2. **Build behavior:** change `pipeline/`, add focused tests, rebuild, and run link checks.
3. **Cross-reference:** update `link_map.py` and run `make check-cross-refs`.
4. **Code sample:** modify and test `src/code-samples/`, run `make code-snippets`, and commit generated MDX.
5. **Egress:** edit the JSON inventory, regenerate, and run `--check`.
6. **Package metadata:** edit `packages.yml` or its generator and review generated MDX.
7. **External integration:** edit `scripts/data/integration_external_docs.yaml` only for third-party rows, validate `docs_url`, and regenerate tables.
8. **OpenAPI:** update the specification or processor/workflow boundary, not generated endpoint pages.
9. **Agent procedure:** choose `AGENTS.md` for a global rule or `.agents/skills/` for an opt-in procedure, then maintain mirrors.
10. **Release watch:** update registry, skill, and schedule, then run `uv run mda deploy`.

## Related pages

- [Build system](/openwiki/architecture/build-system.md)
- [Versioning and navigation](/openwiki/concepts/versioning.md)
- [GitHub Actions](/openwiki/integrations/github-actions.md)
- [Mintlify integration](/openwiki/integrations/mintlify.md)
- [Agent skills](/openwiki/operations/agent-skills.md)
- [Release watch](/openwiki/workflows/release-watch.md)
- [Preprocessing](/openwiki/concepts/preprocessing.md)
- [Reference docs](/openwiki/integrations/reference-docs.md)
- [Code sample lifecycle](/openwiki/workflows/code-sample-lifecycle.md)
