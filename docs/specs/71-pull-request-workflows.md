# Run the Auto-Approve and Dependabot Workflows on pull_request

**Spec file:** `docs/specs/71-pull-request-workflows.md`
**Spec slug:** pull-request-workflows
**Status:** Done
**Owner:** DTidey
**Date:** 2026-12-01

## Problem statement
- From 2026-12-02, GitHub Actions blocks `pull_request_target` by default in public
  repositories. Only an Actions event policy that allows the event can unblock it.
  Source: https://github.blog/changelog/2026-11-02-pull_request_target-blocked-by-default-december-2/
- DTidey/meridian-capital is a public repository.
- Two workflows still use `pull_request_target`:
  - `.github/workflows/auto-manage-dependabot-prs.yml` approves eligible Dependabot PRs and
    enables squash auto-merge.
  - `.github/workflows/auto-approve-own-prs.yml` approves the owner's PRs from `codex/`
    branches.
- Without a change, both workflows stop on 2026-12-02.
- Goal: both workflows run on `pull_request` with the same behavior.
- Packet 70 already moved `pr-title-check.yml` to `pull_request`.

## Scope
In scope:
- The trigger key of the two workflows above, plus one comment line in each file.
- `tests/test_pull_request_workflows.py`: tests for the two workflows and a repo-wide
  trigger check.

Out of scope / non-goals:
- `ci.yml`, the CodeQL workflow, `pr-title-check.yml` and `dependabot.yml`.
- Permissions, `if:` conditions, steps or the changed-files allowlist of the two workflows.
- Repository settings. The repository owner changes these.
- Earlier packets. They record history and do not change.

## Assumptions
These facts come from GitHub's documentation on 2026-12-01:
- Dependabot runs on `pull_request` get a read-only `GITHUB_TOKEN` by default. The
  `permissions` key can raise the token. GitHub's own auto-approve and auto-merge examples use
  `on: pull_request` with `gh pr review --approve` and `gh pr merge --auto`.
  Sources:
  - https://docs.github.com/en/code-security/dependabot/troubleshooting-dependabot/troubleshooting-dependabot-on-github-actions
  - https://docs.github.com/en/code-security/dependabot/working-with-dependabot/automating-dependabot-with-github-actions
- Dependabot runs get only Dependabot secrets, not Actions secrets. The two workflows use only
  `github.token`, so this has no effect.
- A PR from a branch in the same repository is not a fork PR. Its token gets the permissions
  that the workflow sets.
- The repository setting "Allow GitHub Actions to create and approve pull requests" controls
  whether `GITHUB_TOKEN` can approve PRs. The setting is on, because the current workflow
  approves PRs.
  Source: https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository
- "Pull request authors cannot approve their own pull requests." The token acts as
  `github-actions[bot]`, not as the PR author, so this rule does not block it.
  Source: https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests/approving-a-pull-request-with-required-reviews
- Under `pull_request`, `GITHUB_SHA` is the PR merge commit, and the run uses the workflow
  file from that commit. Under `pull_request_target`, the run uses the base branch.
  Source: https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows
- Without `types`, `pull_request` and `pull_request_target` both run on `opened`,
  `synchronize` and `reopened`. The auto-approve workflow keeps no `types` key.

## Proposed behavior / API
### Public interface
- Workflow `Auto-manage Dependabot PRs`: trigger `pull_request`, not `pull_request_target`.
- Workflow `Auto-approve maintenance PRs`: trigger `pull_request`, not `pull_request_target`.

### Inputs / outputs
- Input: the `pull_request` event for a PR to `main`.
- Output: the same approval and auto-merge as before, for the same PRs.
- Error handling: no change. A PR that fails an `if:` condition skips the job.

### Examples
```text
Dependabot PR, only requirements.txt changed -> approve, enable squash auto-merge
Dependabot PR, also changes src code         -> preflight warning, no approval
Owner PR from codex/fix-x to main             -> approve
Owner PR from hermes/fix-x to main            -> skipped
Other user PR from codex/fix-x to main        -> skipped
```

## Acceptance criteria
- AC1: `.github/workflows/auto-manage-dependabot-prs.yml` triggers only on `pull_request`.
  The trigger keeps `types: [opened, reopened, synchronize, ready_for_review]` and
  `branches: [main]`. Permissions, both job `if:` conditions, the changed-files allowlist and
  the approve and merge steps do not change. The file has no checkout step.
- AC2: `.github/workflows/auto-approve-own-prs.yml` triggers only on `pull_request` with
  `branches: [main]`. Permissions, the job `if:` condition and the approve step do not change.
  The file has no checkout step.
