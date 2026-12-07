---
type: route and versioning model
title: Route and Versioning Model
description: Explains how authored source, navigation, language-specific builds, unversioned products, and redirects combine to produce public documentation routes. Covers link rewriting, validation, and safe change workflows.
tags: [documentation, routing, versioning, navigation, redirects]
verified:
  - by: openwiki/0.4.3
    at: 2026-12-07T08:08:02.485Z
sources:
  - id: openwiki-source-d0cdf44431684bdedf34705a
    resource: repo://pipeline/core/builder.py
  - id: openwiki-source-06a4c757b1153b7de4f47a0e
    resource: repo://pipeline/preprocessors/markdown_preprocessor.py
  - id: openwiki-source-8d071ef0669cd8d2d79c6c15
    resource: repo://pipeline/tools/links.py
  - id: openwiki-source-3988d52ac8d59fd5a6618960
    resource: repo://scripts/check_removed_pages_redirects.py
  - id: openwiki-source-a9a8730b7e43a5ad2d0af4f1
    resource: repo://src/docs.json
  - id: openwiki-source-da820a9dbbf8f16f1502a5c0
    resource: repo://src/langsmith/agent-registry.mdx
  - id: openwiki-source-243c6e17a513bece229a34b9
    resource: repo://src/language-toggle.js
  - id: openwiki-source-24e5f74f0f40e9bfd381871f
    resource: repo://tests/unit_tests/test_builder.py
  - id: openwiki-source-f260e53bc2ed7f10cc38d28f
    resource: repo://tests/unit_tests/test_conditional_fences.py
  - id: openwiki-source-eed181414ab9190a75c7447b
    resource: repo://tests/unit_tests/tools/test_move_files.py
generated: { by: "openwiki/0.4.3", at: "2026-12-07T08:08:02.485Z" }
---

# Route and Versioning Model

The repository has separate contracts for authored content, public routes, navigation, and redirects. `AGENTS.md` is the authority for the lifecycle menu model and says to edit `src/` rather than Mintlify `build/`; `src/docs.json` is the authority for reader-facing placement and redirects. Directory names are useful ownership hints, but they do not prove where a page appears or whether a language sibling is emitted.

A route prefix identifies the documentation output target, not a package release version. `/oss/python/` and `/oss/javascript/` mean Python and TypeScript output; compatibility and package-version claims require separate evidence.

## Route selection and redirects

```mermaid
flowchart TD
    Source["Authored file under src"] --> Classify{"Which builder rule applies?"}
    Classify --> Shared["Shared OSS Markdown"]
    Shared --> Nav{"Listed in exactly one OSS language menu?"}
    Nav -->|"Yes"| One["Emit that language route"]
    Nav -->|"No"| Both["Emit Python and JavaScript routes"]
    Classify --> Owned["oss/python or oss/javascript source"]
    Owned --> OwnedRoute["Emit matching route and remove ownership segment"]
    Classify --> Unversioned["Deep Agents Code or OpenWiki"]
    Unversioned --> ProductRoute["Emit one unversioned OSS route"]
    Classify --> Langsmith["Ordinary LangSmith source"]
    Langsmith --> PlainRoute["Emit one unversioned LangSmith route"]
    Classify --> Managed["Direct managed-deep-agents*.mdx"]
    Managed --> ManagedRoute["Emit LangSmith Python and JavaScript routes"]
    Retired["Removed or legacy public URL"] --> Redirect["docs.json redirect to canonical route"]
```

*This diagram separates build-time artifact selection from redirects: a redirect preserves a public URL but does not create a page artifact.*

## What a full build emits

`DocumentationBuilder.build_all()` removes and recreates `build/`. It builds OSS content for Python and JavaScript, builds Deep Agents Code and OpenWiki once, builds ordinary LangSmith content, builds Managed Deep Agents variants, then copies shared files and npm snippets. `src/docs.json` is copied as a shared file; it is configuration and navigation, not a page source.

| Source family | Full-build public route | Rendering target |
| --- | --- | --- |
| Shared `src/oss/` Markdown, excluding exceptions and language-owned trees | One or both of `/oss/python/...` and `/oss/javascript/...` | `python` and/or `js` |
| `src/oss/python/...` | `/oss/python/...`, with `python/` removed from the source remainder | `python` |
| `src/oss/javascript/...` | `/oss/javascript/...`, with `javascript/` removed from the source remainder | `js` |
| `src/oss/deepagents/code/...` | `/oss/deepagents/code/...` | `python` |
| `src/oss/openwiki/...` | `/oss/openwiki/...` | `python` |
| Ordinary `src/langsmith/...` | `/langsmith/...` | `python` |
| Direct `src/langsmith/managed-deep-agents*.mdx` | `/langsmith/python/...` and `/langsmith/javascript/...` | `python` and `js` |

