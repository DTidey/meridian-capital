"""Packet 45: pip-audit runs with no ignores; the packet 36 pillow ignores are gone.

Packet 47: filelock pinned at the version that fixes its October 2026 advisories.

Packet 67: soupsieve pinned at the version that fixes its November 2026 advisories.

Packet 69: virtualenv pinned at the version that fixes PYSEC-2026-4402.

Packet 73: filelock pinned at the version that fixes its December 2026 advisories.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parent.parent
_REQUIREMENTS = ["requirements.txt", "requirements-dev.txt"]


def _pin_in(text: str, package: str) -> str | None:
    match = re.search(rf"^{re.escape(package)}==(\S+)$", text, re.MULTILINE)
    return match.group(1) if match else None


def _pin(requirements: str, package: str) -> str:
    pin = _pin_in((_ROOT / requirements).read_text(), package)
    assert pin, f"{package} not pinned in {requirements}"
    return pin


def _version(pin: str) -> tuple[int, ...]:
    return tuple(int(part) for part in pin.split("."))


def _makefile() -> str:
    return (_ROOT / "Makefile").read_text()


def _audit_lines(makefile: str) -> list[str]:
    """pip-audit recipe lines, with backslash continuations joined."""
    joined = makefile.replace("\\\n", " ")
    return [line for line in joined.splitlines() if "pip-audit" in line]


class TestNoAuditIgnores:
    def test_security_target_has_no_ignores(self):
        audit = _audit_lines(_makefile())
        assert len(audit) == 1
        assert "--ignore-vuln" not in audit[0]
        # An ignore could also arrive through a Makefile variable.
        assert "$(" not in audit[0]

    def test_pillow_ignore_variable_removed(self):
        assert "PILLOW_AUDIT_IGNORES" not in _makefile()


class TestPins:
    def test_pillow_at_fixed_version(self):
        for requirements in _REQUIREMENTS:
            assert _version(_pin(requirements, "pillow")) >= (13,), requirements

    def test_streamlit_allows_pillow_13(self):
        # streamlit 1.66.0 and earlier require pillow<13.
        for requirements in _REQUIREMENTS:
            assert _version(_pin(requirements, "streamlit")) >= (1, 66, 1), requirements

    def test_virtualenv_at_fixed_version(self):
        # PYSEC-2026-4402 is fixed in 21.14.13 (packet 69); the earlier floor was 21.14.9.
        assert _version(_pin("requirements-dev.txt", "virtualenv")) >= (21, 14, 13)

    def test_shared_pins_agree(self):
        # virtualenv is dev-only (via pre-commit), so it is not in requirements.txt.
        for package in ("pillow", "streamlit", "packaging", "certifi"):
            assert _pin("requirements.txt", package) == _pin("requirements-dev.txt", package), (
                package
            )

    def test_filelock_at_fixed_version(self):
        # Dev-only today (via virtualenv, cachecontrol, python-discovery); a runtime pin counts too.
        # CVE-2026-144333..144405 are fixed in 4.3.0 (packet 73); the earlier floor was 4.2.1.
        dev_pin = _pin_in((_ROOT / "requirements-dev.txt").read_text(), "filelock")
        assert dev_pin, "filelock not pinned in requirements-dev.txt"
        for requirements in _REQUIREMENTS:
            pin = _pin_in((_ROOT / requirements).read_text(), "filelock")
            if pin:
                assert _version(pin) >= (4, 3, 0), requirements

    def test_soupsieve_at_fixed_version(self):
        # CVE-2026-126192 is fixed in 2.10 but CVE-2026-126190 only in 4.0; 3.x has neither fix.
        for requirements in _REQUIREMENTS:
            assert _version(_pin(requirements, "soupsieve")) >= (4, 0), requirements

    def test_soupsieve_pins_agree(self):
        assert _pin("requirements.txt", "soupsieve") == _pin("requirements-dev.txt", "soupsieve")

    def test_certifi_at_fixed_version(self):
        for requirements in _REQUIREMENTS:
            assert _version(_pin(requirements, "certifi")) >= (2026, 10, 19), requirements


class TestVersionParsing:
    def test_versions_compare_numerically(self):
        # String comparison would put 2026.9.1 after 2026.10.19, and 21.14.12 before 21.14.9.
        assert _version("2026.9.1") < (2026, 10, 19)
        assert _version("12.3.0") < (13,) <= _version("13.0.0")
        assert _version("21.14.12") >= (21, 14, 9)
        assert _version("3.29.4") < (4, 2, 1) <= _version("4.2.4")
        assert _version("4.2.0") < (4, 2, 1) <= _version("4.10.0")
        # soupsieve: 2.10 sorts before 2.9 as a string; two-part 4.0 meets the (4, 0) floor.
        assert _version("2.9") < _version("2.10") < (4, 0)
        assert _version("3.0.4") < (4, 0) <= _version("4.0")
        # virtualenv: 21.14.12 is the vulnerable pin; 21.14.9 sorts after it as a string.
        assert _version("21.14.12") < (21, 14, 13) <= _version("21.14.13")
        assert _version("21.14.9") < (21, 14, 13) <= _version("21.15.0")
        # filelock: 4.2.4 is the vulnerable pin; 4.10.0 sorts before 4.3.0 as a string.
        assert _version("4.2.4") < _version("4.2.12") < (4, 3, 0) <= _version("4.3.0")
        assert _version("4.10.0") >= (4, 3, 0)


class TestAdversarial:
    def test_ignore_on_continuation_line_is_caught(self):
        text = "security:\n\tpip-audit -r requirements.txt \\\n\t\t--ignore-vuln GHSA-xxxx\n"
        assert "--ignore-vuln" in _audit_lines(text)[0]

    def test_similarly_named_package_does_not_count(self):
        text = "pillow-heif==1.0.0\npillow==12.3.0\n"
        assert _pin_in(text, "pillow") == "12.3.0"
        assert _pin_in("pillow-heif==1.0.0\n", "pillow") is None

    def test_commented_pin_does_not_count(self):
        assert _pin_in("#   pillow==13.0.0\n", "pillow") is None

    def test_soupsieve_lookalike_does_not_count(self):
        text = "soupsieve-ext==4.0\nsoupsieve==2.9\n"
        assert _pin_in(text, "soupsieve") == "2.9"

    def test_soupsieve_pin_in_via_comment_does_not_count(self):
        text = "beautifulsoup4==4.15.0\n    # via soupsieve==4.0\nsoupsieve==2.9\n"
        assert _pin_in(text, "soupsieve") == "2.9"

    def test_virtualenv_lookalike_does_not_count(self):
        text = "virtualenv-clone==21.14.13\nvirtualenv==21.14.12\n"
        assert _pin_in(text, "virtualenv") == "21.14.12"

    def test_virtualenv_pin_in_via_comment_does_not_count(self):
        text = "pre-commit==4.0.0\n    #   virtualenv==21.14.13\nvirtualenv==21.14.12\n"
        assert _pin_in(text, "virtualenv") == "21.14.12"

    def test_virtualenv_missing_pin_is_reported(self, tmp_path, monkeypatch):
        # Only a lookalike, no real pin: the floor test must report it missing, not pass.
        (tmp_path / "requirements-dev.txt").write_text("virtualenv-clone==21.14.13\n")
        assert _pin_in("virtualenv-clone==21.14.13\n", "virtualenv") is None
        monkeypatch.setattr(sys.modules[__name__], "_ROOT", tmp_path)
        with pytest.raises(AssertionError, match="virtualenv not pinned in requirements-dev.txt"):
            TestPins().test_virtualenv_at_fixed_version()

    def test_filelock_lookalike_does_not_count(self):
        text = "filelock-stubs==4.3.0\nfilelock==4.2.4\n"
        assert _pin_in(text, "filelock") == "4.2.4"

    def test_filelock_pin_in_via_comment_does_not_count(self):
        text = "virtualenv==21.14.13\n    #   filelock==4.3.0\nfilelock==4.2.4\n"
        assert _pin_in(text, "filelock") == "4.2.4"

    def test_filelock_vulnerable_runtime_pin_is_reported(self, tmp_path, monkeypatch):
        # A fixed dev pin must not hide a vulnerable pin in requirements.txt.
        (tmp_path / "requirements-dev.txt").write_text("filelock==4.3.0\n")
        (tmp_path / "requirements.txt").write_text("filelock==4.2.4\n")
        monkeypatch.setattr(sys.modules[__name__], "_ROOT", tmp_path)
        with pytest.raises(AssertionError, match="requirements.txt"):
            TestPins().test_filelock_at_fixed_version()

    def test_filelock_fixed_runtime_pin_does_not_replace_dev_pin(self, tmp_path, monkeypatch):
        # A fixed pin in requirements.txt must not satisfy AC1 when the dev pin is missing.
        (tmp_path / "requirements-dev.txt").write_text("filelock-stubs==4.3.0\n")
        (tmp_path / "requirements.txt").write_text("filelock==4.3.0\n")
        monkeypatch.setattr(sys.modules[__name__], "_ROOT", tmp_path)
        with pytest.raises(AssertionError, match="filelock not pinned in requirements-dev.txt"):
            TestPins().test_filelock_at_fixed_version()