- AC3: no workflow file in `.github/workflows/` uses `pull_request_target` in any trigger form.
- AC4: pytest tests load the workflows with PyYAML and check every item in AC1, AC2 and AC3.
  For the Dependabot changed-files filter, the tests:
  - check the exact set of allowed root files
  - evaluate the real filter expression in Python on file lists, with no Node.js
  - expect eligible for only allowed files, and not eligible for an empty list, one forbidden
    file, allowed plus forbidden files and a non-YAML file under `.github/workflows/`
- AC5: at least 3 adversarial tests show that the checks detect:
  - a reverted trigger
  - an added checkout step
  - a lost `if:` condition
  - an added forbidden path in the allowlist
  - `files.every` changed to `files.some`
  - a removed `.yml` / `.yaml` check under `.github/workflows/`
- AC6: no doc, `AGENTS.md` text, open spec or test describes these two workflows as
  `pull_request_target`.

## Security considerations
- Auth/authz impact:
  - Under `pull_request`, the run uses the workflow file from the PR merge commit. A PR that
    edits one of these workflows runs its own edited version.
  - Fork PRs get a read-only token, so an edited copy in a fork PR cannot approve or merge.
  - A same-repository branch needs write access. A user with write access can edit the `if:`
    conditions in a PR and so get an approval from `github-actions[bot]`. Under
    `pull_request_target`, the base-branch file ran, and a PR could not change the conditions.
  - We accept this change. The repository owner is the only user with write access. A
    write-access user can already push workflow changes on any branch.
  - Dependabot PRs: the token is read-only by default. The workflow `permissions` key raises it
    to `contents: write` and `pull-requests: write`, as before.
  - The `if:` conditions read the PR author and the head branch from the event payload. A PR
    cannot change these values.
- Input handling or injection risk: no new input. The `run:` steps use only
  `github.event.pull_request.html_url`, which GitHub generates.
- Secrets or credential handling: only the automatic `GITHUB_TOKEN`. No other secret.
- Data exposure or privacy impact: none.
- File system access impact: none. No job checks out code, and no job runs PR code. A test
  fails if a checkout step appears.
- Network or external service impact: no change. The jobs call the GitHub API, as before.
- Dependency or supply-chain impact: none. No new action.
- Security notes for reviewers/testers:
  - If the owner adds actor rules in the Actions workflow execution policies,
    `dependabot[bot]` must be an allowed actor.
  - Source: https://docs.github.com/actions/how-tos/administer/control-workflow-execution

## Edge cases
- PyYAML reads the bare key `on` as the boolean `True`. The tests look up both keys.
- A trigger can be a string, a list or a mapping. The repo-wide check reads all three forms.
- A Dependabot PR for a GitHub Actions bump edits a file in `.github/workflows/`. The run then
  uses the edited file. Dependabot changes only the action version, so the conditions stay.
- The filter is JavaScript in a `github-script` step. The tests translate three JS tokens
  (`&&`, `||` and the arrow function) to Python. The tests then accept only a fixed set of
  Python syntax nodes before they evaluate the expression. Any other JS syntax fails the test.
- A human push to a Dependabot branch: the PR author stays `dependabot[bot]`, so the
  conditions still match. Only write-access users can push to that branch.

## Test guidance
- AC1 -> `tests/test_pull_request_workflows.py::TestDependabotWorkflow`
- AC2 -> `tests/test_pull_request_workflows.py::TestAutoApproveWorkflow`
- AC3 -> `tests/test_pull_request_workflows.py::TestRepoWide`
- AC4 -> `tests/test_pull_request_workflows.py::TestDependabotWorkflow` (filter tests)
- AC5 -> `tests/test_pull_request_workflows.py::TestAdversarial`
- AC6 -> repository search for `pull_request_target`, recorded in the test plan

## Decision log
- 2026-12-01: Use `pull_request`, not an Actions event policy that allows
  `pull_request_target` for these two files. Reasons:
  - GitHub's own Dependabot examples use `pull_request`.
  - `pull_request` needs no repository setting change.
  - The policy keeps a write token on the base-branch context, which GitHub now blocks by
    default.
- 2026-12-01: Keep all permissions, conditions and steps. The task is a trigger change only.
- 2026-12-01: Test the filter by its behavior, not by its text. A text check missed a wider
  filter, as the Codex review found. The tests evaluate the JS in Python, so no Node.js
  dependency is necessary.
- 2026-12-01: Do not edit packet 70 docs. They describe `pr-title-check.yml` correctly and
  record history.
