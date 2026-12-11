"""GitHub workflows: actions pinned to a commit, no persisted credentials, no tool cache in a release,
a release only from a version tag on the default branch, published once and marked latest.

PyYAML follows YAML 1.1 and reads the `on:` key as True: the checks index `jobs` and `permissions`,
and `on` as True. The pins are read from the text, since the version comment is lost to the YAML
parser.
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
# A Docker action is pinned by its image digest.
PINNED_IMAGE = re.compile(r"^docker://[^@\s]+@sha256:[0-9a-f]{64}$")
VERSION_COMMENT = re.compile(r"^#\s*v?\d+(\.\d+)*\S*$")
# What the release's guard step runs: a vX.Y.Z test of the tag, and an ancestry test of its commit.
TAG_TEST = re.compile(r"\^v.*\[0-9\].*\$")
ANCESTRY_TEST = "git merge-base --is-ancestor"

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


def _publishes(step: Step) -> bool:
    return "gh release" in str(step.get("run", ""))


@pytest.mark.parametrize("workflow", _workflows(), ids=lambda path: path.name)
def test_every_action_is_pinned_to_a_commit_with_its_version(workflow: Path) -> None:
    problems = []
    for match in USES.finditer(workflow.read_text(encoding="utf-8")):
        action, comment = match["action"], (match["comment"] or "").strip()
        if action.startswith("./"):
            continue
        if action.startswith("docker://"):
            if not PINNED_IMAGE.match(action):
                problems.append(f"{action}: not pinned to an image digest (@sha256:...)")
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


@pytest.mark.parametrize("workflow", _workflows(), ids=lambda path: path.name)
def test_mise_itself_is_pinned(workflow: Path) -> None:
    # Without `version`, jdx/mise-action installs the newest mise; `sha256` checks the binary.
    steps = [step for step in _steps(workflow) if _uses(step, "jdx/mise-action")]
    unpinned = [step for step in steps if not {"version", "sha256"} <= set(step.get("with") or {})]
    assert not unpinned, "give every jdx/mise-action step the mise `version` and its `sha256`"


def test_release_runs_mise_without_its_cache() -> None:
    steps = [step for step in _steps(RELEASE) if _uses(step, "jdx/mise-action")]
    assert steps, f"{RELEASE.name} does not run jdx/mise-action"
    cached = [step for step in steps if (step.get("with") or {}).get("cache") is not False]
    assert not cached, "a poisoned tool cache would ship in the release: set `cache: false`"


def test_release_runs_only_for_a_version_tag_on_the_default_branch() -> None:
    triggers = _load(RELEASE).get(True) or {}
    assert set(triggers) == {"push"}, (
        f"{RELEASE.name} runs on push only, not on {sorted(set(triggers) - {'push'})}"
    )
    assert set(triggers["push"]) == {"tags"}, f"{RELEASE.name} runs on tags only, never on a branch"
    steps = _steps(RELEASE)
    publishing = next((index for index, step in enumerate(steps) if _publishes(step)), len(steps))
    guards = [
        index
        for index, step in enumerate(steps[:publishing])
        if ANCESTRY_TEST in str(step.get("run", "")) and TAG_TEST.search(str(step.get("run", "")))
    ]
    assert guards, (
        f"no step before the release tests the tag against vX.Y.Z and its commit with `{ANCESTRY_TEST}`"
    )
    checkouts = [step for step in steps[: guards[0]] if _uses(step, "actions/checkout")]
    assert checkouts, "no checkout before the guard"
    assert (checkouts[-1].get("with") or {}).get("fetch-depth") == 0, (
        "the guard needs the default branch's history: check out with `fetch-depth: 0`"
    )


def test_release_is_published_once_and_marked_latest() -> None:
    scripts = [str(step.get("run", "")) for step in _steps(RELEASE) if _publishes(step)]
    assert scripts, f"{RELEASE.name} publishes no release"
    text = "\n".join(scripts)
    assert "gh release upload" not in text, "a published release is never uploaded to"
    assert "--clobber" not in text, "a published release is never uploaded to"
    assert re.search(r"gh release create\b[^\n]*--latest\b", text.replace("\\\n", " ")), (
        "`gh release create` needs --latest: GitHub ranks by commit date, a rollback tag may not be latest"
    )
