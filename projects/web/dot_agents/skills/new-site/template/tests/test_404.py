"""The not-found page: built, kept out of search engines and the sitemap."""

from __future__ import annotations

from bs4 import BeautifulSoup

from conftest import Build


def _not_found(build: Build) -> BeautifulSoup:
    page = build.public / "404.html"
    assert page.is_file(), "public/404.html is not built: add layouts/404.html"
    return build.soup(page)


def test_404_page_is_noindex(build: Build) -> None:
    robots = _not_found(build).find("meta", attrs={"name": "robots"})
    assert robots is not None, "404.html has no robots meta"
    assert "noindex" in robots.get("content", "")


def test_404_is_not_in_the_sitemap(build: Build) -> None:
    sitemap = build.public / "sitemap.xml"
    if sitemap.exists():
        assert "404" not in sitemap.read_text(encoding="utf-8")


def test_home_page_stays_indexable(site: Build) -> None:
    home = site.soup(site.public / "index.html")
    assert home.find("meta", attrs={"name": "robots"}) is None
