"""Shared fixtures: the production build of the site, and builds of variants of it, once per session.

The build never fails on warnings here: test_build asserts there are none, so a missing template
fails one test on an assertion instead of erroring every test of the session.
"""

from __future__ import annotations

import re
import shutil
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
# The CSP directives that must allow each origin above, what the markup can't show included (an
# analytics origin needs script-src and connect-src): {"https://stats.example.org": ("script-src",
# "connect-src")}. tests/test_csp.py fails on an origin missing here.
THIRD_PARTY_DIRECTIVES: dict[str, tuple[str, ...]] = {}
# Test pages added to a copy of content/ for the fixtures build: Markdown the site's own pages may
# not use yet (a code block, an aligned table), an alias and an unlisted page.
FIXTURES = ROOT / "tests" / "fixtures" / "content"


def _contract_slot(name: str) -> str:
    """The value of a slot of the Contract table in AGENTS.md, or "" when there is none."""
    agents = ROOT / "AGENTS.md"
    text = agents.read_text(encoding="utf-8") if agents.is_file() else ""
    match = re.search(rf"^\|\s*{re.escape(name)}\s*\|(.*)\|\s*$", text, re.MULTILINE)
    return match.group(1).strip() if match else ""


# The one scheme of a single-theme site ("light only" or "dark only" in the Tokens slot), or None for
# a site with both.
_single = re.search(r"\b(light|dark) only\b", _contract_slot("Tokens"))
SINGLE_THEME: str | None = _single.group(1) if _single else None


@dataclass(frozen=True)
class Build:
    public: Path
    log: str

    def pages(self) -> list[Path]:
        """Every built page but redirect stubs (Hugo's alias pages), which only hold a meta refresh."""
        return [page for page in self.files() if not _is_redirect(_parse(page))]

    def files(self) -> list[Path]:
        """Every built HTML file, redirect stubs included."""
        return sorted(self.public.rglob("*.html"))

    def soup(self, page: Path) -> BeautifulSoup:
        return _parse(page)

    def url(self, page: Path) -> str:
        return "/" + page.relative_to(self.public).as_posix().removesuffix("index.html")


@cache
def _parse(page: Path) -> BeautifulSoup:
    return BeautifulSoup(page.read_text(encoding="utf-8"), "html.parser")


def _is_redirect(soup: BeautifulSoup) -> bool:
    return (
        soup.find("meta", attrs={"http-equiv": lambda value: (value or "").lower() == "refresh"}) is not None
    )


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


@pytest.fixture(scope="session")
def fixtures(tmp_path_factory: pytest.TempPathFactory) -> Build:
    content = tmp_path_factory.mktemp("content")
    shutil.copytree(ROOT / "content", content, dirs_exist_ok=True)
    shutil.copytree(FIXTURES, content, dirs_exist_ok=True)
    return built(tmp_path_factory.mktemp("public-fixtures"), content_dir=content)


# The checks that hold on every build take this fixture. A variant build (another config, a copy of
# content/ with test pages) is a session fixture of its own, added to params and ids here.
@pytest.fixture(scope="session", params=["site", "fixtures"], ids=["production", "fixtures"])
def build(request: pytest.FixtureRequest) -> Build:
    return request.getfixturevalue(request.param)
