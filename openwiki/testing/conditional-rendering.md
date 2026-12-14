---
type: testing guide
title: Conditional Rendering Tests
description: Verify that :::python and :::js fences validate, select the correct branch, and produce language-scoped pages and snippets. Use deterministic preprocessor tests for fence behavior and generated-build tests for routes, imports, and artifacts.
tags: [testing, conditional-rendering, markdown-preprocessing, language-versioning]
verified:
  - by: openwiki/0.4.3
    at: 2026-12-14T08:08:11.236Z
sources:
  - id: openwiki-source-012f2c78e3b1446dfc35803f
    resource: repo://Makefile
  - id: openwiki-source-d0cdf44431684bdedf34705a
    resource: repo://pipeline/core/builder.py
  - id: openwiki-source-17f3856bce97f37118963062
    resource: repo://pipeline/preprocessors/handle_auto_links.py
  - id: openwiki-source-06a4c757b1153b7de4f47a0e
    resource: repo://pipeline/preprocessors/markdown_preprocessor.py
  - id: openwiki-source-3ae8d89866d72418f1bdab6b
    resource: repo://pipeline/preprocessors/utm_links.py
  - id: openwiki-source-52856a28e771bf896fcb8ff8
    resource: repo://scripts/check_code_blocks.py
  - id: openwiki-source-24e5f74f0f40e9bfd381871f
    resource: repo://tests/unit_tests/test_builder.py
  - id: openwiki-source-d4d52ce6e86cae527552339b
    resource: repo://tests/unit_tests/test_check_code_blocks.py
  - id: openwiki-source-f260e53bc2ed7f10cc38d28f
    resource: repo://tests/unit_tests/test_conditional_fences.py
generated: { by: "openwiki/0.4.3", at: "2026-12-14T08:08:11.236Z" }
---

# Conditional Rendering Tests

Conditional rendering lets one Markdown or MDX source produce Python and JavaScript variants. The test contract has two levels: the preprocessor validates conditional-fence structure and selects branch content; the builder applies that preprocessor while producing language-specific pages and snippets. Test both targets and assert both inclusion and exclusion—finding the selected text alone does not detect leakage from the other branch.

## Core selection invariant

Use complete, sibling blocks for the two supported target keys:

```markdown
Shared introduction.

:::python
Python only.
:::

:::js
JavaScript only.
:::
```

For target `python`, shared text and `Python only.` remain, while both markers and `JavaScript only.` are absent. For `js`, the inverse applies. `_apply_conditional_rendering()` accepts only these target values; another target raises `ValueError`.

```mermaid
flowchart TD
    Source["Markdown or MDX source"] --> Links["Resolve scoped autolinks"]
    Links --> Cta["Decorate CTA links"]
    Cta --> Validate["Validate conditional fences"]
    Validate --> Render["Select supported branch"]
    Render --> Python["Python output"]
    Render --> JavaScript["JavaScript output"]
    Validate --> Failure["ValueError"]
```

This shows the preprocessor order: validation and selection are the final stages, and invalid conditional structure stops rendering.

`preprocess_markdown()` derives an omitted target from `TARGET_LANGUAGE`, defaulting to `python`; its default autolink scope is the chosen target. Autolink resolution and CTA decoration run before fence validation and branch selection. Consequently, a branch-local reference or eligible CTA is transformed before the nonmatching branch is discarded. The ordinary backtick/tilde fence protection in those line-oriented earlier stages does **not** protect the final validator or renderer.

## Structural validation is part of the contract

Before applying its whole-document substitution, `_apply_conditional_rendering()` calls `_validate_conditional_fences()`. The validator scans lines, tracking one open conditional block. It raises `ValueError` beginning `Broken conditional fences:` for each of these conditions:

- an opening marker occurs while a block is open; the diagnostic names its line and the original opening line;
- a `:::` closer occurs without an open block; or
- the input ends with a block still open.

The focused `tests/unit_tests/test_conditional_fences.py` suite pins a successful pair of Python and JavaScript blocks and each of those failures. Match the relevant diagnostic fragment and line number, not just the exception type, when extending the structural contract.

### Compact closers and adjacency

A closer need not be a line containing only `:::`. Validation accepts text after the closer, and it treats a compact sequence such as `::::::js` as a close followed immediately by a new `:::js` opening. `test_compact_closers_pass()` verifies both forms: a table row can follow `::: | shared |`, and the compact sequence can end a Python branch and begin a JavaScript branch. The JavaScript render retains the shared row and JavaScript text but not the Python text.

This permissiveness is intentional because the renderer's close expression also accepts text after its marker. Keep compact-closer coverage if changing either the validation patterns or rendering pattern; otherwise valid source can fail validation or validation can approve source that renders differently.

### Escaped syntax examples

Escape both markers when documentation must show conditional syntax literally:

```markdown
\:::python
Literal conditional syntax.
\:::
```

Escaped markers do not match the validator's unescaped line patterns and are not eligible for conditional substitution. After rendering, the final unescape pass removes the backslash before every `:::` marker, so the output displays literal `:::python` and `:::`. `test_escaped_fences_are_ignored()` establishes that validation does not reject an escaped pair; a full-preprocessor assertion should additionally verify the unescaped literal output.

### Rendering boundaries

The renderer is not a structural Markdown parser. Its substitution matches a complete, non-escaped `:::<word>` opening plus a later eligible non-escaped close, preserves only matching `python` or `js` content, and removes a nonmatching supported block without normalizing blank lines. A complete block with a different word label is returned unchanged by the rendering replacement, but it must still satisfy the structural validator.

