# Changelog 2026-12-02

## Packet 72: re-run CI when a PR description is edited

- **Full job on `edited`, not a validate-only job.** A separate job with a new name needs a new
  required check, which the task forbids. Gating the `test` job with
  `if: github.event.action != 'edited'` is worse: GitHub reports a skipped job as "Success",
  even for a required check, so a body edit can turn a red `CI / test` green. A test forbids a
  job-level `if:` on `test`.
- **Cost accepted.** `edited` also fires on title edits and base-branch changes. Each starts one
  full run (venv, compile, sync, lint, security, tests). Body edits are rare here, and a
  base-branch change needs a new run anyway because the diff changes.
- **No `ready_for_review`.** Neither `ci.yml` nor `validate_pr.py` reads the PR `draft` flag.
  The test for this matches only the payload key, because the validator uses "draft" for the
  `.ai/pr-description` PR draft files.
- **No `concurrency` group.** Fast repeated edits start parallel runs. Cancelling older runs is
  an optimization beyond the task.
- **Helpers reused.** `tests/test_ci_workflow.py` imports `_load`, `_triggers` and `_mutate` from
  the packet 71 test module, so the PyYAML `on` -> `True` handling stays in one place.
- **No packet suffix in the commit subject.** Recent commits and PR titles in this repository do
  not use one.
