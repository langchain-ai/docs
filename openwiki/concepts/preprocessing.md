---
type: documentation pipeline concept
title: Preprocessing and Generated Content
description: Build-time processing turns source Markdown, language fences, links, snippets, code samples, and assets into deterministic language-aware documentation artifacts. Explains transformation order, generated-file boundaries, validation, failure behavior, and the commands that materialize output.
tags: [build, preprocessing, markdown, snippets, code-samples, generated-content]
verified:
  - by: openwiki/0.4.3
    at: 2026-12-07T08:08:02.485Z
sources:
  - id: openwiki-source-012f2c78e3b1446dfc35803f
    resource: repo://Makefile
  - id: openwiki-source-d0cdf44431684bdedf34705a
    resource: repo://pipeline/core/builder.py
  - id: openwiki-source-17f3856bce97f37118963062
    resource: repo://pipeline/preprocessors/handle_auto_links.py
  - id: openwiki-source-dca59d03b9433eea9242c2e4
    resource: repo://pipeline/preprocessors/link_map.py
  - id: openwiki-source-06a4c757b1153b7de4f47a0e
    resource: repo://pipeline/preprocessors/markdown_preprocessor.py
  - id: openwiki-source-3ae8d89866d72418f1bdab6b
    resource: repo://pipeline/preprocessors/utm_links.py
  - id: openwiki-source-0a0a6c8d7a88288e6b6b9b5b
    resource: repo://scripts/check_cross_refs.py
  - id: openwiki-source-fd0cb9d6fca56bf4963559e9
    resource: repo://scripts/extract_code_snippets.py
  - id: openwiki-source-560bf24db9566b97ee19e383
    resource: repo://scripts/generate_code_snippet_mdx.py
  - id: openwiki-source-2b15ecffacad911ef9db112f
    resource: repo://scripts/test_code_samples.py
  - id: openwiki-source-24e5f74f0f40e9bfd381871f
    resource: repo://tests/unit_tests/test_builder.py
  - id: openwiki-source-c2764a7369c8fbf3e49da6f8
    resource: repo://tests/unit_tests/test_check_cross_refs.py
  - id: openwiki-source-f260e53bc2ed7f10cc38d28f
    resource: repo://tests/unit_tests/test_conditional_fences.py
  - id: openwiki-source-b68d7bad2afd9a38e8c331d5
    resource: repo://tests/unit_tests/test_generate_code_snippet_mdx.py
  - id: openwiki-source-2ecfcd33b729fccd843ab705
    resource: repo://tests/unit_tests/test_handle_auto_links.py
  - id: openwiki-source-5255204fc494ae04cd6ba685
    resource: repo://tests/unit_tests/test_utm_links.py
generated: { by: "openwiki/0.4.3", at: "2026-12-07T08:08:02.485Z" }
---

# Preprocessing and Generated Content

The repository has three distinct content layers:

- **Authoring sources** live primarily under `src/`, including Markdown/MDX, `src/snippets/`, and executable samples under `src/code-samples/`.
- **Checked-in or locally generated intermediates** include `src/code-samples-generated/` (extracted source fragments). `src/snippets/code-samples/` contains MDX generated from those fragments and is consumed as documentation source by the builder.
- **Build artifacts** are written under `build/`. `DocumentationBuilder` clears and recreates this directory; it does not edit the source tree. `make export` then creates a Mintlify zip from `build/`, while `make clean` removes `build/` and Python caches.

This distinction matters: `make code-snippets` is the target that runs extraction and MDX generation; `make build` runs `pipeline build` and consumes whatever generated snippet sources are present. Code-sample execution is separate (`make test-code-samples`) and does not itself build the site. `make update-code-sample-traces` runs samples with tracing, updates `src/code-samples/trace-links.json`, and then invokes `make code-snippets`.

