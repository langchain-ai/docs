---
type: documentation operations
title: Adding, Moving, and Retiring Documentation Pages
description: Safely add, move, rename, or retire documentation pages by selecting the owning source family, declaring emitted routes in navigation, preserving old URLs, checking code ownership, and validating generated output.
tags: [documentation, operations, navigation, redirects, build-system]
verified:
  - by: openwiki/0.4.3
    at: 2026-12-14T08:08:11.236Z
sources:
  - id: openwiki-source-18732c72f962c06354cb62db
    resource: repo://.agents/skills/add-docs-page/SKILL.md
  - id: openwiki-source-b48b39ee604e5154ddb6fbad
    resource: repo://.agents/skills/docs-edit/SKILL.md
  - id: openwiki-source-1307a98427393d045f958ba3
    resource: repo://.github/CODEOWNERS
  - id: openwiki-source-5c124605ed6e394bffee862c
    resource: repo://.github/workflows/_check-links.yml
  - id: openwiki-source-8037e2358a2c4f9b2c722a11
    resource: repo://AGENTS.md
  - id: openwiki-source-012f2c78e3b1446dfc35803f
    resource: repo://Makefile
  - id: openwiki-source-6e6efa1569f158fcdb678ef0
    resource: repo://pipeline/cli.py
  - id: openwiki-source-b481a230af378c0c50ed9994
    resource: repo://pipeline/commands/dev.py
  - id: openwiki-source-d0cdf44431684bdedf34705a
    resource: repo://pipeline/core/builder.py
  - id: openwiki-source-06a4c757b1153b7de4f47a0e
    resource: repo://pipeline/preprocessors/markdown_preprocessor.py
  - id: openwiki-source-8d071ef0669cd8d2d79c6c15
    resource: repo://pipeline/tools/links.py
  - id: openwiki-source-05ccef8d4cf1698187f20464
    resource: repo://pyproject.toml
  - id: openwiki-source-3988d52ac8d59fd5a6618960
    resource: repo://scripts/check_removed_pages_redirects.py
  - id: openwiki-source-fd0cb9d6fca56bf4963559e9
    resource: repo://scripts/extract_code_snippets.py
  - id: openwiki-source-63d8ba810a7c0181c548a307
    resource: repo://scripts/refresh_integration_downloads.py
  - id: openwiki-source-a9a8730b7e43a5ad2d0af4f1
    resource: repo://src/docs.json
  - id: openwiki-source-24e5f74f0f40e9bfd381871f
    resource: repo://tests/unit_tests/test_builder.py
  - id: openwiki-source-58d896f2f9026577fb560fd7
    resource: repo://tests/unit_tests/test_check_removed_pages_redirects.py
  - id: openwiki-source-f260e53bc2ed7f10cc38d28f
    resource: repo://tests/unit_tests/test_conditional_fences.py
  - id: openwiki-source-eed181414ab9190a75c7447b
    resource: repo://tests/unit_tests/tools/test_move_files.py
generated: { by: "openwiki/0.4.3", at: "2026-12-14T08:08:11.236Z" }
---

# Adding, Moving, and Retiring Documentation Pages

A documentation change is complete only when the authored input, its emitted public route, `src/docs.json` navigation, compatibility redirects, ownership, and rendered output agree. Manual pages live below `src/`; `build/` is regenerated output and is never the page-edit target.

```mermaid
flowchart TD
    Start["Classify the requested change"] --> Owner{"Authored page or derived output"}
    Owner -->|"Authored"| Family["Choose source family and emitted routes"]
    Owner -->|"Derived"| Upstream["Change the upstream input or owning workflow"]
    Family --> Navigation["Declare routes in docs.json navigation"]
    Navigation --> Retire{"Published route changed or retired"}
    Retire -->|"Yes"| Redirect["Add redirects from every old public route"]
    Retire -->|"No"| Validate["Run focused validation"]
    Redirect --> Validate
    Upstream --> Regenerate["Run the owning generator"]
    Regenerate --> Validate
    Validate --> Review["Review source config and emitted routes"]
```

