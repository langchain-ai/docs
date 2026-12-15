from managed_deepagents import define_deep_agent
from tools.changelog import check_changelog_has_version
from tools.docs_checkout import ensure_docs_checkout
from tools.docs_edit import check_docs_coverage
from tools.github_prs import create_draft_docs_pr, get_docs_file
from tools.linear_issues import create_linear_issue, note_ship_failure_on_linear_issue
from tools.releases import (
    get_eligible_release,
    get_release_diff,
    get_release_notes,
    list_watched_products,
)
from tools.source import get_product_source_file

# Research stays on Sonnet; shipping (main agent) uses Opus for judgment-heavy edits.
_RESEARCH_MODEL = "langsmith:anthropic/claude-sonnet-4-6"
_SHIP_MODEL = "langsmith:anthropic/claude-opus-4-6"

_READ_TOOLS = [
    list_watched_products,
    get_eligible_release,
    get_release_notes,
    get_release_diff,
    get_product_source_file,
    get_docs_file,
    check_docs_coverage,
    check_changelog_has_version,
]

_WRITE_TOOLS = [
    ensure_docs_checkout,
    create_linear_issue,
    create_draft_docs_pr,
    note_ship_failure_on_linear_issue,
]

_RESEARCH_SYSTEM_PROMPT = """\
You are the release-research subagent for docs-release-watch.

You investigate whether documentation updates are needed for one product release.
You are read-only: you have no Linear or GitHub PR tools.

Call `list_watched_products` (or use the product registry fields on
`get_eligible_release`) and check `update_kind`.

When `update_kind` is `docs` (feature docs):
Follow `/skills/release-research/SKILL.md`. Also load the matching product skill
(`/skills/openwiki/`, `/skills/deepagents/`, `/skills/deepagentsjs/`, or
`/skills/deepagents-code/`) for sources of truth and "what usually needs docs"
judgment only. Ignore any shipping steps in those product skills.
Primary evidence is `get_release_diff`, confirmed with `get_product_source_file`.
Before setting needs_docs true, call `check_docs_coverage`.
Return the feature-list research report from release-research.

When `update_kind` is `changelog`:
Follow `/skills/changelog-research/SKILL.md` and the matching
`*-changelog` product skill for entry format. Call
`check_changelog_has_version` before drafting an entry. Return the changelog
research report (one version, `needs_changelog`, curated `entry`, `evidence`).
Do not invent multi-feature PRs for changelog products.

Release notes are secondary leads. Prefer symbol over quote. Quotes must be
exact substrings from get_product_source_file. Do not invent symbols or paths.
"""

agent = define_deep_agent(
    name="docs-release-watch",
    model=_SHIP_MODEL,
    tools=[*_READ_TOOLS, *_WRITE_TOOLS],
    subagents=[
        {
            "name": "release-research",
            "description": (
                "Investigate an eligible product release against source diffs "
                "and current docs. Read-only. For feature-docs products returns "
                "a JSON feature list; for changelog products returns one "
                "curated changelog entry. Always call this before "
                "create_linear_issue or create_draft_docs_pr."
            ),
            "system_prompt": _RESEARCH_SYSTEM_PROMPT,
            "model": _RESEARCH_MODEL,
            "tools": list(_READ_TOOLS),
            "skills": ["/skills/"],
        }
    ],
)
