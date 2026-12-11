"""Assets: same origin with SRI; a third-party origin only when THIRD_PARTY_ORIGINS lists it, in the
markup and in the built CSS."""

from __future__ import annotations

import re
from collections.abc import Iterator
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from conftest import SITE_ORIGIN, THIRD_PARTY_ORIGINS, Build

# Attributes that load something into the page: one URL each, or a srcset list of them.
LOADING = {
    "src": ("script", "img", "iframe", "source", "audio", "video", "track", "embed", "input"),
    "srcset": ("img", "source"),
    "poster": ("video",),
    "data": ("object",),
}
# Link relations that load or connect to their href (hints included: a preconnect opens a
# connection, a prefetch downloads).
LINK_LOADING = {
    "stylesheet",
    "preload",
    "modulepreload",
    "icon",
    "apple-touch-icon",
    "mask-icon",
    "manifest",
    "preconnect",
    "dns-prefetch",
    "prefetch",
    "prerender",
}
SRI_PREFIXES = ("sha256-", "sha384-", "sha512-")
# url(...) and @import "..." in a stylesheet, quoted or not.
CSS_URL = re.compile(r"""url\(\s*(['"]?)([^'")\s]+)\1\s*\)|@import\s+(['"])([^'"]+)\3""", re.IGNORECASE)


def _origin(url: str) -> str | None:
    """The origin of an absolute or protocol-relative URL, None for a same-origin one."""
    if not url.startswith(("http://", "https://", "//")):
        return None
    parts = urlsplit(url if not url.startswith("//") else f"https:{url}")
    origin = f"{parts.scheme}://{parts.netloc}"
    return None if origin == SITE_ORIGIN else origin


def _candidates(srcset: str) -> list[str]:
    # Splitting at every comma can cut a URL in two, never hide one: the check stays on the safe side.
    return [candidate.split()[0] for candidate in srcset.split(",") if candidate.strip()]


def _loaded(soup: BeautifulSoup) -> Iterator[tuple[str, str]]:
    """Every URL a page loads from its markup, with the tag that loads it, for the message."""
    for attribute, elements in LOADING.items():
        for tag in soup.find_all(list(elements), attrs={attribute: True}):
            values = _candidates(tag[attribute]) if attribute == "srcset" else [tag[attribute]]
            for value in values:
                yield value, f"<{tag.name} {attribute}={tag[attribute]}>"
    for tag in soup.find_all("link"):
        rels = " ".join(tag.get("rel", []))
        if not LINK_LOADING.intersection(tag.get("rel", [])):
            continue
        if tag.get("href"):
            yield tag["href"], f"<link rel={rels} href={tag['href']}>"
        for value in _candidates(tag.get("imagesrcset", "")):
            yield value, f"<link rel={rels} imagesrcset={tag['imagesrcset']}>"


def test_stylesheets_and_scripts_carry_sri(build: Build) -> None:
    problems = []
    for page in build.pages():
        soup = build.soup(page)
        tags = [*soup.find_all("link", rel="stylesheet"), *soup.find_all("script", src=True)]
        for tag in tags:
            url = tag.get("href") or tag.get("src")
            origin = _origin(url)
            pinned = tag.get("integrity", "").startswith(SRI_PREFIXES)
            if origin is None and not pinned:
                problems.append(f"{build.url(page)}: {url} has no integrity attribute")
            elif origin in THIRD_PARTY_ORIGINS and pinned != THIRD_PARTY_ORIGINS[origin]:
                expected = "an integrity attribute" if THIRD_PARTY_ORIGINS[origin] else "no integrity"
                problems.append(f"{build.url(page)}: {url} should carry {expected}")
    assert not problems, "\n".join(problems)


def test_nothing_loads_from_an_unlisted_origin(build: Build) -> None:
    problems = []
    for page in build.pages():
        for url, tag in _loaded(build.soup(page)):
            origin = _origin(url)
            if origin is not None and origin not in THIRD_PARTY_ORIGINS:
                problems.append(f"{build.url(page)}: {tag}")
    assert not problems, "\n".join(problems)


def test_the_css_loads_nothing_from_an_unlisted_origin(build: Build) -> None:
    stylesheets = sorted(build.public.rglob("*.css"))
    assert stylesheets, "no stylesheet in the build"
    problems = []
    for stylesheet in stylesheets:
        for match in CSS_URL.finditer(stylesheet.read_text(encoding="utf-8")):
            url = match.group(2) or match.group(4)
            origin = _origin(url)
            if origin is not None and origin not in THIRD_PARTY_ORIGINS:
                problems.append(f"{stylesheet.relative_to(build.public)}: {url}")
    assert not problems, "\n".join(problems)
