"""Packet 72: CI re-runs when a PR description is edited; the required check name stays."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from tests.test_pull_request_workflows import _load, _mutate, _triggers

_ROOT = Path(__file__).resolve().parent.parent
_CI = _ROOT / ".github" / "workflows" / "ci.yml"
_VALIDATOR = _ROOT / ".github" / "scripts" / "validate_pr.py"

PR_TYPES = ["opened", "edited", "synchronize", "reopened"]
VALIDATE_IF = "github.event_name == 'pull_request'"
VALIDATE_RUN = "python .github/scripts/validate_pr.py"


def trigger_violations(text: str) -> list[str]:
    """Return the names of the CI trigger and check-name rules that the workflow text fails."""
    wf = _load(text)
    triggers = _triggers(wf)
    jobs = wf.get("jobs", {})
    failed = []
    if list(triggers) != ["pull_request", "push"]:
        failed.append("trigger keys")
    if triggers.get("pull_request") != {"types": PR_TYPES}:
        failed.append("pull_request types")
    if triggers.get("push") != {"branches": ["main"]}:
        failed.append("push branches")
    if wf.get("name") != "CI" or list(jobs) != ["test"]:
        failed.append("required check name")
    if "if" in jobs.get("test", {}):
        failed.append("job condition")
    return failed


class TestCiWorkflow:
    def _wf(self) -> dict:
        return _load(_CI.read_text())

    def test_pull_request_types(self):
        assert _triggers(self._wf())["pull_request"] == {"types": PR_TYPES}

    def test_trigger_keys_and_push_branches(self):
        triggers = _triggers(self._wf())
        assert list(triggers) == ["pull_request", "push"]
        assert triggers["push"] == {"branches": ["main"]}

    def test_required_check_name(self):
        wf = self._wf()
        assert wf["name"] == "CI"
        assert list(wf["jobs"]) == ["test"]

    def test_job_has_no_condition(self):
        # A skipped required job reports success, so a body edit could hide a red run.
        assert "if" not in self._wf()["jobs"]["test"]

    def test_validation_step(self):
        steps = self._wf()["jobs"]["test"]["steps"]
        [step] = [s for s in steps if VALIDATE_RUN in s.get("run", "")]
        assert step["if"] == VALIDATE_IF

    def test_no_draft_dependency(self):
        # Neither file reads the payload's draft flag, so ready_for_review is not needed.
        # ("draft" elsewhere in the validator means the .ai/pr-description PR draft file.)
        assert "draft" not in _CI.read_text()
        assert not re.search(r"""["']draft["']|\.draft\b""", _VALIDATOR.read_text())

    def test_real_workflow_has_no_trigger_violations(self):
        assert trigger_violations(_CI.read_text()) == []


class TestAdversarial:
    def test_edited_removed_is_detected(self):
        text = _mutate(_CI.read_text(), "opened, edited, synchronize", "opened, synchronize")
        assert trigger_violations(text) == ["pull_request types"]

    def test_types_removed_is_detected(self):
        text = _mutate(
            _CI.read_text(),
            "  pull_request:\n    types: [opened, edited, synchronize, reopened]\n",
            "  pull_request:\n",
        )
        assert trigger_violations(text) == ["pull_request types"]

    def test_pull_request_target_is_detected(self):
        text = _mutate(_CI.read_text(), "  pull_request:\n", "  pull_request_target:\n")
        assert trigger_violations(text) == ["trigger keys", "pull_request types"]

    def test_ready_for_review_only_swap_is_detected(self):
        text = _mutate(_CI.read_text(), "edited", "ready_for_review")
        assert trigger_violations(text) == ["pull_request types"]

    def test_push_branch_changed_is_detected(self):
        text = _mutate(_CI.read_text(), "branches: [main]", "branches: [main, dev]")
        assert trigger_violations(text) == ["push branches"]

    def test_renamed_job_is_detected(self):
        text = _mutate(_CI.read_text(), "\n  test:\n", "\n  validate:\n")
        assert trigger_violations(text) == ["required check name"]

    def test_skip_on_edited_is_detected(self):
        text = _mutate(
            _CI.read_text(),
            "\n  test:\n",
            "\n  test:\n    if: github.event.action != 'edited'\n",
        )
        assert trigger_violations(text) == ["job condition"]

    @pytest.mark.parametrize(
        "text",
        [
            "name: CI\non: [pull_request, push]\njobs:\n  test: {}\n",
            "name: CI\non: pull_request\njobs:\n  test: {}\n",
        ],
        ids=["list form", "string form"],
    )
    def test_short_trigger_forms_are_detected(self, text):
        assert "pull_request types" in trigger_violations(text)
