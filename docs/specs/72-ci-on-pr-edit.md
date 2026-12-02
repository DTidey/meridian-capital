# Re-run CI When a PR Description Is Edited

**Spec file:** `docs/specs/72-ci-on-pr-edit.md`
**Spec slug:** ci-on-pr-edit
**Status:** Done
**Owner:** DTidey
**Date:** 2026-12-02

## Problem statement
- `.github/workflows/ci.yml` triggers on `pull_request` with no `types` key.
- Without `types`, a `pull_request` workflow runs only on `opened`, `synchronize` and
  `reopened`.
- The `test` job runs `.github/scripts/validate_pr.py`. This script reads the PR body. It checks
  the spec link and the ticked acceptance criteria.
- An edit of the PR body does not start CI. This causes two faults:
  - A green result stays after a user unticks an acceptance criterion or breaks the spec link.
  - A red result stays after a user fixes the body, until the next push.
- Codex found the same fault in a sister repository.
- Goal: CI runs again when a user edits the PR body. The required status check names do not
  change.

## Scope
In scope:
- The `pull_request` trigger in `.github/workflows/ci.yml`.
- `tests/test_ci_workflow.py`: new tests for the CI triggers and the required check name.

Out of scope / non-goals:
- All other workflows, `dependabot.yml` and the repository ruleset.
- `.github/scripts/validate_pr.py`. Its checks do not change.
- The steps, permissions and `push` trigger of `ci.yml`.
- A `concurrency` group to cancel older runs. See the decision log.

## Assumptions
These facts come from GitHub's documentation on 2026-12-02:
- "By default, a workflow only runs when a `pull_request` event's activity type is `opened`,
  `synchronize`, or `reopened`."
  Source: https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows
- The `edited` activity type means: "The title or body of a pull request was edited, or the base
  branch of a pull request was changed."
  Source: https://docs.github.com/en/webhooks/webhook-events-and-payloads#pull_request
- "Workflows will not run on `pull_request` activity if the pull request has a merge conflict."
  This applies to `edited` too. Source: the events page above.
- "A job that is skipped will report its status as "Success". It will not prevent a pull
  request from merging, even if it is a required check."
  Source: https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-jobs-with-conditions
- The event payload holds the current PR body. `validate_pr.py` reads the body from
  `GITHUB_EVENT_PATH`, so a run on `edited` checks the edited body.
- `validate_pr.py` and `ci.yml` do not read the draft state of a PR. A draft PR and a ready PR
  give the same result, so `ready_for_review` is not necessary.

## Proposed behavior / API
### Public interface
- Workflow `CI`, trigger `pull_request`, with `types: [opened, edited, synchronize, reopened]`.
- The job name stays `test`, so the required check stays `CI / test`.

### Inputs / outputs
- Input: a `pull_request` event of type `opened`, `edited`, `synchronize` or `reopened`.
- Output: one full run of the `test` job, with the PR validation, lint, security and tests.
- Error handling: no change. Each failed step fails the job.

### Examples
```text
PR opened                          -> CI runs (as before)
New commit pushed to the PR        -> CI runs (as before)
PR body edited, AC1 unticked       -> CI runs, validation fails, CI / test is red
PR body edited, missing AC ticked  -> CI runs, validation passes, CI / test is green
PR title edited                    -> CI runs (no change in result)
PR base branch changed             -> CI runs on the new diff
Push to main                       -> CI runs (as before)
```

## Acceptance criteria
- AC1: in `.github/workflows/ci.yml`, the `pull_request` trigger has exactly
  `types: [opened, edited, synchronize, reopened]` and no other key.
- AC2: the `ci.yml` triggers are exactly `pull_request` and `push`. The `push` trigger keeps
  `branches: [main]`. No trigger is `pull_request_target`.
- AC3: the workflow name stays `CI` and its only job stays `test`, so the required check name
  `CI / test` does not change. The `test` job has no job-level `if:`, so it never reports a
  skipped success. The PR validation step still runs `.github/scripts/validate_pr.py` on
  `pull_request` events.
- AC4: pytest tests load `ci.yml` with PyYAML and check AC1, AC2 and AC3.
- AC5: at least 3 adversarial tests mutate the real `ci.yml` text and show that the checks
  detect each mutation. The checks pass on the real file. The mutations include:
  - `edited` removed from `types`
  - the `types` key removed, so the default types apply
  - `pull_request` replaced by `pull_request_target`

## Security considerations
- Auth/authz impact: none. Permissions stay `contents: read`. The trigger stays
  `pull_request`, so fork PRs still get a read-only token and no secrets.
- Input handling or injection risk: no new input in a shell. `validate_pr.py` reads the PR body
  from the event file as data. The workflow does not put the body or the title in a `run:`
  step.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none.
- File system access impact: none. The steps do not change.
- Network or external service impact: more CI runs. Each body, title or base-branch edit starts
  one full run. See the decision log for the cost.
- Dependency or supply-chain impact: none. No new action.

## Edge cases
- PyYAML reads the bare key `on` as the boolean `True`. The tests look up both keys.
- A title edit also starts a run. The result does not change, because no CI step reads the
  title. `pr-title-check.yml` checks the title.
- A base-branch change also starts a run. This is correct, because the diff and the list of
  changed files change.
- A PR with a merge conflict does not run on any `pull_request` activity, including `edited`.
- Many fast edits start many runs. The check for the latest commit shows the result of the most
  recent run.

## Test guidance
- AC1 -> `tests/test_ci_workflow.py::TestCiWorkflow::test_pull_request_types`
- AC2 -> `tests/test_ci_workflow.py::TestCiWorkflow::test_trigger_keys_and_push_branches`
- AC3 -> `tests/test_ci_workflow.py::TestCiWorkflow::test_required_check_name`,
  `test_job_has_no_condition`, `test_validation_step`, `test_no_draft_dependency`
- AC4 -> all tests in `tests/test_ci_workflow.py::TestCiWorkflow`
- AC5 -> `tests/test_ci_workflow.py::TestAdversarial`

## Decision log
- 2026-12-02: Run the full `test` job on `edited`. Do not add a separate validate-only job.
  Reasons:
  - A validate-only job with a new name needs a new required check. The task does not allow a
    new required check name.
  - A `test` job that skips on `edited` reports a skipped success under the name `CI / test`.
    A body edit can then hide a failed test run. The tests forbid a job-level `if:`.
  - The full job costs one Ubuntu runner for some minutes. PR body edits are rare in this
    repository. We accept this cost for one simple, correct job.
- 2026-12-02: Do not add `ready_for_review`. No step reads the draft state.
- 2026-12-02: Do not add a `concurrency` group. It is an optimization beyond the scope. It
  also adds cancelled runs to the PR checks.