The `js` preprocessing target maps to the `javascript` URL segment. A `.md` source is written as an `.mdx` artifact.

## Shared OSS navigation and ownership

For shared `.md` and `.mdx` files, the builder recursively collects `oss/python/...` and `oss/javascript/...` entries from the `navigation` object and caches the result until `docs.json` changes. A page listed in exactly one language menu emits only that language. A page listed in both menus, or in neither, emits both. Non-Markdown shared files emit for both languages.

A directory entry can select a shared `dir/index` route only when a language-owned `src/oss/<language>/dir.mdx` or `.md` does not own the corresponding directory route. This is a route-ownership exception, not a rule inferred from directory names. If `docs.json` is missing or invalid, shared OSS pages fall back to both language variants. Focused tests cover one-language selection, directory ownership, single-file rebuilds, and invalid-configuration fallback.

Language-owned sources are an ownership boundary: they emit only into their matching language tree, with the source ownership segment removed. Do not place a page in `src/oss/python/` merely to choose a sidebar. Update the matching Python or TypeScript navigation projection as well.

The current `AGENTS.md` lifecycle map describes two Build dropdowns—Python and TypeScript—with matching tabs. Most tabs use language-versioned OSS routes, but Managed Deep Agents and OpenWiki are exceptions. Lifecycle menus mix `src/oss/` and `src/langsmith/`; menu labels do not mirror source directories. The Build overview is the shared `src/build-overview.mdx` entry, while LangGraph and Deep Agents navigation points at language-prefixed OSS routes.

Current Managed Deep Agents navigation has parallel **Get started**, **Agent capabilities**, **Patterns**, **Build and deploy**, and **Templates** groups in both language tabs. **Agent capabilities** contains a nested **Channels** group. OpenWiki appears at the same unprefixed routes in both Build dropdowns.

## Explicit unversioned exceptions

### OpenWiki and Deep Agents Code

OpenWiki and Deep Agents Code are explicit unversioned products, not language-owned pages inferred from their parent directories. Their source trees emit once at `/oss/openwiki/...` and `/oss/deepagents/code/...`; conditional content uses the Python target as a deterministic rendering fallback, not as a claim that the products are Python-only. OSS link rewriting preserves these route families while prefixing eligible ordinary OSS links.

`docs.json` keeps the same OpenWiki routes in both Build dropdowns. The language-toggle script hides the language dropdown on `/oss/openwiki` and descendants. Former Python and JavaScript Deep Agents Code roots and wildcard descendants redirect to the unprefixed Code family. These redirects preserve public URLs; they do not create duplicate artifacts.

### Managed Deep Agents

Managed Deep Agents is a LangSmith exception. The ordinary LangSmith pass excludes direct `managed-deep-agents*.mdx` files, and the dedicated pass emits Python and JavaScript routes. Full-build discovery is direct and `.mdx`-only; individual-file classification also recognizes `.md`, but a direct `.mdx` file is required for full-build discovery.

The current `docs.json` has parallel Python and TypeScript Managed Deep Agents tabs. Each has **Get started**, **Agent capabilities**, **Patterns**, **Build and deploy**, and **Templates** groups. **Agent capabilities** includes Identity and a nested Channels group; **Build and deploy** includes Custom frontend. The same source can therefore produce deliberately different commands or types: the quickstart uses `uvx --from managed-deepagents mda init` for Python and npm-family `managed-deepagents init` commands for JavaScript, while runtime content uses language fences for native types and absent-sandbox values.

Unversioned Managed Deep Agents overview and legacy per-page URLs in `docs.json` redirect to Python routes because no unprefixed Managed Deep Agents artifact is emitted. This default does not remove the JavaScript artifacts. Shared OSS Async subagents is listed in both language projections and contains corresponding conditional content, so it remains a paired output rather than two independently authored pages.

Agent Registry is ordinary unversioned `/langsmith/agent-registry` content. It is listed in the **Agent Registry** group under Products and setup → LangSmith setup → Overview, alongside agent environments, navigation, creation, and deployment pages. The page describes centralized registration, stable identifiers, display names, and environments; it is not a language-specific counterpart of Managed Deep Agents.

## Preprocessing, links, and snippets

Before language rendering, standard Markdown preprocessing resolves `@[]` autolinks, adds UTM parameters to LangSmith CTA links, and then validates and applies `:::python` and `:::js` conditionals. The builder subsequently scopes eligible snippet imports, rewrites ordinary OSS links, and rewrites bare Managed Deep Agents links.

