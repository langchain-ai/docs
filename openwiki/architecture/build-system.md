---
type: architecture
title: Build and Preprocessing Architecture
description: How the documentation CLI turns authored source into disposable Mintlify output through full or incremental builds, navigation-aware language routing, ordered Markdown preprocessing, snippet generation, and copied assets. Covers development lifecycle, validation boundaries, failures, and safe change points.
tags: [build-system, documentation-pipeline, mintlify, preprocessing, content-routing, validation]
verified:
  - by: openwiki/0.4.3
    at: 2026-11-30T08:08:22.575Z
sources:
  - id: openwiki-source-012f2c78e3b1446dfc35803f
    resource: repo://Makefile
  - id: openwiki-source-6e6efa1569f158fcdb678ef0
    resource: repo://pipeline/cli.py
  - id: openwiki-source-41f7c907e42a5efd3b3405cd
    resource: repo://pipeline/commands/build.py
  - id: openwiki-source-b481a230af378c0c50ed9994
    resource: repo://pipeline/commands/dev.py
  - id: openwiki-source-d0cdf44431684bdedf34705a
    resource: repo://pipeline/core/builder.py
  - id: openwiki-source-636af982f42ea94123d2d7e9
    resource: repo://pipeline/core/watcher.py
  - id: openwiki-source-17f3856bce97f37118963062
    resource: repo://pipeline/preprocessors/handle_auto_links.py
  - id: openwiki-source-06a4c757b1153b7de4f47a0e
    resource: repo://pipeline/preprocessors/markdown_preprocessor.py
  - id: openwiki-source-3ae8d89866d72418f1bdab6b
    resource: repo://pipeline/preprocessors/utm_links.py
  - id: openwiki-source-0267a6f0fe0840056f8e4f6b
    resource: repo://pipeline/tools/docusaurus_parser.py
  - id: openwiki-source-ed508be0f6ddc9b5fd44fffd
    resource: repo://pipeline/tools/notebook/convert.py
  - id: openwiki-source-05ccef8d4cf1698187f20464
    resource: repo://pyproject.toml
  - id: openwiki-source-23775c3de52f3ab95a13cb8b
    resource: repo://README.md
  - id: openwiki-source-a9a8730b7e43a5ad2d0af4f1
    resource: repo://src/docs.json
  - id: openwiki-source-24e5f74f0f40e9bfd381871f
    resource: repo://tests/unit_tests/test_builder.py
  - id: openwiki-source-16b92823fdcb07d686f2e27f
    resource: repo://tests/unit_tests/test_watcher.py
generated: { by: "openwiki/0.4.3", at: "2026-11-30T08:08:22.575Z" }
---

# Build and Preprocessing Architecture

The repository has a deliberate source/output boundary:

- Contributors edit authored documents under `src/`.
- `build/` is disposable Mintlify deployment output. A full build deletes and reconstructs it; contributors should not edit it directly.
- Migration commands transform source documents but are separate from the normal build and development serving path.

The `docs` console script dispatches `build`, `dev`, `mv`, `migrate`, and `migrate-docusaurus`. `docs build --watch` is not a watcher: its parser accepts `--watch`, but `build_command` ignores command arguments and performs one full build. Watching belongs to `docs dev`.

## Full-build control flow

`make build` installs npm dependencies and runs `PYTHONPATH=$(CURDIR) uv run pipeline build`. `build_command` verifies that the source directory exists, creates the output directory, constructs `DocumentationBuilder`, and calls `build_all()`. A missing source directory returns exit code 1.

```mermaid
flowchart TD
    S["Authored src tree"] --> C{"CLI command"}
    C -->|"build or make build"| B["DocumentationBuilder.build_all()"]
    C -->|"dev"| D{"--skip-build?"}
    D -->|"no"| IB["Initial full build"]
    D -->|"yes"| E["Use existing build tree"]
    IB --> W["FileWatcher observes src"]
    E --> W
    B --> R["Clear and recreate build"]
    R --> V["Emit OSS Python and JavaScript routes"]
    V --> U["Emit unversioned OSS and LangSmith"]
    U --> M["Emit Managed Deep Agents variants"]
    M --> H["Copy shared files and snippets"]
    H --> N["Overlay npm components"]
    N --> Mint["Mintlify consumes build"]
    W --> Q["Queue supported changes"]
    Q --> I["Debounce and build_file()"]
    I --> T["Touch predicted output"]
    T --> Mint
    D -->|"initial build fails"| F["dev returns failure"]
    W -->|"watcher or Mint stops"| F
```

