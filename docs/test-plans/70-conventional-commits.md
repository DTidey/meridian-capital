# Test Plan: conventional-commits

Path: `docs/test-plans/70-conventional-commits.md`

## What changed
- `AGENTS.md`: new section `## Commit and PR Title Convention`, and one new line in
  `## PR Requirements`.
- `.github/workflows/pr-title-check.yml`: new `PR Title Check` workflow.
- `tests/test_pr_title_check.py`: new tests.

## Acceptance criteria coverage
- AC1: `TestAgentsMd::test_section_before_pr_requirements`,
  `TestAgentsMd::test_section_lists_types`, `TestAgentsMd::test_section_rules`,
  `TestAgentsMd::test_pr_requirements_line`
- AC2: `TestWorkflow::test_name`, `TestWorkflow::test_trigger_types`,
  `TestWorkflow::test_permissions_read_only`, `TestWorkflow::test_job_skips_dependabot`,
  `TestWorkflow::test_no_checkout_or_run_step`, `TestWorkflow::test_action_and_token`,
  `TestWorkflow::test_types_and_scope`, `TestWorkflow::test_subject_pattern`
- AC3: all `TestWorkflow` tests load the workflow with `yaml.safe_load`.
- AC4: `TestTitleRule::test_passes`, `TestTitleRule::test_fails`,
  `TestTitleRule::test_every_type_passes`, `TestWorkflow::test_rule_uses_workflow_values`
- AC5: `TestAgentsMd::test_section_before_pr_requirements`,
  `TestAgentsMd::test_section_lists_types`, `TestAgentsMd::test_pr_requirements_line`

## Edge cases
- From spec:
  - `feat!: drop py3.11` and `fix(api)!: change x` pass (`TestTitleRule::test_passes`).
  - `feat:add x` fails (`TestTitleRule::test_fails`).
  - PyYAML reads the bare key `on` as `True`. `_triggers` looks up both keys.
- Additional adversarial cases (`TestAdversarial`):
  - A real Dependabot title (`build(deps-dev): Bump ruff from 0.17.5 to 0.17.6`) fails the
    rule. This proves that the job `if` is necessary
    (`test_dependabot_title_fails_rule`).
  - An empty subject (`feat: `) fails (`test_empty_subject_fails`).
  - A type that is a prefix or an extension of an allowed type (`fe`, `fixes`) fails
    (`test_type_prefix_of_allowed_type_fails`).
  - Two spaces after the colon pass. The second space stays in the subject, and a space is not
    an uppercase letter. The test records this known gap
    (`test_double_space_after_colon_is_not_rejected_by_header`).
  - An uppercase scope (`fix(API): read x`) passes. The rule only checks the subject
    (`test_uppercase_scope_is_allowed`).

## Notes
- Before the workflow and `AGENTS.md` changes, 13 tests failed (all `TestWorkflow` and
  `TestAgentsMd` tests). The rule tests passed, because they test only Python `re`.
- `TestWorkflow::test_trigger_types` expects `pull_request`. It failed before the trigger
  change from `pull_request_target`.
- The Python rule is a model of the action. The tests do not run the action itself. The real
  check runs on GitHub when the PR opens.
- `test_rule_uses_workflow_values` reads the types and the subject pattern from the workflow,
  so the model and the workflow cannot drift apart.

## Commands
```bash
make lint
make test
make security
```
