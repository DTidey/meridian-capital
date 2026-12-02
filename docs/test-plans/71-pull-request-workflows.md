# Test Plan: pull-request-workflows

Path: `docs/test-plans/71-pull-request-workflows.md`

## What changed
- `.github/workflows/auto-manage-dependabot-prs.yml`: trigger `pull_request`, not
  `pull_request_target`, plus one comment line.
- `.github/workflows/auto-approve-own-prs.yml`: trigger `pull_request`, not
  `pull_request_target`, plus one comment line.
- `tests/test_pull_request_workflows.py`: new tests (42).

## Acceptance criteria coverage
- AC1: `TestDependabotWorkflow::test_trigger_types_and_branches`,
  `TestDependabotWorkflow::test_permissions`, `TestDependabotWorkflow::test_job_conditions`,
  `TestDependabotWorkflow::test_filter_step`,
  `TestDependabotWorkflow::test_approve_and_merge_steps`,
  `TestDependabotWorkflow::test_no_checkout`
- AC2: `TestAutoApproveWorkflow::test_trigger_and_branches`,
  `TestAutoApproveWorkflow::test_permissions`, `TestAutoApproveWorkflow::test_job_condition`,
  `TestAutoApproveWorkflow::test_approve_step`, `TestAutoApproveWorkflow::test_no_checkout`
- AC3: `TestRepoWide::test_workflow_files_found`, `TestRepoWide::test_no_pull_request_target`
  (one case for each workflow file)
- AC4: all tests load the workflows with `yaml.safe_load`. Filter tests:
  - `TestDependabotWorkflow::test_exact_allowlist`: the allowed root files are exactly
    `pyproject.toml`, `requirements.in`, `requirements.txt`, `requirements-dev.in` and
    `requirements-dev.txt`.
  - `TestDependabotWorkflow::test_filter_eligibility`: 8 file lists (see below).
  - `TestDependabotWorkflow::test_real_workflow_has_no_filter_violations`
- AC5: `TestAdversarial` (see below).
- AC6: a repository search for `pull_request_target`, outside `.venv` and `.git`. The only
  matches are packet 70 docs, `log/changelog-2026-12-01.md` and this packet. They describe
  `pr-title-check.yml` or the move away from `pull_request_target`. No match describes the two
  workflows as `pull_request_target`.

## Filter cases
The tests read the `const eligible = ...;` expression from the workflow and evaluate it in
Python. Expected results:

| Case | Changed files | Eligible |
|---|---|---|
| all allowed | `requirements.txt`, `requirements-dev.txt`, `pyproject.toml` | yes |
| workflow yml and yaml | `.github/workflows/ci.yml`, `.github/workflows/x.yaml` | yes |
| empty | none | no |
| one forbidden | `run_all.py` | no |
| mixed allowed and forbidden | `requirements.txt`, `run_all.py` | no |
| non-yaml under workflows | `.github/workflows/notes.md` | no |
| nested requirements | `docs/requirements.txt` | no |
| other .github path | `.github/scripts/validate_pr.py` | no |

## Edge cases
- From spec:
  - PyYAML reads the bare key `on` as `True`. `_triggers` looks up both keys.
  - A trigger can be a string, a list or a mapping. `_triggers` reads all three forms.
  - The JS-to-Python translation accepts only a fixed set of syntax nodes.
- Additional adversarial cases (`TestAdversarial`):
  - The real workflow text with `pull_request` changed back to `pull_request_target` is
    detected, for both files (`test_reverted_trigger_is_detected`).
  - `pull_request_target` as a string, in a list and in a mapping is detected
    (`test_pull_request_target_in_any_trigger_form`).
  - `on: [push, pull_request]` is not a false positive (`test_pull_request_alone_passes`).
  - An added `actions/checkout@v7` step is detected (`test_added_checkout_step_is_detected`).
  - A lost owner check in the auto-approve `if:` is detected
    (`test_lost_owner_condition_is_detected`).
  - A deleted preflight `if:` in the Dependabot workflow is detected
    (`test_lost_dependabot_condition_is_detected`).
  - An added `contents: write` in the auto-approve permissions is detected
    (`test_widened_permissions_are_detected`).
  - `run_all.py` added to the allowlist fails the exact allowlist, "one forbidden" and "mixed
    allowed and forbidden" (`test_added_forbidden_path_is_detected`).
  - `files.every` changed to `files.some` fails "mixed allowed and forbidden"
    (`test_every_changed_to_some_is_detected`).
  - The `.yml` / `.yaml` check removed fails "non-yaml under workflows"
    (`test_removed_yaml_extension_check_is_detected`).
  - The `files.length > 0` guard removed fails "empty"
    (`test_removed_empty_list_guard_is_detected`).
  - An unknown JS operator (`!`) raises `SyntaxError`, so the check fails closed
    (`test_unknown_js_syntax_fails_closed`).

## Notes
- Before the trigger change, 4 tests failed:
  - `TestDependabotWorkflow::test_trigger_types_and_branches`
  - `TestAutoApproveWorkflow::test_trigger_and_branches`
  - both `TestRepoWide::test_no_pull_request_target` cases
- After the change, all 42 tests pass.
- Each filter mutation was also applied to the real workflow file, and the tests outside
  `TestAdversarial` ran against it. Then the file was restored. Failed tests:
  - added forbidden path: `test_exact_allowlist`, `test_filter_eligibility[one forbidden]`,
    `test_filter_eligibility[mixed allowed and forbidden]`,
    `test_real_workflow_has_no_filter_violations`
  - `every` to `some`: `test_filter_eligibility[mixed allowed and forbidden]`,
    `test_real_workflow_has_no_filter_violations`
  - `.yml` / `.yaml` check removed: `test_filter_eligibility[non-yaml under workflows]`,
    `test_real_workflow_has_no_filter_violations`
  - empty-list guard removed: `test_filter_eligibility[empty]`,
    `test_real_workflow_has_no_filter_violations`
- The tests check the workflow files only. The real runs happen on GitHub. The first
  Dependabot PR and the first owner PR from a `codex/` branch after merge are the first live
  runs.

## Commands
```bash
make lint
make test
make security
```
