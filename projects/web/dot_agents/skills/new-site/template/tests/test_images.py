"""Images: every <img> of every built page has width, height and alt (an empty alt when decorative)."""

from __future__ import annotations

from conftest import Build

REQUIRED = ("width", "height", "alt")


def test_every_image_has_width_height_and_alt(build: Build) -> None:
    problems = []
    for page in build.pages():
        for image in build.soup(page).find_all("img"):
            missing = [attribute for attribute in REQUIRED if not image.has_attr(attribute)]
            if missing:
                problems.append(f"{build.url(page)}: {image.get('src')} has no {', '.join(missing)}")
    assert build.pages()
    assert not problems, "\n".join(problems)
