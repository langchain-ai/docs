from managed_deepagents import define_schedule

schedule = define_schedule(
    cron="20 12 * * 1,3,5",
    timezone="America/Los_Angeles",
    prompt=(
        "Run the LangGraph JS changelog check (product=langgraphjs). "
        "update_kind is changelog: call the release-research subagent and have "
        "it follow changelog-research plus langgraphjs-changelog. "
        "Use check_changelog_has_version before shipping. "
        "If needs_changelog, ship one version with ship-changelog-update: "
        "ensure_docs_checkout, prepend one Update to "
        "src/oss/javascript/releases/changelog.mdx, "
        "changed_paths_json, product=langgraphjs. "
        "Never claim a ticket or PR without a tool-returned URL. "
        "Lead with the outcome. If nothing is needed, say so briefly and stop."
    ),
)
