"""Shared fixtures: the production build of the site, and builds of variants of it, once per session.

The build never fails on warnings here: test_build asserts there are none, so a missing template
fails one test on an assertion instead of erroring every test of the session.
"""

from __future__ import annotations

import subprocess
import tomllib
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
CONFIG = tomllib.loads((ROOT / "hugo.toml").read_text(encoding="utf-8"))
SITE_ORIGIN = CONFIG["baseURL"].rstrip("/")
LANGUAGE = CONFIG["defaultContentLanguage"]
# Every origin other than ours that a page may load from, and whether its tags carry SRI (True) or
# must not (False, for a script its owner changes in place). Keep it in step with the Third-party
# origins slot of AGENTS.md.
THIRD_PARTY_ORIGINS: dict[str, bool] = {}


@dataclass(frozen=True)
class Build:
    public: Path
    log: str

    def pages(self) -> list[Path]:
        return sorted(self.public.rglob("*.html"))

    def soup(self, page: Path) -> BeautifulSoup:
        return _parse(page)

    def url(self, page: Path) -> str:
        return "/" + page.relative_to(self.public).as_posix().removesuffix("index.html")


@cache
def _parse(page: Path) -> BeautifulSoup:
    return BeautifulSoup(page.read_text(encoding="utf-8"), "html.parser")


def hugo_build(
    destination: Path,
    *,
    extra_config: Path | None = None,
    content_dir: Path | None = None,
) -> subprocess.CompletedProcess[str]:
    command = [
        "hugo",
        "build",
        "--minify",
        "--environment",
        "production",
        "--destination",
        str(destination),
        "--cleanDestinationDir",
        "--printPathWarnings",
        "--logLevel",
        "info",
    ]
    if extra_config is not None:
        # The override comes last, so it wins over hugo.toml. Tables merge key by key, but a list
        # (module.mounts, menus) replaces the one of hugo.toml as a whole: repeat what it needs.
        command.extend(["--config", f"{ROOT / 'hugo.toml'},{extra_config}"])
    if content_dir is not None:
        command.extend(["--contentDir", str(content_dir)])
    return subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)


def built(
    public: Path,
    *,
    extra_config: Path | None = None,
    content_dir: Path | None = None,
) -> Build:
    result = hugo_build(public, extra_config=extra_config, content_dir=content_dir)
    log = result.stdout + result.stderr
    if result.returncode != 0:
        pytest.fail(f"hugo build exited with {result.returncode}:\n{log}", pytrace=False)
    return Build(public=public, log=log)


@pytest.fixture(scope="session")
def site(tmp_path_factory: pytest.TempPathFactory) -> Build:
    return built(tmp_path_factory.mktemp("public"))


# The checks that hold on every build take this fixture. A variant build (another config, a copy of
# content/ with test pages) is a session fixture of its own, added to params and ids here.
@pytest.fixture(scope="session", params=["site"], ids=["production"])
def build(request: pytest.FixtureRequest) -> Build:
    return request.getfixturevalue(request.param)