```mermaid
flowchart TD
    Samples["src/code-samples sources"] --> Extract["make code-snippets: extract markers"]
    Extract --> Generated["src/code-samples-generated fragments"]
    Generated --> MDX["src/snippets/code-samples MDX"]
    Sources["src Markdown and MDX"] --> Select["pipeline build target selection"]
    MDX --> Select
    Select --> References["resolve scoped references"]
    References --> Cta["decorate LangSmith CTA links"]
    Cta --> Validate["validate conditional fences"]
    Validate --> Render["render language blocks"]
    Render --> Routes["rewrite snippet and product routes"]
    Routes --> Shared["copy assets and shared files"]
    Shared --> Build["build/ artifacts"]
    Validate --> Failure["raise ValueError for broken fences"]
```
Figure: source generation feeds the build, while preprocessing and asset copying materialize the final `build/` tree.

## Build entrypoint and materialization

`make build` installs JavaScript dependencies and runs `PYTHONPATH="$(CURDIR)" uv run pipeline build`. The build command constructs `DocumentationBuilder(src_dir, build_dir)` and calls `build_all()`. `build_all()` deletes the existing build directory, builds OSS Python and JavaScript trees, builds language-agnostic Deep Agents Code and OpenWiki pages, builds LangSmith content and Managed Deep Agents variants, copies shared files, and copies selected components from `@langchain/docs-sandbox` when that package is installed.

For a regular Markdown or MDX file, `_process_markdown_file()` reads source, delegates to `_process_markdown_content()`, appends an eligible source footer, converts `.md` output to `.mdx`, and writes the artifact. `_process_markdown_content()` calls `preprocess_markdown()`, then applies language-specific snippet-import, OSS, and Managed Deep Agents rewrites. Non-Markdown files in the builder's supported extension set—including JSON, SVG/raster images, video, CSS/JS, JSX/TSX, fonts, and text—are copied rather than Markdown-preprocessed. `docs.yml` is parsed and materialized as `docs.json`.

The builder's OSS Link Rewriting rewrites /oss/ paths to include language prefixes (python/javascript) for versioned builds, inserting the language name after 'oss'. Links already specifying a language or referencing language-agnostic paths (/oss/deepagents/code, /oss/openwiki) and image paths are left unchanged.

The Managed Deep Agents rewrite changes bare Markdown or HTML /langsmith/managed-deep-agents routes to the selected language route; URLs already containing a language segment do not match the bare-route pattern.

## Target selection and transformation order

The target_language parameter (python or js) flows from build entry points through DocumentationBuilder to preprocess_markdown(), determining conditional block retention and scope for cross-reference resolution. Environment variable TARGET_LANGUAGE is used as default if not passed as a parameter.

For regular Markdown files, preprocess_markdown() resolves autolinks, decorates LangSmith CTA links, and then applies conditional rendering; DocumentationBuilder._process_markdown_content() subsequently rewrites language-scoped snippet imports, OSS links, and Managed Deep Agents links, while _process_markdown_file() adds the source footer before writing output.

1. **Scoped cross-references.** The first source-level transformation resolves `@[link_name]` and `@[title][link_name]` patterns into markdown links by looking up link_name in scope-specific SCOPE_LINK_MAPS. Scope is set by conditional fences or defaults to default_scope; scope changes inside code fences do not affect processing. Unresolved links are logged as info warnings and left unchanged.
2. **CTA attribution.** The second source-level transformation tags conversion-oriented links to smith.langchain.com (CTA paths: '', '/', '/agents', '/agents/') with utm_source=docs, utm_medium=cta, utm_campaign=langsmith-signup, and utm_content derived from file path. Functional links (settings, hub, traces) and content in code blocks are skipped. Existing query parameters are preserved.
3. **Conditional rendering.** Conditional rendering runs after cross-reference resolution and CTA decoration. It validates conditional fence structure first, then processes `:::python` and `:::js` blocks to retain content matching the target language and remove the other supported block. Escaped blocks (`\:::`) are preserved as literal text and unescaped in the output. Unsupported labels are left unchanged rather than selected, and ValueError is raised for an invalid target or nested, stray, or unclosed conditional fences.
4. **Output rewrites.** The builder rewrites imports and product routes, adds the source footer where appropriate, and writes the selected artifact.

