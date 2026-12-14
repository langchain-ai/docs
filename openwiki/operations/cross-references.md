---
type: operations guide
title: Cross-References and Link Maintenance
description: Author scoped API cross-references safely, keep language-prefixed routes and redirects correct when pages move, and run separate source-map, anchor, and generated-site link checks.
tags: [documentation, cross-references, link-maintenance, validation]
verified:
  - by: openwiki/0.4.3
    at: 2026-12-14T08:08:11.236Z
sources:
  - id: openwiki-source-18732c72f962c06354cb62db
    resource: repo://.agents/skills/add-docs-page/SKILL.md
  - id: openwiki-source-164e2da859b5277df81c7d94
    resource: repo://.github/workflows/ci.yml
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
  - id: openwiki-source-8d071ef0669cd8d2d79c6c15
    resource: repo://pipeline/tools/links.py
  - id: openwiki-source-0a0a6c8d7a88288e6b6b9b5b
    resource: repo://scripts/check_cross_refs.py
  - id: openwiki-source-49f717adb7cc59501f5c17ac
    resource: repo://scripts/filter_mint_broken_links.py
  - id: openwiki-source-a9a8730b7e43a5ad2d0af4f1
    resource: repo://src/docs.json
  - id: openwiki-source-867d24ecd094a73112272b9b
    resource: repo://src/oss/langchain/mcp/index.mdx
  - id: openwiki-source-3b99ef795fb96770516215eb
    resource: repo://src/oss/langchain/mcp/tools.mdx
  - id: openwiki-source-2ecfcd33b729fccd843ab705
    resource: repo://tests/unit_tests/test_handle_auto_links.py
generated: { by: "openwiki/0.4.3", at: "2026-12-14T08:08:11.236Z" }
---

# Cross-References and Link Maintenance

This page covers two related but separate link systems:

- **Semantic API references** use `@[Name]` and are resolved from the scoped API map during preprocessing.
- **Documentation links** use ordinary Markdown or MDX links and must point at generated site routes, anchors, or external destinations.

A passing check in one system does not prove the other is safe. Keep API aliases in `LINK_MAPS`; use ordinary links for guide pages, redirects, anchors, and other documentation routes.

## Author a semantic API reference

Outside a regular fenced code block, the resolver accepts these forms:

```markdown
Use @[StateGraph] to define a graph.
Read @[the graph reference][StateGraph].
Pass @[`StateGraph`] to preserve code formatting in the link title.
```

The forms mean:

- `@[StateGraph]` uses the map key as the link title.
- `@[the graph reference][StateGraph]` supplies a custom title.
- `@[`StateGraph`]` preserves backticks in the generated title.
- A backticked key in a custom-title form selects the same key, but does not add backticks to the supplied title.

<!-- openwiki: broken internal link [url] file "url" does not exist. Fix the href or restore the target, then delete this comment. -->
An exact, case-sensitive map hit becomes a Markdown `[title](url)` link. If no mapping exists, preprocessing logs the file, line, name, and scope and leaves the original marker unchanged. That is non-fatal to preprocessing, but it is a source defect: run `make check-cross-refs` rather than accepting the literal marker.

To document the syntax itself, escape the marker:

```markdown
Write \@[StateGraph] when documenting the syntax.
```

The resolver skips the escaped marker and removes the escape during final unescaping, so readers see literal `@[StateGraph]` and not a link.

## Scope, fences, and preprocessing order

`preprocess_markdown()` chooses `target_language` from its argument, then `TARGET_LANGUAGE`, then `python`. Unless `default_scope` is explicit, that target is the initial API-reference scope. Autolink replacement runs before UTM decoration and conditional rendering, while conditional fence lines are still available to the resolver.

```mermaid
flowchart TD
    Source["Markdown or MDX source"] --> Setup["Choose target and default scope"]
    Setup --> Scan["Scan lines"]
    Scan --> Code{"Regular code fence"}
    Code -->|"yes"| Toggle["Toggle code state and preserve line"]
    Toggle --> Scan
    Code -->|"inside fence"| KeepCode["Preserve without resolving"]
    KeepCode --> Scan
    Code -->|"no"| Cond{"Conditional fence"}
    Cond -->|"yes"| SetScope["Set supported language scope"]
    SetScope --> Scan
    Cond -->|"no"| Ref{"Unescaped semantic reference"}
    Ref -->|"no"| Keep["Preserve line"]
    Keep --> Scan
    Ref -->|"yes"| Lookup{"Key in active map"}
    Lookup -->|"yes"| Emit["Emit Markdown link"]
    Lookup -->|"no"| Literal["Log and retain marker"]
    Emit --> Scan
    Literal --> Scan
    Scan --> Render["Validate and render conditional blocks"]
```

