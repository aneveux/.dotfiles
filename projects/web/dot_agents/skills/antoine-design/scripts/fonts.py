# /// script
# requires-python = ">=3.15"
# dependencies = ["fonttools==4.69.1", "brotli==1.2.1"]
# ///
"""Build the self-hosted fonts: download the pinned releases, check glyphs, subset, write fonts.css.

Sources, the official GitHub releases: Geist and Geist Mono from vercel/geist-font v1.9.2
(binaries 1.900), Departure Mono from rektdeckard/departure-mono v1.500. Each archive is checked
against its sha256 before anything is read from it. Every face must hold REQUIRED before it is
subset to RANGES, with its licence file copied next to it.

Each web face gets a fallback face on a local system font, scaled so that a line of SAMPLE keeps
its width, with the web face's vertical metrics, so the swap moves nothing (the method of
mondetortues' scripts/font-fallbacks.py):

    size-adjust       = average advance of the web face / average advance of the system face
    ascent-override   = web ascender / units per em / size-adjust
    descent-override  = web descender / units per em / size-adjust
    line-gap-override = web line gap / units per em / size-adjust

The system faces are read from Liberation Sans and Liberation Mono, the metric clones of Arial and
Courier New (Debian and Ubuntu `fonts-liberation`), found with fc-match.

Usage:
    uv run scripts/fonts.py    # writes fonts/ and css/fonts.css
"""

from __future__ import annotations

import hashlib
import io
import subprocess
import sys
import urllib.request
import zipfile
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "fonts"
FONTS_CSS = ROOT / "css" / "fonts.css"
URL_PREFIX = "/fonts"
# Biome's line width in the sites (the new-site starter's biome.json): fonts.css lands in their assets.
LINE_WIDTH = 110

# Basic Latin and Latin-1 (the guillemets), oe and Y with diaeresis, General Punctuation (quotes,
# dashes), the euro sign.
RANGES = (
    (0x0000, 0x00FF),
    (0x0152, 0x0153),
    (0x0178, 0x0178),
    (0x2000, 0x206F),
    (0x20AC, 0x20AC),
)
UNICODE_RANGE = "U+0000-00FF, U+0152-0153, U+0178, U+2000-206F, U+20AC"
# What the copy needs from those ranges, checked in every face before subsetting. U+202F and U+2009
# are in no face, and U+00AD is not in Geist: French spacing uses U+00A0.
LATIN = (*range(0x0020, 0x007F), *(code for code in range(0x00A0, 0x0100) if code != 0x00AD))
# Quotes, dashes, the bullet, the ellipsis and the single guillemets.
PUNCTUATION = (0x2013, 0x2014, 0x2018, 0x2019, 0x201A, 0x201C, 0x201D, 0x201E, 0x2022, 0x2026, 0x2039, 0x203A)
REQUIRED = frozenset((*LATIN, 0x0152, 0x0153, 0x0178, 0x20AC, *PUNCTUATION))
FEATURES = [
    "kern",
    "liga",
    "clig",
    "calt",
    "ccmp",
    "locl",
    "mark",
    "mkmk",
    "case",
    "frac",
    "lnum",
    "onum",
    "pnum",
    "tnum",
]
USE_TYPO_METRICS = 1 << 7
SAMPLE = (
    "Antoine Neveux writes about software, the JVM, Linux and the small tools he builds. Un billet "
    "sur les automates de Conway et l\u2019été 2026\u00a0: « vivre et laisser vivre », soixante-quatre "
    "cellules sur une grille de 4 px."
)


@dataclass(frozen=True)
class Release:
    url: str
    sha256: str
    licence: str  # member path of the licence file
    licence_name: str


@dataclass(frozen=True)
class Fallback:
    weight: int
    system: str  # fc-match pattern of the metric clone
    local_names: tuple[str, ...]


@dataclass(frozen=True)
class Face:
    family: str
    release: Release
    member: str
    directory: str
    slug: str
    style: str
    weight: str  # the @font-face descriptor: "400", or "100 900" for a variable face
    fallbacks: tuple[Fallback, ...]