```mermaid
sequenceDiagram
    participant Source as Source Markdown
    participant Pre as preprocess_markdown
    participant Builder as DocumentationBuilder
    participant Disk as build directory
    Source->>Pre: content plus target language
    Pre->>Pre: resolve links and CTA URLs
    Pre->>Pre: validate and render conditional fences
    Pre-->>Builder: transformed content
    Builder->>Builder: rewrite imports and routes
    Builder->>Builder: append eligible footer
    Builder->>Disk: write .mdx artifact
```
Figure: the regular Markdown call sequence; source files remain untouched.

### Fence boundaries and invariants

Regular code fences protect cross-reference resolution and CTA decoration, but not conditional-fence validation or rendering: replace_autolinks() and add_utm_to_cta_links() track backtick or tilde fence state, whereas conditional validation and rendering inspect the whole input. Escaped autolinks and escaped conditional markers are unescaped by their respective final passes.

Autolink and CTA processing use a single Boolean code-fence state that toggles on every line matching a backtick or tilde fence of at least three characters; they do not validate matching opening and closing delimiters, so well-formed balanced source fences are an authoring invariant.

SCOPE_LINK_MAPS assembles Python and JS reference URLs from host-and-scope LINK_MAPS entries, joining relative paths while preserving absolute targets. Python includes MCPAdapter, tool conversion, MultiServerMCPClient, MCP loading, interceptor, callback, and connection/session references; JavaScript includes MCPAdapter and MCPAdapter.listTools. Selected aliases provide cross-scope compatibility, and the runtime 'global' scope defaults to 'python' with an error-level log.

## Language-specific outputs and snippets

The builder emits a shared OSS Markdown page for both targets unless docs.json navigation lists its route in exactly one language, in which case it emits only that target; source files below oss/python or oss/javascript are selected only for their matching target. Deep Agents Code and OpenWiki emit once with Python selection, ordinary LangSmith Markdown uses Python selection, Managed Deep Agents pages emit Python and JavaScript routes, and snippet Markdown produces language-prefixed copies plus a Python-default copy.

The builder's Snippet Import Path Rewriting rewrites snippet imports from '/snippets/path' to '/snippets/{language}/path' for language-specific builds. Already language-scoped imports (containing 'python/' or 'javascript/') are left unchanged.

Shared MDX snippets are processed once as source but materialized under `build/snippets/python/...`, `build/snippets/javascript/...`, and the default `build/snippets/...` path. Each language copy receives preprocessing and absolute language-aware route rewriting; the default copy uses Python selection. This avoids depth-dependent relative links when one snippet is imported by pages at different nesting levels. Snippet files do not receive the source footer.

Source footer generation appends a Mintlify callout with an MCP connection link plus GitHub edit and issue links to markdown content. It does not append links to the home page (index.mdx), snippet files (anything with 'snippets' in path), or files outside src/ directory.

## Code-sample extraction and generated MDX

`src/code-samples/` is executable source, not generated documentation. `scripts/extract_code_snippets.py` scans `.py`, `.ts`, `.java`, `.kt`, `.go`, and `.sh` files (excluding `node_modules`) for language-appropriate `:snippet-start:` and `:snippet-end:` markers. It removes `:remove-start:` regions, dedents bodies, normalizes line endings, and writes Bluehawk-compatible files named `<source-basename>.snippet.<snippet-id>.<ext>` into `src/code-samples-generated/`. An unclosed snippet or remove region fails the extraction. `CODE_SNIPPET_SOURCES` narrows extraction to validated paths under `src/code-samples/`; full extraction removes old generated language files, while partial extraction replaces only selected source stems.