*The diagram shows the line-oriented autolink pass followed by conditional rendering.*

A `:::python` or `:::js` line changes the active scope for following lines; a bare `:::` resets it to the default. Scope labels are lowercased, but the flattened maps contain only `python` and `js`. `global` is not a supported authoring scope: if it reaches `_transform_link()`, the resolver logs an error and falls back to Python.

Regular fences beginning with at least three backticks or tildes toggle one code-fence state. Delimiters and contents are preserved, and code-fence state takes precedence over conditional scope changes. An unclosed recognized fence therefore leaves the remainder of the document untransformed.

That protection applies only to semantic-reference replacement. Conditional validation and rendering scan the whole document without regular-code-fence state. An unescaped complete `:::python ... :::` or `:::js ... :::` sequence inside a code example can still be interpreted during final rendering. Escape conditional syntax that must be shown literally. Conditional validation raises `ValueError` for nested openings, stray closers, or an unclosed block; supported blocks are retained only when their language matches the target, while unsupported blocks remain unchanged.

## Maintain scoped API maps

`LINK_MAPS` contains entries with a `scope`, a base `host`, and an exact-name `links` dictionary. `_enumerate_links()` flattens entries into `SCOPE_LINK_MAPS`, groups them by scope, and prefixes relative destinations with their host. Multiple API hosts can contribute to one language scope, and one semantic name can resolve to different destinations by language.

Language fences let shared prose use one source key for language-specific API destinations. For example, both maps contain `MCPAdapter`, while the method aliases are `MCPAdapter.list_tools` in Python and `MCPAdapter.listTools` in JavaScript. In shared, unfenced `src/oss/` content, a key must exist in both maps; otherwise put the language-specific reference inside the matching `:::python` or `:::js` block.

When changing an API destination:

1. Confirm the exact author-facing key and supported scope or scopes.
2. Update the relevant `LINK_MAPS` entry, preferably with a path relative to its `host`.
3. Keep the semantic alias stable when only the API destination moves; update the map instead of every consumer.
4. Run the focused resolver tests and `make check-cross-refs`.

The API map is not a documentation-route registry. A guide page, redirect, anchor, or externally owned destination needs an ordinary link.

## Move pages without breaking routes

`docs mv` scans Markdown, MDX, and notebook Markdown cells under `src`. It updates relative links that point to the moved file, recalculates relative links inside the moved document, and rewrites recognized site-absolute routes. Use a dry run first:

```bash
uv run docs mv src/langsmith/old-name.mdx src/langsmith/new-name.mdx --dry-run
```

For site routes, the mover models every form that reaches the source: shared OSS pages have unversioned, `/oss/python/...`, and `/oss/javascript/...` forms; language-specific OSS pages have their language form plus an unversioned form; Managed Agents pages have unversioned and language-prefixed forms; Deep Agents Code and OpenWiki remain unversioned. It preserves the form at the destination. Exact route matching retains anchors, query-independent route syntax, link titles, and trailing slashes.

The mover leaves ambiguous forms unchanged—for example, an unversioned language-specific link that also reaches a counterpart in another language—or a form with no equivalent destination, such as a JavaScript route when a page moves into `oss/python/`. It logs a warning; read every `Left ... links unchanged` message and repair those links manually. `docs mv` also updates navigation values and redirect destinations in `src/docs.json`, but intentionally leaves redirect `source` values unchanged.

The mover does not create a redirect. For a moved, renamed, or deleted published page, add a redirect to the `redirects` array in `src/docs.json`:

```json
{ "source": "/langsmith/old-name", "destination": "/langsmith/new-name" }
```

Redirects are site paths beginning with `/`. A language-versioned move needs redirects for each published language route, plus an unversioned redirect when the old URL had one. Mint's `--check-redirects` verifies that redirect destinations resolve; a redirect source is intentionally not treated as a page route by the mover.