Do not rely on regular Markdown code fences to shield conditional-looking text: fence state exists in the autolink and CTA scanners, whereas validation and conditional selection scan the whole input without that state. Escape markers in a code sample if they must remain inert. Nested conditional blocks are invalid input, rather than a first-close rendering convention; validation rejects the second opening before regex rendering begins.

## Language-fenced code checks

Conditional fences and ordinary code fences solve different problems. The conditional renderer chooses Markdown content; `scripts/check_code_blocks.py` checks the syntax of inline Python, JavaScript, and TypeScript code fences without executing them. It extracts backtick or tilde fences from changed `.mdx` files under `src/`, reports the source line of failures, and compares each block with the merge base so unchanged legacy examples do not fail a pull request. Python is parsed with `ast`; JavaScript and TypeScript are parsed with the TypeScript compiler. Placeholders, common install lines, and selected `...` elisions are normalized or retried deliberately, so those documentation conventions do not hide an unrelated syntax error.

This checker does not validate `:::python`/`:::js` structure or decide which branch is emitted. Use it alongside the conditional-fence tests: a conditional fixture catches selection, escaping, malformed structure, and leakage, while the code-block checker catches malformed code inside the ordinary language fences carried by the source. JavaScript and TypeScript checks require the `typescript` package on `NODE_PATH`; the checker exits nonzero and prints a file/line diagnostic when a block still cannot parse.

```bash
uv run python scripts/check_code_blocks.py
```

For the focused unit coverage of extraction, line reporting, accepted documentation conventions, and Python/TypeScript syntax failures, run:

```bash
make test TEST_FILE=tests/unit_tests/test_check_code_blocks.py
```

## Route-specific pages and generated artifacts

`DocumentationBuilder.build_all()` clears the build directory, then builds `oss/python` with target `python` and `oss/javascript` with target `js`. The OSS builder filters language-specific source directories and uses navigation ownership for shared pages: a shared page listed only in one language's navigation is emitted only there, while a page listed in both—or in neither—is emitted in both. A source page can therefore have correct conditional content and still be absent from one route by design.

`_process_markdown_content()` runs `preprocess_markdown()` first, then rewrites targeted snippet imports, OSS routes, and Managed Deep Agents routes in that order. Use a direct conditional-fence test for parser/validator behavior; add a builder fixture when the change also affects generated paths, imports, route ownership, or the placement of target output.

`test_build_all_creates_managed_deep_agents_language_routes()` is the relevant artifact-level model. It creates a shared snippet containing both branch types, calls `build_all()`, and reads the generated Python and JavaScript snippet copies. The test asserts each copy retains its matching branch and excludes the other, while also checking language-specific snippet imports and rewritten Managed Deep Agents and OSS routes in the pages.

`test_shared_oss_page_in_one_nav_builds_one_language()` is the route-ownership model: it asserts Python-only and JavaScript-only navigation entries produce only their respective output, while pages listed in both or neither language build in both trees. Keep this test alongside conditional-content assertions when changing navigation filtering, because route omission is a different failure from branch leakage.

Shared Markdown snippets have an independent output path: the builder preprocesses each for both targets and writes `build/snippets/python/` and `build/snippets/javascript/`; it also writes a Python-targeted unprefixed copy for unversioned consumers. When a page imports a conditional snippet, inspect both the scoped import and both generated snippet artifacts.

```mermaid
flowchart LR
    SourcePage["Source OSS or snippet"] --> Nav["Navigation and language filtering"]
    Nav --> PyPage["build/oss/python or Python route"]
    Nav --> JsPage["build/oss/javascript or JavaScript route"]
    SourceSnippet["Shared snippet"] --> PySnippet["build/snippets/python"]
    SourceSnippet --> JsSnippet["build/snippets/javascript"]
    SourceSnippet --> DefaultSnippet["Python-targeted default copy"]
```

This diagram distinguishes route ownership for pages from the independently generated language-scoped snippet copies.

## Focused commands and regression checklist

Run the validator-focused suite after changes to conditional syntax, diagnostics, escaping, or compact closers:

```bash
make test TEST_FILE=tests/unit_tests/test_conditional_fences.py
```

Run the builder suite when output selection interacts with snippets, routes, or imports:

```bash
make test TEST_FILE=tests/unit_tests/test_builder.py
```

`make test` uses pytest with network sockets disabled except Unix sockets. The validator and renderer assertions above are deterministic unit-level checks: they exercise strings in memory and do not require a generated build. The builder assertions are different: they require `build_all()` to generate language-specific pages and snippets so tests can inspect actual routes, imports, and files. For an end-to-end artifact check, `make build` installs Node dependencies and invokes `pipeline build` through `PYTHONPATH=$(CURDIR) uv run pipeline build`.

1. Render the same balanced fixture for `python` and `js`; assert shared content, retained matching content, absent nonmatching content, and removed fences.
2. Pin every malformed case introduced by a syntax change: nested open, stray close, and never-closed block. Assert the diagnostic's relevant line information.
3. Retain escaped-marker coverage and assert literal, unescaped output at the full-preprocessor boundary.
4. Retain compact closer coverage for a closer with trailing text and for close-plus-open adjacency.
5. If the change reaches build output, call `build_all()` and inspect both language-specific artifacts, including rewritten imports, routes, and route ownership when relevant.

## See also

- [Markdown preprocessing pipeline](/openwiki/concepts/preprocessing.md)
- [Versioned content workflow](/openwiki/workflows/versioned-content.md)
- [Builder tests](/openwiki/testing/builder-tests.md)
- [Testing overview](/openwiki/testing/test-overview.md)