Conditional fences are structurally validated before the regular-expression renderer runs. Nested opens, stray closes, and unclosed blocks raise `ValueError` with line diagnostics. A matching supported block keeps its contents and removes the other supported branch; escaped `\\:::` markers become literal markers. Keep blocks balanced and non-nested, and escape markers that must appear in displayed code or prose.

An eligible absolute `/oss/...` link is prefixed with the active `/oss/python/` or `/oss/javascript/` route unless it is already language-qualified, is an image, or points into OpenWiki or Deep Agents Code. Bare Managed Deep Agents links similarly follow the active `/langsmith/python/` or `/langsmith/javascript/` target; an already-qualified link remains pinned. Shared snippets receive Python and JavaScript copies with target preprocessing and absolute rewritten links, while the original snippet path is a Python-targeted default for unversioned importers.

## Reader-side language switching

`src/language-toggle.js` recognizes only these paired prefixes:

- `/oss/python/` ↔ `/oss/javascript/`
- `/langsmith/python/` ↔ `/langsmith/javascript/`

On a resolvable paired page, the capture-phase click handler navigates directly to the counterpart and preserves the hash. It records the source path, target language, and timestamp in `sessionStorage` so a full reload can complete the switch. The pending record is consumed once and expires after eight seconds. An unprefixed page such as `/build-overview` has no computed counterpart, so normal landing-page navigation remains in control.

The switcher is navigation convenience, not artifact validation. It does not prove that a sibling exists; inspect build output, menu entries, and redirects independently. OpenWiki is intentionally hidden from the language dropdown, while its routes remain present in both Build menus.

## Page existence and redirect validation

`scripts/check_removed_pages_redirects.py` recursively extracts page strings from products, tabs, dropdowns, and groups in `docs.json`. It maps direct paths to `src/{path}.mdx` or `.md`, and maps `oss/python/...` and `oss/javascript/...` navigation paths to shared `src/oss/...` sources. A missing source is an error even when a navigation path looks plausible.

For a change, the script compares the base and head navigation sets. A removed page needs a `redirects` entry only when none of its candidate source files still exists; a source that remains reachable does not require a redirect. Redirect matching supports exact paths and `:path*` prefix wildcards. The redirect destination should be an emitted canonical route—redirects do not make missing artifacts valid.

## Moving pages without breaking route forms

`pipeline/tools/links.py` treats a source move as a route migration, not just a filesystem rename. It computes every public form that can reach the source, including shared OSS unversioned and language-prefixed forms, language-owned OSS forms, Managed Deep Agents language variants, and unversioned products. It rewrites navigation entries and redirect destinations while deliberately leaving redirect `source` keys unchanged. The route rewriter preserves anchors, trailing slashes, and link titles, and matches exact normalized routes rather than arbitrary prose.

The move tool is conservative when route ownership is ambiguous. For example, an unversioned link to a language-owned OSS page is left alone if a counterpart source could also answer it; a language form with no equivalent at the destination is also left unchanged and logged. Relative Markdown links are updated separately, and external, mailto, and fragment-only links are not rewritten. The focused tests in `tests/unit_tests/tools/test_move_files.py` cover these route forms, ambiguity rules, `docs.json` source-versus-destination handling, anchors, and relative links.

## Safe change and verification workflow

1. Classify source ownership from the builder and explicit exceptions; do not infer a public route from a directory name alone.
2. Update the appropriate `src/docs.json` lifecycle menu. For a shared OSS page, inspect both language projections: exactly one entry intentionally produces one output, while both or neither produces two.
3. Add redirects only for retired or externally supported URLs, and point them at emitted canonical routes. Check wildcard scope carefully.
4. Keep conditional fences balanced and use complete semantic units inside each language branch.
5. Run a clean build and check both required and intentionally absent artifacts. Inspect generated links, snippets, and language-specific content.
6. Run `make check-cross-refs` after changing autolinks and `make broken-links-with-anchors` after route or anchor changes. Never edit `build/`.
7. Run the page-existence and removed-page redirect check when navigation changes. Extend focused tests in `tests/unit_tests/test_builder.py` for route classification and transformations, and `tests/unit_tests/test_conditional_fences.py` for fence failures.

Source collection also rejects symlinks and files resolving outside the requested source root, preventing host files from entering build artifacts.

## Related pages

- [Build system](/openwiki/architecture/build-system.md)
- [Mintlify integration](/openwiki/integrations/mintlify.md)
- [Adding pages](/openwiki/operations/adding-pages.md)
- [Maintaining versioned content](/openwiki/workflows/versioned-content.md)
