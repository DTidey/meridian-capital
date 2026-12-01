"""Packet 70: Conventional Commits rule in AGENTS.md and the PR Title Check workflow."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

_ROOT = Path(__file__).resolve().parent.parent
_WORKFLOW = _ROOT / ".github" / "workflows" / "pr-title-check.yml"
_AGENTS = _ROOT / "AGENTS.md"

TYPES = [
    "feat",
    "fix",
    "docs",
    "style",
    "refactor",
    "perf",
    "test",
    "build",
    "ci",
    "chore",
    "revert",
]
# Header format of the Conventional Commits parser preset, which the action uses by default.
HEADER = re.compile(r"^(\w*)(?:\((.*)\))?!?: (.*)$")
SUBJECT = r"^(?![A-Z]).+$"


def _workflow() -> dict:
    return yaml.safe_load(_WORKFLOW.read_text())


def _triggers(wf: dict) -> dict:
    # PyYAML (YAML 1.1) reads the bare key `on` as the boolean True.
    return wf.get("on", wf.get(True))


def _job(wf: dict) -> dict:
    assert list(wf["jobs"]) == ["main"]
    return wf["jobs"]["main"]


def _action_step(wf: dict) -> dict:
    steps = [s for s in _job(wf)["steps"] if "uses" in s]
    assert len(steps) == 1
    return steps[0]


def title_ok(title: str, types: list[str] = TYPES, subject: str = SUBJECT) -> bool:
    match = HEADER.match(title)
    if not match:
        return False
    kind, _scope, text = match.groups()
    return kind in types and re.match(subject, text) is not None


class TestWorkflow:
    def test_name(self):
        assert _workflow()["name"] == "PR Title Check"

    def test_trigger_types(self):
        triggers = _triggers(_workflow())
        assert list(triggers) == ["pull_request_target"]
        assert triggers["pull_request_target"]["types"] == [
            "opened",
            "edited",
            "synchronize",
            "reopened",
        ]

    def test_permissions_read_only(self):
        assert _workflow()["permissions"] == {"pull-requests": "read"}

    def test_job_skips_dependabot(self):
        job = _job(_workflow())
        assert job["name"] == "Validate PR title"
        assert job["runs-on"] == "ubuntu-latest"
        assert job["if"] == "github.event.pull_request.user.login != 'dependabot[bot]'"

    def test_no_checkout_or_run_step(self):
        steps = _job(_workflow())["steps"]
        assert all("run" not in s for s in steps)
        assert all("checkout" not in s.get("uses", "") for s in steps)
        assert "checkout" not in _WORKFLOW.read_text()

    def test_action_and_token(self):
        step = _action_step(_workflow())
        assert step["uses"] == "amannn/action-semantic-pull-request@v6"
        assert step["env"] == {"GITHUB_TOKEN": "${{ secrets.GITHUB_TOKEN }}"}

    def test_types_and_scope(self):
        inputs = _action_step(_workflow())["with"]
        assert inputs["types"].split() == TYPES
        assert inputs["requireScope"] is False

    def test_subject_pattern(self):
        inputs = _action_step(_workflow())["with"]
        assert inputs["subjectPattern"] == SUBJECT
        assert "uppercase" in inputs["subjectPatternError"]

    def test_rule_uses_workflow_values(self):
        inputs = _action_step(_workflow())["with"]
        assert title_ok("feat: add x", inputs["types"].split(), inputs["subjectPattern"])
        assert not title_ok("feat: Add x", inputs["types"].split(), inputs["subjectPattern"])


class TestTitleRule:
    @pytest.mark.parametrize(
        "title",
        [
            "feat: add x",
            "fix(api): read Yahoo's data",
            "feat!: drop py3.11",
            "fix(api)!: change x",
            "ci: add PR title check and Conventional Commits rule (packet 70)",
        ],
    )
    def test_passes(self, title):
        assert title_ok(title)

    @pytest.mark.parametrize(
        "title",
        [
            "Feat: add x",
            "feat: Add x",
            "update readme",
            "feature: add x",
            "feat:add x",
        ],
    )
    def test_fails(self, title):
        assert not title_ok(title)

    @pytest.mark.parametrize("kind", TYPES)
    def test_every_type_passes(self, kind):
        assert title_ok(f"{kind}: do x")


class TestAdversarial:
    def test_dependabot_title_fails_rule(self):
        # The job `if` exists because this title fails the rule.
        assert not title_ok("build(deps-dev): Bump ruff from 0.17.5 to 0.17.6")

    def test_empty_subject_fails(self):
        assert not title_ok("feat: ")

    def test_type_prefix_of_allowed_type_fails(self):
        assert not title_ok("fe: add x")
        assert not title_ok("fixes: add x")

    def test_double_space_after_colon_is_not_rejected_by_header(self):
        # The header keeps the extra space in the subject; a space is not [A-Z], so it passes.
        assert title_ok("feat:  add x")

    def test_uppercase_scope_is_allowed(self):
        assert title_ok("fix(API): read x")


def _section(text: str, heading: str) -> str:
    start = text.index(heading)
    end = text.find("\n## ", start + len(heading))
    return text[start : end if end != -1 else len(text)]


class TestAgentsMd:
    def test_section_before_pr_requirements(self):
        text = _AGENTS.read_text()
        assert text.index("## Commit and PR Title Convention") < text.index("## PR Requirements")

    def test_section_lists_types(self):
        section = _section(_AGENTS.read_text(), "## Commit and PR Title Convention")
        for kind in TYPES:
            assert f"`{kind}`" in section

    def test_section_rules(self):
        section = _section(_AGENTS.read_text(), "## Commit and PR Title Convention")
        for phrase in [
            "Conventional Commits 1.0.0",
            "`<type>(<optional scope>): <subject>`",
            "72 characters",
            "BREAKING CHANGE:",
            "Squash",
            "Dependabot",
        ]:
            assert phrase in section

    def test_pr_requirements_line(self):
        section = _section(_AGENTS.read_text(), "## PR Requirements")
        assert (
            "PR title follows the Commit and PR Title Convention (checked by `PR Title Check`)."
            in section
        )
