"""Assets: same origin with SRI; a third-party origin only when THIRD_PARTY_ORIGINS lists it."""

from __future__ import annotations

from urllib.parse import urlsplit

from conftest import THIRD_PARTY_ORIGINS, Build

# Attributes that load something into the page, by element.
LOADING = {"script": "src", "img": "src", "iframe": "src", "source": "src", "audio": "src", "video": "src"}
LINK_LOADING = {"stylesheet", "preload", "modulepreload", "icon", "apple-touch-icon", "manifest"}
SRI_PREFIXES = ("sha256-", "sha384-", "sha512-")


def _origin(url: str) -> str | None:
    """The origin of an absolute or protocol-relative URL, None for a same-origin one."""
    if not url.startswith(("http://", "https://", "//")):
        return None
    parts = urlsplit(url if not url.startswith("//") else f"https:{url}")
    return f"{parts.scheme}://{parts.netloc}"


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
        soup = build.soup(page)
        for element, attribute in LOADING.items():
            for tag in soup.find_all(element, attrs={attribute: True}):
                origin = _origin(tag[attribute])
                if origin is not None and origin not in THIRD_PARTY_ORIGINS:
                    problems.append(f"{build.url(page)}: <{element} {attribute}={tag[attribute]}>")
        for tag in soup.find_all("link", href=True):
            origin = _origin(tag["href"])
            loads = LINK_LOADING.intersection(tag.get("rel", []))
            if loads and origin is not None and origin not in THIRD_PARTY_ORIGINS:
                problems.append(f"{build.url(page)}: <link rel={' '.join(tag['rel'])} href={tag['href']}>")
    assert not problems, "\n".join(problems)
