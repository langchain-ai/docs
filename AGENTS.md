> Four files derive from this one, for agents that do not read `AGENTS.md`. When you change a section listed below, update its copies in the same PR:
>
> - **Style guide** (through Product and feature name capitalization) is mirrored verbatim in `.cursor/rules/docs-style.mdc` and `.github/instructions/docs-style.instructions.md`. Both are path-scoped to `src/**/*.mdx`, so they load only when a page is edited.
> - **Critical rules, Repository structure, Quick reference, Frontmatter, and Syntax** are summarized in `.cursorrules` and `.github/copilot-instructions.md`.

# LangChain Documentation Guidelines

Documentation for LangChain products hosted on Mintlify. These guidelines apply to manually authored content under `src/`, not Mintlify `build/` output.

## Critical rules

1. **Always ask for clarification** rather than making assumptions
2. **Never fabricate** examples, JSON snippets, policy details, or use case descriptions: use only content from the user or existing source files
3. **Never use markdown in frontmatter `description`**: breaks SEO
4. **Never edit `build/`**: Mintlify build output (regenerate with `make build` or `make dev`)
5. **Always update `src/docs.json`** when adding new pages
6. **Use Tabler icons only**, not FontAwesome
7. **Test code examples** before including them

## Quick reference

| What | Where/How |
|------|-----------|
| LangSmith docs | `src/langsmith/` |
| Open source docs | `src/oss/` (LangChain, LangGraph, Deep Agents) |
| Python integrations | `src/oss/python/integrations/` |
| JS integrations | `src/oss/javascript/integrations/` |
| Reusable snippets | `src/snippets/` |
| Images | `src/images/` |
| Provider icons | `src/images/providers/` |
| Navigation config | `src/docs.json` |
| Build system | `pipeline/` |
| Icon library | Tabler: <https://tabler.io/icons> |
| Mintlify components | <https://mintlify.com/docs/components> |
| API reference site | [reference.langchain.com](https://reference.langchain.com/python/). Built outside this repo. [Report reference docs issues](https://github.com/langchain-ai/docs/issues/new?template=04-reference-docs.yml) |
| Mintlify MCP server | `npx add-mcp https://www.mintlify.com/docs/mcp` |
| Authoring skills | `.agents/skills/` (run `make skills` for Claude Code) |

## Skills

Task-specific procedures live in `.agents/skills/`, one directory per skill.
Cursor, Codex, GitHub Copilot, Gemini CLI, OpenCode, and Deep Agents read that
path directly. Claude Code reads `.claude/skills/` only, so run `make skills`
once to link the tree, and again in each new git worktree.

| Skill | Use it for |
|-------|-----------|
| `add-docs-page` | Adding, moving, renaming, or deleting a page: directory choice, frontmatter, `src/docs.json` navigation, redirects, verification. |
| `docs-edit` | Editing a page that already has an open PR: checking out that PR's own branch, forked PRs, reading the real diff, checking the edit against related pages. |
| `docs-restructure` | Splitting a page that grew too long, moving sections between pages, retiring a page, or a topic documented in two places: the duplication map, choosing one owner, cutting rather than relocating. |
| `docs-team-voice` | Drafting or revising prose in the house voice: sentence length, cross-link density, stating defaults, the revision pass. |
| `docs-review` | Reviewing changed prose against Vale and the style guide, reporting the rule each finding breaks. `add-docs-page` invokes it before committing. |
| `docs-tooling-notion` | Recording new or changed tooling on the internal Notion pages: which page owns the topic, and how to edit safely. Required whenever a PR adds or changes a script, workflow, or check. |
| `docs-code-samples` | Moving inline MDX code blocks into external, testable sample files. |
| `verify-against-source` | Checking that a code sample, signature, default, or behavior claim is true: which repository owns each product, how to reach the private ones, checking that a PR documents what it claims, and naming what stayed unverified. |
| `submit-integration` | Turning a structured integration issue submission into a listing. Invoked by CI. |
| `update-integrations-prs` | Processing open integration PRs against the featuring policy. |
| `update-example-models` | Rolling a provider example model ID across docs and the snippet generator. |

Invoke a skill when the task matches it. Adding or changing tooling (a script,
a workflow, a Makefile target, a PR check, a scheduled job, or a skill) also
carries a documentation step: invoke `docs-tooling-notion` before handing off
the pull request, whether or not anyone asked for it. This file holds the rules
that apply to every task; a skill holds the procedure that only some tasks need,
so skills link back here rather than restating these rules. See
[`.agents/skills/README.md`](.agents/skills/README.md) for how to add one.

Always follow `docs-team-voice` when writing prose, and run `docs-review` on
your changes before committing.

## Before you change a page

### Do not guess

Make a change only when the target page and the exact content are clear from
the request, the existing docs, or the product source. When a request has more
than one reasonable reading, or needs a product, legal, or launch decision, ask
instead of implementing.

### Read existing content first

Before adding content, read the target page and its siblings in the same
`src/docs.json` group.

- Place new content where it fits the page's existing flow. Do not append it to
  the end by default.
- If the topic already exists elsewhere, extend that section or link to it. Do
  not write a second copy. See `docs-restructure`.
- Match the page's existing conventions for headings, callouts, and pointer
  phrasing.

### Fix the whole docs set, not one page

A change is not done when the requested page is correct. Grep `src/` for the
feature name and for every term, default, limit, or version the change touches.
Then fix each page that now contradicts the change, links to a renamed anchor,
or imports a changed snippet. Include those fixes in the same PR and list them
in the PR description.

### Keep private details out

This repository and its CI logs are public. Do not write private source paths,
code, flag names, or unreleased feature names into docs, commits, or PR text.
See [Private evidence](.agents/skills/verify-against-source/SKILL.md#private-evidence)
in `verify-against-source`.

## Project structure

This project uses Mintlify for documentation. Key files: `src/docs.json` (navigation + site config), MDX files with YAML frontmatter for page metadata. When making multi-file docs changes, always update `src/docs.json` navigation and any redirect mappings. Custom CSS lives in `src/style.css`.

```txt
docs/
├── src/                        # All manually authored content
│   ├── docs.json               # Mintlify config + navigation
│   ├── index.mdx               # Home page
│   ├── style.css               # Custom CSS
│   ├── langsmith/              # LangSmith product docs
│   │   └── fleet/              #   Fleet (nav: "No-code agents" > Fleet tab)
│   ├── oss/                    # Open source docs
│   │   ├── langchain/          #   LangChain framework
│   │   ├── langgraph/          #   LangGraph framework
│   │   ├── deepagents/         #   Deep Agents
│   │   │   └── code/           #     Deep Agents Code (unversioned, no language split)
│   │   ├── openwiki/           #   OpenWiki (unversioned, no language split)
│   │   ├── python/             #   Python-specific (integrations, migrations, releases)
│   │   ├── javascript/         #   TypeScript-specific (integrations, migrations, releases)
│   │   ├── integrations/       #   Shared integration content
│   │   ├── concepts/           #   Conceptual overviews
│   │   ├── contributing/       #   Contribution guides
│   │   └── reference/          #   Reference tab entry pages (link to reference.langchain.com)
│   ├── snippets/               # Reusable MDX snippets
│   │   ├── langsmith/          #   LangSmith snippets
│   │   ├── oss/                #   OSS snippets
│   │   └── code-samples/       #   Embedded code samples
│   ├── images/                 # Documentation images
│   │   ├── brand/              #   Logos, favicons
│   │   └── providers/          #   Provider icons (dark/ and light/ variants)
│   ├── code-samples/           # Testable standalone code samples (see make test-code-samples)
│   └── fonts/                  # TWK Lausanne font files
├── pipeline/                   # Python build system & preprocessors
├── build/                      # Build output, do not edit
├── scripts/                    # Helper utilities and automation scripts
└── tests/                      # Pipeline tests
```

## Navigation map

Navigation is defined in `src/docs.json`. The site has 3 products, each a `menu` of items rather than a flat tab list. When adding pages, find the correct product → menu item → tab → group below, then update the matching section in `docs.json`.

Product and menu names in `docs.json` do not match source directory names. Menu items mix LangSmith and OSS content: the Build menu draws from both `src/oss/` and `src/langsmith/`, and Test, Deploy, and Monitor all draw from `src/langsmith/`. Locate pages by directory, not by product name.

### AGENT RUNTIME

Three menu items: No-code agents, Build, Deploy.

The site home page (`src/index.mdx`) is not a menu item. The logo links to `/`. Deep Agents Code (`src/oss/deepagents/code/`) is also not a menu item; its pages stay at `/oss/deepagents/code/...` and are listed in a hidden Build tab (see below).

#### Build

Two language dropdowns (Python, TypeScript) with the same 10 tabs each. Most content is language-versioned from `src/oss/`; two tabs are exceptions.

| Tab | Source | Groups |
|-----|--------|--------|
| Overview | `src/build-overview.mdx` | Single page |
| Managed Agents | `src/langsmith/managed-agents*.mdx`, `src/langsmith/build-an-agent.mdx` | Get started, No-code (Studio), Agent capabilities (Channels), Build and deploy, Templates |
| Deep Agents | `src/oss/deepagents/` | Get started, Deployment (Going to production), Execution environment, Context management, Delegation, Steering, Frontend (Patterns), Protocols |
| LangChain | `src/oss/langchain/` | Get started, Core components, Middleware, Frontend (Patterns → Generative UI, Integrations), Advanced usage (Multi-agent), Agent development (Test), Production |
| LangGraph | `src/oss/langgraph/` | Get started, Capabilities, Patterns, Build with the Graph API, Deployment, Frontend, Advanced (Build with the Functional API) |
| OpenWiki | `src/oss/openwiki/` | Modes, Integrations, Search and link, Visualize, CLI reference, Customize, Providers, Automate updates, Changelog |
| Integrations | `src/oss/python/integrations/` or `src/oss/javascript/integrations/` | Python: Popular Providers, Integrations by component. TypeScript: Popular Providers (OpenAI, Anthropic, Google, AWS, Microsoft, Vercel AI Gateway), General integrations, RAG integrations |
| Learn | `src/oss/` (various) | Tutorials (Managed Agents, Deep Agents, LangChain, Multi-agent, LangGraph), Conceptual overviews, Additional resources. TypeScript adds LangChain Academy |
| Reference | `src/oss/reference/` | Reference, Releases (Releases, Migration guides), Policies; short entry pages linking to reference.langchain.com |
| Contribute | `src/oss/contributing/` | Contribute (Integrations) |

Two Build tabs are not language-versioned in the usual way:

- **Managed Agents** lives in `src/langsmith/`, not `src/oss/`. Files named `managed-agents*.mdx` emit only language-prefixed routes (`/langsmith/python/...` and `/langsmith/javascript/...`). The unversioned `/langsmith/managed-agents*` URLs redirect to the Python routes via `docs.json`. The Studio entry page (`build-an-agent.mdx`) is unversioned at `/langsmith/build-an-agent` and is listed in both language No-code groups with Export from Studio.
- **OpenWiki** ships one set of pages at `/oss/openwiki/...` with no language split. Conditional fences resolve against the Python branch.

#### Deploy

Seven tabs, all files flat in `src/langsmith/`:

| Tab | Groups |
|-----|--------|
| Get started | Deployment components, Develop & test, Frameworks and platforms (Full-stack web apps), Reference (Agent Server API, Control Plane API, Related) |
| Agent Server | Develop your application (Set up dependencies, Persistence), Capabilities (Assistants, Runs, Double-texting), How to build, Auth & access control (Custom auth tutorial), Server customization (Replace built-in backends, Extend the HTTP server, Headers and logging) |
| Deploy to Cloud | Deployment guide, Reference |
| Deploy to BYOC | Configure |
| Deploy to Self-hosted | Configure, Reference |
| Prompt & Context Hub | Prompts (Create and manage prompts, Connect to models), Context Hub, Tutorials |
| Sandboxes | No groups |

The Get started tab's Reference group holds two OpenAPI-generated sections. See [Reference docs](#reference-docs) below.

#### No-code agents

| Menu item | Source | Groups |
|-----------|--------|--------|
| No-code agents | `src/langsmith/fleet/` (Fleet tab) | Fleet: Get started, Configure, Tools and automation, Advanced, Additional resources |

"No-code agents" holds Fleet only. Studio build docs live under Build → Managed Agents. The Fleet source directory and URLs still use `fleet`. The Studio build page also appears in the Agent Registry group through the `build-an-agent-link.mdx` stub, which points at `/langsmith/build-an-agent` with `url:` frontmatter.

"Deep Agents Code" ships one set of pages at `/oss/deepagents/code/...` with no language split, even though it sits under `src/oss/deepagents/`. Conditional fences resolve against the Python branch. It is not shown in the product menus: its pages are listed in a `"Deep Agents Code"` tab with `"hidden": true` and `"searchable": true` in both Build dropdowns, which keeps them out of the rendered navigation but in site search, the sitemap, and `llms.txt`. Add new Deep Agents Code pages to that tab in both dropdowns.

### AGENT IMPROVEMENT

Three menu items: Test, Monitor, Engine.

#### Test

Six tabs, all files flat in `src/langsmith/`:

| Tab | Groups |
|-----|--------|
| Get started | No groups |
| Datasets & Experiments | Datasets (Create a dataset), Run an evaluation, Evaluation techniques (Define evaluation target, Scoring methods, Experiment configuration, Multimodal evaluations), Analyze experiment results, Tutorials, Common data types |
| Evaluators | Evaluator types (UI, SDK), Frameworks & integrations, Improve evaluators |
| Annotation Queues | Feedback |
| Test from Playground | No groups |
| Test from Studio | No groups |

#### Monitor

Five tabs, all files flat in `src/langsmith/`:

| Tab | Groups |
|-----|--------|
| Overview | Single page |
| Trace | Tracing setup (Integrations → LLM providers, Agent frameworks, Voice AI frameworks, Developer tools, Productivity; Manual instrumentation), Configuration & troubleshooting (Project & environment settings, Advanced tracing techniques, Data & privacy, Troubleshooting guides) |
| Debug | Viewing & managing traces, Agent and CLI access, Bulk export trace data, Trajectory view, Data type reference |
| Observe | Monitoring & alerting, Online evaluators, Automations |
| Reference | SmithDB API migration, LangSmith REST API |

The Reference tab's LangSmith REST API group is OpenAPI-generated. See [Reference docs](#reference-docs) below.

#### Engine

Flat group list from `src/langsmith/engine*.mdx`. No tab groups.

### AGENT GOVERNANCE

Three menu items: LangSmith setup, LLM Gateway, Tool Gateway.

#### LangSmith setup

Six tabs, all files flat in `src/langsmith/`:

| Tab | Groups |
|-----|--------|
| Overview | Hosting, Agent Registry, Policies, Additional resources |
| Account | Billing & usage |
| Cloud | Network, Reference |
| BYOC | No groups |
| Self-hosted | Get started by cloud provider, Deploy with Terraform (AWS, GCP, Azure), Install an instance (Additional features → Enable Sandboxes), Configure an instance, Connect external services, Platform auth & access control, SmithDB, Manage an instance, Monitor an instance, Scripts, Reference |
| Govern | Organization (Workspace setup), Users & access control, Auditing, Data & compliance |

#### LLM Gateway

Flat group list from `src/langsmith/llm-gateway*.mdx`: Core capabilities, Administration and governance, Advanced.

#### Tool Gateway

Flat group list from `src/langsmith/tool-gateway*.mdx`: Get started, Set up tools, Use tools, Govern and observe, Reference (Tool Gateway API).

### Source directory summary

Because nav names and directories diverge, use this to go from a file to its place in the nav:

| Source | Appears under |
|--------|---------------|
| `src/index.mdx` | Site home (`/`; not in product menus) |
| `src/oss/deepagents/` (except `code/`) | Build → Deep Agents |
| `src/oss/deepagents/code/` | Build → hidden Deep Agents Code tab (`/oss/deepagents/code/...`; not shown in product menus) |
| `src/oss/langchain/` | Build → LangChain |
| `src/oss/langgraph/` | Build → LangGraph |
| `src/oss/openwiki/` | Build → OpenWiki |
| `src/oss/{python,javascript}/integrations/` | Build → Integrations |
| `src/oss/reference/` | Build → Reference |
| `src/oss/contributing/` | Build → Contribute |
| `src/langsmith/managed-agents*.mdx` | Build → Managed Agents |
| `src/langsmith/tool-gateway*.mdx` | Agent Governance → Tool Gateway |
| `src/langsmith/fleet/` | Agent Runtime → No-code agents → Fleet |
| `src/langsmith/build-an-agent.mdx` | Build → Managed Agents (No-code) |
| `src/langsmith/agent-registry.mdx`, `agent-environments.mdx`, `navigate-agents.mdx`, `create-an-agent.mdx`, `build-an-agent-link.mdx` (stub for `build-an-agent.mdx`), `deploy-to-agent-environment.mdx` | Agent Governance → LangSmith setup → Overview → Agent Registry |
| `src/langsmith/*.mdx` (everything else) | Test, Deploy, Monitor, or LangSmith setup, depending on subject |

### Reference docs

Four OpenAPI-generated sections. Mintlify generates the endpoint pages at deploy time, so they do not exist in the local `build/` output. `make broken-links-with-anchors` filters them as false positives.

| Section | Nav location | Spec source | Generated under |
|---------|--------------|-------------|-----------------|
| Agent Server API | Deploy → Get started → Reference | `src/langsmith/agent-server-openapi.json` (committed) | `/langsmith/agent-server-api/` |
| Control Plane API | Deploy → Get started → Reference | `https://api.host.langchain.com/openapi.json` (fetched at deploy time, no local file) | `/api-reference/` |
| LangSmith REST API | Monitor → Reference | `src/langsmith/langsmith-platform-openapi.json` (committed) | `/langsmith/smith-api/` |
| Tool Gateway API | Agent Governance → Tool Gateway → Reference | `src/langsmith/tool-gateway-openapi.json` (committed) | `/langsmith/tool-gateway-api/` |

`src/langsmith/langsmith-platform-openapi.json` is refreshed daily by `.github/workflows/refresh-langsmith-openapi.yml`, which runs `scripts/process_langsmith_openapi.py` and opens or appends to a standing `chore/refresh-langsmith-openapi` PR. Do not edit it by hand.

`src/langsmith/agent-server-openapi.json` is updated by PRs that the `langgraph-api-sync-openapi.yml` workflow in the private `langchainplus` monorepo opens, titled `Update Agent ServerOpenAPI spec for API version X.Y.Z`. The workflow copies `langgraph-api/api/openapi.json` from that repository. The standalone `langgraph-api` repository is archived. Do not edit the spec by hand. To change it, change the source in `langchainplus`.

`src/langsmith/tool-gateway-openapi.json` is updated by PRs that the `tool-gateway-sync-openapi.yml` workflow in `langchainplus` opens from the `update-tool-gateway-openapi` branch, titled `chore: refresh the Tool Gateway OpenAPI spec`. The workflow runs on weekdays and converts the Swagger contract from the latest production release. The `servers` list is the exception: the workflow keeps the values already in this repository. Do not edit the rest of the spec by hand.

`make check-openapi` validates the Agent Server and Tool Gateway specs.

## Local development

See [Contributing to documentation](/oss/contributing/documentation) for setup instructions.

### Command-line tools

Two distinct binaries drive local work. Do not assume `mint` is the only command just because the `Makefile` targets shell out to it: `docs` is a first-class, preferred entry point installed separately via Python:

- **`docs`**: The primary CLI, a Python console script (`docs = "pipeline.cli:main"` in `pyproject.toml`) installed into the virtualenv by `uv sync` (the first step of `make install`). Provides `docs dev`, `docs build`, `docs migrate`, and `docs mv`. The `make` targets wrap this CLI. If `docs` is not found after `make install`, relaunch your shell (or activate the venv) so `.venv/bin/docs` lands on `PATH`.
- **`mint`**: Mintlify's CLI, a separate global npm binary (`npm install -g mint@latest`). The build targets shell out to it for `mint dev`, `mint broken-links`, and `mint export`.

## Frontmatter

Every MDX file requires:

```yaml
---
title: Clear, concise page title
description: SEO summary, no markdown allowed (no links, backticks, formatting)
---
```

**Integration page descriptions:** `"Integrate with the ClassName type using LangChain Python."`

- Example: `"Integrate with the ChatOpenAI chat model using LangChain Python."`

## Syntax

### Language-specific content

Use `:::python` or `:::js` fences for language-specific content. Every shared page under `src/oss/` builds a Python and a JavaScript version, and the fences decide what each version keeps.

A shared page listed in only one language's navigation in `src/docs.json` builds only that language. To make a page Python-only, list it only in the Python nav, and add a `docs.json` redirect for the JavaScript URL if that URL was ever published. Pages listed in both navs, or in neither, build both versions.

```txt
:::python
Python-only content here
:::
```

Close each fence before opening the next. `make build` fails on a nested, stray, or unclosed fence.

### Code highlighting

```python
highlighted = True  # [!code highlight]
added = True        # [!code ++]
removed = True      # [!code --]
```

### API reference links

Use `@[ClassName]` to auto-link to API docs. Defined in `pipeline/preprocessors/link_map.py`.

**Use for:** First mention of SDK classes/methods (`@[ChatOpenAI]`, `@[StateGraph]`, `@[create_agent]`)

**Don't use for:** Repeated mentions, general concepts, or when a descriptive link is clearer

## Assets

**Images:** Store in `src/images/`. Use descriptive filenames and alt text.

**SVG text:** Keep labels as native `<text>` when sharpness at reading size matters. Mintlify CLI 4.2.671 strips `<text>` and `<use>` from plain MDX; use a named-export JSX snippet for native SVG rendering, as in `src/snippets/sandbox-diagram.jsx`. Reference only trusted local assets, and compare the result at the actual docs column width rather than only in an enlarged viewer.

**Icons:** Use Tabler names only (`icon="home"`, `icon="brand-github"`). For missing icons, use SVG path: `icon="/images/providers/name.svg"`

Common Tabler names: `home` (not house), `tool` (not wrench), `player-play` (not play), `bulb` (not lightbulb), `alert-triangle` (not exclamation-triangle)

## Components

| Component | Use for |
|-----------|---------|
| `<Tabs>` / `<Tab>` | Python/JS examples |
| `<Steps>` / `<Step>` | Numbered instructions |
| `<Accordion>` | Collapsible content |
| `<CodeGroup>` | Tabbed code blocks |
| `<Card>` / `<CardGroup>` | Navigation/overview links only (not for highlighting points) |
| `<Note>`, `<Tip>`, `<Warning>`, `<Info>` | Callouts |
| `<Prompt>` | Copyable AI-assistant prompt. **Required at the top of every migration guide** |

Use only Mintlify built-ins or components imported on the page. Mintlify silently renders any other tag as nothing. Confirm an unfamiliar tag on [Mintlify components](https://mintlify.com/docs/components) or through the `docs-mintlify` MCP server; `<Important>`, `<Anchor>`, and `:::note` are not Mintlify syntax. CI runs `make check-mdx` to catch both.

### Migration guide convention

Every migration guide (any page under `src/oss/python/migrate/` or `src/oss/javascript/migrate/`) **must** include a `<Prompt>` component as the very first element after the frontmatter and any import statements. The prompt should be a complete, paste-ready instruction that an AI coding assistant can use to perform the migration automatically.

Minimal template:

```mdx
<Prompt
    description="Short one-line description of the migration."
    icon="arrow-right"
    actions={["copy"]}
>
Migrate this codebase from `old-package` to `new-package` (requires `new-package>=x.y.z`).

Key changes:

1. ...
2. ...

Search the codebase for all usages of `OldClass`, `old_function`, and imports from `old_module`, and apply the necessary changes. Flag anything that cannot be migrated automatically.
</Prompt>
```

The prompt must cover every API rename, import path change, behavioral difference, and removed feature that the page documents. End with an explicit instruction to search and flag.

### Version-added admonitions

When documenting new features, APIs, or behavior that requires a minimum package or CLI version, add a version-added admonition near the first mention of the feature. Use a `<Note>` callout with a concise requirement, for example: `Feature name requires \`package>=x.y.z\`.` For a CLI, runtime, or chart version, use the prose form instead ("Feature name requires Codex CLI v0.153.4 or later."). See [Version requirements](#version-requirements).

For language-specific requirements, wrap the note in the relevant `:::python` or `:::js` fence. Include separate notes when Python and TypeScript packages have different minimum versions.

## Mermaid diagram styling

Use these `classDef` colors (from LangChain brand palette) for all mermaid diagrams. See `.github/brand-guidelines.md` for the full brand color reference.

| Role | classDef value |
|------|---------------|
| **process** (blue) | `fill:#E5F4FF,stroke:#006DDD,stroke-width:2px,color:#030710` |
| **trigger** (green) | `fill:#F6FFDB,stroke:#6E8900,stroke-width:2px,color:#2E3900` |
| **decision** (purple) | `fill:#FDF3FF,stroke:#7E65AE,stroke-width:2px,color:#504B5F` |
| **output** (plum) | `fill:#EBD0F0,stroke:#885270,stroke-width:2px,color:#441E33` |
| **alert** (peach) | `fill:#F8E8E6,stroke:#B27D75,stroke-width:2px,color:#634643` |
| **neutral** (muted blue) | `fill:#F2FAFF,stroke:#40668D,stroke-width:2px,color:#2F4B68` |

When using `%%{init}%%` theme variables, use: `lineColor:'#40668D'`, `primaryColor:'#E5F4FF'`, `primaryTextColor:'#030710'`, `primaryBorderColor:'#006DDD'`.

Do not use Tailwind default colors, Material Design colors, or other off-brand palettes in mermaid diagrams.

## Style guide

Follow [Google Developer Documentation Style Guide](https://developers.google.com/style).

**Do:**

- Match existing conventions in the file you are editing: do not restructure, combine, or split pages unless explicitly asked
- Reference existing pages for style patterns when creating new content
- Be concise: cut filler words and wordy phrases ("to" not "in order to", "because" not "due to the fact that", "can" not "has the ability to")
- Second-person imperative present tense ("Run the following code…")
- Active voice ("The function returns a list" not "A list is returned by the function")
- State what is available now. When a feature is unavailable in some context, such as a deployment type, a language SDK, or a plan, say so as a plain fact, without planned releases, dates, or roadmap commitments. Deprecation and removal notices are exempt and can name the version or date of the change.
- Sentence-case headings starting with active verb, not gerund ("Add a tool" not "Adding a tool")
- American English spelling
- Oxford commas in lists ("traces, datasets, and experiments")
- Descriptive link text ("[View the tracing docs](/langsmith/tracing)" not "click [this link](/langsmith/tracing)")
- Add cross-links where applicable
- Use `@[ClassName]` link map for API references
- Use `:::python`/`:::js` fencing on OSS docs
- Language tags on all code blocks (use actual language, not `output`)
- Sort imports in all code snippets (stdlib, third-party, local)
- Use `.content_blocks` instead of `.content` when accessing message content in LangChain code snippets
- Test code examples and links before publishing

**Don't:**

- Skip frontmatter
- Use absolute URLs for internal links
- Use markdown in description fields
- Use `/python/` or `/javascript/` in links (resolved by build pipeline)
- Use model aliases: use full identifiers (e.g., `claude-sonnet-4-6`)
- Use `>=` in prose for version minimums: write "v0.153.4 or later"; reserve `>=` for package specifiers in code (`langsmith>=0.3.13`)
- Use "→" to separate UI navigation steps: write "Go to **Settings** > **API Keys**"
- State LangChain prices in dollars or other currencies, such as the price of an LSU, a plan, or a seat: link to the pricing page (`https://www.langchain.com/pricing`) instead, because prices change outside the docs release cycle. Usage rates stated in LSU are fine. Cloud-provider cost estimates for infrastructure you run, such as the BYOC data plane cost pages, are not LangChain pricing
- Use FontAwesome icon names
- Use nested double quotes in component attributes: use `default="['a', 'b']"` not `default='["a", "b"]'`
- Use contractions ("do not" not "don't", "cannot" not "can't", "it is" not "it's")
- Use first person ("we", "I", "our", "let's"): write in second person or use the product name as subject
- Use future tense ("The function returns X" not "The function will return X")
- Use weasel words or filler (avoid "simply", "easily", "just", "very", "basically", "obviously")
- Use H5 or H6 headings
- Start headings with articles ("Add a tool" not "The tool setup guide")
- Use em dashes: prefer commas, colons, or separate sentences instead. Only use an em dash when no alternative reads naturally
- Add spaces around em dashes: write `word—word` not `word — word` (`make lint_prose` enforces this)
- Use excessive bold/italics in body text
- Start bulleted list items with a lowercase letter: always capitalize the first word
- Include "key features" lists
- Use horizontal lines (`---`) to separate sections: use headings instead
- Apply bold to UI element names unless existing docs already do so
- Misspell product names: use "prebuilt" (not "pre-built"), "Deep Agents" (not "DeepAgents"), "PyPI" (not "PyPi"), "URL" (not "url")
- Skip `make lint_prose`: always run it on changed files before committing and fix all violations

### Structure conventions

Match these patterns, drawn from established pages, when authoring new content:

- **Open with definition, then benefit, then task**: start a section (and the page) with a one-sentence statement of what the feature is or does, follow with a sentence on what it enables for the reader, then give the procedure or detail. When a page has a sibling variant (for example, a paid or self-hosted version), link it in the opening lines.
- **Introduce procedures with a colon lead-in**: precede steps with a phrase such as "To add a channel:", then a numbered list (or the `<Steps>` component) of imperative steps. State a step's result as a follow-on line when it matters ("The Add User modal displays."). Flag optional steps inline with "(Optional)". For long, multi-stage tasks, use `### Step N. <verb>` headings.
- **Use bold-led definition lists for options**: for parameters, permissions, secrets, or enumerated types, write `- **Term**: Explanation.` and end each explanation with a period.
- **Link on first mention, and point forward at section ends**: link a feature, class, or term on first mention only, not on repeats. Two pointer forms are established, and neither is canonical, so do not mass-convert one into the other. Use the long form ("For more information, see [Page](/path)") at section ends and for standalone pointers. Use the short form ("See [Page](/path)") where the pointer trails an already-complete thought, such as an FAQ answer or a table cell, and especially in a run where nearly every item ends in a pointer. Close substantial pages with a `## See also` list of related links.
- **State requirements and constraints up front**: put permission, plan tier, or preview requirements before the steps they govern ("Adding MCP servers requires admin permissions."). Write hard constraints as plain facts ("Once an agent identity is set, it cannot be changed.").

### Model references

Always use the latest generally available (GA) models when referencing LLMs in docstrings and illustrative code snippets. Avoid preview or beta identifiers unless the model has no GA equivalent. Outdated model names signal stale code and confuse users.

Before writing or updating model references, verify current model IDs against the provider's official docs. Do not rely on memorized or cached model names. They go stale quickly.

### Version requirements

Write version minimums as "<version> or later" in prose. Reserve `>=` for package specifiers, where it is literal install syntax and belongs in backticks.

- Tools, CLIs, runtimes, servers, and Helm charts: "Codex CLI v0.153.4 or later", "Node.js 22.x or later", "Helm chart version 0.12.33 or later".
- Package specifiers: `langsmith>=0.3.13`, `langchain>=1.0.0`. Readers paste these into an install command, so keep the operator.

Keep a `v` prefix when the page or the upstream project already uses one. Do not add one to a package specifier. When another requirement follows the version, set it off with a comma so it does not read as part of the constraint ("v0.153.4 or later, with plugin hooks enabled").

This rule covers version numbers only. Leave `>=` as is in numeric parameter constraints ("Must be >= 0") and in comparison-operator reference tables.

### Navigation paths

Separate UI navigation steps with a greater-than sign surrounded by spaces, not an arrow: "Go to **Settings** > **API Keys**". Bold the UI labels, either individually (`**Settings** > **API Keys**`) or as a single span (`**Settings > API Keys**`), and match whichever form the page already uses. Vale enforces this as `LangChain.NavPathArrows`.

The arrow character stays where it does not mark navigation: mermaid diagrams, data flow (`browser or client → data plane`), API renames in migration guides (`create_react_agent` → `create_agent`), state progressions, and UI labels that literally contain an arrow ("Manage app access →").

### Release stage names

LangSmith ships features through three release stages: alpha, beta, and generally available (GA). See [Release stages](/langsmith/release-stages) for what each stage means.

These are common nouns, not proper nouns. Write them lowercase in prose, including parenthetical and inline status markers:

- Lowercase mid-sentence and in markers: "available in beta", "is in beta", "(beta)", "the feature is in alpha".
- Capitalize only where normal sentence case requires it: the first word of a sentence or heading ("Beta is optional.", "## Beta").
- Keep the literal product UI label capitalized when quoting it as a tag: the `Beta` tag, frontmatter `tag: "Beta"`. The same applies to a stage name standing alone as a table cell's only label.
- Spell out "generally available" on first use, then use "GA". GA is always uppercase.
- Do not change code identifiers, package version identifiers (`1.0.0b1`), or literal CLI output that contains "Beta".

### Product and feature name capitalization

Capitalize a word when it refers to a **product or brand name**, or to a **named feature** of a product. Use lowercase when it refers to a **common noun**: a thing you build, an instance, or a type.

**Capitalize** product and brand names:

- LangChain, LangGraph, LangSmith, Deep Agents, Managed Agents, Fleet, Engine

The product is **Engine**. Use "ask" as a verb, not as part of the name. Write "You can ask Engine to analyze a trace" or "Engine analyzes traces", not "Ask Engine analyzes traces". In the guide title, sidebar entry, and button label **Ask Engine**, "Ask" is a verb.

**Capitalize** named features of a product:

- Agent Registry (a named feature of LangSmith)
- LLM Gateway and Tool Gateway (named features of LangSmith; Vale enforces Tool Gateway)

**Lowercase** common nouns (things you create, instances, or types):

- "Create a dashboard" (dashboard = a thing you build, not a product name)
- "a deep agent created using Deep Agents" (the first "deep agent" is a common noun; "Deep Agents" is the product name)
- "Run an experiment", "View your traces", "Manage your projects"
- "Build agents across the agent development lifecycle" (the lifecycle is a process, not a product; marketing materials capitalize it, docs do not)
- "LangChain provides the open agent engineering platform" (the phrase describes what LangChain provides; it is not a product name)

When in doubt, ask: is this word the proper name of a product or a named feature, or is it describing a thing the user creates or works with? If the latter, use lowercase.

Spell out "agent development lifecycle" in prose. Do not use the "ADLC" acronym, which appears in marketing materials but not in the documentation.

Reserve "the platform" for LangSmith. LangChain is the open agent engineering ecosystem, not a platform. Marketing's short blurb ("an open agent engineering platform") compresses the whole company into a single noun to fit the character limits of a search result. Docs have the room to be precise, so do not carry that phrasing onto pages.

## Adding pages

1. Create MDX file with required frontmatter in the correct directory (see navigation map above)
2. Update `src/docs.json` to add the page to the correct product → tab → group
3. For new groups, include an index page: `"pages": ["group/index", "group/page"]`

### Common workflows

**Add a new LangSmith doc:**

1. Create `src/langsmith/<name>.mdx` with frontmatter
2. Decide which product the page belongs to, then find the matching menu item in `src/docs.json`: `navigation.products[0]` is AGENT RUNTIME (No-code agents, Build, Deploy); `products[1]` is AGENT IMPROVEMENT (Test, Monitor, Engine); `products[2]` is AGENT GOVERNANCE (LangSmith setup, LLM Gateway, Tool Gateway)
3. Add the page path (e.g., `"langsmith/<name>"`) to the correct group's `pages` array

**Add a new integration page (Python):**

1. Create `src/oss/python/integrations/<component>/<provider>.mdx`
2. Add the page to the component's index page (`src/oss/python/integrations/<component>/index.mdx`); only edit `src/docs.json` when creating a brand-new component group
3. Use description format: `"Integrate with the ClassName type using LangChain Python."`
4. If the provider has an overview page at `src/oss/python/integrations/providers/<provider>.mdx`, add or update a section there linking to the new page (`/oss/integrations/<component>/<provider>`)

**Add a new integration page (TypeScript):**

1. Create `src/oss/javascript/integrations/<component>/<provider>.mdx`
2. Add the page to the component's index page (`src/oss/javascript/integrations/<component>/index.mdx`); only edit `src/docs.json` when creating a brand-new component group
3. If the provider has an overview page at `src/oss/javascript/integrations/providers/<provider>.mdx`, add or update a section there linking to the new page (`/oss/integrations/<component>/<provider>`)

**Add a reusable snippet:**

1. Create `src/snippets/<product>/<name>.mdx`
2. Import it below the frontmatter of the consuming page: `import PascalCaseName from '/snippets/<product>/<name>.mdx';`
3. Render it where the content belongs: `<PascalCaseName />`

Use the import form, not Mintlify's `<Snippet file="..." />`. The build pipeline rewrites snippet imports to language-specific copies under `/snippets/{python,javascript}/` (`_rewrite_snippet_imports_for_language` in `pipeline/core/builder.py`), and that rewrite only matches `from '/snippets/...'` imports. Every snippet reference in `src/` uses the import form.

## Debugging

When investigating a bug or unexpected behavior, always start by reading the relevant code and logs before forming a hypothesis. Do not assume something is working or ask the user to confirm. Verify it yourself first.

### CI broken-links failures

`make broken-links-with-anchors` runs `mint broken-links --check-anchors --check-redirects`, the same check CI runs, then filters known false positives (OpenAPI-generated pages: `/langsmith/agent-server-api/`, `/langsmith/smith-api/`, `/langsmith/tool-gateway-api/`, `/api-reference/`; relative-link false positives such as `../langchain/agents`). Output format:

```txt
found N broken links in M files

some-file.mdx                    ← file header (always printed)
 ⎿  /path/to/broken-target       ← indented = actual broken link

another-file.mdx                 ← no indented lines = all its links were filtered out (false positive)
```

**Shortcut:** Skip straight to `⎿` lines: those are the only real failures. File headers without `⎿` lines beneath them are OpenAPI pages that exist at deploy time but not locally.

**Common cause:** Page renamed/deleted but link and/or `src/docs.json` nav entry still references old name. Fix both the link in the MDX file AND the corresponding entry in `docs.json`.

To run locally: `make broken-links-with-anchors`. Do not use plain `make broken-links`: it skips anchors, so it can pass locally on a link CI rejects.

## Helper scripts

### Refresh Deep Agents eval matrix

The model-by-eval-category table on `/oss/python/deepagents/models` is generated by `scripts/refresh_deepagents_category_matrix.py`. The script pulls `category_scores` from the latest successful [Evals - GHA](https://github.com/langchain-ai/deepagents/actions/workflows/evals.yml) runs in `langchain-ai/deepagents` and writes the table to `src/snippets/deepagents-eval-category-matrix.mdx` (imported by `src/oss/deepagents/models.mdx`). Run it whenever new eval results land and the published table is out of date.

Setup and run:

```bash
export GITHUB_TOKEN="$(gh auth token)"  # needs Actions: Read on langchain-ai/deepagents; SSO-authorize for langchain-ai
uv run python scripts/refresh_deepagents_category_matrix.py --write
```

Notes:

- For the latest `(model, category)` value per cell, the script walks runs newest-first and keeps the first hit. Models with fewer than four of the six fixed categories filled are dropped (`MIN_FILLED_CATEGORIES`).
- Only models explicitly listed in `INCLUDED_MODELS` (in the script) appear in the table. To surface a new model, add its `provider:model` key there.
- The fixed columns are defined by `FIXED_CATEGORY_COLUMNS` in the script (`unit_test` is intentionally excluded).
- Without `--write`, the script prints the table to stdout for inspection.
- After regenerating, commit only `src/snippets/deepagents-eval-category-matrix.mdx`. Do not edit that snippet by hand.

### Refresh the MDA OAuth catalog

The OAuth service table on `/langsmith/managed-agents-connections` is generated by
`scripts/refresh_mda_oauth_catalog.py`. The catalog is compiled into the `mda` binary, so the
script reads it from the installed CLI and writes
`src/snippets/langsmith/mda-oauth-catalog.mdx` (imported by
`src/langsmith/managed-agents-connections.mdx`).

```bash
uv tool upgrade --pre managed-deepagents   # output reflects the locally installed version
uv run python scripts/refresh_mda_oauth_catalog.py --write
```

Notes:

- `mda connections catalog --json` reads a compiled-in catalog, so no LangSmith API key or
  workspace ID is needed.
- Without `--write`, the script prints the table to stdout for inspection.
- After regenerating, commit only `src/snippets/langsmith/mda-oauth-catalog.mdx`. Do not edit
  that snippet by hand.

### Update the egress IP inventory

The LangSmith and LangSmith Agent Server egress IP tables on `/langsmith/cloud-ip-allowlist` and
`/langsmith/cloud-platform-features` are generated from
`src/langsmith/egress-ip-addresses.json` by `scripts/generate_egress_ip_tables.py`. The JSON is
also published as-is at `/langsmith/egress-ip-addresses.json` for customers to poll.

Each address has a service (`langsmith` or `langsmith-deployment`), cloud (`gcp` or `aws`),
customer region (`us`, `eu`, or `apac`), and IPv4 `/32` CIDR. Customers must allowlist every
matching CIDR, including allocated reserves. Publish new reserves before using them. Attaching
an already-published address does not require an inventory update. Remove an address only
after it stops carrying traffic and has been released.

```bash
uv run python scripts/generate_egress_ip_tables.py           # rewrite the version and both tables
uv run python scripts/generate_egress_ip_tables.py --check   # fail if anything is stale
```

Notes:

- Commit the JSON and both generated pages together. Do not edit the generated tables or the
  `version` field by hand.
- `make test` runs the same `--check` on the committed files, so CI fails on drift.
- After deployment, verify the changes at
  [the public JSON](https://docs.langchain.com/langsmith/egress-ip-addresses.json).

### Check integration repo links

`scripts/check_integration_repos.py` scans every third-party `repo:` in `packages.yml`
against GitHub. When a repo is 404, it looks for a live alternate on PyPI, npm, and
existing `docs_url` values in `scripts/data/integration_external_docs.yaml`:

- **Rename**: different live third-party GitHub `owner/repo` found → update
  `packages.yml` (and listing hrefs that used the old URL). Never auto-retarget
  into `langchain-ai/*`.
- **Docs URL redirect**: an external `docs_url` that permanently redirects (HTTP
  301 or 308) → update that `docs_url` and matching listing hrefs (for example
  `hashlock.markets/docs` → `docs.hashlock.markets`). Temporary redirects
  (302/307) are left alone.
- **Delist**: no live GitHub, GitLab, or partner-docs home → remove the package
  from `packages.yml`, matching external YAML rows, downloads-table rows, and the
  `all_providers` card when no other package shares the provider key
  (`name_short`).
- **Attention only**: a live GitLab project or partner docs/homepage remains (for
  example Writer's `dev.writer.com` when GitHub is gone), or the only alternate
  is first-party → do not change listings; report in the evidence table.
- **Skipped**: first-party `langchain-ai/*` packages.

```bash
export GITHUB_TOKEN="$(gh auth token)"
uv run python scripts/check_integration_repos.py
uv run python scripts/check_integration_repos.py --write --evidence /tmp/evidence.md
```

The weekly workflow `.github/workflows/check-integration-repos.yml` runs this with
`--write` and opens or updates a standing **draft** PR on `chore/dead-integration-repos`.

### Clean up orphaned files

`scripts/check_orphaned_files.py` finds files under `src/` that nothing uses:
images, videos, diagram sources, snippets, and code samples. Pages are out of
scope, because removing a page needs a redirect and a judgment call. A file is
deleted only when two independent checks agree that nothing uses it:

- **Reference walk**: Starting from `src/docs.json` and the files Mintlify loads
  by convention, the script follows page links, snippet imports, asset paths,
  and code-sample snippet names. A `src/` path that a file outside `src/` names
  also counts as used. A quoted file name in a code sample, such as
  `"audio.wav"`, counts as a use of the file with that name below the sample's
  directory, because samples often build fixture paths at runtime.
- **Mention search**: The script searches every other file in the repository
  for the candidate's repository path, site path, and published URL as plain
  text. For a code sample, it also searches for the sample's snippet code, so a
  hand-written snippet that copies the code keeps the sample. A kept sample
  keeps the snippets it generates. Any match keeps the file and lists it under
  "Kept because another file mentions it".

```bash
make check-orphans   # report only
make clean-orphans   # delete what both checks agree on, then report what remains
```

Notes:

- `make clean-orphans` never deletes a file with uncommitted changes, an
  untracked file, or a file that either one uses. It also removes the
  `src/code-samples/trace-links.json` entries for deleted code samples.
- `make broken-links-with-anchors` does not catch every wrong deletion: it
  misses video sources, snippet imports, and files that only a `.jsx` component
  uses. The mention search covers those cases, so keep it.
- To keep a file that nothing in the repository references, such as one an
  outside site loads by URL, add a glob and a reason to
  `scripts/data/orphan_exceptions.txt`.
- "Unused code-sample snippets" lists snippet blocks no page imports in a
  code sample that is otherwise in use. Remove the block's `:snippet-start:` and
  `:snippet-end:` lines, run `make code-snippets`, then delete the stale MDX
  file.

The workflow `.github/workflows/check-orphaned-files.yml` runs `make clean-orphans`
on manual dispatch and posts the report to the job summary. With `dry_run` off on
`main`, it rebuilds `chore/orphaned-files-cleanup` from `main` and opens or
updates a PR for review.

## Pre-commit linting

Always run `make lint_prose` (Vale) before handing off or committing doc changes. CI blocks on it. Common offenders: em-dashes with surrounding spaces (` — ` → `—`, enforced by `LangChain.DashesSpaces`), terminology, style.

Scope to changed files for speed: `make lint_prose FILES="src/path/to/file.mdx"` (or pass space-separated paths). Run with no `FILES` arg to lint all of `src/`.

The Vale version is pinned once, in `.mise.toml`. The `Makefile`, `scripts/install-vale.sh`, and the `lint-prose` workflow all read it from there, so local runs use the same engine as CI. Bump it only in `.mise.toml`. Do not hardcode a version in any of the three call sites.

Also run the checks that match your change. CI runs the same ones.

- `make broken-links-with-anchors`: when links, pages, anchors, or nav entries change.
- `make test-code-samples`: when files under `src/code-samples/` change.
- `make check-openapi`: when an OpenAPI spec changes.
- `make check-cross-refs`: when `@[ClassName]` API links or `pipeline/preprocessors/link_map.py` change.
- `uv run python scripts/check_removed_pages_redirects.py`: when a page moves or is deleted.
- `make build`: confirms the pipeline still builds.

After pushing, check the PR's CI and fix failures your change caused. If a failure also happens on `main`, note it in the PR description and do not block on it.

## Changelog / Release notes

When extracting data from PRs or changelogs, use the "Release Note:" section in PR bodies, not PR titles. Always verify the data source format before processing.

Do not add or rewrite changelog entries unless the request asks for one. Changelogs are written by automation or by the team that ships the release, so an entry added alongside a feature page duplicates or contradicts theirs. A docs PR for a new feature does not need a changelog entry. Fixing a link or anchor inside a changelog after a page rename is fine.

## Pull requests

- Branch from the latest `main`
- To change an open PR, push to its branch instead of opening a second PR. See `docs-edit`.
- Reference the Linear issue with `Closes DOC-N` or `Refs DOC-N` when one exists
- Explain the "why" of changes
- Highlight areas needing careful review, including pages fixed outside the original scope
- Disclose AI agent involvement as one plain sentence in the description, for example "Prepared with Claude Code."
- Do not add a `🤖 Generated with [Claude Code]` badge or similar to PR descriptions or commit messages, and do not add a `Co-Authored-By` trailer for an AI agent to commits. This aligns with the `langster-safety` skill. The `check-pr-ai-attribution` workflow fails a PR whose description contains either one, and a ruleset on `main` blocks the Claude trailer.
