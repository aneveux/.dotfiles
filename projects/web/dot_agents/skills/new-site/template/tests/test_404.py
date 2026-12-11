"""The not-found page and the sitemap: the 404 is built, noindex and canonical-free, and the sitemap
lists no page that asks search engines to leave it out."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from conftest import SITE_ORIGIN, Build

SITEMAP_NS = {"sitemap": "http://www.sitemaps.org/schemas/sitemap/0.9"}


def _not_found(build: Build) -> BeautifulSoup:
    page = build.public / "404.html"
    assert page.is_file(), "public/404.html is not built: add layouts/404.html"
    return build.soup(page)


def _noindex(soup: BeautifulSoup) -> bool:
    robots = soup.find("meta", attrs={"name": "robots"})
    return robots is not None and "noindex" in robots.get("content", "")


def _built_file(build: Build, location: str) -> Path:
    path = urlsplit(location).path
    return build.public / (path.lstrip("/") + ("index.html" if path.endswith("/") else ""))


def test_404_page_is_noindex(build: Build) -> None:
    assert _noindex(_not_found(build)), "404.html has no robots meta with noindex"


def test_404_page_has_no_canonical_url(build: Build) -> None:
    # The page answers every missing URL: a canonical or og:url would name one URL for all of them.
    soup = _not_found(build)
    assert soup.find("link", rel="canonical") is None, "404.html has a canonical link"
    assert soup.find("meta", property="og:url") is None, "404.html has an og:url"


def test_the_sitemap_lists_no_noindex_page(build: Build) -> None:
    sitemap = build.public / "sitemap.xml"
    assert sitemap.is_file(), "public/sitemap.xml is not built"
    locations = [loc.text or "" for loc in ET.parse(sitemap).getroot().iterfind(".//sitemap:loc", SITEMAP_NS)]
    assert locations, "the sitemap lists no page"
    problems = []
    for location in locations:
        page = _built_file(build, location)
        if not location.startswith(f"{SITE_ORIGIN}/") or not page.is_file():
            problems.append(f"{location}: not a page of this build")
        elif _noindex(build.soup(page)):
            problems.append(f"{location}: noindex, yet in the sitemap (sitemap: {{disable: true}})")
    assert not problems, "\n".join(problems)


def test_the_unlisted_fixture_is_built_and_noindex(fixtures: Build) -> None:
    # Keeps the sitemap check biting: the fixtures build holds a noindex page it must leave out.
    page = fixtures.public / "fixtures" / "unlisted" / "index.html"
    assert page.is_file(), "tests/fixtures/content/fixtures/unlisted.md is not built"
    assert _noindex(fixtures.soup(page)), "the unlisted fixture has no robots meta with noindex"


def test_home_page_stays_indexable(site: Build) -> None:
    home = site.soup(site.public / "index.html")
    assert home.find("meta", attrs={"name": "robots"}) is None