`generate_code_snippet_mdx.py` converts those generated fragments into `src/snippets/code-samples/` MDX. It emits a fenced block with the matching language, strips optional code-group tab and fence-modifier markers, and can expand eligible Python/TypeScript Deep Agents model snippets into a seven-tab `<CodeGroup>`. It preserves provider-specific embedding or chat model IDs, honors `KEEP MODEL`, and appends a trace link when `src/code-samples/trace-links.json` contains one for that snippet. These generated MDX files are the snippet inputs later copied and re-materialized by the builder.

Code-sample testing is an operationally separate stage. `make test-code-samples` optionally installs `src/code-samples/package.json` dependencies and runs `scripts/test_code_samples.py`; `FILES`, `CODE_SAMPLE_PATHS`, and `CODE_SAMPLE_JOBS` select and parallelize samples, while known shared dataset, experiment, and prompt groups remain ordered. Rate-limited calls are retried with backoff. `CODE_SAMPLE_TRACING=1` enables trace collection; the update target requires `LANGSMITH_API_KEY` and regenerates snippets after updating the trace manifest.

## Shared assets and external generated components

`is_shared_file()` prevents duplication of root navigation files, `docs.json`, snippet paths, `images`, `.well-known`, `fonts`, and JS/CSS assets. Shared files are written at their source-relative location in `build/`; image and font files are copied byte-for-byte rather than passed through Markdown transformations. The builder then copies `PatternEmbed.jsx`, `ExampleEmbed.jsx`, and `ChatLangChainEmbed.js` from `node_modules/@langchain/docs-sandbox/dist` to their build destinations. If the package or an expected file is absent, it logs a warning and continues; install dependencies before a production build when those components are required.

When recursively collecting source files, the builder skips all symlinks and any path that resolves outside the selected root, preventing a committed documentation-tree link from bringing host content into build artifacts.

## Validation, failures, and safe extension

The make check-cross-refs validator scans Markdown and MDX under src using the same cross-reference and fence patterns, ignores code fences and escaped references, and fails with exit code 1 for unresolved references. Unfenced references in shared OSS pages must resolve in both Python and JS scopes, while language-specific paths use one scope; code-sample snippets and node_modules are skipped.

An unresolved cross-reference is logged at info level with file and line context and is left literal, whereas exceptions during content or file processing are logged and re-raised. The source-footer helper is best-effort: it logs internal failures and returns the original content.

Make targets have deliberately different materialization semantics: `make check-cross-refs` validates source and does not write build output; `make code-snippets` writes generated source/intermediate files; `make build` writes and replaces `build/`; `make export` writes an archive; and `make clean` removes build artifacts but does not regenerate or remove source snippets. Keep these boundaries when adding a preprocessor or generator.

Preserve ordering: scope-sensitive references resolve while supported conditional fences still exist, validation runs before rendering can conceal malformed structure, and route rewrites follow source preprocessing. Keep route exclusions to avoid double prefixes or changing language-agnostic products. Add mappings in `pipeline/preprocessors/link_map.py`, add extraction markers in executable samples, and update focused tests for any new syntax or failure mode.

## Focused regression coverage

`tests/unit_tests/test_conditional_fences.py` verifies successful rendering of balanced blocks, accepted compact closer forms, ignored escaped markers, and line-specific `ValueError` failures for nested, stray, malformed, and unclosed conditional fences. `tests/unit_tests/test_handle_auto_links.py` covers replacement outside regular fences, preservation inside backtick, tilde, extended, indented, and unclosed fences, conditional-looking lines inside code, and escaping. `tests/unit_tests/test_utm_links.py` covers CTA allowlisting, path-derived attribution, query and title preservation, exclusions, and fence skipping.

`tests/unit_tests/test_generate_code_snippet_mdx.py` checks model-tab expansion, provider-specific model exclusions, keep markers, and language-specific provider keys. `tests/unit_tests/test_test_code_samples.py` checks product-directory filtering, explicit-file filtering, and serialization groups. `tests/unit_tests/test_check_cross_refs.py` covers scope-aware validation, the both-scope requirement for shared OSS content, titled and backticked references, and exclusions. Builder tests cover language route insertion and exemptions, scoped snippet copies, and Managed Deep Agents variants.
