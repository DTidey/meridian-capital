## Spec

- Spec: `docs/specs/70-conventional-commits.md`
- Test plan: `docs/test-plans/70-conventional-commits.md`
- PR draft path: `.ai/pr-description/70-conventional-commits.md`

## Summary

PR title: `ci: add PR title check and Conventional Commits rule (packet 70)`

Adopts Conventional Commits 1.0.0 for commit messages and PR titles, and checks PR titles in CI.

- `AGENTS.md`: new section `## Commit and PR Title Convention` before `## PR Requirements`:
  - the header format and the 11 allowed types
  - the subject rules and the 72-character header limit
  - breaking changes, the optional body, squash merges and the Dependabot exemption
- `AGENTS.md` `## PR Requirements`: one new line that points to the convention.
- New workflow `.github/workflows/pr-title-check.yml` (`PR Title Check`):
  - `pull_request` on opened, edited, synchronize and reopened
  - top-level `permissions: pull-requests: read`, no checkout step
  - skips Dependabot PRs
  - uses `amannn/action-semantic-pull-request@v6` (latest major, v6.1.4)
- `tests/test_pr_title_check.py`: tests for the workflow, the title rule and `AGENTS.md`.

The check is not a required status. `## GitHub Enforcement` does not change.

## Acceptance Criteria

- [x] AC1: `AGENTS.md` has the `## Commit and PR Title Convention` section before
  `## PR Requirements`, and the new `## PR Requirements` line.
- [x] AC2: `.github/workflows/pr-title-check.yml` has the trigger, permissions, Dependabot skip,
  action, types, `requireScope: false` and subject pattern from the spec. It has no checkout
  step.
- [x] AC3: pytest tests load the workflow with PyYAML and check every AC2 item.
- [x] AC4: pytest tests apply the title rule with Python `re`, and the 8 example titles give the
  stated result.
- [x] AC5: a pytest test checks the `AGENTS.md` section, its 11 types and the new
  `## PR Requirements` line.

## Security Review

- [x] Security considerations reviewed in `docs/specs/70-conventional-commits.md`:
  - `pull_request` trigger, not `pull_request_target`, with the token limited to
    `pull-requests: read`
  - no checkout step, no `run:` step, and the PR title is not put in a script
  - one new third-party action, pinned to the major tag `v6`

## Validation

- `make lint`: pass
- `make test`: 1926 passed
- `make security`: bandit clean, pip-audit "No known vulnerabilities found"
- `.github/scripts/validate_pr.py` with this draft as the PR body: "PR validation passed."
- Before the implementation, 13 of the 39 new tests failed. After it, all 39 pass.
- Before the trigger change, `test_trigger_types` failed. After it, all 39 pass.

## Risks and follow-ups

- The tests model the action with Python `re`. The real action runs only on GitHub. This PR is
  the first live run.
- The major tag `v6` can move. Dependabot updates GitHub Actions. A commit SHA pin is stricter.
- `PR Title Check` is not a required status. The owner can add it in the GitHub ruleset.
- `pull_request` runs the workflow file from the PR, so this PR checks its own title.
- A PR can change the workflow and so its own check. The check enforces a format. It is not a
  security control.
