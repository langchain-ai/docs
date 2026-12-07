---
type: build integration
title: NPM Snippet Overlay
description: How the documentation package, the code-samples package, generated MDX, local components, and the npm overlay cooperate to produce reusable snippets. Covers prerequisites, ownership, language routing, precedence, refresh behavior, and failure modes.
tags: [npm, snippets, jsx, documentation-build, mdx]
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
  - id: openwiki-source-2d6fb565fec243c560da8729
    resource: repo://src/code-samples/package-lock.json
  - id: openwiki-source-e0401fc6d5f2a13d30455bd9
    resource: repo://src/code-samples/package.json
generated: { by: "openwiki/0.4.3", at: "2026-12-07T08:08:02.485Z" }
verified:
  - by: openwiki/0.4.3
    at: 2026-12-07T08:08:02.485Z
---

## Overview

Reusable examples have separate source-of-truth and lifecycle rules:

| Kind | Source of truth | Build treatment | Language behavior |
| --- | --- | --- | --- |
| Local JSX/TSX component | A committed `.jsx` or `.tsx` file in `src/snippets/` | Copied as a shared file to the same relative `build/` path | One shared component asset |
| Package component | An explicitly mapped file in `node_modules/@langchain/docs-sandbox/dist/` | Copied during the full-build npm overlay | One shared component asset |
| Authored MDX snippet | A committed `.md` or `.mdx` file in `src/snippets/` | Preprocessed into a default and two language-specific copies | Imports are rewritten for Python or JavaScript pages |
| Generated code-sample snippet | Generated `.mdx` under `src/snippets/code-samples/` from `src/code-samples/` | Thereafter handled as snippet MDX | Follows the MDX-snippet path, not the component path |

The committed source files are the changeable inputs. `node_modules/` and `src/code-samples/node_modules/` are installed dependency state; `build/`, `src/code-samples-generated/`, and generated code-sample MDX are disposable outputs. Component files are copied assets, not Markdown passed through `preprocess_markdown()`. MDX imports the public `/snippets/...` output path rather than importing the package directly.

## Two npm installations, two responsibilities

The repository root `package.json` is the documentation build's private manifest. It declares `@langchain/docs-sandbox` as `^0.0.24`; the root lockfile resolves `0.0.24` and records peer dependencies React `^18 || ^19` and Zod `^4.3.6`. `make build` runs root `npm install` before `PYTHONPATH="$(CURDIR)" uv run pipeline build`, so this installation supplies the package used by the overlay.

`src/code-samples/package.json` is a separate ES-module package for executable samples. Its dependencies include the provider SDKs and LangChain packages used by those samples, and its lockfile pins the corresponding dependency graph. `make test-code-samples` conditionally runs `(cd src/code-samples && npm install --silent)` before invoking `scripts/test_code_samples.py`; `make code-snippets` only extracts and renders snippets and does not install this package. Keep these installs distinct: installing the code-samples package does not provide `@langchain/docs-sandbox`, and installing the root package does not install sample dependencies.

## Full-build flow and precedence

The build command constructs a `DocumentationBuilder` for `src` and `build`, then calls `build_all()`. A full build removes any existing `build/`, creates Python and JavaScript routed documentation plus unversioned documentation families, copies shared files, and finally overlays the allowlisted npm artifacts. It does not generate `llms.txt` indexes.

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

This diagram shows the two related paths: the code-sample generator creates source-tree MDX before the ordinary builder processes snippets, while the package overlay runs after shared-file copying and can replace a source-tree fallback.

The builder treats `.jsx` and `.tsx` as direct-copy component extensions. Because paths containing `snippets` are shared, a local file such as `src/snippets/event-selection-graph.jsx` becomes `build/snippets/event-selection-graph.jsx` without an allowlist entry.

The npm integration is intentionally narrower. `_copy_npm_snippets()` reads `node_modules/@langchain/docs-sandbox/dist/` and copies only these class-level mappings:

| Package `dist/` artifact | Generated location | Consumer |
| --- | --- | --- |
| `PatternEmbed.jsx` | `build/snippets/pattern-embed.jsx` | MDX import from `/snippets/pattern-embed.jsx` |
| `ExampleEmbed.jsx` | `build/snippets/example-embed.jsx` | MDX import from `/snippets/example-embed.jsx` |
| `ChatLangChainEmbed.js` | `build/ChatLangChainEmbed.js` | Deferred script in `docs.json` |