Caption: Full builds reconstruct the tree; development mode adds a narrower incremental path and Mintlify server.

`build_all()` clears `build/`, emits OSS Python and JavaScript content, emits unversioned Deep Agents Code, OpenWiki, and LangSmith content, emits Managed Deep Agents language variants, copies shared files, and overlays npm components from `@langchain/docs-sandbox`. It does not generate `llms` artifacts.

`docs dev` optionally performs the initial full build, creates `FileWatcher(src, build)`, and starts `mint dev --port 3000` with `build/` as its working directory. A failed initial build, missing `mint`, nonzero Mint exit, or unexpected watcher stop returns failure. Shutdown terminates Mint and escalates to kill after five seconds.

## Route families and navigation-driven selection

The builder recursively reads `navigation` from `src/docs.json`. It caches the resulting OSS route sets until the file's modification time changes, so navigation edits are noticed by later incremental builds. If `docs.json` is missing or invalid, shared pages fall back to both languages.

| Source family | Output and rendering |
| --- | --- |
| Shared `src/oss/` Markdown | `build/oss/python/...` and/or `build/oss/javascript/...`, selected from navigation. |
| `src/oss/python/` or `src/oss/javascript/` | Only the matching language pass, with the source language directory removed from the output route. |
| `src/oss/deepagents/code/` | One unprefixed `build/oss/deepagents/code/...` tree, rendered with Python conditions. |
| `src/oss/openwiki/` | One unprefixed `build/oss/openwiki/...` tree, rendered with Python conditions. |
| Ordinary `src/langsmith/` | One unversioned `build/langsmith/...` tree, rendered with Python conditions. |
| Direct `src/langsmith/managed-deep-agents*.mdx` | `build/langsmith/python/...` and `build/langsmith/javascript/...`; no unversioned page. |
| Root and shared inputs | Source-relative output under `build/`, built or copied once. |

For shared OSS Markdown, a page listed only in one language's navigation is emitted only for that language. A page listed in both or neither navigation is emitted for both; non-Markdown files are emitted for both. A navigation entry such as `dir` can represent `dir/index`, unless a language-specific `src/oss/<language>/dir.md` or `.mdx` owns that route.

Deep Agents Code and OpenWiki are unversioned exceptions: their routes remain unprefixed and are excluded from OSS language-link rewriting. Managed Deep Agents is the LangSmith exception. Its source pages build at language-prefixed routes, while `src/docs.json` supplies redirects from unversioned Managed Deep Agents URLs to Python routes.

During a language-specific pass, an eligible `/oss/path` becomes `/oss/python/path` or `/oss/javascript/path`. Existing language prefixes, image paths, and Deep Agents Code/OpenWiki paths are exempt. Managed Deep Agents links receive the analogous `/langsmith/python/` or `/langsmith/javascript/` prefix.

## Supported files and output processing

Supported extensions include Markdown/MDX, JSON/YAML, SVG and raster/video media, text/HTML, CSS/JS, JSX/TSX, and WOFF/TTF fonts. `TEMPLATE.mdx` and unknown extensions are skipped. `docs.yml` is parsed with `yaml.safe_load` and written as JSON; other supported non-Markdown files use `copy2`. Markdown is written as processed output, and `.md` becomes `.mdx`.

The Markdown path is ordered:

1. `preprocess_markdown()` resolves `@[LinkName]` through `SCOPE_LINK_MAPS`, adds selected UTM parameters to LangSmith CTA links, and renders language conditionals.
2. Versioned pages rewrite unscoped imports such as `from '/snippets/component.mdx'` to `/snippets/python/component.mdx` or `/snippets/javascript/component.mdx`. Already-prefixed imports are unchanged.
3. The builder rewrites eligible OSS and Managed Deep Agents routes.
4. The output receives contributor callouts with GitHub edit and issue links, except root `index.mdx` and files beneath `snippets`.

Autolink misses are logged and left unresolved rather than failing the build. UTM rewriting applies only to selected `smith.langchain.com` CTA paths, preserves existing query parameters, derives `utm_content` from the source path, leaves functional paths unchanged, and skips fenced code. `:::python` is kept for Python and removed for JavaScript; `:::js` behaves conversely. Unsupported labels remain intact, and escaped `\:::` is emitted as literal syntax. Nested, stray, or unclosed conditional fences raise `ValueError`; builder Markdown-processing errors are logged and re-raised.

