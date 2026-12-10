# /// script
# requires-python = ">=3.15"
# dependencies = []
# ///
"""Write preview/preview-dark.html (Mocha) from preview/preview.html (Latte), the one hand-kept page.

Each replacement must match exactly once, so a change to the Latte page that breaks one fails here
instead of leaving the two pages apart.

Usage:
    uv run scripts/previews.py           # writes preview/preview-dark.html
    uv run scripts/previews.py --check   # writes nothing, exits 1 if it is stale
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LATTE = ROOT / "preview" / "preview.html"
MOCHA = ROOT / "preview" / "preview-dark.html"
REPLACEMENTS = (
    ('<html lang="en" data-theme="latte">', '<html lang="en" data-theme="mocha">'),
    ('<meta name="color-scheme" content="light">', '<meta name="color-scheme" content="dark">'),
    ("<title>antoine-design: catalog, Latte</title>", "<title>antoine-design: catalog, Mocha</title>"),
    ("version 0.4.0, Latte (day)", "version 0.4.0, Mocha (night)"),
    ("sites, in Catppuccin Latte.", "sites, in Catppuccin Mocha."),
    (
        '<a href="/preview/preview-dark.html">The same page in Mocha</a>\n        shows the night theme.',
        '<a href="/preview/preview.html">The same page in Latte</a>\n        shows the day theme.',
    ),
    (
        '<a href="/preview/preview-dark.html">Mocha catalog</a>',
        '<a href="/preview/preview.html">Latte catalog</a>',
    ),
)


def render(latte: str) -> str:
    mocha = latte
    for old, new in REPLACEMENTS:
        count = mocha.count(old)
        if count != 1:
            raise SystemExit(f"previews.py: {old!r} appears {count} times in {LATTE.name}, expected once")
        mocha = mocha.replace(old, new)
    return mocha


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="write nothing, fail if the page is stale")
    check = parser.parse_args().check
    mocha = render(LATTE.read_text(encoding="utf-8"))
    if check:
        if not MOCHA.exists() or MOCHA.read_text(encoding="utf-8") != mocha:
            print(f"previews.py: {MOCHA.name} is stale: run mise run previews", file=sys.stderr)
            return 1
        return 0
    MOCHA.write_text(mocha, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