Publishing another file in the package does not expose it automatically. To add one safely, update the appropriate allowlist, select its generated destination, update the importing MDX or site configuration, and add focused coverage. Because the overlay is last, an allowlisted package artifact wins over a local fallback with the same output path.

## Page consumption and component contracts

Pages consume emitted public paths:

```jsx
import { PatternEmbed } from "/snippets/pattern-embed.jsx"

<PatternEmbed pattern="branching-chat" />
```

```jsx
import { ExampleEmbed } from "/snippets/example-embed.jsx"

<ExampleEmbed example="copilotkit" minHeight={700} />
```

These patterns are represented in `branching-chat.mdx` and `integrations/copilotkit.mdx`. The identifiers and props are contracts of the installed component implementation, so verify supported values when upgrading the package. The root-level `ChatLangChainEmbed.js` has a separate route: `src/docs.json` loads `/ChatLangChainEmbed.js` with `defer`, while the overlay supplies the generated root script.

## Language routing: MDX versus components

The regular Markdown path preprocesses content, then for a language build rewrites only imports from `/snippets/` whose paths end in `.md` or `.mdx`. An unscoped Markdown import becomes `/snippets/python/...` or `/snippets/javascript/...`; an already scoped import is preserved. JSX and TSX imports do not match this Markdown-only pattern, so local components and `PatternEmbed`/`ExampleEmbed` remain at one shared `/snippets/*.jsx` path for both documentation variants.

Snippet Markdown is emitted in three forms: a Python-default copy at the original path, plus language-specific copies under `build/snippets/python/` and `build/snippets/javascript/`. This lets versioned pages consume content processed for their target language while unversioned consumers use the default. Do not add a language prefix to component imports unless the rewrite and output contract are intentionally extended together.

## Generated code samples are not npm components

`make code-snippets` creates `src/code-samples-generated/`, extracts marked regions from executable files under `src/code-samples/`, and renders the extracted files as MDX in `src/snippets/code-samples/`. The generated MDX then follows the ordinary language-aware snippet path; it is not a JSX or TSX npm component. Change executable samples in `src/code-samples/`, not generated MDX. `make update-code-sample-traces` additionally runs the samples with tracing and regenerates the snippets. See [Code Sample Lifecycle](/openwiki/workflows/code-sample-lifecycle.md).

## Failure and refresh behavior

The npm overlay is best-effort:

- If `node_modules/@langchain/docs-sandbox/dist/` is absent, it warns to run `npm install` and returns.
- If an allowlisted artifact is absent, it warns and continues with the remaining mappings.
- Therefore, a successful pipeline invocation does not prove that every package-provided component exists in `build/`.

The development watcher rebuilds changed source paths through `build_file()`. It does not call `build_all()` and therefore does not rerun `_copy_npm_snippets()`. After installing or upgrading the root package, or changing an allowlist, run a full build:

```bash
make build
```

After changing executable samples, use `make code-snippets` to refresh generated MDX; use `make test-code-samples` first when validating sample behavior. For a missing package component, inspect the installed `dist/` filename, run the full build, and check the mapped output path and importing route. Do not edit `node_modules/`, `src/code-samples-generated/`, generated MDX, or `build/`; regeneration and installation replace those states.

## Tests and safe changes

Focused builder tests verify that a local TSX snippet is copied and that language rewriting changes Markdown imports while preserving JSX imports and already language-scoped Markdown imports. There is currently no direct unit test for `_copy_npm_snippets()`.

When changing npm artifacts, add coverage for the mapping output, overwrite precedence over a source-tree fallback, and both missing-directory and missing-artifact warnings. Keep this separate from MDX import-rewrite tests: the latter protect the intentional boundary between language-versioned Markdown snippets and shared JSX/TSX components. For code-sample changes, the operational check is `make test-code-samples`; the generated-output check is `make code-snippets`.

For broader context, see [Build System Architecture](/openwiki/architecture/build-system.md), [Mintlify](/openwiki/integrations/mintlify.md), and [CLI Tools](/openwiki/operations/cli-tools.md).
