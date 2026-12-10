# /// script
# requires-python = ">=3.15"
# dependencies = ["pillow==13.0.0", "pyyaml==6.0.4"]
# ///
"""Draw the default site icons: a Game of Life glider on its 3 by 3 grid, on a Mocha tile.

Live cells in mauve, dead cells in surface0, the tile in base, read from the DESIGN.md palette. Each
size is drawn at its own resolution on whole pixels, so no cell is ever scaled or blurred:

    icons/favicon.svg            16 px grid, for browsers that take an SVG icon
    icons/favicon.ico            16, 32 and 48 px frames, for the others
    icons/apple-touch-icon.png   180 px, opaque and full bleed: iOS rounds the corners itself

Usage:
    uv run scripts/favicon.py           # writes icons/
    uv run scripts/favicon.py --check   # writes nothing, exits 1 if a file is stale
"""

from __future__ import annotations

import argparse
import io
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
DESIGN = ROOT / "DESIGN.md"
ICONS = ROOT / "icons"
# The glider, heading down and right: (column, row) of its live cells.
GLIDER = frozenset({(1, 0), (2, 1), (0, 2), (1, 2), (2, 2)})
TILE, DEAD, LIVE = "base", "surface0", "mauve"
SUPERSAMPLE = 8


@dataclass(frozen=True)
class Layout:
    size: int
    cell: int
    gap: int
    margin: int
    radius: int

    def origin(self, index: int) -> int:
        return self.margin + index * (self.cell + self.gap)


SVG = Layout(16, 4, 1, 1, 3)
ICO = (Layout(16, 4, 1, 1, 3), Layout(32, 8, 2, 2, 6), Layout(48, 12, 3, 3, 9))
TOUCH = Layout(180, 40, 10, 20, 0)


def colours() -> dict[str, str]:
    lines = DESIGN.read_text(encoding="utf-8").splitlines()
    data = yaml.safe_load("\n".join(lines[1 : lines.index("---", 1)]))
    mocha = data["palette"]["mocha"]
    return {name: mocha[name] for name in (TILE, DEAD, LIVE)}


def cells() -> list[tuple[int, int, bool]]:
    return [(column, row, (column, row) in GLIDER) for row in range(3) for column in range(3)]


def svg(palette: dict[str, str]) -> str:
    def path(alive: bool) -> str:
        return "".join(
            f"M{SVG.origin(column)} {SVG.origin(row)}h{SVG.cell}v{SVG.cell}h-{SVG.cell}z"
            for column, row, live in cells()
            if live is alive
        )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SVG.size} {SVG.size}" '
        f'width="{SVG.size}" height="{SVG.size}">'
        f'<rect width="{SVG.size}" height="{SVG.size}" rx="{SVG.radius}" fill="{palette[TILE]}"/>'
        f'<g shape-rendering="crispEdges"><path fill="{palette[DEAD]}" d="{path(False)}"/>'
        f'<path fill="{palette[LIVE]}" d="{path(True)}"/></g></svg>\n'
    )


def raster(layout: Layout, palette: dict[str, str]) -> Image.Image:
    # Only the tile's rounded corners are antialiased; the cells land on whole pixels.
    big = layout.size * SUPERSAMPLE
    tile = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    ImageDraw.Draw(tile).rounded_rectangle(
        (0, 0, big - 1, big - 1), layout.radius * SUPERSAMPLE, fill=palette[TILE]
    )
    image = tile.resize((layout.size, layout.size), Image.Resampling.BOX)
    draw = ImageDraw.Draw(image)
    for column, row, alive in cells():
        left, top = layout.origin(column), layout.origin(row)
        colour = palette[LIVE] if alive else palette[DEAD]
        draw.rectangle((left, top, left + layout.cell - 1, top + layout.cell - 1), fill=colour)
    return image


def encode(image: Image.Image, **options: object) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, **options)
    return buffer.getvalue()


def render() -> dict[Path, bytes]:
    palette = colours()
    frames = [raster(layout, palette) for layout in ICO]
    return {
        ICONS / "favicon.svg": svg(palette).encode("utf-8"),
        ICONS / "favicon.ico": encode(
            frames[-1],
            format="ICO",
            sizes=[(layout.size, layout.size) for layout in ICO],
            append_images=frames[:-1],
        ),
        ICONS / "apple-touch-icon.png": encode(
            raster(TOUCH, palette).convert("RGB"), format="PNG", optimize=True
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="write nothing, fail if a file is stale")
    check = parser.parse_args().check
    try:
        outputs = render()
    except (KeyError, ValueError, yaml.YAMLError) as error:
        print(f"favicon.py: {error}", file=sys.stderr)
        return 1
    status = 0
    for path, content in outputs.items():
        if not check:
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(content)
        elif not path.is_file() or path.read_bytes() != content:
            print(f"favicon.py: {path.relative_to(ROOT)} is stale: run mise run favicon", file=sys.stderr)
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