This flow separates durable source changes from derivative output and makes route compatibility an explicit decision.

## Start with the repository procedure

`AGENTS.md` is the repository-wide authoring contract: it defines the source-directory map, frontmatter, navigation, and syntax rules. Use the `add-docs-page` skill for additions, moves, renames, and deletions; it joins directory choice, navigation, redirects, ownership, and verification. For an in-place edit on an existing PR, use `docs-edit`: work on the PR's head branch, inspect the real diff, verify claims against owning sources, and check related pages for contradictions or duplication. Run `docs-review` after finished prose edits; skip it for a navigation-only reorder or redirect-only fix.

Do not invent examples, field names, product behavior, or policy details. Put a new page in the directory selected by the source-directory map, not merely the menu that sounds appropriate. Navigation names and source directories differ: **No-code agents** is sourced from `src/langsmith/fleet/`, while Build mixes OSS and LangSmith content.

## Establish the source owner and route family

| Source family | Authored location | Emitted routes and navigation consequence |
| --- | --- | --- |
| Shared OSS | `src/oss/`, excluding language-owned and unversioned product directories | The builder emits `/oss/python/...` and/or `/oss/javascript/...`. A page listed in one language navigation builds only there; a page listed in both, or in neither, builds both. Use one source file with `:::python` and `:::js` sections. |
| Language-owned OSS | `src/oss/python/` or `src/oss/javascript/` | One matching language route; put it in that language's navigation branch. |
| OpenWiki and Deep Agents Code | `src/oss/openwiki/` or `src/oss/deepagents/code/` | One unversioned `/oss/openwiki/...` or `/oss/deepagents/code/...` route. These are not duplicated. |
| Ordinary LangSmith | `src/langsmith/` | One unversioned `/langsmith/...` route. Place it in the lifecycle or product menu that owns the reader journey. |
| Managed Agents | Direct `src/langsmith/managed-agents*.md` or `.mdx`, or `src/langsmith/managed-deep-agents*.md` or `.mdx` files | Python and JavaScript routes under `/langsmith/python/...` and `/langsmith/javascript/...`; expose the relevant route in both language tabs. |

The builder clears `build/`, builds the shared OSS Python and JavaScript trees, builds OpenWiki and Deep Agents Code once, emits ordinary LangSmith content once, emits Managed Agents in both language variants, and copies shared files. Shared OSS language selection comes from the routes found anywhere under the navigation object: exactly one language entry makes a page language-specific; both entries or neither entry makes it build for both. A directory landing page may be written as `group` rather than `group/index`, unless a language-specific source file owns that route.

Shared OSS pages use one source file rather than copied language pages. Preprocessing retains the active conditional block, and language builds rewrite ordinary root-relative `/oss/...` links to the active language route. A shared page intentionally listed only in one language must not be added to the other language navigation; add a redirect for the other URL if it was ever published. Conditional fences must be closed and must not nest: the preprocessor rejects stray, nested, and unclosed fences.

OpenWiki and Deep Agents Code are deliberate exceptions. Their conditional blocks resolve using the Python target, and `/oss/openwiki/...` and `/oss/deepagents/code/...` links stay unprefixed even when the linking page is versioned. Managed Agents sources are excluded from ordinary unversioned LangSmith output and emitted for both languages. Unversioned Managed Agents aliases redirect to Python; do not add a duplicate unversioned page.

When linking to an unversioned OpenWiki or Deep Agents Code page from versioned OSS content, use `/oss/openwiki/...` or `/oss/deepagents/code/...`, not a language-prefixed variant.

## Add an authored page to current navigation

`src/docs.json` is the authoritative route and navigation configuration. Its current hierarchy is `navigation.products[]` → `menu[]`. A menu item can have direct `pages`, `tabs`, or—under Build—`dropdowns[]` with `tabs[]`; a `pages` list can contain strings and recursively nested group objects. Locate the adjacent page in the actual menu branch before editing.

