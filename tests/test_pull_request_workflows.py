"""Packet 71: auto-approve and Dependabot workflows run on pull_request, not pull_request_target."""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest
import yaml

_ROOT = Path(__file__).resolve().parent.parent
_WORKFLOWS = _ROOT / ".github" / "workflows"
_DEPENDABOT = _WORKFLOWS / "auto-manage-dependabot-prs.yml"
_APPROVE = _WORKFLOWS / "auto-approve-own-prs.yml"

DEPENDABOT_PREFLIGHT_IF = (
    "github.event.pull_request.user.login == 'dependabot[bot]' && "
    "startsWith(github.event.pull_request.head.ref, 'dependabot/')"
)
DEPENDABOT_MANAGE_IF = "needs.preflight.outputs.eligible == 'true'"
APPROVE_IF = (
    "github.event.pull_request.user.login == github.repository_owner && "
    "startsWith(github.event.pull_request.head.ref, 'codex/')"
)
APPROVE_RUN = 'gh pr review "${{ github.event.pull_request.html_url }}" --approve'
MERGE_RUN = 'gh pr merge "${{ github.event.pull_request.html_url }}" --auto --squash'
TOKEN_ENV = {"GH_TOKEN": "${{ github.token }}"}
ALLOWED_ROOT_FILES = [
    "pyproject.toml",
    "requirements.in",
    "requirements.txt",
    "requirements-dev.in",
    "requirements-dev.txt",
]


def _load(text: str) -> dict:
    return yaml.safe_load(text)


def _triggers(wf: dict) -> dict:
    # PyYAML (YAML 1.1) reads the bare key `on` as the boolean True.
    on = wf.get("on", wf.get(True))
    if isinstance(on, str):
        return {on: None}
    if isinstance(on, list):
        return dict.fromkeys(on)
    return on or {}


def uses_pull_request_target(wf: dict) -> bool:
    return "pull_request_target" in _triggers(wf)


def _steps(wf: dict) -> list[dict]:
    return [step for job in wf["jobs"].values() for step in job.get("steps", [])]


def checks_out_code(wf: dict) -> bool:
    return any("checkout" in step.get("uses", "") for step in _steps(wf))


def _workflow_files() -> list[Path]:
    return sorted([*_WORKFLOWS.glob("*.yml"), *_WORKFLOWS.glob("*.yaml")])


# --- Dependabot changed-files filter: the github-script JS, evaluated in Python -------------

SET_OUTPUT = 'core.setOutput("eligible", eligible ? "true" : "false");'
# JS tokens the predicate may use, and their Python form. Any other syntax fails to parse.
_JS_TO_PY = [("&&", " and "), ("||", " or "), ("({ filename }) =>", "lambda filename:")]
_SAFE_NODES = (
    ast.Expression,
    ast.BoolOp,
    ast.And,
    ast.Or,
    ast.Compare,
    ast.Gt,
    ast.Attribute,
    ast.Name,
    ast.Load,
    ast.Call,
    ast.Lambda,
    ast.arguments,
    ast.arg,
    ast.Constant,
)
# (case name, changed files, expected eligibility)
FILTER_CASES = [
    ("all allowed", ["requirements.txt", "requirements-dev.txt", "pyproject.toml"], True),
    ("workflow yml and yaml", [".github/workflows/ci.yml", ".github/workflows/x.yaml"], True),
    ("empty", [], False),
    ("one forbidden", ["run_all.py"], False),
    ("mixed allowed and forbidden", ["requirements.txt", "run_all.py"], False),
    ("non-yaml under workflows", [".github/workflows/notes.md"], False),
    ("nested requirements", ["docs/requirements.txt"], False),
    ("other .github path", [".github/scripts/validate_pr.py"], False),
]


class _JSStr(str):
    def startsWith(self, prefix: str) -> bool:  # noqa: N802 - JS method name
        return self.startswith(prefix)

    def endsWith(self, suffix: str) -> bool:  # noqa: N802 - JS method name
        return self.endswith(suffix)


class _JSSet(frozenset):
    def has(self, item: str) -> bool:
        return item in self


class _JSFiles(list):
    @property
    def length(self) -> int:
        return len(self)

    def every(self, pred) -> bool:
        return all(pred(_JSStr(name)) for name in self)

    def some(self, pred) -> bool:
        return any(pred(_JSStr(name)) for name in self)


