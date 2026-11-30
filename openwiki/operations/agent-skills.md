---
type: operations guide
title: Agent Skills and Authoring Instructions
description: Explains the always-on authoring contract, mirrored editor guidance, canonical skill discovery, source verification, focused documentation procedures, and the follow-up required when repository tooling changes.
tags: [agents, skills, documentation, authoring, validation]
verified:
  - by: openwiki/0.4.3
    at: 2026-11-30T08:08:22.575Z
sources:
  - id: openwiki-source-18732c72f962c06354cb62db
    resource: repo://.agents/skills/add-docs-page/SKILL.md
  - id: openwiki-source-ddbddbe474c8dc57119458d7
    resource: repo://.agents/skills/docs-code-samples/SKILL.md
  - id: openwiki-source-b48b39ee604e5154ddb6fbad
    resource: repo://.agents/skills/docs-edit/SKILL.md
  - id: openwiki-source-a9c698a5d38546d584591637
    resource: repo://.agents/skills/docs-restructure/SKILL.md
  - id: openwiki-source-b372ee6d00ad6d446e0fc042
    resource: repo://.agents/skills/docs-review/SKILL.md
  - id: openwiki-source-a5534bfe9d1400e6ecbd306e
    resource: repo://.agents/skills/docs-team-voice/SKILL.md
  - id: openwiki-source-1694d3d0c97b7809ac846496
    resource: repo://.agents/skills/docs-tooling-notion/SKILL.md
  - id: openwiki-source-9361c44d74c0e18006d0d76f
    resource: repo://.agents/skills/README.md
  - id: openwiki-source-d0231ed4f359c0492aa150de
    resource: repo://.agents/skills/verify-against-source/SKILL.md
  - id: openwiki-source-f96dad653d7389511b4b22a3
    resource: repo://.cursor/rules/docs-style.mdc
  - id: openwiki-source-b4ad59e3499ed93df00886ad
    resource: repo://.cursorrules
  - id: openwiki-source-5f54d12d1c36eab1c81a9b6d
    resource: repo://.github/copilot-instructions.md
  - id: openwiki-source-96745df062e0f1ffe2f232da
    resource: repo://.github/instructions/docs-style.instructions.md
  - id: openwiki-source-8037e2358a2c4f9b2c722a11
    resource: repo://AGENTS.md
  - id: openwiki-source-012f2c78e3b1446dfc35803f
    resource: repo://Makefile
  - id: openwiki-source-1695beda93a0ca504f038424
    resource: repo://tests/unit_tests/test_skills.py
generated: { by: "openwiki/0.4.3", at: "2026-11-30T08:08:22.575Z" }
---

# Agent Skills and Authoring Instructions

