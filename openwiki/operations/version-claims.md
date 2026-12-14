---
type: operational maintenance guide
title: Version Claims and Evidence
description: Identify, validate, and refresh package and upstream-mirrored version requirements in authored documentation. Explains registry routing, automated numeric replacement, human review of surrounding requirements, exceptions, CI gates, and focused tests.
tags: [version-claims, documentation, maintenance, ci, package-registries]
verified:
  - by: openwiki/0.4.3
    at: 2026-12-14T08:08:11.236Z
sources:
  - id: openwiki-source-21617d8a6b2b570989a7c900
    resource: repo://.github/workflows/check-version-claims.yml
  - id: openwiki-source-0976291f8216a4c7151f20a7
    resource: repo://.github/workflows/refresh-external-versions.yml
  - id: openwiki-source-d282f31d82e34c26a1df41a1
    resource: repo://docs-release-watch/instructions.md
  - id: openwiki-source-6d70aabf6818feb460142a35
    resource: repo://docs-release-watch/skills/release-research/SKILL.md
  - id: openwiki-source-2b522af6f26794f2e71ccb4e
    resource: repo://docs-release-watch/tools/products.py
  - id: openwiki-source-6b3ad04031a04803eb901844
    resource: repo://scripts/check_external_versions.py
  - id: openwiki-source-99b53585619b83f258314f8b
    resource: repo://scripts/check_version_claims.py
  - id: openwiki-source-bd35b3b527f9ad0799d45497
    resource: repo://scripts/data/external_versions.yaml
  - id: openwiki-source-0cd1dbd077626457942be406
    resource: repo://scripts/version_claims_ignore.cfg
  - id: openwiki-source-767ba7f91ae1fe979b27db8c
    resource: repo://src/langsmith/trace-with-codex.mdx
  - id: openwiki-source-a10b62517b8302a8d4cf3b31
    resource: repo://tests/unit_tests/test_check_external_versions.py
  - id: openwiki-source-607673c5c40214b511f9e0a7
    resource: repo://tests/unit_tests/test_check_version_claims.py
generated: { by: "openwiki/0.4.3", at: "2026-12-14T08:08:11.236Z" }
---

# Version Claims and Evidence

Version claims in authored documentation have two different owners and two different maintenance paths:

- **Package claims** such as `langchain>=1.3.2` are checked against PyPI or npm to ensure that the named release exists. Publication existence is machine-checkable; the feature version that a page actually requires is a human decision.
- **Mirrored requirements** restate a requirement owned by another project, such as the Codex CLI version required by a plugin. These are registered in `scripts/data/external_versions.yaml` and refreshed from the upstream GitHub source. The refresh can replace captured version digits, but a person must verify the surrounding requirement.

The distinction prevents an updater from silently converting “the feature needs version X” into “use the latest version.”

## Keep release evidence separate from version validation

The release-watch tooling is a discovery and documentation workflow, not a substitute for source verification. `scripts/products.py`-style product configuration in `docs-release-watch/tools/products.py` separates feature documentation (`update_kind: "docs"`) from changelog maintenance, identifies the relevant repository and docs paths, and scopes shared release feeds with tag prefixes. For a feature-docs release, the runbook considers only the configured age window, then uses the release diff and tagged product source to confirm a user-facing API, flag, command, default, or behavior before proposing a docs change. Release notes and memory are leads rather than evidence; unsupported symbols, defaults, versions, and release behavior must be omitted.

This boundary matters when a release introduces a version requirement: a tagged source can prove that the requirement or behavior exists, while the package checker can prove only that a literal `>=` or `==` release was published. Neither tool chooses the feature floor. Human review must connect the documented minimum to the feature evidence and check the final page wording.

## Choose the right maintenance path

Use `scripts/check_version_claims.py` for literal package specifiers using `>=` or `==`. It scans authored `src/**/*.mdx`, recognizes unscoped and npm-scoped names, Python extras, and alphanumeric dotted versions, and records every matching line. A sentence-ending period is not included in the version.