GEIST = Release(
    "https://github.com/vercel/geist-font/releases/download/v1.9.2/geist-font-v1.9.2.zip",
    "15f066d58dcb99fb10014a49913009fdaf41e464cfb8851a44b44e593c95d3d8",
    "geist-font/OFL.txt",
    "OFL.txt",
)
DEPARTURE = Release(
    "https://github.com/rektdeckard/departure-mono/releases/download/v1.500/DepartureMono-1.500.zip",
    "bf3e48059aeef4617ec585bdea81dcc3491c576b3e7a472f52faf40e09ee5c3a",
    "DepartureMono-1.500/LICENSE",
    "LICENSE",
)
ARIAL = ("Arial", "ArialMT", "Liberation Sans", "LiberationSans")
ARIAL_BOLD = (
    "Arial Bold",
    "Arial-BoldMT",
    "Liberation Sans Bold",
    "LiberationSans-Bold",
)
COURIER = ("Courier New", "CourierNewPSMT", "Liberation Mono", "LiberationMono")
FACES = (
    Face(
        "Geist",
        GEIST,
        "geist-font/Geist/variable/Geist[wght].ttf",
        "geist",
        "geist-variable",
        "normal",
        "100 900",
        (
            Fallback(400, "Liberation Sans:style=Regular", ARIAL),
            Fallback(600, "Liberation Sans:style=Bold", ARIAL_BOLD),
            # The brand weight: Arial has no heavier face, so its bold scaled to Geist at 800.
            Fallback(800, "Liberation Sans:style=Bold", ARIAL_BOLD),
        ),
    ),
    Face(
        "Geist",
        GEIST,
        "geist-font/Geist/variable/Geist-Italic[wght].ttf",
        "geist",
        "geist-italic-variable",
        "italic",
        "100 900",
        (),
    ),
    Face(
        "Geist Mono",
        GEIST,
        "geist-font/GeistMono/ttf/GeistMono-Regular.ttf",
        "geist",
        "geist-mono-regular",
        "normal",
        "400",
        (Fallback(400, "Liberation Mono:style=Regular", COURIER),),
    ),
    Face(
        "Departure Mono",
        DEPARTURE,
        "DepartureMono-1.500/DepartureMono-Regular.otf",
        "departure-mono",
        "departure-mono-regular",
        "normal",
        "400",
        (Fallback(400, "Liberation Mono:style=Regular", COURIER),),
    ),
)


class FontError(Exception):
    """A download, a checksum, a glyph or a system face is missing: nothing is written."""


def download(release: Release) -> zipfile.ZipFile:
    with urllib.request.urlopen(release.url, timeout=60) as response:
        data = response.read()
    digest = hashlib.sha256(data).hexdigest()
    if digest != release.sha256:
        raise FontError(f"{release.url}: sha256 {digest}, expected {release.sha256}")
    return zipfile.ZipFile(io.BytesIO(data))


def missing_glyphs(font: TTFont) -> list[str]:
    cmap = font.getBestCmap()
    return [f"U+{code:04X}" for code in sorted(REQUIRED) if code not in cmap]


def subset_woff2(source: bytes) -> bytes:
    options = subset.Options()
    options.flavor = "woff2"
    options.layout_features = FEATURES
    options.drop_tables += ["meta"]
    # recalcTimestamp=False keeps head.modified from the source, so the same input gives the same bytes.
    font = TTFont(io.BytesIO(source), recalcTimestamp=False)
    subsetter = subset.Subsetter(options)
    subsetter.populate(unicodes=[code for start, end in RANGES for code in range(start, end + 1)])
    subsetter.subset(font)
    buffer = io.BytesIO()
    subset.save_font(font, buffer, options)
    return buffer.getvalue()


def system_face(pattern: str) -> TTFont:
    result = subprocess.run(
        ["fc-match", "--format=%{file}", pattern],
        capture_output=True,
        text=True,
        check=True,
    )
    path = Path(result.stdout)
    family = pattern.split(":")[0].replace(" ", "")
    if family not in path.name:
        raise FontError(f"{pattern} is not installed (fc-match gave {path}): install fonts-liberation")
    return TTFont(path)


def average_advance(font: TTFont) -> float:
    """The advance of SAMPLE's characters, weighted by frequency, in em."""
    cmap, metrics = font.getBestCmap(), font["hmtx"]
    counts = Counter(SAMPLE)
    missing = sorted(character for character in counts if ord(character) not in cmap)
    if missing:
        raise FontError(f"no glyph for {missing} in a fallback measurement")
    total = sum(metrics[cmap[ord(character)]][0] * count for character, count in counts.items())
    return total / sum(counts.values()) / font["head"].unitsPerEm


def vertical_metrics(font: TTFont) -> tuple[float, float, float]:
    """The ascender, descender (positive) and line gap browsers use, in em."""
    upm, os2 = font["head"].unitsPerEm, font["OS/2"]
    if os2.fsSelection & USE_TYPO_METRICS:
        values = (os2.sTypoAscender, -os2.sTypoDescender, os2.sTypoLineGap)
    else:
        hhea = font["hhea"]
        values = (hhea.ascent, -hhea.descent, hhea.lineGap)
    return (values[0] / upm, values[1] / upm, values[2] / upm)