## Shared files and snippets

`is_shared_file()` keeps `docs.json`, selected root pages, all paths under `snippets`, `images`, `.well-known`, and `fonts`, plus every `.js` and `.css` file at one source-relative output path. Full builds collect these after the language-specific passes.

A shared Markdown snippet is emitted as three forms: a default source-relative copy with Python-resolved links, `build/snippets/python/...`, and `build/snippets/javascript/...`. Versioned consumers import the language-specific copy, which prevents nested pages from resolving a snippet's links relative to the wrong page. After source snippets are processed, mapped React components from `@langchain/docs-sandbox` overwrite source-tree copies in `build/snippets/`; the package's mapped `ChatLangChainEmbed.js` is copied to the build root. Missing package directories or mapped files produce warnings.

Whole-tree source collection rejects symlinks, ignores non-regular files, and requires resolved paths to remain under the requested source root. This prevents a source-tree link from pulling host files into generated artifacts.

## Development lifecycle and incremental limits

The watcher accepts supported create and modification events, ignores editor backups (`~`, `.bak`, `.orig`) and hidden temporary files (`.tmp`, `.temp`, `.swp`), debounces for 0.2 seconds, and rebuilds a batch in worker threads with at most four workers. It then touches predicted output files so Mintlify notices the change.

Incremental output is intentionally weaker than reconstruction:

- Deletion removes only the source-relative build path; it does not apply language or special routing. Deleted versioned or Managed Deep Agents sources can therefore leave generated variants until a full build.
- `build_file()` does not rerun shared-file collection or the npm overlay. Navigation, package, cross-file, and derived-asset changes require a full build.
- Managed Deep Agents rebuilding emits both language routes, but watcher touch logic treats `langsmith` as unversioned and does not touch those emitted routes. Use a full build when hot reload misses the edit.
- A single-file incremental failure propagates; failures while rebuilding a multi-file batch are logged per file and the batch continues.

## Migration boundary

`pipeline migrate PATH` recursively converts MkDocs-oriented `.ipynb`, `.md`, and `.markdown`; `pipeline migrate-docusaurus PATH` additionally accepts `.mdx`. `--dry-run` prints converted output, `--output` writes to a separate destination, and in-place notebook conversion writes Markdown then deletes the original notebook only after successful processing. `mv` is separate: it moves a file and updates links.

Notebook conversion uses `nbformat` and `nbconvert` preprocessors to hide `# hide-cell` cells, normalize links and image paths, mark executable code, rewrite supported cell magics, remove `noqa` comments, escape embedded fences, filter empty text outputs, and inline supported attachments. Unsupported cell magics raise `NotImplementedError`. MkDocs input goes through `to_mint`; Docusaurus input converts frontmatter, admonitions, tabs, code blocks, imports, links, and assets. Parse errors and unexpected exceptions are isolated per file and reported in aggregate; failed files are not partially rewritten.

## Validation and focused tests

`make broken-links` builds first, runs Mintlify from `build/` with redirect checking, filters deployment-time OpenAPI and standalone-snippet reports, and fails when filtered output still contains broken-link lines. The anchor variant also enables anchor checks. OpenAPI endpoint pages are intentionally absent locally because Mintlify generates them at deployment. `make check-mdx` runs Mintlify validation for unknown components and foreign syntax. `make export` validates the `mint export` capability, rejects Node major versions 25 or newer, and exports from `build/`; `make htmltest` unpacks that zip and checks external links only.

Focused builder tests cover language-link rewriting, unversioned products, symlink rejection, snippet routing and language copies, Managed Deep Agents routes, navigation-aware selection, directory navigation ownership, and invalid-`docs.json` fallback. Watcher tests cover editor-file filtering. Run these tests against source and use a full build when changing navigation, shared assets, npm snippets, routing, or deletion behavior.

## Related pages

- [Source map architecture](/openwiki/architecture/source-map.md)
- [Preprocessing concepts](/openwiki/concepts/preprocessing.md)
- [Versioning concepts](/openwiki/concepts/versioning.md)
- [Mintlify integration](/openwiki/integrations/mintlify.md)
- [Builder tests](/openwiki/testing/builder-tests.md)
