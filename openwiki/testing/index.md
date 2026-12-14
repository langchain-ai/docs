# Files

- [Builder Tests](builder-tests.md) - Focused pytest guidance for DocumentationBuilder route selection, language-prefix rewriting, OpenWiki and Deep Agents Code single-tree output, Managed Agents variants, snippets, navigation, invalid configuration, and symlink safety.
- [Conditional Rendering Tests](conditional-rendering.md) - Verify that :::python and :::js fences validate, select the correct branch, and produce language-scoped pages and snippets. Use deterministic preprocessor tests for fence behavior and generated-build tests for routes, imports, and artifacts.
- [Testing and Validation Overview](test-overview.md) - Map documentation and pipeline changes to the smallest deterministic check, generated-site validation, or credentialed CI boundary that proves the affected contract. Covers unit tests, generated content, links, prose, egress inventories, code samples, release-watch logic, OpenAPI, exports, and CI-only checks.
