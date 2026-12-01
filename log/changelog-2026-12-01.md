# Changelog 2026-12-01

## Packet 70: Conventional Commits and PR Title Check

- **Action v6, not v5.** fonrex uses `amannn/action-semantic-pull-request@v5`. The latest
  release is v6.1.4, and the tag `v6` points to the same commit. Major-tag pin, as `ci.yml`
  does for `actions/checkout@v7`.
- **`reopened` added to the triggers.** fonrex has only opened, edited and synchronize. A
  reopened PR then gets a fresh check.
- **`pull_request`, not `pull_request_target`.** fonrex uses `pull_request_target`. From
  2026-12-02 GitHub blocks it by default in public repositories unless an Actions policy allows
  it. The check only reads the title, so it needs no base-branch write token, and
  `pull_request` also runs on the PR that adds the workflow. Trade-off: a PR can edit the
  workflow and so its own check; acceptable for a format check.
- **Least privilege.** Top-level `permissions: pull-requests: read`, no checkout step and no
  `run:` step, so the untrusted title never reaches a shell and PR code never runs.
- **Dependabot skip by job `if`.** Dependabot titles here are `build(deps): Bump x ...`: the
  prefix is valid, but the subject starts with uppercase `Bump`. The `if` keeps
  `dependabot.yml` unchanged, as the task requires.
- **Header pattern from the parser preset.** `action.yml` sets no `headerPattern` default.
  The tests model the action with the Conventional Commits preset pattern
  `^(\w*)(?:\((.*)\))?!?: (.*)$`, the type list and the subject pattern. One test reads the
  types and the pattern from the workflow, so the model cannot drift from it.
- **Known gap recorded, not fixed.** `feat:  add x` (two spaces) passes the action, because the
  second space stays in the subject and is not `[A-Z]`. A stricter `subjectPattern` is beyond
  the requested rule.
- **The 72-character limit is not checked in CI.** None of the 13 inputs of v6.1.4 limits the
  header length. The limit is a written rule in `AGENTS.md` only.
- **First live run on this PR.** `pull_request` reads the workflow from the PR head, so this
  PR checks its own title.
- **PyYAML `on` key.** YAML 1.1 reads bare `on` as `True`. The tests look up both keys rather
  than quote `on` in the workflow, to match the other workflows.