Use `scripts/check_external_versions.py` when the documentation deliberately mirrors an upstream project’s requirement. The registry entry identifies the page, an exact-once page pattern, and either a GitHub file pattern or the latest GitHub release. Do not register a feature floor merely because it is a version: upstream metadata cannot establish when a documentation feature landed.

```mermaid
flowchart TD
  Start["Version requirement changes"] --> Kind{"What does the claim represent?"}
  Kind -->|"Published package specifier"| Package["Run package checker"]
  Kind -->|"Requirement owned upstream"| Mirror["Check external-version registry"]
  Package --> Route["Resolve PyPI or npm"]
  Route --> Result{"Named release exists?"}
  Result -->|"No"| FixPackage["Correct the claim or document an exact ignore"]
  Result -->|"Yes"| Done["Review and merge"]
  Mirror --> Upstream["Fetch GitHub file or latest release"]
  Upstream --> Drift{"Upstream version differs?"}
  Drift -->|"No"| Done
  Drift -->|"Yes"| Rewrite["Rewrite captured version digits"]
  Rewrite --> Human["Human verifies surrounding requirements"]
  Human --> Done
```

*The package checker proves publication; the external refresher proposes a numeric mirror update that still requires human review.*

## Validate package claims

Run the focused check from the repository root after editing a page:

```bash
uv run python scripts/check_version_claims.py --files src/path/to/page.mdx
```

Without `--files`, the command checks every `.mdx` file under `src/`. With it, only existing `.mdx` arguments are retained; an empty selection succeeds with `no .mdx files to check`. `--advisory-only` reports findings but always exits successfully.

Registry routing is part of correctness because the same package name can have unrelated PyPI and npm release lines. Precedence is:

1. An `@scope/` name selects npm.
2. Python extras such as `[livekit]` select PyPI.
3. The nearest recognized Python or JavaScript/TypeScript/Node/npm label on the same line wins when it is within 40 characters.
4. An enclosing `:::python` or `:::js` fence supplies the ecosystem.
5. A `/python/` or `/javascript/` page path supplies the default, as does the JavaScript-only `src/langsmith/trace-with-vercel-ai-sdk.mdx` override.
6. A bare claim defaults to PyPI.

The local label outranks a fence or page path, allowing one unfenced sentence to name both SDKs. A closing `:::` clears the active fence so later claims are routed normally.

The checker groups duplicate `(ecosystem, package)` lookups while retaining every `file:line` location. It uses up to eight concurrent workers, reads the complete published release set and latest release from PyPI or npm, and treats an exact version as valid. A truncated floor is valid only when it prefixes a published release at a dot boundary: `1.1` matches `1.1.0`, not `1.14.0`.

Only allowlisted package-name shapes are interpolated into registry URLs. Unsafe names are not fetched. Network errors, malformed payloads, unavailable packages, and missing registry fields become unresolved notes rather than unpublished-version findings. A successful lookup that lacks the requested version is a blocking finding unless `--advisory-only` is active.

The pull-request workflow applies this check only to changed authored MDX. It finds changed files under `src/` from the merge base, skips setup when no applicable page changed, runs on Python 3.13 in a read-only ten-minute job, and does not upgrade old-but-published floors. The scheduled full sweep uses advisory mode over every page so a registry outage or yanked release does not fail the scheduled job.

## Refresh requirements mirrored from upstream

The registry currently contains two requirements on `src/langsmith/trace-with-codex.mdx`: the Codex CLI version and the Node.js version required by the LangSmith Codex tracing plugin. Each page pattern must match exactly once. A registry page must be a relative path inside `src/`; upstream repository slugs and GitHub file paths are validated before URL construction. Supported source types are:

- `github_file`, which fetches a file from `raw.githubusercontent.com` and extracts its named `version` group with a configured pattern.
- `github_release`, which reads the latest GitHub release and removes one leading `v` from its tag.

Inspect or update entries locally with:

```bash
uv run python scripts/check_external_versions.py
uv run python scripts/check_external_versions.py --only codex-cli
uv run python scripts/check_external_versions.py --write
```

