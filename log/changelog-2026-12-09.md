# Changelog 2026-12-09

## Packet 73: re-pin filelock for the December 2026 advisories

- **Pin 4.3.0, not 4.2.12.** pip-audit reports 30 advisories against filelock 4.2.4
  (CVE-2026-144333 to CVE-2026-144405). It gives 4.3.0 as the fix for 29 of them and 4.2.12 for
  one. Thus 4.3.0 is the lowest version that clears all 30. pip-audit reports nothing against
  4.3.0.
- **Upgrade, not ignore.** Packet 45 removed all pip-audit ignores, and a test keeps the
  Makefile free of them.
- **Only filelock moves.** `pip-compile --upgrade-package filelock==4.3.0` changed one line in
  `requirements-dev.txt`. The `# via` comments (cachecontrol, python-discovery, virtualenv) stay
  the same. `requirements.txt` does not pin filelock.
- **Floor raised in the existing test.** `test_filelock_at_fixed_version` had a 4.2.1 floor from
  packet 47, so it passed on the vulnerable 4.2.4. The floor is now 4.3.0, as packet 69 did for
  virtualenv. The raised test fails against the `main` pins.
- **Validation in a throwaway venv under `/tmp`.** The shared `.venv` stays untouched because
  other jobs use it. Run `make sync` there after merge.
- **A parent cap downgrades, it does not fail.** pip-tools can discard the filelock pin and
  resolve a lower version under a `filelock<4.3.0` cap. `requirements-dev.in` sets no floor. The
  floor test and `make security` catch the downgrade, so no `.in` floor is added.
- **Dev pin required.** The floor test asserts the dev pin with a message. A new test checks that
  a fixed `requirements.txt` pin cannot hide a missing dev pin.
