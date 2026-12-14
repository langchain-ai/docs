---
type: build integration
title: NPM and Snippet Overlays
description: How npm dependencies, local reusable snippets, and generated code-sample MDX enter documentation builds. Covers language-scoped snippet copies, docs-sandbox overlays, precedence, lifecycle, and failure or drift boundaries.
tags: [npm, snippets, jsx, documentation-build, mdx]
verified:
  - by: openwiki/0.4.3
    at: 2026-12-14T08:08:11.236Z
sources:
  - id: openwiki-source-012f2c78e3b1446dfc35803f
    resource: repo://Makefile
  - id: openwiki-source-5093b074f16e0b77479219b2
    resource: repo://package-lock.json
  - id: openwiki-source-5b54a58d1b51cd490b0e7162
    resource: repo://package.json
  - id: openwiki-source-41f7c907e42a5efd3b3405cd
    resource: repo://pipeline/commands/build.py
  - id: openwiki-source-d0cdf44431684bdedf34705a
    resource: repo://pipeline/core/builder.py
  - id: openwiki-source-636af982f42ea94123d2d7e9
    resource: repo://pipeline/core/watcher.py
  - id: openwiki-source-560bf24db9566b97ee19e383
    resource: repo://scripts/generate_code_snippet_mdx.py
  - id: openwiki-source-2b3973f7b179794fb4534f89
    resource: repo://src/code-samples/go.mod
  - id: openwiki-source-2d6fb565fec243c560da8729
    resource: repo://src/code-samples/package-lock.json
  - id: openwiki-source-e0401fc6d5f2a13d30455bd9
    resource: repo://src/code-samples/package.json
  - id: openwiki-source-24e5f74f0f40e9bfd381871f
    resource: repo://tests/unit_tests/test_builder.py
generated: { by: "openwiki/0.4.3", at: "2026-12-14T08:08:11.236Z" }
---

## Overview

Reusable examples have distinct sources of truth and lifecycle rules:

| Kind | Source of truth | Build treatment | Language behavior |
| --- | --- | --- | --- |
| Local JSX/TSX component | A committed `.jsx` or `.tsx` file in `src/snippets/` | Copied as a shared file to the same relative `build/` path | One shared component asset |
| Package component | An explicitly mapped file in `node_modules/@langchain/docs-sandbox/dist/` | Copied during the full-build npm overlay | One shared component asset |
| Authored MDX snippet | A committed `.md` or `.mdx` file in `src/snippets/` | Preprocessed into a default and two language-specific copies | Imports are rewritten for Python or JavaScript pages |
| Generated code-sample snippet | Generated `.mdx` under `src/snippets/code-samples/` from `src/code-samples/` | Thereafter handled as snippet MDX | Follows the MDX-snippet path, not the component path |

Committed source files are the changeable inputs. `node_modules/` and `src/code-samples/node_modules/` are installed dependency state; `build/`, `src/code-samples-generated/`, and generated code-sample MDX are disposable outputs. MDX imports the public `/snippets/...` output path rather than importing the package directly. Do not hand-edit generated snippet trees.

## Two npm installations, two responsibilities

The repository-root `package.json` is the documentation build's private manifest. It declares `@langchain/docs-sandbox` as `^0.0.25`; `package-lock.json` resolves `0.0.25` and records peer dependencies React `^18 || ^19` and Zod `^4.3.6`. `make build` runs root `npm install` before `PYTHONPATH="$(CURDIR)" uv run pipeline build`, so this installation supplies the package used by the overlay.

`src/code-samples/package.json` is a separate ES-module package for executable samples. Its dependencies include provider SDKs and LangChain packages used by those samples, and its lockfile pins that dependency graph. `make test-code-samples` installs it from `src/code-samples` before invoking `scripts/test_code_samples.py`; `make code-snippets` only extracts and renders snippets and does not install this package. Installing the code-samples package does not provide `@langchain/docs-sandbox`, and installing the root package does not install sample dependencies.

The Go samples have their own module boundary as well: `src/code-samples/go.mod` declares Go `1.26.7` and direct dependencies on `github.com/google/uuid` and `github.com/langchain-ai/langsmith-go`; `go.sum` records their checksums. These are sample-runtime dependencies, not npm overlay inputs.

## Full-build flow and precedence

`pipeline build` constructs a `DocumentationBuilder` for `src` and `build`, then calls `build_all()`. A full build removes any existing `build/`, creates Python and JavaScript routed documentation plus unversioned documentation families, copies shared files, and finally overlays the allowlisted npm artifacts. It does not generate `llms.txt` indexes.

```mermaid
flowchart TD
    Install["root npm install"] --> Package["docs-sandbox dist"]
    Source["Committed src files"] --> Shared["Copy shared files"]
    Shared --> Overlay["Copy allowlisted npm artifacts"]
    Package --> Overlay
    Overlay --> Output["Disposable build tree"]
    Output --> Site["Documentation site"]
    Samples["src/code-samples"] --> Extract["Extract marked regions"]
    Extract --> Render["Render generated MDX"]
    Render --> Source
```

Caption: the generator produces source-tree MDX before the ordinary builder runs, while the npm overlay runs after shared-file copying and can replace a source-tree fallback.