This repository separates universal authoring rules from task-specific procedures. [`AGENTS.md`](https://github.com/langchain-ai/docs/blob/main/AGENTS.md) is the authoritative contract for every documentation change. The tracked `.agents/skills/` tree supplies conditional workflows that agents load when a task matches a skill description.

## Follow the instruction hierarchy

Read `AGENTS.md` before making a non-trivial change. It owns the rules that apply everywhere: do not fabricate facts or examples, keep frontmatter descriptions free of Markdown, do not edit `build/`, update navigation for new pages, use approved components and icons, and test code examples. It also owns repository structure, frontmatter, syntax, navigation, and style guidance.

A skill owns a focused procedure, not a second copy of that contract. Its frontmatter `description` is the discovery interface; its body loads after an agent matches the task. Skills link to `AGENTS.md` instead of duplicating universal rules. This prevents a procedural page from becoming a divergent policy.

### Distinguish authoritative and mirrored files

`AGENTS.md` is authoritative. Four files derive from it for agents that do not read the root contract:

- `.cursorrules` and `.github/copilot-instructions.md` summarize the critical rules, repository structure, quick reference, frontmatter, and syntax sections.
- `.cursor/rules/docs-style.mdc` and `.github/instructions/docs-style.instructions.md` mirror the style guide through Product and feature-name capitalization. Their path scope is `src/**/*.mdx`.

Change the authoritative section and its required mirrors together. The mirrors improve agent compatibility; they do not create a separate instruction hierarchy.

## Discover and install skills

The tracked `.agents/skills/` tree is the canonical source for agents that discover project skills directly. Each skill is a directory containing `SKILL.md` with YAML frontmatter and Markdown instructions. Cursor, Codex, GitHub Copilot, Gemini CLI, OpenCode, Deep Agents, and other supported agents read this path directly.

Claude Code is the exception: it reads the gitignored `.claude/skills/` directory. Run this after cloning, pulling a skill addition or rename, and creating a worktree:

```bash
make skills
```

The target creates symlinks from `.claude/skills/` to `.agents/skills/`, leaves existing non-symlink personal entries alone, and removes broken links. Because the links point to the canonical tree, canonical edits appear through them immediately. Run the target again in each new worktree.

The `skills` CLI installs a local source by copying it, so copied skills can become stale. Re-run the installation command after source changes:

```bash
npx skills add ./.agents/skills --skill '*' --agent <agent> --yes
```

```mermaid
flowchart TD
  Canonical["Tracked .agents/skills tree"] --> Direct["Agents with direct discovery"]
  Canonical --> MakeSkills["make skills"]
  MakeSkills --> ClaudeLinks["Symlinked .claude/skills tree"]
  ClaudeLinks --> Claude["Claude Code"]
  Canonical --> SkillsCli["skills CLI"]
  SkillsCli --> Copy["Copied installation"]
  Copy --> Refresh["Rerun after source changes"]
```

This flow distinguishes the canonical source, Claude Code's live links, and copied installations.

The canonical tree currently contains eleven skills: `add-docs-page`, `docs-code-samples`, `docs-edit`, `docs-restructure`, `docs-review`, `docs-team-voice`, `docs-tooling-notion`, `submit-integration`, `update-example-models`, `update-integrations-prs`, and `verify-against-source`. The README catalog, the `AGENTS.md` Skills table, and the structural tests must agree with that tree.

## Select the owning procedure

Use the narrowest procedure that matches the work:

| Work | Procedure | Responsibility |
| --- | --- | --- |
| Add, move, rename, or delete a page | `add-docs-page` | Selects the source family, frontmatter, navigation, redirects, verification, and final review handoff. |
| Edit an existing page or an open PR | `docs-edit` | Keeps edits on the existing PR head branch, handles cross-repository PRs, checks related pages, and routes generated-file fixes to their generator or input. |
| Choose one owner across duplicated pages | `docs-restructure` | Maps the page family, assigns one topic owner, cuts duplicate sections in favor of a pointer, and delegates redirects and lifecycle mechanics to `add-docs-page`. |
| Draft or revise voice | `docs-team-voice` | Covers sentence shape, active voice, conditions, identifiers, links, and the revision pass. |
| Review changed prose | `docs-review` | Reads the changed page in context, runs Vale, applies manual style checks, and reports each finding with its rule. |
| Verify behavior or a sample | `verify-against-source` | Ranks executable samples, executable non-model code, owning public source, installed packages, and reference signatures as evidence. |
| Extract runnable samples | `docs-code-samples` | Separates reader-facing snippet regions from harness-only removal regions and requires the visible body to execute before extraction. |
| Record changed tooling | `docs-tooling-notion` | Assigns one Notion home and updates the tooling discovery row after a safe, narrow update. |

`add-docs-page` makes page lifecycle work explicit: a new page needs navigation, a move or deletion needs redirects, factual claims need product-source verification, and finished prose goes through `docs-review` before committing.

`docs-edit` is the right boundary for an in-place change. It uses the existing PR's head branch rather than creating a second branch, uses `gh pr checkout` for cross-repository PRs, compares the real PR diff, and checks sibling pages for contradictions, duplication, and missing entry points. It also directs authors to repair generated outputs through their generator or upstream input.

`docs-restructure` is different from shortening one page. It first maps the page family and distinctive content, selects one owner per topic, and deletes duplicate material in favor of a pointer. If a topic has moved, check inbound anchors and cross-page pointers before applying the lifecycle mechanics owned by `add-docs-page`.

## Verify facts against public source

Documentation pages and README files are secondary evidence. `verify-against-source` checks the claim rather than a plausible paraphrase. Use evidence in this order:

1. Run the sample end to end when credentials and services are available.
2. Run the non-model portion when the model-dependent half cannot run.
3. Read the owning public library source.
4. Check the installed package at the repository's pinned version.
5. Consult reference signatures for parameters and types, not runtime behavior.

Record the public file or symbol checked and state remaining gaps, such as a model-dependent path or a runtime-generated UI label. Do not expose private-source paths, symbols, code, flags, or unreleased product details. Public documentation can describe only behavior supported by the public evidence and the change being documented.

When a claim crosses Python and TypeScript, verify both package implementations. When a setting spans a chart and a service, verify the public owners that are available rather than inferring precedence from a settings table. A sibling documentation page can identify a topic to investigate, but it does not settle product truth.

## Validate skills and samples

Create a skill at `.agents/skills/<kebab-case-name>/SKILL.md`. The directory and frontmatter `name` must match, the name must be kebab-case, and the discovery description must be nonempty and no longer than 1024 characters. Referenced repository paths and Make targets must exist.

Run validation against the canonical tree, not Claude's symlink view:

```bash
claude plugin validate .agents/skills --strict
make test TEST_FILE=tests/unit_tests/test_skills.py
```

The structural tests check frontmatter and referenced paths, then require exact catalog agreement between the canonical tree, `.agents/skills/README.md`, and the `AGENTS.md` Skills table. A skill addition or rename therefore changes the skill file, the catalog, and the root table as one coherent change.

For runnable documentation samples, keep visible code between language-specific `:snippet-start:` and `:snippet-end:` markers. Put test-only harness code in `:remove-start:` and `:remove-end:` regions. The visible snippet body must execute before any exit or blocking-call guard. Related Python snippets may share a file; split TypeScript or JavaScript files when imports or module-scope bindings would collide because the entire file executes during `make test-code-samples`.

Test the source before extraction:

```bash
make test-code-samples FILES="src/code-samples/langchain/return-a-string.py"
make code-snippets
```

`make code-snippets` extracts the tested source and generates MDX. It does not replace execution of the source sample, and generated snippet trees are not hand-editing surfaces.

## Document tooling changes

Adding or changing a tracked script, GitHub Actions workflow, Make target, PR check, scheduled job, agent, skill, MCP server, or git hook requires the `docs-tooling-notion` follow-up before pull-request handoff. This applies whether or not the change request mentions documentation.

The procedure gives each topic one Notion home. Repository files remain authoritative for skill bodies and other implementation details; Notion records that the tooling exists and how to discover it. Most workflows, scripts, agents, skills, and MCP servers belong on **Docs automation and agents**. Local contributor commands and PR gates belong on **Local setup and quality gates**. Fetch the chosen page before every edit, use narrow `update_content` changes, and add or update the parent's Detailed list row with the repository source path.

## Keep review boundaries clear

`docs-review` is diff-scoped. It reads the whole changed page and relevant siblings, reviews changed lines and existing content made wrong by the change, runs `make lint_prose`, applies manual style checks that Vale does not cover, and reports findings with the applicable rule. It supports PR, branch, and working-tree review modes. The repository currently has no tracked `.agents/skills/docs-review/ci-mode.md` and no `.github` workflow invoking `docs-review` or `verify-against-source`; do not treat an older CI-only contract as current behavior.

`docs-team-voice` handles sentence rhythm and wording. `verify-against-source` settles factual behavior against stronger public evidence. These paths meet at handoff but should not substitute for one another.

```mermaid
sequenceDiagram
  participant Author as Author or reviewer
  participant Diff as Target diff
  participant Vale as Vale and manual checks
  participant Source as Public source
  participant Handoff as Review handoff
  Author->>Diff: Resolve PR, branch, or working tree
  Diff->>Vale: Inspect changed prose in context
  Diff->>Source: Verify behavior and samples separately
  Vale-->>Handoff: Report findings with rules
  Source-->>Handoff: Report evidence and gaps
```

This sequence shows how prose quality and product truth remain separate review paths that meet at handoff.

## See also

- [Adding and Moving Documentation Pages](/openwiki/operations/adding-pages.md)
- [GitHub Actions Integration](/openwiki/integrations/github-actions.md)
- [OpenWiki quickstart](/openwiki/quickstart.md)
- [Testing and Validation Overview](/openwiki/testing/test-overview.md)