The builder creates ordinary OSS pages under both `build/oss/python/...` and `build/oss/javascript/...`. During each language build it rewrites unprefixed `/oss/...` links to the full language name, skips links already prefixed with `/oss/python/` or `/oss/javascript/`, and leaves language-agnostic `/oss/deepagents/code` and `/oss/openwiki` routes unprefixed. This is why hand-written language prefixes must match the destination and must not be added twice.

## Protect anchors and snippets

Heading text determines its generated slug. Rewording a heading can silently break inbound `#anchor` links, including links in `src/docs.json`; changing only capitalization is safe because slugs are lowercased. Before editing a heading, search for its old anchor across `src/`. If the landing spot must survive a heading change, update inbound links or use an explicit `id` on a supported `<Step>` or `<Accordion>` component.

Snippet links have another boundary: the build rewrites snippet imports and `/oss/` links to language-prefixed standalone snippet paths. Mint checks snippets as standalone files even though those links resolve after the snippet is inlined into a page. `scripts/filter_mint_broken_links.py` removes known snippet reports and deploy-time OpenAPI paths; when `--check-anchors` is enabled it also removes verified imported-snippet anchor false positives. Do not use the filter to hide a new route or anchor failure.

## Validate source references

Run:

```bash
make check-cross-refs
```

The target runs `scripts/check_cross_refs.py` over `.md` and `.mdx` files beneath `src/`. It reports the source-relative file, line, reference name, and applicable scopes, then exits with status 1 when a reference is absent from any required map. It is a source-level map-membership check, not a full preprocessor or generated-site simulation.

Default scopes are path-derived:

| Source location | Required scope for an unfenced reference |
| --- | --- |
| `oss/python/` | `python` |
| `oss/javascript/` | `js` |
| Other `oss/` content | `python` and `js` |
| Non-OSS content | `python` |

A supported conditional fence narrows checking to its named scope. A bare or unsupported fence restores path-derived scopes. The checker requires a shared, unfenced OSS reference to resolve in **all** applicable scopes. It skips `snippets/code-samples/`, paths containing `node_modules`, escaped references, and recognized code-fence contents; invalid UTF-8 files are warned about and skipped. As with preprocessing, an unclosed recognized code fence excludes the remainder of the file. Unsupported labels are unsafe because the checker restores defaults while the resolver selects the unsupported lowercased scope, whose map is empty.

## Run the right link gates

Source validation and generated-site checks are separate:

- `make check-cross-refs` checks symbolic `@[Name]` references against local scoped maps.
- `make broken-links` builds the site and runs Mintlify with `--check-redirects`.
- `make broken-links-with-anchors` adds `--check-anchors` as well as redirect checking.
- `make check-legacy-links` invokes `scripts/check_legacy_doc_links.sh` for legacy documentation-link rules.

CI installs the test dependency group and runs `make check-cross-refs` as a dedicated job. The rendered-site link job runs the anchor-and-redirect target. A passing map check does not prove that a generated route, redirect, or anchor is reachable; a passing Mint check does not prove that a semantic name exists in `SCOPE_LINK_MAPS`.

After changing resolver, map, scope, route-rewrite, or validator behavior, run:

```bash
uv run pytest tests/unit_tests/test_handle_auto_links.py tests/unit_tests/test_check_cross_refs.py tests/unit_tests/tools/test_move_files.py -vv
make check-cross-refs
make broken-links-with-anchors
```

The focused tests cover replacement, titled and backticked forms, escapes, code-fence protection, conditional-looking content inside code, unclosed fences, path-derived scopes, shared-OSS all-scope requirements, multiple references on one line, exclusions, route forms, ambiguous destinations, anchors, `docs.json`, notebooks, dry runs, and actual moves.

| Symptom | Action |
| --- | --- |
| Literal `@[Name]` remains after preprocessing | Check the exact key and active scope; repair the map or fence the reference. |
| Shared OSS content fails validation | Add a compatible key to both maps, or use a language fence. |
| Later references are neither resolved nor checked | Close the earlier regular code fence. |
| A route or anchor fails while map validation passes | Run `make broken-links-with-anchors`; repair the route, heading anchor, or redirect. |
| Mint passes but a symbolic name fails | Run `make check-cross-refs` and repair the source name or scoped map. |

For the broader preprocessing sequence, see [Preprocessing and Link Resolution](/openwiki/concepts/preprocessing.md). For versioned page behavior, see [Versioning](/openwiki/concepts/versioning.md). For page creation and moves, see [Adding Pages](/openwiki/operations/adding-pages.md).
