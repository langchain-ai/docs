---
type: route-family and content-versioning model
title: Content Versioning and Route Families
description: Explains how source ownership, navigation, language targets, product exceptions, and redirects determine public documentation routes. Covers build control flow, link rewriting, language switching, validation, and safe page moves.
tags: [documentation, routing, versioning, navigation, redirects]
verified:
  - by: openwiki/0.4.3
    at: 2026-12-14T08:08:11.236Z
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
generated: { by: "openwiki/0.4.3", at: "2026-12-14T08:08:11.236Z" }
---

# Content Versioning and Route Families

Public documentation routes are produced by several cooperating contracts: authored source, the builder, `src/docs.json` navigation, link preprocessing, and redirects. Source directories are ownership hints, not proof of public URLs. Navigation must be checked alongside builder exceptions, and redirects preserve old URLs without creating page artifacts.

`/oss/python/` and `/oss/javascript/` identify rendering and navigation families, not package release versions. They should not be used as evidence for compatibility or package-version claims.

## Route selection

```mermaid
flowchart TD
    Source["Authored source under src"] --> Classify{"Which builder rule applies?"}
    Classify --> Shared["Shared OSS Markdown"]
    Shared --> Nav{"Listed in exactly one language navigation?"}
    Nav -->|"Yes"| One["Emit that language route"]
    Nav -->|"No"| Both["Emit Python and JavaScript routes"]
    Classify --> Owned["oss/python or oss/javascript source"]
    Owned --> OwnedRoute["Emit matching route and remove ownership segment"]
    Classify --> Product["Deep Agents Code or OpenWiki"]
    Product --> ProductRoute["Emit one unversioned OSS route"]
    Classify --> Langsmith["Ordinary LangSmith source"]
    Langsmith --> Plain["Emit one unversioned LangSmith route"]
    Classify --> Managed["Managed Agents source"]
    Managed --> ManagedRoutes["Emit Python and JavaScript LangSmith routes"]
    Retired["Removed or legacy public URL"] --> Redirect["docs.json redirect to canonical route"]
```

*This flow shows build-time route selection separately from redirects: a redirect preserves a public URL but does not produce a page artifact.*

## What a full build emits

A full build clears and recreates `build/`, builds ordinary OSS for Python and JavaScript, emits Deep Agents Code and OpenWiki once at unversioned OSS routes, builds ordinary LangSmith, builds Managed Agents variants, and copies shared files and npm snippets. `src/docs.json` is copied as shared configuration; it is navigation and redirect input, not a page source.

| Source family | Public route family | Rendering target |
| --- | --- | --- |
| Shared `src/oss/` Markdown, excluding exceptions and language-owned trees | `/oss/python/...` and/or `/oss/javascript/...` | `python` and/or `js` |
| `src/oss/python/...` | `/oss/python/...`, with `python/` removed from the source remainder | `python` |
| `src/oss/javascript/...` | `/oss/javascript/...`, with `javascript/` removed from the source remainder | `js` |
| `src/oss/deepagents/code/...` | `/oss/deepagents/code/...` | `python` |
| `src/oss/openwiki/...` | `/oss/openwiki/...` | `python` |
| Ordinary `src/langsmith/...` | `/langsmith/...` | `python` |
| Direct Managed Agents files in `src/langsmith/` | `/langsmith/python/...` and `/langsmith/javascript/...` | `python` and `js` |

The `js` target maps to the `javascript` URL segment. A `.md` source is written as an `.mdx` artifact.

## Shared OSS navigation and language ownership

For shared `.md` and `.mdx` files, the builder recursively collects language-prefixed OSS entries from the `navigation` object in `docs.json` and caches the result until that file changes. A page listed in exactly one language menu emits only that language. A page listed in both menus, or in neither, emits both. Non-Markdown shared files emit for both languages.

A directory navigation entry counts as a shared `dir/index` route only when no matching language-owned `src/oss/<language>/dir.mdx` or `.md` owns that directory route. If `docs.json` is absent or invalid, shared OSS pages fall back to both languages. The focused builder tests cover one-language selection, directory ownership, single-file rebuilds, and invalid-configuration fallback.

Language-owned sources are an ownership boundary: they emit only in their matching language tree, with the ownership directory removed. Do not place a page under `src/oss/python/` or `src/oss/javascript/` merely to select a sidebar; update the corresponding language navigation projection as well. The lifecycle menus mix `src/oss/` and `src/langsmith/`, so menu labels do not necessarily mirror source directories.

## Product exceptions

### Deep Agents Code and OpenWiki

Deep Agents Code and OpenWiki are explicit unversioned OSS exceptions, not language-owned pages inferred from parent directories. Their sources build once under `/oss/deepagents/code/` and `/oss/openwiki/` using the Python conditional target. That target is a deterministic rendering fallback, not a claim that the products are Python-only. Link rewriting preserves these route families and prefixes eligible ordinary OSS links.

OpenWiki is listed at the same unprefixed routes in both Build dropdowns. The language-toggle script hides the language dropdown on `/oss/openwiki` and descendants. Former Python and JavaScript Deep Agents Code roots and wildcard descendants redirect to the unprefixed Code family; redirects do not create duplicate artifacts.

### Managed Agents aliases