Normal check mode returns failure for drift or an unreadable entry. `--write` replaces only the characters captured by the page pattern’s `version` group and returns successfully even when an upstream lookup is unavailable, allowing resolved entries to continue into the scheduled pull request. A missing page, a pattern that matches zero or multiple times, an invalid registry entry, or an unavailable upstream is reported as unreadable rather than guessed.

The scheduled `.github/workflows/refresh-external-versions.yml` runs Mondays at 08:00 UTC or by manual dispatch. Its write job runs `--write`, restores the captured changes onto the standing `chore/refresh-external-versions` branch when its PR is open, and otherwise creates that PR. It only commits changes under `src/`. The workflow has a separate read-only full sweep using `check_version_claims.py --advisory-only`.

```mermaid
sequenceDiagram
  participant Schedule as Refresh workflow
  participant Checker as External version checker
  participant Registry as external_versions.yaml
  participant Upstream as GitHub upstream
  participant PR as Standing refresh PR
  Schedule->>Checker: Run --write
  Checker->>Registry: Load and validate entries
  loop Each entry
    Checker->>Checker: Match page exactly once
    Checker->>Upstream: Fetch file or latest release
    Upstream-->>Checker: Current version or unavailable
    Checker->>Checker: Compare captured version
    Checker->>Checker: Rewrite only version group on drift
  end
  Checker-->>Schedule: Report synced, drifted, unreadable
  Schedule->>PR: Append or create src-only refresh commit
  PR-->>Schedule: Human review of surrounding prose
```

*The refresh workflow automates the numeric comparison and rewrite, but review owns semantic compatibility.*

A changed upstream README may also change a peer dependency, flag, prerequisite, platform condition, or meaning of “or later.” The script does not inspect those changes. Review the upstream source and the complete diff before merging every refresh PR, even when only a number changed locally.

## Exceptions and safety boundaries

`scripts/version_claims_ignore.cfg` contains exact specifier strings for deliberately unresolvable package claims. Blank lines and `#` comments, including trailing comments, are stripped before matching; filtering occurs before registry lookup. Use an entry only with a documented reason, such as an intentional `0.0.1` floor meaning “any release” or a placeholder in a configuration example. Correct an erroneous version instead of adding an ignore. Keep the `.cfg` suffix because Dependabot may treat `.txt` files as requirements and rewrite the literal specifier.

The checker does not select feature floors, upgrade old releases, or infer compatibility. A published release may still be too low, too high, intentionally capped, or incompatible with the documented feature. Keep narrative minima in human-readable prose such as “version 1.3.2 or later”; use literal `package>=1.3.2` or `package==1.3.2` where package-specifier syntax is intended. General prose version statements are outside the package checker’s syntax.

## Extend and test safely

Start with the focused unit suites before changing behavior:

```bash
uv run pytest tests/unit_tests/test_check_version_claims.py tests/unit_tests/test_check_external_versions.py -vv
```

`test_check_version_claims.py` protects routing precedence, exact pins, repeated locations, truncated release matching, ignore parsing, unsafe package names, lookup failures, and representative PyPI/npm payloads. `test_check_external_versions.py` covers exact-once matching, replacement of only the captured digits, page containment, unsafe upstream identifiers, file and release sources, drift and write mode, unreadable entries, committed registry validity, and the non-failing `--write` outage behavior. The Makefile’s `test` target can run the same focused paths through `TEST_FILE` when repository-wide test setup is preferred.

After a parser or registry change, run the smallest relevant suite and then check a representative MDX page. Preserve the boundaries: automatic package validation is about publication existence, external refresh is about synchronizing an upstream-owned number, and human review decides whether the surrounding requirement remains true.

## See also

- [GitHub Actions and CI Automation](/openwiki/integrations/github-actions.md)
- [Adding Documentation Pages](/openwiki/operations/adding-pages.md)
- [LangSmith OpenAPI Refresh](/openwiki/workflows/langsmith-openapi-refresh.md)
- [Versioned Content](/openwiki/workflows/versioned-content.md)
- [Agent Skills](/openwiki/operations/agent-skills.md)
- [Release Watch](/openwiki/workflows/release-watch.md)
- [Testing Overview](/openwiki/testing/test-overview.md)
