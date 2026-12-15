"""Tests for scripts/changelog_pipeline.py helpers that need no network or model."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from email.message import Message
from io import BytesIO
from types import SimpleNamespace
from typing import TYPE_CHECKING, Never
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit
from uuid import UUID

import pytest
from cryptography.fernet import Fernet

from scripts import changelog_pipeline as cp

if TYPE_CHECKING:
    from pathlib import Path
    from urllib.request import Request


def test_week_label_same_and_spanning_month() -> None:
    """Labels match the changelog's existing week format."""
    assert (
        cp._week_label(dt.date(2026, 10, 5), dt.date(2026, 10, 12))
        == "October 5-12, 2026"
    )
    assert (
        cp._week_label(dt.date(2026, 9, 28), dt.date(2026, 10, 5))
        == "September 28-October 5, 2026"
    )


@pytest.mark.parametrize(
    "today", [dt.date(2026, 10, 12), dt.date(2026, 10, 13), dt.date(2026, 10, 18)]
)
def test_default_window_ends_on_most_recent_monday(today: dt.date) -> None:
    """The default window is the week that ended on the last Monday."""
    assert cp._default_window(today) == (dt.date(2026, 10, 5), dt.date(2026, 10, 12))


def test_strict_closes_nested_objects() -> None:
    """Structured outputs need every object closed."""
    schema = {
        "type": "object",
        "properties": {"a": {"type": "array", "items": {"type": "object"}}},
    }
    strict = cp._strict(schema)
    assert strict["additionalProperties"] is False
    assert strict["properties"]["a"]["items"]["additionalProperties"] is False
    assert "additionalProperties" not in schema  # the input is not mutated


def test_strict_turns_type_lists_into_any_of() -> None:
    """A nullable field uses anyOf, which structured outputs support."""
    schema = {"type": "object", "properties": {"flag": {"type": ["string", "null"]}}}
    flag = cp._strict(schema)["properties"]["flag"]
    assert flag == {"anyOf": [{"type": "string"}, {"type": "null"}]}


@pytest.mark.parametrize(
    ("body", "want"),
    [
        ("## Description\n\nFlag: none\n", ["none"]),
        ("Flag: custom_apps_editing", ["custom_apps_editing"]),
        ("The Flag: line goes on its own line", []),
        ("```\nFlag: none\n```\n\nFlag: new_feature\n", ["new_feature"]),
        ("~~~md\nFlag: none\n~~~\nFlag: new_feature", ["new_feature"]),
        ("<!-- e.g.\nFlag: none\n-->\nFlag: new_feature", ["new_feature"]),
        ("> Flag: none\n\nFlag: new_feature", ["new_feature"]),
        ("    Flag: none\n\nFlag: new_feature", ["new_feature"]),
        ("Flag: none\nFlag: None", ["none"]),
        ("Flag: none\nFlag: new_feature", ["none", "new_feature"]),
        (
            "````markdown\n```go\nFlag: example\n```\n````\n\nFlag: real_flag",
            ["real_flag"],
        ),
        (
            "```\nFlag: none\n``` not a close\nFlag: example_2\n```\nFlag: real_flag",
            ["real_flag"],
        ),
        ("Flag: real_flag\n```\nFlag: example", ["real_flag"]),
        ("Flag: <!--\n-->none", []),
        ("```Flag: none```\nFlag: real_flag", ["real_flag"]),
        ("Flag: Some_Flag\nFlag: some_flag", ["Some_Flag"]),
    ],
)
def test_declared_flags_matches_langdev_rules(body: str, want: list[str]) -> None:
    """Flag: parsing matches the langdev `changelog` check."""
    assert cp._declared_flags(body) == want


def test_declared_flag_prefers_flag_line_then_fragment() -> None:
    """The Flag: line wins; fragments cover older PRs; conflicts hold."""
    fragment = [{"data": {"flag": "legacy_flag"}}]
    assert cp._declared_flag({"body": "Flag: none", "fragments": fragment}) is None
    assert (
        cp._declared_flag({"body": "Flag: new_feature", "fragments": []})
        == "new_feature"
    )
    assert cp._declared_flag({"body": "", "fragments": fragment}) == "legacy_flag"
    assert (
        cp._declared_flag({"body": "Flag: a_flag\nFlag: b_flag", "fragments": []})
        == cp.CONFLICTING_FLAGS
    )


def test_insert_update_goes_before_the_first_block(tmp_path: Path) -> None:
    """New weeks go above the newest existing week."""
    page = tmp_path / "changelog.mdx"
    page.write_text(
        '---\ntitle: X\n---\n\nIntro.\n\n<Update label="old">\n- a\n</Update>\n'
    )
    cp._insert_update(page, '<Update label="new">\n- b\n</Update>\n')
    text = page.read_text()
    assert text.index('label="new"') < text.index('label="old"')
    assert text.startswith('---\ntitle: X\n---\n\nIntro.\n\n<Update label="new">')


def test_apply_renames_whole_words_only() -> None:
    """Renames replace whole words only."""
    assert (
        cp._apply_renames("Polly now opens in the sidepane.")
        == "LangSmith Chat now opens in the sidepane."
    )
    assert cp._apply_renames("Pollyanna stays.") == "Pollyanna stays."


def test_ticket_re_skips_model_names() -> None:
    """Ticket IDs are caught; model names are not."""
    assert cp.TICKET_RE.search("Fixed in LSO-4430.")
    assert not cp.TICKET_RE.search("Now uses GPT-6 by default.")
    assert not cp.TICKET_RE.search("now uses gpt-6.1-sol")


