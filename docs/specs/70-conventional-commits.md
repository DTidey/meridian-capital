# Conventional Commits for Commit Messages and PR Titles

**Spec file:** `docs/specs/70-conventional-commits.md`
**Spec slug:** conventional-commits
**Status:** Done
**Owner:** DTidey
**Date:** 2026-12-01

## Problem statement
- The repository has no written rule for commit messages or PR titles.
- Recent commits on `main` mostly use Conventional Commits, but Dependabot and some manual
  commits do not.
- `main` uses squash merges. The PR title becomes the commit subject on `main`. A bad PR title
  gives a bad history line, and no check catches it.
- Goal: adopt Conventional Commits 1.0.0 (https://www.conventionalcommits.org/en/v1.0.0/) for
  commit messages and PR titles, and check PR titles in CI.

## Scope
In scope:
- `AGENTS.md`: a new section `## Commit and PR Title Convention` before `## PR Requirements`,
  and one new line in `## PR Requirements`.
- `.github/workflows/pr-title-check.yml`: a new workflow that checks the PR title.
- `tests/test_pr_title_check.py`: tests for the workflow, the title rule and `AGENTS.md`.

Out of scope / non-goals:
- A required status check for `PR Title Check`. The repository owner decides this in the GitHub
  ruleset. `## GitHub Enforcement` in `AGENTS.md` does not change.
- A local commit-msg hook (for example, commitlint in pre-commit).
- Changes to the CI, CodeQL, auto-approve or Dependabot workflows, or to `dependabot.yml`.
- Rewriting old commits.

## Assumptions
- `amannn/action-semantic-pull-request` v6 is the latest major release (v6.1.4 on 2026-12-01).
  The workflow pins the major tag `v6`, as `ci.yml` pins `actions/checkout@v7`.
- The action sets no `headerPattern`, so its parser uses the Conventional Commits preset
  pattern `^(\w*)(?:\((.*)\))?!?: (.*)$`. The action then checks the type against `types`
  and the subject against `subjectPattern`.
- Dependabot PR titles have the form `build(deps): Bump x from 1 to 2`. The subject starts with
  `Bump` (upper case), so the subject pattern fails them. The job skips Dependabot PRs.
- PyYAML 6.0.4 is already pinned in `requirements.txt` and `requirements-dev.txt`. The tests
  use it. No new dependency.

## Proposed behavior / API
### Public interface
- New GitHub Actions workflow `PR Title Check`, job `Validate PR title`.
- New `AGENTS.md` section `## Commit and PR Title Convention`.

### Inputs / outputs
- Input: the PR title from the `pull_request` event.
- Output: the check passes or fails. On failure, the action reports the reason in the check
  output.
- Error handling: a title that does not match the format, an unknown type, or a subject that
  starts with an uppercase letter fails the check. The failure message for the subject is the
  `subjectPatternError` text.

### Examples
```text
feat: add x                    -> pass
fix(api): read Yahoo's data    -> pass
feat!: drop py3.11             -> pass
Feat: add x                    -> fail (type is not in the list)
feat: Add x                    -> fail (subject starts with an uppercase letter)
update readme                  -> fail (no type)
feature: add x                 -> fail (type is not in the list)
feat:add x                     -> fail (no space after the colon)
```

## Acceptance criteria
- AC1: `AGENTS.md` has a section `## Commit and PR Title Convention` before
  `## PR Requirements`. The section states these rules:
  - Every commit message and every PR title follows Conventional Commits 1.0.0:
    `<type>(<optional scope>): <subject>`.
  - Allowed types: feat, fix, docs, style, refactor, perf, test, build, ci, chore, revert.
  - Subject: imperative mood, starts with a lowercase letter, no trailing period. The whole
    header is 72 characters or fewer.
  - Breaking changes: `!` after the type or scope, plus a `BREAKING CHANGE:` footer.
  - An optional body follows one blank line and explains what changed and why.
  - Squash merges use the PR title as the commit subject on `main`, so the PR title follows the
    same format.
  - Dependabot PRs are exempt from the title check (their subjects start with `Bump`).
  `## PR Requirements` has the line "PR title follows the Commit and PR Title Convention
  (checked by `PR Title Check`)."
- AC2: `.github/workflows/pr-title-check.yml` exists with:
  - `name: "PR Title Check"` and the trigger `pull_request` with the types opened,
    edited, synchronize and reopened.
  - Top-level `permissions` with only `pull-requests: read`.
  - No checkout step, and no step that runs PR code.
  - One job `main`, named `Validate PR title`, on `ubuntu-latest`, with
    `if: github.event.pull_request.user.login != 'dependabot[bot]'`.
  - One step that uses `amannn/action-semantic-pull-request@v6`. The step has:
    - the env `GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}`
    - the 11 types from AC1 and `requireScope: false`
    - `subjectPattern: ^(?![A-Z]).+$`
    - a `subjectPatternError` that says the subject must not start with an uppercase letter
- AC3: pytest tests load the workflow with PyYAML and check every item in AC2.
- AC4: pytest tests apply the title rule with Python `re` (header pattern, type list and
  subject pattern). The 8 titles in Examples give the stated result.
- AC5: a pytest test checks that the `AGENTS.md` section exists before `## PR Requirements`,
  lists the 11 types, and that `## PR Requirements` has the new line.

## Security considerations
- Auth/authz impact: the workflow runs on `pull_request`. It does not use
  `pull_request_target`, so it never gets a base-branch token with write access. The workflow
  sets top-level `permissions` to `pull-requests: read` only, so the token can only read the PR.
- A PR can change this workflow file, and so its own check. This is normal for `pull_request`
  workflows. The check enforces a format. It is not a security control.
- Input handling or injection risk: the PR title is untrusted. The workflow does not put the
  title in a `run:` script. Only the action reads it, as data. The workflow has no checkout
  step, so it does not run PR code.
- Secrets or credential handling: only the automatic `GITHUB_TOKEN`, with read scope. No other
  secret.
- Data exposure or privacy impact: none.
- File system access impact: none. The job does not check out the repository.
- Network or external service impact: the action calls the GitHub API to read the PR.
- Dependency or supply-chain impact: a new third-party action, pinned to the major tag `v6`. A
  major tag can move. This matches the repository practice for other actions, and Dependabot
  updates GitHub Actions. We recommend a commit SHA pin if the owner wants a stricter policy.
- Security notes for reviewers/testers: the tests fail if a future edit adds a checkout step or
  widens `permissions`.

## Edge cases
- `feat!: drop py3.11`: the `!` breaking marker without a scope passes.
- `fix(api)!: change x`: the `!` breaking marker after a scope passes.
- `feat:add x`: no space after the colon fails.
- A subject that starts with a digit or a symbol passes the subject pattern. The rule only
  forbids an uppercase first letter.
- `build(deps): Bump x` (a Dependabot title) fails the rule. The job `if` skips it.
- PyYAML reads the bare key `on` as the boolean `True`. The tests look up both keys.

## Test guidance
- AC1 -> `tests/test_pr_title_check.py::TestAgentsMd`
- AC2 -> `tests/test_pr_title_check.py::TestWorkflow`
- AC3 -> `tests/test_pr_title_check.py::TestWorkflow`
- AC4 -> `tests/test_pr_title_check.py::TestTitleRule`
- AC5 -> `tests/test_pr_title_check.py::TestAgentsMd`

## Decision log
- 2026-12-01: Pin `amannn/action-semantic-pull-request@v6`, the latest major. The fonrex
  repository uses v5.
- 2026-12-01: Use `pull_request`, not `pull_request_target` (fonrex uses it). Reasons:
  - From 2026-12-02, GitHub blocks `pull_request_target` by default in public repositories,
    unless an Actions policy allows it.
  - `pull_request` is safer. The check only reads the PR title and needs no write token.
  - `pull_request` also runs on the PR that adds the workflow.
- 2026-12-01: Add `reopened` to the trigger types. A reopened PR then gets a fresh check.
- 2026-12-01: Skip Dependabot with a job `if`. Its subjects start with `Bump`, which fails the
  subject pattern. A change to `dependabot.yml` is out of scope.
- 2026-12-01: Do not make the check a required status. The owner decides this in the ruleset.
