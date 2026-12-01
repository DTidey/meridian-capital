## Spec

- Spec: `docs/specs/71-pull-request-workflows.md`
- Test plan: `docs/test-plans/71-pull-request-workflows.md`
- PR draft path: `.ai/pr-description/71-pull-request-workflows.md`

## Summary

PR title: `ci: run auto-approve and dependabot workflows on pull_request`

From 2026-12-02, GitHub blocks `pull_request_target` by default in public repositories. This
PR moves the last two workflows that use it to `pull_request`:

- `.github/workflows/auto-manage-dependabot-prs.yml`: trigger `pull_request`. The types,
  branches, permissions, `if:` conditions, changed-files allowlist and steps do not change.
- `.github/workflows/auto-approve-own-prs.yml`: trigger `pull_request`. The branches,
  permissions, `if:` condition and step do not change.
- Each file gets one comment line: the run uses the PR merge commit, so the jobs must never
  fetch or run PR code.
- `tests/test_pull_request_workflows.py`: 42 tests:
  - both workflows and a repo-wide check that no workflow uses `pull_request_target`
  - the Dependabot changed-files filter, evaluated in Python on 8 file lists
  - adversarial mutations of the triggers, steps, conditions, permissions and filter

GitHub documentation confirms that `pull_request` can do both jobs:
- The Dependabot token is read-only by default, and the `permissions` key raises it. GitHub's
  own auto-approve and auto-merge examples use `pull_request`.
- The token acts as `github-actions[bot]`, so it can approve the owner's `codex/` PRs. The
  "Allow GitHub Actions to create and approve pull requests" setting is already on.

## Acceptance Criteria

- [x] AC1: the Dependabot workflow triggers only on `pull_request` with the same types and
  branches. Permissions, conditions, allowlist and steps do not change. No checkout step.
- [x] AC2: the auto-approve workflow triggers only on `pull_request` with the same branches.
  Permissions, condition and step do not change. No checkout step.
- [x] AC3: no workflow file in `.github/workflows/` uses `pull_request_target`.
- [x] AC4: pytest tests load the workflows with PyYAML and check AC1 to AC3. The tests check
  the exact allowlist and evaluate the Dependabot filter on file lists.
- [x] AC5: adversarial tests detect these changes:
  - a reverted trigger
  - an added checkout step
  - a lost `if:` condition
  - an added forbidden path
  - `every` changed to `some`
  - a removed YAML check
- [x] AC6: no doc, `AGENTS.md` text, open spec or test describes these two workflows as
  `pull_request_target`.

## Security Review

- [x] Security considerations reviewed in `docs/specs/71-pull-request-workflows.md`:
  - A same-repository PR now runs its own copy of the workflow, so it can edit the `if:`
    conditions. Only write-access users can push such a branch, and the owner is the only one.
  - Fork PRs get a read-only token, so an edited copy in a fork cannot approve or merge.
  - No checkout step and no run of PR code. A test fails if a checkout step appears.
  - Permissions do not change. No new secret and no new action.

## Validation

- `make lint`: pass
- `make test`: 1968 passed
- `make security`: bandit clean, pip-audit "No known vulnerabilities found"
- `.github/scripts/validate_pr.py` with this draft as the PR body: "PR validation passed."
- Before the trigger change, 4 of the 42 new tests failed. After it, all 42 pass.
- Each filter mutation, applied to the real workflow file, failed the filter tests. The test
  plan lists the failed tests for each mutation.

## Risks and follow-ups

- The tests check the workflow files only. The first Dependabot PR and the first owner PR from
  a `codex/` branch after merge are the first live runs.
- This PR comes from a `hermes/` branch, so the auto-approve workflow skips it.
- If the owner adds actor rules to the Actions workflow execution policies, `dependabot[bot]`
  must be an allowed actor.
