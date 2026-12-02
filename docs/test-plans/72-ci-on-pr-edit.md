# Test Plan: ci-on-pr-edit

Path: `docs/test-plans/72-ci-on-pr-edit.md`

## What changed
- `.github/workflows/ci.yml`: the `pull_request` trigger gets
  `types: [opened, edited, synchronize, reopened]`.
- `tests/test_ci_workflow.py`: new tests (16). The file uses the helpers `_load`, `_triggers`
  and `_mutate` from `tests/test_pull_request_workflows.py`.

## Acceptance criteria coverage
- AC1: `TestCiWorkflow::test_pull_request_types`
- AC2: `TestCiWorkflow::test_trigger_keys_and_push_branches`. The packet 71 test
  `tests/test_pull_request_workflows.py::TestRepoWide::test_no_pull_request_target[ci.yml]`
  also covers `pull_request_target`.
- AC3:
  - `TestCiWorkflow::test_required_check_name`: workflow name `CI`, only job `test`.
  - `TestCiWorkflow::test_job_has_no_condition`: no job-level `if:`.
  - `TestCiWorkflow::test_validation_step`: the step runs `validate_pr.py` with
    `if: github.event_name == 'pull_request'`.
  - `TestCiWorkflow::test_no_draft_dependency`: `ci.yml` has no `draft` text, and
    `validate_pr.py` does not read the `draft` payload key.
- AC4: all tests in `TestCiWorkflow` load `ci.yml` with `yaml.safe_load`.
  `TestCiWorkflow::test_real_workflow_has_no_trigger_violations` runs all rules at once.
- AC5: `TestAdversarial` (see below).

## Edge cases
- From spec:
  - PyYAML reads the bare key `on` as `True`. `_triggers` looks up both keys.
  - A title edit or a base-branch change also starts a run. No test is necessary, because the
    trigger has no filter for these cases.
- Additional adversarial cases (`TestAdversarial`). Each test mutates the real `ci.yml` text
  and expects an exact list of failed rules from `trigger_violations`:
  - `edited` removed from `types` -> `pull_request types`
    (`test_edited_removed_is_detected`).
  - The `types` line removed, so the default types apply -> `pull_request types`
    (`test_types_removed_is_detected`).
  - `pull_request` replaced by `pull_request_target` -> `trigger keys`, `pull_request types`
    (`test_pull_request_target_is_detected`).
  - `edited` replaced by `ready_for_review` -> `pull_request types`
    (`test_ready_for_review_only_swap_is_detected`).
  - `push` branches widened to `[main, dev]` -> `push branches`
    (`test_push_branch_changed_is_detected`).
  - Job `test` renamed to `validate` -> `required check name`
    (`test_renamed_job_is_detected`).
  - Job-level `if: github.event.action != 'edited'` added -> `job condition`
    (`test_skip_on_edited_is_detected`). A skipped required job reports success, so this
    mutation can hide a red run.
  - `on: [pull_request, push]` and `on: pull_request` have no `types`, so both fail
    `pull_request types` (`test_short_trigger_forms_are_detected`).

## Notes
- Before the `ci.yml` change, 9 of the 16 new tests failed:
  - `test_pull_request_types` and `test_real_workflow_has_no_trigger_violations`
  - `test_no_draft_dependency`, from a first version that also matched "PR draft" file names.
    The test now matches only the `draft` payload key.
  - 6 adversarial tests, because their mutation target or their expected list needs the fixed
    file.
- After the change, all 16 tests pass.
- Each mutation was also applied to the real `ci.yml`. Then `TestCiWorkflow` ran against it,
  and the file was restored from a copy. Failed tests:
  - `edited` removed: `test_pull_request_types`, `test_real_workflow_has_no_trigger_violations`
  - `types` removed: `test_pull_request_types`, `test_real_workflow_has_no_trigger_violations`
  - `pull_request_target`: `test_pull_request_types`, `test_trigger_keys_and_push_branches`,
    `test_real_workflow_has_no_trigger_violations`
  - skip on `edited`: `test_job_has_no_condition`,
    `test_real_workflow_has_no_trigger_violations`
  - job renamed: `test_required_check_name`, `test_job_has_no_condition`,
    `test_validation_step`, `test_real_workflow_has_no_trigger_violations`
  - push branch widened: `test_trigger_keys_and_push_branches`,
    `test_real_workflow_has_no_trigger_violations`
- The tests check the workflow file only. The first PR body edit after merge is the first live
  run.

## Commands
```bash
make lint
make test
make security
```