1. Create the `.md` or `.mdx` source in the selected owner directory. Give it frontmatter with a concise `title` and a plain-text `description`: no Markdown, links, or backticks.
2. Add the extensionless path relative to `src` to the appropriate `pages` array. For example, `src/langsmith/sandboxes.mdx` becomes `langsmith/sandboxes`.
3. Add every entry required by the output family: normally one for a language-owned or unversioned page, and the appropriate Python and JavaScript entries for a shared OSS or Managed Agents page. A route may intentionally appear in more than one discovery location.
4. Put an index route first when creating a group. For an existing integration component, update its `index.mdx`; change `docs.json` only when creating the component group.
5. Treat changed headings as public fragment changes. Search inbound `#anchor` links first. Capitalization-only changes retain the lowercased slug; otherwise update consumers or preserve a component landing point with an explicit `id`.

Before introducing unfamiliar JSX, verify it is a Mintlify built-in or import it explicitly. `make check-mdx` catches unknown components and foreign syntax. If the same block is repeated on three or more pages, extract it to `src/snippets/`; verify both built language-specific targets exist after regeneration. Reusable snippet imports use `from '/snippets/...'` and are rewritten by the builder.

### Check code ownership

`.github/CODEOWNERS` supplies required reviewers, and the last matching rule wins. The catch-all is `* @lnhsingh`; `/src/oss/` is owned by `@npentrel`, and `/src/oss/deepagents/code/` adds `@mdrxy`. Ordinary `/src/langsmith/` files default to `@katmayb`, while later filename and prefix rules assign evaluation, runtime, governance, and other areas to their specific owners. Check every new, moved, or renamed page and every new snippet against the final path. `docs mv` does not update CODEOWNERS, so a rule naming an old path may stop matching after a move; add a more specific rule in the relevant writer area when a catch-all is not appropriate.

## Move or retire a public page

Preview a source move before changing files:

```bash
uv run docs mv src/langsmith/evaluation.mdx src/langsmith/deploy/evaluation.mdx --dry-run
```

The installed `docs` console script routes to `pipeline.cli:main`. `docs mv` scans Markdown, MDX, and notebook Markdown cells, updating relative links and recognized site-absolute routes. It also changes navigation values and redirect destinations in `docs.json`, but intentionally leaves redirect sources unchanged. Review every `Left ... links unchanged` warning: the mover did not find a safe replacement. A real run appends the move to `link_changes.jsonl`, moves the source, and updates internal links in the moved document.

The mover does not decide discovery placement or create redirects. After a move, rename, or retirement:

1. Inspect the actual `menu` branch and move or remove its route entry.
2. Search for remaining old root-relative URLs and fragment links, including mover warnings.
3. Add a top-level `redirects` entry for every old published URL. Add one per language-specific route when applicable, and preserve or replace Managed Agents' unversioned alias to Python.

```json
{ "source": "/langsmith/evaluation", "destination": "/langsmith/deploy/evaluation" }
```

Use site paths beginning with `/`. The removed-pages script is an additional backstop, not sufficient proof for the current navigation: its extractor handles direct product pages, legacy tabs, dropdown tabs, and groups, but does not traverse the present `products[].menu[]` layer. Manually inspect the changed menu branch and validate the built site.

```bash
python3 scripts/check_removed_pages_redirects.py --base-ref origin/main src/docs.json
```

The checker verifies that paths it extracts resolve to source files and that removed paths without remaining source files have redirects. The pull-request workflow runs the same class of check against base and head `docs.json`; treat it as a backstop, not a replacement for reviewing route families and menu placement.

## Change inputs owned by generators

Do not hand-edit generated surfaces. `build/` is validation output: the builder clears it and regenerates it from `src`, while development mode performs an initial build, watches `src`, and serves `build` through `mint dev`. The `changelog-weekly.yml` workflow owns `src/langsmith/changelog.mdx` and `src/snippets/langsmith/fleet-changelog.mdx`, the Helm changelog bot owns the self-hosted changelog, automated PRs own `src/langsmith/agent-server-changelog.mdx`, and workflows or upstream repositories own the LangSmith platform and Agent Server OpenAPI specifications. `src/snippets/deepagents-eval-category-matrix.mdx` and `src/snippets/langsmith/mda-oauth-catalog.mdx` are also workflow-generated. Change the upstream input or owner, then regenerate.