def _filter_script(text: str) -> str:
    return _load(text)["jobs"]["preflight"]["steps"][0]["with"]["script"]


def allowed_root_files(script: str) -> set[str]:
    match = re.search(r"const allowedRootFiles = new Set\(\[(.*?)\]\);", script, re.S)
    assert match, "allowedRootFiles literal not found"
    return set(re.findall(r'"([^"]*)"', match.group(1)))


def eligibility_predicate(script: str):
    match = re.search(r"const eligible =(.*?);", script, re.S)
    assert match, "eligible expression not found"
    expr = " ".join(match.group(1).split())
    for js, py in _JS_TO_PY:
        expr = expr.replace(js, py)
    tree = ast.parse(expr, mode="eval")
    for node in ast.walk(tree):
        assert isinstance(node, _SAFE_NODES), f"unexpected syntax: {type(node).__name__}"
    code = compile(tree, "<eligible>", "eval")
    allowed = _JSSet(allowed_root_files(script))
    return lambda names: eval(  # nosec B307 - AST checked against a whitelist above
        # Globals, not locals: the arrow-function lambda must see these names.
        code,
        {"__builtins__": {}, "files": _JSFiles(names), "allowedRootFiles": allowed},
    )


def filter_violations(text: str) -> list[str]:
    """Return the names of the filter checks that the workflow text fails."""
    script = _filter_script(text)
    failed = []
    if allowed_root_files(script) != set(ALLOWED_ROOT_FILES):
        failed.append("exact allowlist")
    if SET_OUTPUT not in script:
        failed.append("output")
    eligible = eligibility_predicate(script)
    failed += [name for name, files, want in FILTER_CASES if eligible(files) is not want]
    return failed


def _mutate(text: str, old: str, new: str) -> str:
    assert text.count(old) == 1, f"mutation target not found once: {old!r}"
    return text.replace(old, new)


class TestDependabotWorkflow:
    def _wf(self) -> dict:
        return _load(_DEPENDABOT.read_text())

    def test_trigger_types_and_branches(self):
        triggers = _triggers(self._wf())
        assert list(triggers) == ["pull_request"]
        assert triggers["pull_request"] == {
            "types": ["opened", "reopened", "synchronize", "ready_for_review"],
            "branches": ["main"],
        }

    def test_permissions(self):
        assert self._wf()["permissions"] == {"contents": "write", "pull-requests": "write"}

    def test_job_conditions(self):
        jobs = self._wf()["jobs"]
        assert list(jobs) == ["preflight", "auto-manage"]
        assert jobs["preflight"]["if"] == DEPENDABOT_PREFLIGHT_IF
        assert jobs["auto-manage"]["needs"] == "preflight"
        assert jobs["auto-manage"]["if"] == DEPENDABOT_MANAGE_IF

    def test_filter_step(self):
        steps = self._wf()["jobs"]["preflight"]["steps"]
        assert len(steps) == 1
        assert steps[0]["id"] == "filter"
        assert steps[0]["uses"] == "actions/github-script@v9"
        assert SET_OUTPUT in steps[0]["with"]["script"]

    def test_exact_allowlist(self):
        script = _filter_script(_DEPENDABOT.read_text())
        assert allowed_root_files(script) == set(ALLOWED_ROOT_FILES)

    @pytest.mark.parametrize(
        ("name", "files", "want"), FILTER_CASES, ids=[c[0] for c in FILTER_CASES]
    )
    def test_filter_eligibility(self, name, files, want):
        eligible = eligibility_predicate(_filter_script(_DEPENDABOT.read_text()))
        assert eligible(files) is want

    def test_real_workflow_has_no_filter_violations(self):
        assert filter_violations(_DEPENDABOT.read_text()) == []

    def test_approve_and_merge_steps(self):
        steps = self._wf()["jobs"]["auto-manage"]["steps"]
        assert [s["run"] for s in steps] == [APPROVE_RUN, MERGE_RUN]
        assert all(s["env"] == TOKEN_ENV for s in steps)

    def test_no_checkout(self):
        assert not checks_out_code(self._wf())
        assert "checkout" not in _DEPENDABOT.read_text()