The builder treats `.jsx` and `.tsx` as direct-copy component extensions. Files under `src/snippets/` therefore become shared assets such as `build/snippets/event-selection-graph.jsx`. The npm integration is narrower: `_copy_npm_snippets()` reads `node_modules/@langchain/docs-sandbox/dist/` and applies only these mappings:

| Package `dist/` artifact | Generated location | Consumer |
| --- | --- | --- |
| `PatternEmbed.jsx` | `build/snippets/pattern-embed.jsx` | MDX import from `/snippets/pattern-embed.jsx` |
| `ExampleEmbed.jsx` | `build/snippets/example-embed.jsx` | MDX import from `/snippets/example-embed.jsx` |
| `ChatLangChainEmbed.js` | `build/ChatLangChainEmbed.js` | Deferred script in `docs.json` |

Publishing another file in the package does not expose it automatically. To add one, update the appropriate allowlist, choose its generated destination, update importing MDX or site configuration, and add focused coverage. Because the overlay is last, an allowlisted package artifact wins over a local fallback with the same output path. The JSX/TSX components are not language-versioned; one installed component serves both documentation variants.

## Consumption contracts

Pages consume emitted public paths:

```jsx
import { PatternEmbed } from "/snippets/pattern-embed.jsx"

<PatternEmbed pattern="branching-chat" />
```

```jsx
import { ExampleEmbed } from "/snippets/example-embed.jsx"

<ExampleEmbed example="copilotkit" minHeight={700} />
```

These imports are represented in pages such as `branching-chat.mdx` and `integrations/copilotkit.mdx`. Component identifiers and props are contracts of the installed implementation, so verify supported values when upgrading the package. `src/docs.json` loads `/ChatLangChainEmbed.js` with `defer`; the overlay supplies that root script.

## Language routing: MDX versus components

The regular Markdown path preprocesses content, then language-specific processing rewrites only imports from `/snippets/` whose paths end in `.md` or `.mdx`. An unscoped import becomes `/snippets/python/...` or `/snippets/javascript/...`; an already scoped import is preserved. JSX and TSX imports do not match this Markdown-only pattern, so local components and `PatternEmbed`/`ExampleEmbed` remain at one shared `/snippets/*.jsx` path.

Snippet Markdown is emitted in three forms: a Python-default copy at the original path, plus language-specific copies under `build/snippets/python/` and `build/snippets/javascript/`. Versioned pages consume the target-language copy; unversioned consumers use the default. The focused builder test also protects the boundary by asserting that a JSX import remains unchanged while an MDX import is scoped.

## Generated code samples are not npm components

`make code-snippets` creates `src/code-samples-generated/`, extracts marked regions from executable files under `src/code-samples/`, and renders the extracted files as MDX in `src/snippets/code-samples/`. The renderer can expand recognized Deep Agents model strings into provider tabs and preserves explicit keep markers; otherwise it emits a single fenced block. The generated MDX then follows the ordinary language-aware snippet path. It is not a JSX or TSX npm component.

Change executable samples in `src/code-samples/`, not generated extraction output or generated MDX. `make update-code-sample-traces` runs samples with tracing, updates trace links, and then regenerates snippets. Use [Code Sample Lifecycle](/openwiki/workflows/code-sample-lifecycle.md) for the source-to-output workflow.

## Failure and refresh behavior

The npm overlay is best-effort:

- If `node_modules/@langchain/docs-sandbox/dist/` is absent, it warns to run `npm install` and returns.
- If an allowlisted artifact is absent, it warns and continues with the remaining mappings.
- A successful pipeline invocation therefore does not prove that every package-provided component exists in `build/`.

The development watcher rebuilds changed source paths through `build_file()`. It does not call `build_all()` and therefore does not rerun `_copy_npm_snippets()`. After installing or upgrading the root package, or changing an allowlist, run a full build:

```bash
make build
```

After changing executable samples, use `make code-snippets` to refresh generated MDX; use `make test-code-samples` first when validating sample behavior. For a missing package component, inspect the installed `dist/` filename, run the full build, and check the mapped output path and importing route. Do not edit `node_modules/`, `src/code-samples-generated/`, generated MDX, or `build/`; installation and regeneration replace those states.

## Tests and safe changes

Focused builder tests verify language rewriting, language-prefixed snippet copies for nested consumers, and preservation of JSX imports and already scoped MDX imports. There is no direct unit test for `_copy_npm_snippets()` currently.

When changing npm artifacts, add coverage for mapping output, overwrite precedence over a source-tree fallback, and both missing-directory and missing-artifact warnings. Keep this separate from MDX import-rewrite tests: those tests protect the intentional boundary between language-versioned Markdown snippets and shared JSX/TSX components. For code-sample changes, the operational checks are `make test-code-samples` and then `make code-snippets`.

For broader context, see [Build System Architecture](/openwiki/architecture/build-system.md), [CLI Tools](/openwiki/operations/cli-tools.md), [Test Overview](/openwiki/testing/test-overview.md), and [Code Sample Lifecycle](/openwiki/workflows/code-sample-lifecycle.md).