Testable examples belong in `src/code-samples/`; `make code-snippets` derives files in `src/code-samples-generated/` and `src/snippets/code-samples/`. Edit and test the source sample, then regenerate; do not patch derived artifacts. The extractor accepts language-appropriate `:snippet-start:` and `:snippet-end:` markers, removes marked display exclusions, and rejects unclosed snippet or removal regions. The Make target runs extraction before MDX generation.

Integration listing tables derive from hosted integration-page frontmatter plus external discovery records. External records link through `docs_url`, and the refresh script rejects unsafe URL schemes. OpenAPI groups in `docs.json` are Mintlify-generated endpoint sections; their endpoint pages are not authored MDX and may not appear in a local build.

## Validate the emitted contract

Choose checks that exercise the input you changed. For a normal authored page lifecycle change, run these in order:

```bash
make lint_prose FILES="src/path/to/page.mdx"
make check-mdx
make broken-links-with-anchors
```

- `make lint_prose` installs the pinned Vale binary and lints the named files, or all of `src/` when `FILES` is omitted.
- Both `make check-mdx` and the broken-link targets build first. `make broken-links` asks Mint to check redirects as well as links, filters expected reports for deployment-generated OpenAPI pages and standalone snippet files, and fails on remaining reports. Use `make broken-links-with-anchors` when a heading or fragment changed.
- The reusable link-validation workflow runs anchor-aware link checks, MDX validation, and OpenAPI validation with its pinned Mint version. Run `make check-cross-refs` after changing `@[...]` references, and run the owning sample or generator command after changing its inputs.
- Use `make dev` for rendered inspection. It performs an initial build, watches `src`, and serves `build` through `mint dev`; inspect both language outputs where the family emits both.
- When modifying lifecycle tooling itself, run a focused suite with `make test TEST_FILE=<test-path>`. Relevant examples include `tests/unit_tests/test_builder.py`, `tests/unit_tests/test_conditional_fences.py`, `tests/unit_tests/tools/test_move_files.py`, and `tests/unit_tests/test_check_removed_pages_redirects.py`.
- If `uv` blocks the build because its required version does not match, run `PYTHONPATH="$(pwd)" .venv/bin/python -m pipeline build`; in a fresh worktree, point at the main checkout's `.venv` interpreter instead. If the Vale hook reports an untrusted `.mise.toml`, run `mise trust` once in that worktree.
- Run `docs-review` after finished prose edits; skip it for a navigation-only reorder or redirect-only fix.

A successful build is evidence, not source ownership. Before completion, review authored files, `src/docs.json`, CODEOWNERS matches, redirect destinations, generator inputs and regenerated artifacts, plus the relevant emitted routes.

## Completion checklist

- [ ] The change is in authored source or a generator input, never `build/` or deployment-generated output.
- [ ] The source family and navigation entries match every intended emitted route.
- [ ] Frontmatter descriptions are plain text, and a new integration follows its component-index convention.
- [ ] The final paths match the intended CODEOWNERS rules.
- [ ] Each moved or retired public route, including applicable language variants and aliases, redirects to a maintained destination.
- [ ] Inbound fragment links were checked before heading changes.
- [ ] Generated snippets, samples, listings, changelogs, and specifications were regenerated by their owners.
- [ ] Focused linting, build-backed MDX and link/redirect checks, and source/output review completed.

## See also

- [Versioning](/openwiki/concepts/versioning.md)
- [Mintlify integration](/openwiki/integrations/mintlify.md)
- [Agent skills](/openwiki/operations/agent-skills.md)
- [Cross-references](/openwiki/operations/cross-references.md)
- [Testing overview](/openwiki/testing/test-overview.md)
