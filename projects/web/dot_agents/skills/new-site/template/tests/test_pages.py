"""Head basics on every rendered page: lang, title, description, canonical URL."""

from __future__ import annotations

from pathlib import Path

from conftest import LANGUAGE, SITE_ORIGIN, Build

DESCRIPTION_LENGTH = range(120, 161)


def _indexable(site: Build) -> list[Path]:
    pages = []
    for page in site.pages():
        robots = site.soup(page).find("meta", attrs={"name": "robots"})
        if robots is None or "noindex" not in robots.get("content", ""):
            pages.append(page)
    return pages


def test_every_page_has_the_site_language(build: Build) -> None:
    wrong = [build.url(page) for page in build.pages() if build.soup(page).html.get("lang") != LANGUAGE]
    assert not wrong, f"pages without lang={LANGUAGE}: {wrong}"


def test_every_page_has_a_title(build: Build) -> None:
    missing = [
        build.url(page) for page in build.pages() if not (build.soup(page).title or "").get_text(strip=True)
    ]
    assert not missing, f"pages without a <title>: {missing}"


def test_indexable_pages_have_a_description_of_120_to_160_characters(build: Build) -> None:
    problems = []
    for page in _indexable(build):
        meta = build.soup(page).find("meta", attrs={"name": "description"})
        content = meta.get("content", "") if meta else ""
        if len(content) not in DESCRIPTION_LENGTH:
            problems.append(f"{build.url(page)}: {len(content)} characters")
    assert not problems, "\n".join(problems)


def test_indexable_pages_have_an_absolute_canonical_url(build: Build) -> None:
    problems = []
    for page in _indexable(build):
        link = build.soup(page).find("link", rel="canonical")
        target = link.get("href", "") if link else ""
        if not target.startswith(f"{SITE_ORIGIN}/"):
            problems.append(f"{build.url(page)}: {target or 'missing'}")
    assert not problems, "\n".join(problems)
