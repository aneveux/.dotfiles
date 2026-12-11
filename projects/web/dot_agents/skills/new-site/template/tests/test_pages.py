"""Head basics on every rendered page: lang, title, description, canonical URL, Open Graph image.

Redirect stubs (Hugo's alias pages) are left out by Build.pages(): they hold a meta refresh and a
canonical, nothing to check."""

from __future__ import annotations

from pathlib import Path
from urllib.parse import urlsplit

from conftest import LANGUAGE, SITE_ORIGIN, Build

DESCRIPTION_LENGTH = range(120, 161)
OPEN_GRAPH_IMAGE = ("og:image", "og:image:width", "og:image:height", "og:image:alt")


def _indexable(site: Build) -> list[Path]:
    pages = []
    for page in site.pages():
        robots = site.soup(page).find("meta", attrs={"name": "robots"})
        if robots is None or "noindex" not in robots.get("content", ""):
            pages.append(page)
    return pages


def image_size(data: bytes) -> tuple[int, int] | None:
    """The width and height of a PNG or a JPEG, read from its header; None for any other format."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    if not data.startswith(b"\xff\xd8"):
        return None
    index = 2
    while index + 9 < len(data) and data[index] == 0xFF:
        marker = data[index + 1]
        if marker == 0xFF or 0xD0 <= marker <= 0xD8 or marker == 0x01:
            index += 1 if marker == 0xFF else 2
            continue
        # A start-of-frame segment holds the size: every 0xC0 to 0xCF but DHT, JPG and DAC.
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            return int.from_bytes(data[index + 7 : index + 9], "big"), int.from_bytes(
                data[index + 5 : index + 7], "big"
            )
        index += 2 + int.from_bytes(data[index + 2 : index + 4], "big")
    return None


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


def test_indexable_pages_have_an_open_graph_image_of_its_real_size(build: Build) -> None:
    problems = []
    for page in _indexable(build):
        soup = build.soup(page)
        found = {meta["property"]: meta.get("content", "") for meta in soup.find_all("meta", property=True)}
        if missing := [name for name in OPEN_GRAPH_IMAGE if not found.get(name)]:
            problems.append(f"{build.url(page)}: no {', '.join(missing)}")
            continue
        url = found["og:image"]
        image = build.public / urlsplit(url).path.lstrip("/")
        if not url.startswith(f"{SITE_ORIGIN}/") or not image.is_file():
            problems.append(f"{build.url(page)}: og:image {url} is not an absolute URL of this build")
            continue
        size = image_size(image.read_bytes())
        written = (found["og:image:width"], found["og:image:height"])
        if size is None:
            problems.append(f"{build.url(page)}: og:image {url} is neither a PNG nor a JPEG")
        elif written != (str(size[0]), str(size[1])):
            problems.append(
                f"{build.url(page)}: og:image is {size[0]}x{size[1]}, the tags say {'x'.join(written)}"
            )
    assert not problems, "\n".join(problems)


def test_redirect_stubs_are_left_out(fixtures: Build) -> None:
    # The fixtures build holds an alias: its stub is built, and kept out of the checks above.
    stub = fixtures.public / "fixtures" / "old-markup" / "index.html"
    assert stub.is_file(), "the alias of tests/fixtures/content/fixtures/markup.md is not built"
    assert stub in fixtures.files()
    assert stub not in fixtures.pages()