class _FakeStream:
    """Stands in for the SDK's message stream context manager."""

    def __init__(self, message: SimpleNamespace) -> None:
        self._message = message

    def __enter__(self) -> _FakeStream:  # noqa: PYI034 - test double
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def get_final_message(self) -> SimpleNamespace:
        return self._message


def test_claude_api_parses_structured_output_and_prices_cache(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The API path streams, sends a closed schema, caches, and prices usage."""
    calls = {}

    class FakeMessages:
        def stream(self, **kwargs: object) -> _FakeStream:
            calls.update(kwargs)
            return _FakeStream(
                SimpleNamespace(
                    stop_reason="end_turn",
                    content=[
                        SimpleNamespace(type="thinking", thinking=""),
                        SimpleNamespace(
                            type="text", text=json.dumps({"tier": "announce"})
                        ),
                    ],
                    usage=SimpleNamespace(
                        input_tokens=1_000_000,
                        output_tokens=1_000_000,
                        cache_creation_input_tokens=0,
                        cache_read_input_tokens=1_000_000,
                    ),
                )
            )

    monkeypatch.setattr(cp, "_api_client", SimpleNamespace(messages=FakeMessages()))
    schema = {"type": "object", "properties": {"flag": {"type": ["string", "null"]}}}
    out, meta = cp._claude_api("system", schema, "prompt", "haiku")
    assert out == {"tier": "announce"}
    assert calls["model"] == "claude-haiku-5-5"
    assert calls["max_tokens"] == cp.API_MAX_TOKENS
    sent = calls["output_config"]["format"]["schema"]
    assert sent["additionalProperties"] is False
    assert sent["properties"]["flag"] == {
        "anyOf": [{"type": "string"}, {"type": "null"}]
    }
    assert calls["system"][0]["cache_control"] == {"type": "ephemeral"}
    # $0.10 input + $0.50 output + 1M cache reads at a tenth of the input price.
    assert meta["cost_usd"] == pytest.approx(0.10 + 0.50 + 0.01)


@pytest.mark.parametrize("stop_reason", ["refusal", "max_tokens"])
def test_claude_api_raises_unless_the_turn_ended(
    monkeypatch: pytest.MonkeyPatch, stop_reason: str
) -> None:
    """A refusal or a truncated response is an error, not a partial result."""

    class FakeMessages:
        def stream(self, **_: object) -> _FakeStream:
            return _FakeStream(
                SimpleNamespace(stop_reason=stop_reason, content=[], usage=None)
            )

    monkeypatch.setattr(cp, "_api_client", SimpleNamespace(messages=FakeMessages()))
    with pytest.raises(RuntimeError, match=stop_reason):
        cp._claude_api("system", {"type": "object"}, "prompt", "sonnet")


def test_release_held_by_flag_state() -> None:
    """Pending or missing flags stay held; archived or conflicting flags drop."""
    held = {
        "1": {"flag": "shipped", "title": "a"},
        "2": {"flag": "cleaned_up", "title": "b"},
        "3": {"flag": "pending", "title": "c"},
        "4": {"flag": "gone", "title": "d"},
        "5": {"flag": cp.CONFLICTING_FLAGS, "title": "e"},
    }
    flags = {
        "shipped": {"rolled_out": True, "archived": False},
        "cleaned_up": {"rolled_out": False, "archived": True},
        "pending": {"rolled_out": False, "archived": False},
    }
    released, kept, dropped = cp._release_held(held, flags)
    assert sorted(released) == ["1"]
    assert sorted(kept) == ["3", "4"]
    assert sorted(dropped) == ["2", "5"]
    assert "not found in Datadog" in kept["4"]


def test_released_prs_are_marked_for_grouping_and_writing() -> None:
    """Released PRs carry a marker, so stale "behind a flag" notes do not drop them."""
    pr = {
        "title": "feat: custom views",
        "body": "Behind a flag, default off.",
        "files": ["a.ts"],
        "omitted_files": [],
        "diff": "+x",
    }
    prs = {1: pr, 2: {**pr, "title": "fix: other"}}
    results = {n: {"pass1": {"reason": "flag off", "evidence": []}} for n in prs}
    notes = cp._group_notes([1, 2], prs, results, frozenset({1}))
    assert notes.splitlines()[0].startswith("#1 | [released] feat: custom views")
    assert "[released]" not in notes.splitlines()[1]

    group = {"label": "Custom views", "layer": "highlight", "prs": [1]}
    assert 'released="true"' in cp._group_prompt(group, prs, frozenset({1}))
    assert 'released="true"' not in cp._group_prompt(group, prs)
    assert "[released]" in cp.GROUP_SYSTEM
    assert 'released="true"' in cp.ENTRY_SYSTEM
    assert 'released="true"' in cp.HIGHLIGHT_SYSTEM
    assert cp.ROLLOUT_FACT in cp._group_prompt(group, prs, frozenset({1}))
    assert "<rollout>" not in cp._group_prompt(group, prs)


def test_datadog_state_overrides_a_dropped_released_group() -> None:
    """A released PR's group publishes unless an earlier entry announced it."""
    groups = [
        {"prs": [1], "layer": "drop", "announced_before": False},
        {"prs": [2], "layer": "drop", "announced_before": True},
        {"prs": [3], "layer": "drop", "announced_before": False},
        {"prs": [4, 5], "layer": "drop"},
        {"prs": [6], "layer": "highlight", "announced_before": False},
    ]
    assert cp._keep_released(groups, frozenset({1, 2, 5, 6})) == 2
    assert [g["layer"] for g in groups] == [
        "change",  # released, not announced: Datadog wins over the stale notes
        "drop",  # released, but last week's entry already announced it
        "drop",  # not released: the model's drop stands
        "change",  # one released PR is enough; a missing field means not announced
        "highlight",  # not dropped: unchanged
    ]
    # Declared and required: the name appears once in properties, once in required.
    assert json.dumps(cp.GROUP_SCHEMA).count('"announced_before"') == 2


def test_write_held_orders_by_pr_number(tmp_path: Path) -> None:
    """The held list is written in PR order, so weekly diffs stay small."""
    path = tmp_path / "held.json"
    cp._write_held(path, {"100": {"flag": "a"}, "9": {"flag": "b"}})
    assert list(json.loads(path.read_text())) == ["9", "100"]
    assert cp._load_held(path) == {"9": {"flag": "b"}, "100": {"flag": "a"}}
    assert cp._load_held(tmp_path / "missing.json") == {}


def test_list_feat_fix_filters_by_merge_date_and_stops_paging(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Merged feat/fix PRs in the window are kept; the end date is exclusive."""

    def pr(number: int, title: str, merged: str | None, updated: str) -> dict:
        return {
            "number": number,
            "title": title,
            "merged_at": merged,
            "updated_at": updated,
        }

    first = [pr(1, "feat: in window", "2026-10-06T10:00:00Z", "2026-10-13T00:00:00Z")]
    first += [
        pr(2, "chore: wrong type", "2026-10-06T10:00:00Z", "2026-10-12T00:00:00Z")
    ]
    first += [pr(3, "fix: closed unmerged", None, "2026-10-11T00:00:00Z")]
    first += [
        pr(4, "fix: after window", "2026-10-14T00:00:00Z", "2026-10-14T00:00:00Z")
    ]
    # Merged on the window's end Monday: belongs to the next week.
    first += [pr(7, "fix: end Monday", "2026-10-12T09:00:00Z", "2026-10-12T09:00:00Z")]
    first += [pr(100 + i, "docs: x", None, "2026-10-10T00:00:00Z") for i in range(95)]
    second = [pr(5, "fix: old", "2026-09-30T00:00:00Z", "2026-10-01T00:00:00Z")] * 100
    pages = [first, second, [pr(6, "feat: never read", "2026-10-06T00:00:00Z", "x")]]
    calls = []

    def fake_run(argv: list[str], **_: object) -> str:
        calls.append(argv)
        return json.dumps(pages[len(calls) - 1])

    monkeypatch.setattr(cp, "_run", fake_run)
    got = cp._list_feat_fix(dt.date(2026, 10, 5), dt.date(2026, 10, 12))
    assert got == [1]
    assert len(calls) == 2  # the second page ends before the window, so paging stops


def test_render_puts_fixes_under_their_own_heading() -> None:
    """Fixes get a heading, so the collapsed list does not read as the section above."""
    groups = [
        {
            "product": "cloud",
            "layer": "change",
            "section": "Tracing",
            "entry": "c.",
            "rank": 1,
        },
        {"product": "cloud", "layer": "fix", "section": "", "entry": "f.", "rank": 2},
    ]
    block = cp._render("cloud", "October 5-12, 2026", groups, set(), "2026-10-05")
    assert (
        "## Tracing\n\n- c.\n\n## Fixes and improvements\n\n"
        '<Accordion title="Show all fixes">\n\n- f.\n\n</Accordion>'
    ) in block


@pytest.mark.parametrize("layer", ["highlight", "change", "fix"])
def test_render_normalizes_generated_entry_prose(layer: str) -> None:
    """Generated bullets and repeated product words are fixed outside inline code."""
    groups = [
        {
            "product": "cloud",
            "layer": layer,
            "title": "Chat updates",
            "section": "Engine",
            "entry": "- LangSmith Chat chat now shows `LangSmith Chat chat`.",
            "rank": 1,
        },
    ]
    block = cp._render("cloud", "October 5-12, 2026", groups, set(), "2026-10-05")
    prefix = "- **Chat updates**: " if layer == "highlight" else "- "
    assert f"\n{prefix}LangSmith Chat now shows `LangSmith Chat chat`.\n" in block


@pytest.mark.parametrize(
    ("text", "want"),
    [
        ("saves to /downloads/<filename>", "saves to /downloads/\\<filename>"),
        ("returns {id}", "returns \\{id\\}"),
        ("keeps `<x>` and `{y}` as code", "keeps `<x>` and `{y}` as code"),
        ("already \\<escaped", "already \\<escaped"),
    ],
)
def test_mdx_escape_outside_code_spans(text: str, want: str) -> None:
    """A bare <tag> or {expr} would make MDX fail to parse the changelog."""
    assert cp._mdx_escape(text) == want


def test_gating_flags_finds_classifier_and_neighbor_flags() -> None:
    """An unrolled hinted flag, or a held neighbor's flag, gates an entry."""
    deep = "a/b/c/d/e/f.py"
    prs = {
        1: {"title": "feat: agent archive button", "files": [deep]},
        2: {"title": "feat: agent archive api", "files": [deep]},
        3: {"title": "fix: unrelated", "files": ["x.py"]},
    }
    results = {
        1: {"pass1": {"feature_flag": "fleet_support_archive"}},
        3: {"pass1": {"feature_flag": "shipped_flag"}},
    }
    flags = {
        "fleet_support_archive": {"rolled_out": False},
        "shipped_flag": {"rolled_out": True},
        "held_flag": {"rolled_out": False},
    }
    held = [(2, "held_flag")]
    gates = cp._gating_flags({"prs": [1]}, prs, results, held, flags)
    assert [flag for flag, _ in gates] == ["fleet_support_archive", "held_flag"]
    assert cp._gating_flags({"prs": [3]}, prs, results, held, flags) == []


def test_text_reasons_catch_internal_names_and_flag_keys() -> None:
    """Text problems go to a human; they are separate from gating."""
    flags = {"webhook_unification": {"rolled_out": False}}
    group = {"title": "", "entry": "Behind the webhook_unification_backend flag."}
    assert cp._text_reasons(group, flags) == ["names flag key webhook_unification"]
    group = {"title": "", "entry": "Set it on the host-backend deployment."}
    assert cp._text_reasons(group, flags) == ["internal name: host-backend"]
    assert cp._text_reasons({"title": "T", "entry": "Plain text."}, flags) == []


@pytest.mark.parametrize(
    ("entry", "leak"),
    [
        ("Run `langdev rr stackup` to start it.", "langdev"),
        ("Log in with no Supabase sign-in screen.", "Supabase"),
        ("Available on staging and US prod control planes.", "prod control planes"),
    ],
)
def test_text_reasons_catch_internal_tooling_and_environments(
    entry: str, leak: str
) -> None:
    """LangChain's own dev tooling and environments never reach the changelog."""
    group = {"title": "", "entry": entry}
    assert cp._text_reasons(group, {}) == [f"internal name: {leak}"]


@pytest.mark.parametrize(
    ("entry", "leak"),
    [
        ("Pass `enableColumnReordering: false` to `useDataGrid`.", "useDataGrid"),
        ("DataGridV2 column headers can now be dragged.", "DataGridV2"),
        ("Approval runs on each reconciler tick.", "reconciler"),
        ("It can no longer crowd out other customers.", "other customers"),
    ],
)
def test_text_reasons_catch_frontend_code_and_hosting_internals(
    entry: str, leak: str
) -> None:
    """Component names and how Cloud is run never reach the Cloud changelog."""
    group = {"title": "", "entry": entry}
    assert cp._text_reasons(group, {}) == [f"internal name: {leak}"]


@pytest.mark.parametrize(
    ("entry", "match"),
    [
        ("Self-hosted operators can now show a banner.", "Self-hosted"),
        ("Instance admins can now edit the identity provider.", "Instance admins"),
    ],
)
def test_text_reasons_send_self_hosted_entries_to_rewrite(
    entry: str, match: str
) -> None:
    """Self-hosted detail is rewritten out or dropped; its own changelog covers it."""
    group = {"title": "", "entry": entry}
    assert cp._text_reasons(group, {}) == [f"self-hosted detail: {match}"]


def test_text_reasons_keep_byoc_helm_values() -> None:
    """BYOC data planes set Helm values too, so Helm alone is not self-hosted detail."""
    group = {"title": "", "entry": "Set `foo` in your BYOC data plane's Helm values."}
    assert cp._text_reasons(group, {}) == []


def test_group_prompt_drops_self_hosted_only_changes() -> None:
    """The grouping step no longer tells the model to keep self-hosted changes."""
    assert "reaches only self-hosted installations" in cp.GROUP_SYSTEM
    assert "self-hosted installations are for" not in cp.GROUP_SYSTEM


@pytest.mark.parametrize(
    "entry",
    [
        "Users and useful defaults stay the same.",
        "Call `/v2/runs/analytics` with OpenAI or GPT-6.",
    ],
)
def test_component_re_skips_ordinary_words_and_versioned_routes(entry: str) -> None:
    """The case-sensitive patterns leave plain words and API routes alone."""
    assert cp._text_reasons({"title": "", "entry": entry}, {}) == []


def test_latest_bullets_skips_the_week_being_written(tmp_path: Path) -> None:
    """A rerun after the new week is inserted still compares against last week."""
    changelog = tmp_path / "changelog.mdx"
    changelog.write_text(
        '<Update label="Oct 19-26">\n- This week.\n</Update>\n'
        '<Update label="Oct 12-19">\n- Last week.\n</Update>\n'
        '<Update label="Oct 5-12">\n- Older.\n</Update>\n'
    )
    assert cp._latest_bullets(changelog, skip="Oct 19-26") == ["Last week."]
    assert cp._latest_bullets(changelog, skip="Oct 26-Nov 2") == ["This week."]


def test_rollout_reasons_flag_partial_availability() -> None:
    """An entry for some workspaces only is left out, never rewritten to sound GA."""
    group = {"title": "", "entry": "It runs for workspaces in a limited rollout."}
    assert cp._rollout_reasons(group) == ["partial rollout: limited rollout"]
    group = {"title": "", "entry": "This behavior is off by default until enabled."}
    assert cp._rollout_reasons(group) == ["partial rollout: off by default until"]
    group = {"title": "", "entry": "Wrapping is off by default."}
    assert cp._rollout_reasons(group) == []


def test_preflight_model_stops_on_a_rejected_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A rejected key stops the run before collection, not once per PR."""

    def reject(*_: object) -> None:
        msg = "Error code: 401 - invalid x-api-key"
        raise RuntimeError(msg)

    monkeypatch.setenv("ANTHROPIC_API_KEY", "bad")
    monkeypatch.setattr(cp, "_claude_api", reject)
    with pytest.raises(SystemExit, match="invalid x-api-key"):
        cp._preflight_model()


def test_hourly_github_rate_limit_stops_without_short_retries(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An exhausted hourly budget must not sleep and retry for every PR."""
    monkeypatch.setattr(
        cp.subprocess,
        "run",
        lambda *_args, **_kwargs: SimpleNamespace(
            returncode=1, stdout="", stderr="gh: API rate limit exceeded (HTTP 403)"
        ),
    )

    def unexpected_sleep(_seconds: float) -> Never:
        pytest.fail("Hourly quota exhaustion must stop immediately")

    monkeypatch.setattr(cp.time, "sleep", unexpected_sleep)
    with pytest.raises(RuntimeError, match="API rate limit exceeded"):
        cp._run(["gh", "api", "rate_limit"], timeout=1)


def test_secondary_github_rate_limit_can_recover(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A temporary secondary limit still allows a successful retry."""
    replies = iter(
        [
            SimpleNamespace(
                returncode=1,
                stdout="",
                stderr="You have exceeded a secondary rate limit",
            ),
            SimpleNamespace(returncode=0, stdout="[]", stderr=""),
        ]
    )
    monkeypatch.setattr(cp.subprocess, "run", lambda *_args, **_kwargs: next(replies))
    monkeypatch.setattr(cp.time, "sleep", lambda _seconds: None)
    assert cp._run(["gh", "api", "example"], timeout=1) == "[]"


@pytest.mark.parametrize("remaining", [0, 3])
def test_collection_rejects_insufficient_github_quota(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, remaining: int
) -> None:
    """Stop before PR fetches when even their minimum request budget is unavailable."""
    monkeypatch.setattr(
        cp,
        "_gh_api",
        lambda _path: {
            "resources": {"core": {"limit": 5000, "remaining": remaining, "reset": 0}}
        },
    )
    monkeypatch.setattr(cp, "_list_feat_fix", lambda *_args: [101, 102])

    def unexpected_fetch(*_args: object) -> Never:
        pytest.fail("PRs must not be fetched with insufficient quota")

    monkeypatch.setattr(cp, "_collect_one", unexpected_fetch)
    with pytest.raises(SystemExit, match="1970-01-01T00:00:00\\+00:00"):
        cp.cmd_collect(
            argparse.Namespace(
                out=str(tmp_path), since="2026-11-09", until="2026-11-16", workers=1
            )
        )


@pytest.mark.parametrize("cached", [False, True])
def test_collection_budget_accounts_for_cached_prs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, cached: bool
) -> None:
    """A complete collection succeeds with enough quota for its uncached PRs."""
    prs = tmp_path / "prs"
    prs.mkdir()
    if cached:
        (prs / "101.json").write_text("{}")
    monkeypatch.setattr(
        cp,
        "_gh_api",
        lambda _path: {
            "resources": {
                "core": {"limit": 5000, "remaining": 2 if cached else 4, "reset": 0}
            }
        },
    )
    monkeypatch.setattr(cp, "_list_feat_fix", lambda *_args: [101, 102])
    monkeypatch.setattr(
        cp,
        "_collect_one",
        lambda number, path: (path / f"{number}.json").write_text("{}"),
    )
    cp.cmd_collect(
        argparse.Namespace(
            out=str(tmp_path), since="2026-11-09", until="2026-11-16", workers=1
        )
    )
    assert sorted(path.name for path in prs.iterdir()) == ["101.json", "102.json"]


def test_weekly_refuses_partial_pr_collection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A failed PR read cannot become a successful but incomplete weekly changelog."""
    monkeypatch.setattr(cp, "_preflight_model", lambda: None)
    monkeypatch.setattr(
        cp,
        "_gh_api",
        lambda _path: {
            "resources": {"core": {"limit": 5000, "remaining": 5000, "reset": 0}}
        },
    )
    monkeypatch.setattr(cp, "_list_feat_fix", lambda *_args: [101, 102])

    def collect(number: int, path: Path) -> None:
        if number == 102:
            message = "GitHub request failed"
            raise RuntimeError(message)
        (path / f"{number}.json").write_text("{}")

    def unexpected_classification(*_args: object) -> Never:
        pytest.fail("An incomplete collection must not reach classification")

    monkeypatch.setattr(cp, "_collect_one", collect)
    monkeypatch.setattr(cp, "cmd_classify", unexpected_classification)
    with pytest.raises(RuntimeError, match="refusing to generate a partial changelog"):
        cp.cmd_weekly(
            argparse.Namespace(
                out=str(tmp_path), since="2026-11-09", until="2026-11-16", write=False
            )
        )
    assert not list(tmp_path.glob("mock-*"))


def test_fix_text_publishes_clean_rewrites_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A clean rewrite publishes; a leaky one goes to a human; a drop is recorded."""
    replies = {
        1: {"action": "rewrite", "title": "", "entry": "Set the token age limit."},
        2: {"action": "rewrite", "title": "", "entry": "Set it on host-backend."},
        3: {"action": "drop", "title": "", "entry": "", "reason": "self-hosted only"},
    }

    def fake_claude(
        _system: str, _schema: dict, prompt: str, _model: str, _workdir: Path
    ) -> tuple[dict, dict]:
        match = re.search(r'number="?(\d+)', prompt)
        assert match is not None
        number = int(match.group(1))
        return replies[number], {"cost_usd": 0.01}

    monkeypatch.setattr(cp, "_claude", fake_claude)
    monkeypatch.setattr(cp, "_group_prompt", lambda g, _prs: f'number="{g["prs"][0]}"')
    groups = [
        ({"prs": [n], "layer": "change", "title": "", "entry": "x"}, ["internal"])
        for n in (1, 2, 3)
    ]
    fixed, still, dropped, cost = cp._fix_text(groups, {}, {}, tmp_path, 2)
    assert [new["entry"] for _, new in fixed] == ["Set the token age limit."]
    assert still[0][1][-1] == "rewrite still has internal name: host-backend"
    assert dropped[0][1] == "self-hosted only"
    assert cost == pytest.approx(0.03)


def test_state_files_are_encrypted_and_fail_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A .enc file never holds plaintext, and needs the right key to read."""
    path = tmp_path / "held.json.enc"
    monkeypatch.delenv(cp.STATE_KEY_ENV, raising=False)
    with pytest.raises(SystemExit, match=cp.STATE_KEY_ENV):
        cp._write_state(path, {"1": {"flag": "secret_flag"}})
    assert not path.exists()
    monkeypatch.setenv(cp.STATE_KEY_ENV, Fernet.generate_key().decode())
    cp._write_state(path, {"1": {"flag": "secret_flag"}})
    assert b"secret_flag" not in path.read_bytes()
    assert cp._read_state(path) == {"1": {"flag": "secret_flag"}}
    monkeypatch.setenv(cp.STATE_KEY_ENV, Fernet.generate_key().decode())
    with pytest.raises(SystemExit, match="Cannot decrypt"):
        cp._read_state(path)


def test_held_list_folds_in_and_retires_the_plaintext_copy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The first encrypted write absorbs the old plaintext list and deletes it."""
    monkeypatch.setenv(cp.STATE_KEY_ENV, Fernet.generate_key().decode())
    legacy = tmp_path / ".changelog_held.json"
    legacy.write_text(json.dumps({"9": {"flag": "old"}}))
    path = tmp_path / ".changelog_held.json.enc"
    held = cp._load_held(path)
    assert held == {"9": {"flag": "old"}}
    cp._write_held(path, {**held, "10": {"flag": "new"}})
    assert not legacy.exists()
    assert cp._load_held(path) == {"9": {"flag": "old"}, "10": {"flag": "new"}}


def _datadog_flag(**environment: object) -> dict:
    return {
        "value_type": "BOOLEAN",
        "variants": [{"id": "on", "value": "true"}, {"id": "off", "value": "false"}],
        "feature_flag_environments": [
            {
                "environment_id": "prod",
                "status": "ENABLED",
                "default_variant_id": "on",
                "allocations": None,
                **environment,
            }
        ],
    }


def _allocation(variant: str = "on", **fields: object) -> dict:
    return {
        "order_position": 0,
        "type": "FEATURE_GATE",
        "targeting_rules": [],
        "variant_weights": [{"variant_id": variant, "value": 100}],
        **fields,
    }


@pytest.mark.parametrize(
    ("environment", "expected"),
    [
        ({}, True),
        ({"status": "DISABLED"}, False),
        ({"status": "UNKNOWN"}, False),
        ({"default_variant_id": "off"}, False),
        ({"default_variant_id": "missing"}, False),
        ({"override_variant_id": "off"}, False),
        ({"default_variant_id": "off", "override_variant_id": "on"}, True),
        ({"default_variant_id": "off", "allocations": [_allocation()]}, True),
        ({"allocations": [_allocation("off")]}, False),
        (
            {
                "allocations": [
                    _allocation(
                        targeting_rules=[
                            {
                                "conditions": [
                                    {
                                        "attribute": "tier",
                                        "operator": "ONE_OF",
                                        "value": ["preview"],
                                    }
                                ]
                            }
                        ]
                    )
                ]
            },
            True,
        ),
        (
            {
                "default_variant_id": "off",
                "allocations": [
                    _allocation(
                        targeting_rules=[
                            {
                                "conditions": [
                                    {
                                        "attribute": "tier",
                                        "operator": "ONE_OF",
                                        "value": ["preview"],
                                    }
                                ]
                            }
                        ]
                    )
                ],
            },
            False,
        ),
        (
            {
                "allocations": [
                    _allocation(
                        "off",
                        targeting_rules=[
                            {
                                "conditions": [
                                    {
                                        "attribute": "tier",
                                        "operator": "ONE_OF",
                                        "value": ["preview"],
                                    }
                                ]
                            }
                        ],
                    )
                ]
            },
            False,
        ),
        (
            {
                "allocations": [
                    _allocation(
                        variant_weights=[
                            {"variant_id": "on", "value": 50},
                            {"variant_id": "off", "value": 50},
                        ]
                    )
                ]
            },
            False,
        ),
        (
            {
                "allocations": [
                    _allocation(variant_weights=[{"variant_id": "on", "value": 50}])
                ]
            },
            False,
        ),
        ({"allocations": [_allocation(variant_weights=[])]}, False),
        ({"allocations": [_allocation(experiment_id="experiment")]}, False),
        (
            {
                "allocations": [
                    _allocation(
                        exposure_schedule={"rollout_steps": [{"exposure_ratio": 1}]}
                    )
                ]
            },
            False,
        ),
        ({"allocations": [_allocation(status="draft")]}, False),
        ({"allocations": [_allocation(type="UNKNOWN")]}, False),
        ({"allocations": {}}, False),
        ({"allocations": [_allocation(order_position=None)]}, False),
    ],
)
def test_is_fully_rolled_out(environment: dict, expected: bool) -> None:
    """Enabled is insufficient: every reachable audience must receive the on value."""
    assert cp.is_fully_rolled_out(_datadog_flag(**environment), {"prod"}) is expected


def test_rollout_requires_complete_production_details() -> None:
    """Every production environment must be present and rolled out."""
    flag = _datadog_flag()
    assert not cp.is_fully_rolled_out(flag, set())
    assert not cp.is_fully_rolled_out(flag, {"prod", "other-prod"})
    other = {**flag["feature_flag_environments"][0], "environment_id": "other-prod"}
    flag["feature_flag_environments"].append(other)
    assert cp.is_fully_rolled_out(flag, {"prod", "other-prod"})
    other["default_variant_id"] = "off"
    assert not cp.is_fully_rolled_out(flag, {"prod", "other-prod"})
    flag["archived_at"] = "2026-01-01T00:00:00Z"
    assert not cp.is_fully_rolled_out(flag, {"prod"})
    del flag["archived_at"]
    del flag["feature_flag_environments"][0]["allocations"]
    assert not cp.is_fully_rolled_out(flag, {"prod"})


def test_rollout_honors_rule_order_and_targeted_exceptions() -> None:
    """A reachable exception blocks rollout; rules after a catch-all cannot."""
    catchall = _allocation(order_position=1)
    exception = _allocation(
        "off",
        order_position=0,
        targeting_rules=[
            {
                "conditions": [
                    {"attribute": "tier", "operator": "ONE_OF", "value": ["preview"]}
                ]
            }
        ],
    )
    flag = _datadog_flag(default_variant_id="off", allocations=[catchall, exception])
    assert not cp.is_fully_rolled_out(flag, {"prod"})
    exception["order_position"] = 2
    assert cp.is_fully_rolled_out(flag, {"prod"})


def test_non_boolean_rollout_requires_one_known_variant() -> None:
    """Uniform non-boolean values retain the existing release behavior."""
    flag = _datadog_flag()
    flag["value_type"] = "STRING"
    flag["variants"] = [{"id": "on", "value": "general"}]
    assert cp.is_fully_rolled_out(flag, {"prod"})
    flag["variants"] = []
    assert not cp.is_fully_rolled_out(flag, {"prod"})


@pytest.mark.parametrize("flag_count", [4, 50, 51, 100])
def test_datadog_inventory_paginates_and_fetches_details(
    monkeypatch: pytest.MonkeyPatch,
    flag_count: int,
) -> None:
    """List payloads omit allocations; rollout must use each detail response."""
    monkeypatch.setenv("DD_API_KEY", "test-api")
    monkeypatch.setenv("DD_APP_KEY", "test-app")
    flags = [
        {"id": str(UUID(int=i + 1)), "attributes": {"key": f"flag-{i}"}}
        for i in range(flag_count)
    ]
    detail_reads = []
    listing_complete = False

    def get(path: str, headers: dict) -> dict:
        nonlocal listing_complete
        assert headers == {"DD-API-KEY": "test-api", "DD-APPLICATION-KEY": "test-app"}
        url = urlsplit(path)
        query = parse_qs(url.query)
        if url.path.endswith("/environments"):
            assert query["limit"] == ["50"]
            # Environment reads beyond the end can repeat the final short page.
            return {
                "data": [
                    {"id": "prod", "attributes": {"is_production": True}},
                    {"id": "dev", "attributes": {"is_production": False}},
                ]
            }
        if url.path == "/api/v2/feature-flags":
            assert query["sort"] == ["created_at"]
            assert query["page[limit]"] == ["50"]
            offset = int(query["page[offset]"][0])
            page = flags[offset : offset + 50]
            listing_complete = offset + len(page) >= len(flags)
            return {
                "data": page,
                "links": {"next": "https://example.com/never-follow"},
            }
        assert listing_complete
        index = UUID(url.path.rsplit("/", 1)[1]).int - 1
        detail_reads.append(index)
        return {"data": {"attributes": {"key": f"flag-{index}", **_datadog_flag()}}}

    monkeypatch.setattr(cp, "_datadog_get", get)
    index, production = cp.datadog_flag_index()
    assert production == {"prod"}
    assert set(index) == {f"flag-{i}" for i in range(flag_count)}
    assert detail_reads == list(range(flag_count))
    assert cp.is_fully_rolled_out(index[f"flag-{flag_count - 1}"], production)


def test_inventory_failure_never_reuses_a_snapshot(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An API error cannot publish from a previous Eppo or Datadog success."""
    old = {"example": {"rolled_out": True}}
    for provider in ("eppo", "datadog"):
        (tmp_path / f"{provider}-flags.json").write_text(json.dumps(old))

    def unavailable() -> Never:
        url = "https://api.datadoghq.com"
        raise HTTPError(url, 403, "Forbidden", Message(), None)

    monkeypatch.setattr(cp, "datadog_flag_index", unavailable)
    with pytest.raises(HTTPError):
        cp._load_flags(tmp_path)
    monkeypatch.setattr(
        cp,
        "datadog_flag_index",
        lambda: ({"example": _datadog_flag(default_variant_id="off")}, {"prod"}),
    )
    flags = cp._load_flags(tmp_path)
    assert flags["example"]["rolled_out"] is False
    assert json.loads((tmp_path / "datadog-flags.json").read_text()) == flags


def test_datadog_inventory_rejects_missing_production_and_duplicate_pages(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Missing credentials/configuration or a looping API must stop the run."""
    monkeypatch.setenv("DD_API_KEY", "test-api")
    monkeypatch.setenv("DD_APP_KEY", "test-app")
    monkeypatch.setattr(cp, "_datadog_get", lambda *_: {"data": []})
    with pytest.raises(ValueError, match="No Datadog production"):
        cp.datadog_flag_index()
    for page in ([{"id": "same"}] * 2, [{"id": str(i)} for i in range(50)]):
        monkeypatch.setattr(cp, "_datadog_get", lambda *_, page=page: {"data": page})
        with pytest.raises(ValueError, match="duplicate"):
            list(cp._datadog_resources("/api/v2/feature-flags", {}))
    monkeypatch.delenv("DD_APP_KEY")
    with pytest.raises(SystemExit, match="DD_APP_KEY"):
        cp.datadog_flag_index()


def test_datadog_http_uses_site_and_rejects_redirects(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Credentials go only to the selected, allowlisted Datadog site."""
    monkeypatch.setenv("DD_SITE", "us5.datadoghq.com")

    def opener(handler: cp._NoDatadogRedirect) -> SimpleNamespace:
        # urllib calls this before issuing a redirected authenticated request.
        with pytest.raises(ValueError, match="redirects"):
            handler.redirect_request(
                None, None, 302, "Found", {}, "https://example.com"
            )

        def request(req: Request, timeout: int) -> BytesIO:
            assert req.full_url == "https://api.us5.datadoghq.com/api/v2/feature-flags"
            assert req.get_header("Dd-api-key") == "test-api"
            assert timeout == 15
            return BytesIO(b'{"data": []}')

        return SimpleNamespace(open=request)

    monkeypatch.setattr(cp.urllib.request, "build_opener", opener)
    assert cp._datadog_get("/api/v2/feature-flags", {"DD-API-KEY": "test-api"}) == {
        "data": []
    }
    monkeypatch.setenv("DD_SITE", "datadoghq.com@example.com")
    with pytest.raises(ValueError, match="allowlist"):
        cp._datadog_get("/api/v2/feature-flags", {})


@pytest.mark.parametrize(
    ("retry_headers", "expected_delay"),
    [
        ({"Retry-After": "2"}, 3),
        ({"X-RateLimit-Reset": "4"}, 5),
        ({"Retry-After": "Thu, 01 Jan 1970 00:00:10 GMT"}, 11),
        ({"Retry-After": "invalid", "X-RateLimit-Reset": "4"}, 5),
        ({"Retry-After": "nan", "X-RateLimit-Reset": "4"}, 5),
        ({"X-RateLimit-Reset": "0"}, 1),
        ({}, 65),
    ],
)
def test_datadog_http_recovers_after_rate_limit(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture,
    retry_headers: dict[str, str],
    expected_delay: int,
) -> None:
    """Retry the same read after the server's wait without logging its payload."""
    headers = Message()
    for key, value in retry_headers.items():
        headers[key] = value
    calls = 0

    def request(req: Request, timeout: int) -> BytesIO:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise HTTPError(req.full_url, 429, "Too Many Requests", headers, None)
        return BytesIO(b'{"data": {"complete": true}}')

    monkeypatch.setattr(
        cp.urllib.request, "build_opener", lambda _: SimpleNamespace(open=request)
    )
    delays = []
    monkeypatch.setattr(cp.time, "sleep", delays.append)
    monkeypatch.setattr(cp.time, "time", lambda: 0)
    assert cp._datadog_get("/api/v2/feature-flags", {"DD-API-KEY": "test-api"}) == {
        "data": {"complete": True}
    }
    assert delays == [expected_delay]
    assert "Datadog rate limit: retry 1/5" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("status", "reset", "expected_attempts"),
    [(429, "1", 6), (429, "3600", 1), (403, "1", 1)],
)
def test_datadog_http_failure_is_bounded(
    monkeypatch: pytest.MonkeyPatch,
    status: int,
    reset: str,
    expected_attempts: int,
) -> None:
    """Persistent quota exhaustion or denied access must fail, never return data."""
    headers = Message()
    headers["X-RateLimit-Reset"] = reset
    attempts = 0

    def request(req: Request, timeout: int) -> Never:
        nonlocal attempts
        attempts += 1
        raise HTTPError(req.full_url, status, "unavailable", headers, None)

    monkeypatch.setattr(
        cp.urllib.request, "build_opener", lambda _: SimpleNamespace(open=request)
    )
    monkeypatch.setattr(cp.time, "sleep", lambda _: None)
    with pytest.raises(HTTPError) as raised:
        cp._datadog_get("/api/v2/feature-flags", {})
    assert raised.value.code == status
    assert attempts == expected_attempts


def test_mock_preserves_new_missing_flags(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A declared missing flag and its related entry can release in a later week."""
    for directory in ("prs", "results"):
        (tmp_path / directory).mkdir()
    (tmp_path / "prs/1.json").write_text(
        json.dumps(
            {
                "title": "feat: example",
                "body": "Flag: example",
                "merged_at": "2026-01-06",
                "files": ["src/components/widgets/example/controls/button.py"],
                "fragments": [],
            }
        )
    )
    (tmp_path / "results/1.json").write_text(
        json.dumps({"pass1": {"tier": "announce"}})
    )
    (tmp_path / "prs/2.json").write_text(
        json.dumps(
            {
                "title": "fix: example",
                "body": "",
                "merged_at": "2026-01-07",
                "files": ["src/components/widgets/example/controls/button.py"],
                "fragments": [],
            }
        )
    )
    (tmp_path / "results/2.json").write_text(
        json.dumps(
            {
                "pass1": {"tier": "announce", "reason": "New controls", "evidence": []},
            }
        )
    )
    group = {
        "label": "Example",
        "layer": "change",
        "product": "cloud",
        "rank": 1,
        "prs": [2],
    }
    (tmp_path / "datadog-flags.json").write_text("{}")
    monkeypatch.setattr(cp, "_claude", lambda *_: ({"groups": [group]}, {}))
    monkeypatch.setattr(
        cp,
        "_write_group",
        lambda *_: {
            **group,
            "title": "Example",
            "entry": "Adds example controls.",
            "meta": {"cost_usd": 0},
        },
    )
    monkeypatch.setattr(cp, "_docs_pages", dict)
    monkeypatch.setattr(cp, "_beta_features", list)
    monkeypatch.setattr(cp, "_latest_bullets", lambda *_, **__: [])
    cp.cmd_mock(
        argparse.Namespace(
            out=str(tmp_path),
            results="results",
            since="2026-01-05",
            until="2026-01-12",
            label=None,
            workers=1,
        )
    )
    output = tmp_path / "mock-2026-01-05"
    held = json.loads((output / "held.json").read_text())
    assert {number: entry["flag"] for number, entry in held.items()} == {
        "1": "example",
        "2": "example",
    }
    assert not (output / "mock.mdx").read_text().strip()
    released, kept, dropped = cp._release_held(held, {"example": {"rolled_out": True}})
    assert list(released) == ["1", "2"]
    assert not kept
    assert not dropped
