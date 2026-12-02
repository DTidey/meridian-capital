## Spec

- Spec: `docs/specs/72-ci-on-pr-edit.md`
- Test plan: `docs/test-plans/72-ci-on-pr-edit.md`
- PR draft path: `.ai/pr-description/72-ci-on-pr-edit.md`

## Summary

PR title: `ci: re-run ci when a pr description is edited`

`validate_pr.py` checks the PR body in the `CI / test` job. Before this PR, an edit of the PR
body did not start CI:
- A green result stayed after a user unticked an acceptance criterion.
- A red result stayed after a user fixed the body, until the next push.

This PR changes one line and adds tests:
- `.github/workflows/ci.yml`: the `pull_request` trigger gets
  `types: [opened, edited, synchronize, reopened]`. The `push` trigger, permissions and steps
  do not change.
- `tests/test_ci_workflow.py`: 16 tests for the trigger types, the push branches and the
  required check name `CI / test`, plus adversarial mutations.

Design: the full `test` job runs on `edited`. We did not add a separate validate-only job:
- A new job name needs a new required check.
- A `test` job that skips on `edited` reports a skipped success. A body edit can then hide a
  red run.

GitHub documentation: the `edited` type also fires on title edits and base-branch changes. The
extra runs cost one runner for some minutes each, and body edits are rare.

No step reads the draft state of a PR, so `ready_for_review` is not necessary.

## Acceptance Criteria

- [x] AC1: the `pull_request` trigger has exactly
  `types: [opened, edited, synchronize, reopened]`.
- [x] AC2: the triggers are exactly `pull_request` and `push`, with `push` on `branches: [main]`.
  No trigger is `pull_request_target`.
- [x] AC3: the workflow name stays `CI` and its only job stays `test`, with no job-level `if:`.
  The validation step still runs `validate_pr.py` on `pull_request` events.
- [x] AC4: pytest tests load `ci.yml` with PyYAML and check AC1, AC2 and AC3.
- [x] AC5: adversarial tests detect these mutations of the real `ci.yml`:
  - `edited` removed
  - `types` removed, so the default types apply
  - `pull_request` replaced by `pull_request_target`
  - a renamed job, a skip on `edited` and a widened push branch list

## Security Review

- [x] Security considerations reviewed in `docs/specs/72-ci-on-pr-edit.md`:
  - Permissions stay `contents: read`. The trigger stays `pull_request`, so fork PRs still get
    a read-only token and no secrets.
  - No `run:` step uses the PR body or title. `validate_pr.py` reads the body from the event
    file as data.
  - No new action and no new secret.

## Validation

- `make lint`: pass
- `make test`: 1984 passed
- `make security`: bandit clean, pip-audit "No known vulnerabilities found"
- `.github/scripts/validate_pr.py` with this draft as the PR body: "PR validation passed."
  With AC1 unticked, it fails with the missing AC1 error.
- Before the `ci.yml` change, 9 of the 16 new tests failed. After it, all 16 pass.
- Each mutation, applied to the real `ci.yml`, failed `TestCiWorkflow`. The test plan lists the
  failed tests for each mutation.

## Risks and follow-ups

- Title edits and base-branch changes also start a full run. This costs runner minutes but does
  not change the result of a title edit.
- Many fast edits start many runs. A `concurrency` group can cancel older runs. This PR does
  not add one.
- A PR with a merge conflict does not run on any `pull_request` activity, including `edited`.
- The tests check the workflow file only. The first PR body edit after merge is the first live
  run.