class TestAutoApproveWorkflow:
    def _wf(self) -> dict:
        return _load(_APPROVE.read_text())

    def test_trigger_and_branches(self):
        triggers = _triggers(self._wf())
        assert list(triggers) == ["pull_request"]
        assert triggers["pull_request"] == {"branches": ["main"]}

    def test_permissions(self):
        assert self._wf()["permissions"] == {"pull-requests": "write"}

    def test_job_condition(self):
        jobs = self._wf()["jobs"]
        assert list(jobs) == ["auto-approve"]
        assert jobs["auto-approve"]["if"] == APPROVE_IF

    def test_approve_step(self):
        steps = self._wf()["jobs"]["auto-approve"]["steps"]
        assert [s["run"] for s in steps] == [APPROVE_RUN]
        assert steps[0]["env"] == TOKEN_ENV

    def test_no_checkout(self):
        assert not checks_out_code(self._wf())
        assert "checkout" not in _APPROVE.read_text()


class TestRepoWide:
    def test_workflow_files_found(self):
        names = {p.name for p in _workflow_files()}
        assert {_DEPENDABOT.name, _APPROVE.name} <= names

    @pytest.mark.parametrize("path", _workflow_files(), ids=lambda p: p.name)
    def test_no_pull_request_target(self, path):
        assert not uses_pull_request_target(_load(path.read_text()))


class TestAdversarial:
    @pytest.mark.parametrize("path", [_DEPENDABOT, _APPROVE], ids=lambda p: p.name)
    def test_reverted_trigger_is_detected(self, path):
        text = path.read_text().replace("  pull_request:", "  pull_request_target:", 1)
        assert uses_pull_request_target(_load(text))

    @pytest.mark.parametrize(
        "text",
        [
            "on: pull_request_target\njobs: {}\n",
            "on: [push, pull_request_target]\njobs: {}\n",
            "on:\n  push:\n  pull_request_target:\n    branches: [main]\njobs: {}\n",
        ],
    )
    def test_pull_request_target_in_any_trigger_form(self, text):
        assert uses_pull_request_target(_load(text))

    def test_pull_request_alone_passes(self):
        assert not uses_pull_request_target(_load("on: [push, pull_request]\njobs: {}\n"))

    def test_added_checkout_step_is_detected(self):
        text = _APPROVE.read_text().replace(
            "    steps:\n",
            "    steps:\n      - uses: actions/checkout@v7\n",
            1,
        )
        assert checks_out_code(_load(text))

    def test_lost_owner_condition_is_detected(self):
        text = _APPROVE.read_text().replace(
            "github.event.pull_request.user.login == github.repository_owner &&\n      ", "", 1
        )
        assert _load(text)["jobs"]["auto-approve"]["if"] != APPROVE_IF

    def test_lost_dependabot_condition_is_detected(self):
        wf = _load(_DEPENDABOT.read_text())
        del wf["jobs"]["preflight"]["if"]
        assert wf["jobs"]["preflight"].get("if") != DEPENDABOT_PREFLIGHT_IF

    def test_added_forbidden_path_is_detected(self):
        text = _mutate(
            _DEPENDABOT.read_text(),
            '"pyproject.toml",\n',
            '"pyproject.toml",\n              "run_all.py",\n',
        )
        assert filter_violations(text) == [
            "exact allowlist",
            "one forbidden",
            "mixed allowed and forbidden",
        ]

    def test_every_changed_to_some_is_detected(self):
        text = _mutate(_DEPENDABOT.read_text(), "files.every(", "files.some(")
        assert filter_violations(text) == ["mixed allowed and forbidden"]

    def test_removed_yaml_extension_check_is_detected(self):
        text = _mutate(
            _DEPENDABOT.read_text(),
            '(filename.startsWith(".github/workflows/") &&\n'
            '                  (filename.endsWith(".yml") || filename.endsWith(".yaml")))',
            'filename.startsWith(".github/workflows/")',
        )
        assert filter_violations(text) == ["non-yaml under workflows"]

    def test_removed_empty_list_guard_is_detected(self):
        text = _mutate(_DEPENDABOT.read_text(), "files.length > 0 &&\n", "")
        assert filter_violations(text) == ["empty"]

    def test_unknown_js_syntax_fails_closed(self):
        text = _mutate(_DEPENDABOT.read_text(), "files.length > 0 &&", "!files.x &&")
        with pytest.raises(SyntaxError):
            filter_violations(text)

    def test_widened_permissions_are_detected(self):
        text = _APPROVE.read_text().replace(
            "  pull-requests: write\n", "  pull-requests: write\n  contents: write\n", 1
        )
        assert _load(text)["permissions"] != {"pull-requests": "write"}