def web_instance(source: bytes, weight: int) -> TTFont:
    font = TTFont(io.BytesIO(source))
    return instantiateVariableFont(font, {"wght": weight}) if "fvar" in font else font


def fallback_block(face: Face, fallback: Fallback, source: bytes) -> str:
    web = web_instance(source, fallback.weight)
    size = average_advance(web) / average_advance(system_face(fallback.system))
    ascent, descent, gap = (value / size for value in vertical_metrics(web))
    sources = ", ".join(f'local("{name}")' for name in fallback.local_names)
    return "\n".join(
        [
            "@font-face {",
            f'  font-family: "{face.family} Fallback";',
            f"  font-weight: {fallback.weight};",
            biome_declaration("src", sources),
            f"  size-adjust: {size * 100:.2f}%;",
            f"  ascent-override: {ascent * 100:.2f}%;",
            f"  descent-override: {descent * 100:.2f}%;",
            f"  line-gap-override: {gap * 100:.2f}%;",
            "}",
        ]
    )


def biome_declaration(name: str, value: str) -> str:
    """A declaration as Biome formats it: on one line, or the value alone on the next one."""
    line = f"  {name}: {value};"
    if len(line) <= LINE_WIDTH:
        return line
    broken = f"    {value};"
    if len(broken) > LINE_WIDTH:
        raise FontError(f"{name}: {value} is too long for one line, and Biome would fill it")
    return f"  {name}:\n{broken}"


def face_block(face: Face, file_name: str) -> str:
    return "\n".join(
        [
            "@font-face {",
            f'  font-family: "{face.family}";',
            f"  font-style: {face.style};",
            f"  font-weight: {face.weight};",
            "  font-display: swap;",
            f'  src: url("{URL_PREFIX}/{face.directory}/{file_name}") format("woff2");',
            f"  unicode-range: {UNICODE_RANGE};",
            "}",
        ]
    )


HEADER = """\
/* Generated by scripts/fonts.py: never edit by hand, run `mise run fonts`.
 *
 * Geist and Geist Mono (vercel/geist-font v1.9.2, binaries 1.900) and Departure Mono
 * (rektdeckard/departure-mono v1.500), SIL Open Font License 1.1, licence files next to the fonts.
 * WOFF2 subsets of {ranges}.
 * No face holds U+202F, so French spacing uses U+00A0. File names carry a content hash, so they can
 * be cached as immutable.
 *
 * Each fallback face scales a local Arial or Courier New (or their clones, Liberation Sans and
 * Liberation Mono) to the width of the web face, with its vertical metrics, so the swap moves
 * nothing. Preload only the faces of the first paint: Geist upright, and Departure Mono when the
 * header sets it.
 */"""


def build() -> tuple[dict[Path, bytes], str]:
    archives = {release.url: download(release) for release in {face.release for face in FACES}}
    outputs: dict[Path, bytes] = {}
    blocks: list[str] = []
    fallbacks: list[str] = []
    for face in FACES:
        archive = archives[face.release.url]
        source = archive.read(face.member)
        missing = missing_glyphs(TTFont(io.BytesIO(source)))
        if missing:
            raise FontError(f"{face.member} lacks {', '.join(missing)}")
        woff2 = subset_woff2(source)
        file_name = f"{face.slug}.{hashlib.sha256(woff2).hexdigest()[:8]}.woff2"
        outputs[FONTS / face.directory / file_name] = woff2
        outputs[FONTS / face.directory / face.release.licence_name] = archive.read(face.release.licence)
        blocks.append(face_block(face, file_name))
        fallbacks += [fallback_block(face, fallback, source) for fallback in face.fallbacks]
    css = "\n\n".join([HEADER.format(ranges=UNICODE_RANGE), *blocks, *fallbacks]) + "\n"
    return outputs, css


def write(outputs: dict[Path, bytes], css: str) -> None:
    for directory in {path.parent for path in outputs}:
        directory.mkdir(parents=True, exist_ok=True)
        for stale in directory.glob("*.woff2"):
            if stale not in outputs:
                stale.unlink()
    for path, data in outputs.items():
        path.write_bytes(data)
    FONTS_CSS.parent.mkdir(parents=True, exist_ok=True)
    FONTS_CSS.write_text(css, encoding="utf-8")


def main() -> int:
    try:
        outputs, css = build()
    except (FontError, OSError, KeyError, subprocess.CalledProcessError) as error:
        print(f"fonts.py: {error}", file=sys.stderr)
        return 1
    write(outputs, css)
    for path, data in sorted(outputs.items()):
        print(f"{path.relative_to(ROOT)}  {len(data)} bytes")
    print(f"{FONTS_CSS.relative_to(ROOT)} written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
