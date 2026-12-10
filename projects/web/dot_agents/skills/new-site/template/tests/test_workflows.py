"""GitHub workflows: actions pinned to a commit, no persisted credentials, no tool cache in a release.

PyYAML follows YAML 1.1 and reads the `on:` key as True: the checks index `jobs` and `permissions`
only. The pins are read from the text, since the version comment is lost to the YAML parser.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
import yaml

from conftest import ROOT

WORKFLOWS = ROOT / ".github" / "workflows"
RELEASE = WORKFLOWS / "deploy.yml"
USES = re.compile(r"^\s*(?:-\s+)?uses:\s*(?P<action>[^\s#]+)\s*(?P<comment>#.*)?$", re.MULTILINE)
PINNED = re.compile(r"^[\w.-]+/[\w./-]+@[0-9a-f]{40}$")
VERSION_COMMENT = re.compile(r"^#\s*v?\d+(\.\d+)*\S*$")

Step = dict[str, Any]


def _workflows() -> list[Path]:
    files = sorted([*WORKFLOWS.glob("*.yml"), *WORKFLOWS.glob("*.yaml")])
    assert files, f"no workflow in {WORKFLOWS}"
    return files


def _load(workflow: Path) -> dict[Any, Any]:
    return yaml.safe_load(workflow.read_text(encoding="utf-8"))


def _steps(workflow: Path) -> list[Step]:
    return [step for job in _load(workflow)["jobs"].values() for step in job.get("steps", [])]


def _uses(step: Step, action: str) -> bool:
    return str(step.get("uses", "")).startswith(f"{action}@")


@pytest.mark.parametrize("workflow", _workflows(), ids=lambda path: path.name)
def test_every_action_is_pinned_to_a_commit_with_its_version(workflow: Path) -> None:
    problems = []
    for match in USES.finditer(workflow.read_text(encoding="utf-8")):
        action, comment = match["action"], (match["comment"] or "").strip()
        if action.startswith(("./", "docker://")):
            continue
        if not PINNED.match(action):
            problems.append(f"{action}: not pinned to a 40-character commit SHA")
        elif not VERSION_COMMENT.match(comment):
            problems.append(f"{action}: no version comment (# vX.Y.Z)")
    assert not problems, "\n".join(problems)


@pytest.mark.parametrize("workflow", _workflows(), ids=lambda path: path.name)
def test_workflow_grants_nothing_by_default(workflow: Path) -> None:
    assert _load(workflow).get("permissions") == {}, "declare `permissions: {}` and grant per job"


@pytest.mark.parametrize("workflow", _workflows(), ids=lambda path: path.name)
def test_checkouts_do_not_persist_credentials(workflow: Path) -> None:
    checkouts = [step for step in _steps(workflow) if _uses(step, "actions/checkout")]
    persisted = [
        step for step in checkouts if (step.get("with") or {}).get("persist-credentials") is not False
    ]
    assert not persisted, f"set `persist-credentials: false` on {len(persisted)} checkout step(s)"


def test_release_runs_mise_without_its_cache() -> None:
    steps = [step for step in _steps(RELEASE) if _uses(step, "jdx/mise-action")]
    assert steps, f"{RELEASE.name} does not run jdx/mise-action"
    cached = [step for step in steps if (step.get("with") or {}).get("cache") is not False]
    assert not cached, "a poisoned tool cache would ship in the release: set `cache: false`"