Managed Agents is a LangSmith exception. The ordinary LangSmith pass excludes direct `managed-agents*.mdx` and legacy `managed-deep-agents*.mdx` files; a dedicated pass emits both Python and JavaScript routes. Full-build discovery is direct and `.mdx`-only, while individual classification accepts `.md` and `.mdx`. Therefore a directly classified `.md` file can be recognized, but it is not discovered by the full-build glob.

The current navigation has parallel Python and TypeScript tabs with **Get started**, **Agent capabilities**, **Patterns**, **Build and deploy**, and **Templates** groups. **Agent capabilities** nests **Channels** and includes **Identity**; **Build and deploy** includes **Custom frontend**. Language conditionals allow the paired pages to use native types and different commands—for example, Python uses `uvx --from managed-deepagents mda init`, while JavaScript uses npm-family `managed-deepagents init` commands.

Unversioned Managed Agents URLs and legacy per-page aliases redirect to Python canonical routes because no unversioned Managed Agents artifact is emitted. The JavaScript artifacts remain available. Shared OSS pages listed in both language projections remain paired outputs rather than independently authored pages.

The unversioned LangSmith Agent Registry is separate ordinary content at `/langsmith/agent-registry`. It is placed in Products and setup → LangSmith setup → Overview and describes centralized registration, stable identifiers, display names, and environments; it is not a language-specific Managed Agents counterpart.

## Preprocessing and link families

The builder preprocesses Markdown by resolving `@[]` autolinks, adding UTM parameters to LangSmith CTA links, applying validated `:::python` and `:::js` conditionals, scoping snippet imports, and rewriting OSS and Managed Agents links.

Conditional fences are validated before rendering: nested opens, stray closes, and unclosed blocks raise `ValueError` with line diagnostics. A matching supported branch is retained, the other is removed, and escaped `\\:::` markers are unescaped. Keep fences balanced and non-nested.

An eligible absolute `/oss/...` link is prefixed with the active language route unless it is already language-qualified, is an image, or points into OpenWiki or Deep Agents Code. Bare Managed Agents links similarly follow `/langsmith/python/` or `/langsmith/javascript/`; an already-qualified link remains pinned. Shared snippets receive Python and JavaScript copies with target-specific preprocessing and absolute rewritten links, while the original snippet path remains a Python-targeted default for unversioned importers.

## Reader-side switching

`src/language-toggle.js` pairs only:

- `/oss/python/` ↔ `/oss/javascript/`
- `/langsmith/python/` ↔ `/langsmith/javascript/`

On a resolvable paired page, the capture-phase click handler navigates directly to the counterpart and preserves the hash. It records the source path, target language, and timestamp in `sessionStorage` for reloads; the record is consumed once and expires after eight seconds. Unprefixed pages have no computed counterpart. The switcher is navigation convenience, not artifact validation: inspect output, navigation, and redirects independently.

## Redirects and validation

`scripts/check_removed_pages_redirects.py` recursively extracts pages from products, tabs, dropdowns, and groups. It maps direct paths to `src/{path}.mdx` or `.md`, and maps language-prefixed OSS routes to shared `src/oss/...` sources. Missing source files are errors even when navigation paths look plausible.

For a change, the checker compares base and head navigation sets. A removed page requires a redirect only when no candidate source remains. Redirect matching supports exact paths and `:path*` wildcard prefixes; destinations should be emitted canonical routes. A redirect cannot make a missing artifact valid.

## Moving pages safely

`pipeline/tools/links.py` treats a source move as a public-route migration. It computes unversioned and language-specific forms for shared OSS pages, language-owned OSS pages, Managed Agents aliases, and unversioned products. It rewrites navigation entries and redirect destinations while leaving redirect `source` keys unchanged. Route rewriting preserves anchors, trailing slashes, and link titles, and matches exact normalized routes rather than arbitrary prose.

The move tool is conservative when ownership is ambiguous. An unversioned link to a language-owned page is left unchanged when a counterpart source could also answer it; a language form with no destination equivalent is also left unchanged and logged. Relative Markdown links are updated separately, while external, `mailto`, and fragment-only links are not rewritten. Focused tests cover route forms, ambiguity, `docs.json` source-versus-destination handling, anchors, and relative links.

## Safe change workflow

1. Classify source ownership from builder rules and explicit exceptions; never infer a public route from a directory alone.
2. Update `src/docs.json` and inspect both language projections. Exactly one navigation entry intentionally produces one output; both or neither produces two.
3. Add redirects for retired or externally supported URLs only, targeting emitted canonical routes; check wildcard scope.
4. Keep conditional fences balanced and place complete semantic units inside each branch.
5. Run a clean build and inspect required and intentionally absent artifacts, generated links, snippets, and language-specific content.
6. Run `make check-cross-refs` after autolinks and `make broken-links-with-anchors` after route or anchor changes. Never edit `build/`.
7. Run the page-existence and removed-page redirect checks after navigation changes. Extend `tests/unit_tests/test_builder.py` for route classification and `tests/unit_tests/test_conditional_fences.py` for fence failures.

Source collection rejects symlinks and paths resolving outside the requested source root, preventing host files from entering build artifacts.

## Related pages

- [Build system](/openwiki/architecture/build-system.md)
- [Mintlify integration](/openwiki/integrations/mintlify.md)
- [Adding pages](/openwiki/operations/adding-pages.md)
- [Maintaining versioned content](/openwiki/workflows/versioned-content.md)
