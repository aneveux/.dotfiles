"""The builds are clean: no warning, no error, no deprecation."""

from __future__ import annotations

import re

from conftest import Build


def _lines(log: str, pattern: str) -> list[str]:
    return [line for line in log.splitlines() if re.search(pattern, line)]


def test_build_logs_no_warning_or_error(build: Build) -> None:
    problems = _lines(build.log, r"^(WARN|ERROR)\b")
    assert not problems, "\n".join(problems)


def test_build_logs_no_deprecation(build: Build) -> None:
    deprecations = _lines(build.log, r"(?i)deprecat")
    assert not deprecations, "\n".join(deprecations)
