# /// script
# requires-python = ">=3.15"
# dependencies = ["pyyaml==6.0.4"]
# ///
"""Install or update antoine-design in a site under the web contract: one command, a plain copy.

1. Regenerates tokens.css and CONTRAST.md (scripts/tokens.py), and stops if a rule is broken.
2. Copies the system into the paths the site's Contract slots name: tokens.css to the Tokens slot;
   base, layout and utilities next to it; every component stylesheet and fonts.css into its
   components/ (the starter's main-css.html bundles them all); the shared JS into
   assets/js/antoine-design/; the default icons into assets/antoine-design/icons/; the pre-paint
   script and the partials into layouts/_partials/antoine-design/; the fonts and their licences into
   static/fonts/; the sprites into static/sprites/. The system owns these files and overwrites them; a
   site keeps its deviations in files of its own.
3. Writes or updates the line "antoine-design version: X" in docs/DESIGN-SYSTEM.md.
4. Prints the sha256 of the pre-paint script and fails if the Security headers file lacks it.

It refuses a site whose AGENTS.md is not on contract version 1, or whose CSS slot declares another
@layer order than the system's.

Usage:
    uv run scripts/sync.py /absolute/path/to/site     # or: mise -C <skill> run sync -- <site>
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import importlib.util
import re
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTRACT_VERSION = "1"
LAYERS = "@layer tokens, base, layout, components, utilities"
VERSION_LINE = "antoine-design version:"
JS_DIR = Path("assets/js/antoine-design")
ICONS_DIR = Path("assets/antoine-design/icons")
PARTIALS_DIR = Path("layouts/_partials/antoine-design")
PARTIAL = PARTIALS_DIR / "theme-init.html"
FONTS_DIR = Path("static/fonts")
SPRITES_DIR = Path("static/sprites")
SHARED_JS = ("theme-switch.js", "backdrop.js", "life-divider.js")
NEXT_TO_TOKENS = ("base.css", "layout.css", "utilities.css")
SLOT_ROW = re.compile(r"^\|\s*([^|]+?)\s*\|\s*(.*?)\s*\|\s*$")
BACKTICKED = re.compile(r"`([^`]+)`")


class SyncError(Exception):
    """The site can't take the system as it is: nothing past this point is written."""


@dataclass(frozen=True)
class Slots:
    tokens: Path
    security_headers: Path
    css: str


def read_slots(site: Path) -> Slots:
    agents = site / "AGENTS.md"
    if not agents.is_file():
        raise SyncError(f"{agents} is missing: is {site} a site under the web contract?")
    text = agents.read_text(encoding="utf-8")
    section = text.split("\n## Contract\n", 1)
    if len(section) != 2:
        raise SyncError(f"{agents.name} has no ## Contract section")
    body = section[1].split("\n## ", 1)[0]
    version = re.search(r"^Contract version:\s*(\S+)", body, re.MULTILINE)
    if not version or version.group(1) != CONTRACT_VERSION:
        raise SyncError(
            f"{agents.name}: contract version {version and version.group(1)}, "
            f"the sync knows {CONTRACT_VERSION}"
        )
    slots = {match.group(1): match.group(2) for line in body.splitlines() if (match := SLOT_ROW.match(line))}

    def first_path(slot: str) -> str:
        found = BACKTICKED.search(slots.get(slot, ""))
        if not found:
            raise SyncError(f"{agents.name}: the {slot} slot names no path in backticks")
        return found.group(1)

    css = first_path("CSS")
    if css.rstrip(";") != LAYERS:
        raise SyncError(f"{agents.name}: the CSS slot declares {css!r}, the system needs {LAYERS!r}")
    return Slots(Path(first_path("Tokens")), Path(first_path("Security headers")), css)


def regenerate_tokens() -> None:
    # The skill lives in the chezmoi source: no __pycache__ next to the scripts.
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("tokens", ROOT / "scripts" / "tokens.py")
    if spec is None or spec.loader is None:
        raise SyncError("scripts/tokens.py can't be loaded")
    tokens = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tokens)
    if tokens.run(check=False) != 0:
        raise SyncError("scripts/tokens.py found a broken rule: fix the front matter first")


def copies(site: Path, slots: Slots) -> dict[Path, Path]:
    """Every file to copy, source to destination."""
    css_dir = site / slots.tokens.parent
    plan = {ROOT / "tokens.css": site / slots.tokens}
    plan |= {ROOT / "css" / name: css_dir / name for name in NEXT_TO_TOKENS}
    plan |= {
        source: css_dir / "components" / source.name
        for source in sorted((ROOT / "css" / "components").glob("*.css"))
    }
    plan[ROOT / "css" / "fonts.css"] = css_dir / "components" / "fonts.css"
    plan |= {ROOT / "js" / name: site / JS_DIR / name for name in SHARED_JS}
    plan |= {source: site / ICONS_DIR / source.name for source in sorted((ROOT / "icons").glob("*.*"))}
    plan |= {
        source: site / PARTIALS_DIR / source.name for source in sorted((ROOT / "partials").glob("*.html"))
    }
    plan |= {
        source: site / FONTS_DIR / source.relative_to(ROOT / "fonts")
        for source in sorted((ROOT / "fonts").rglob("*"))
        if source.is_file()
    }
    plan |= {source: site / SPRITES_DIR / source.name for source in sorted((ROOT / "sprites").glob("*.svg"))}
    return plan


def remove_stale_fonts(site: Path, plan: dict[Path, Path]) -> list[Path]:
    """Font files carry a content hash in their name: drop the ones a new build replaced."""
    written = set(plan.values())
    stale = [
        path
        for directory in {destination.parent for destination in written if destination.suffix == ".woff2"}
        if directory.is_dir()
        for path in directory.glob("*.woff2")
        if path not in written
    ]
    for path in stale:
        path.unlink()
    return stale


def write_partial(site: Path) -> Path:
    script = (ROOT / "js" / "theme-init.js").read_text(encoding="utf-8")
    destination = site / PARTIAL
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(f"<script>{script}</script>\n", encoding="utf-8")
    return destination


def design_version() -> str:
    lines = (ROOT / "DESIGN.md").read_text(encoding="utf-8").splitlines()
    for line in lines[1 : lines.index("---", 1)]:
        if line.startswith("designVersion:"):
            return line.split(":", 1)[1].strip()
    raise SyncError("DESIGN.md has no designVersion")


def record_version(site: Path, version: str) -> Path:
    path = site / "docs" / "DESIGN-SYSTEM.md"
    if not path.is_file():
        raise SyncError(f"{path} is missing: the contract requires it")
    lines = path.read_text(encoding="utf-8").splitlines()
    line = f"{VERSION_LINE} {version}"
    found = [index for index, existing in enumerate(lines) if existing.startswith(VERSION_LINE)]
    if len(found) > 1:
        raise SyncError(f"{path.name} has {len(found)} '{VERSION_LINE}' lines, keep one")
    if found:
        lines[found[0]] = line
    else:
        heading = next((index for index, existing in enumerate(lines) if existing.startswith("# ")), -1)
        lines[heading + 1 : heading + 1] = ["", line]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def script_hash() -> str:
    digest = hashlib.sha256((ROOT / "js" / "theme-init.js").read_bytes()).digest()
    return "'sha256-" + base64.b64encode(digest).decode() + "'"


def sync(site: Path) -> int:
    slots = read_slots(site)
    regenerate_tokens()
    plan = copies(site, slots)
    for source, destination in plan.items():
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    stale = remove_stale_fonts(site, plan)
    partial = write_partial(site)
    version = design_version()
    docs = record_version(site, version)
    for destination in sorted(plan.values()):
        print(f"copied   {destination.relative_to(site)}")
    for path in stale:
        print(f"removed  {path.relative_to(site)}")
    print(f"wrote    {partial.relative_to(site)}")
    print(f"recorded {docs.relative_to(site)}: {VERSION_LINE} {version}")
    digest = script_hash()
    print(f"pre-paint script hash: {digest}")
    headers = site / slots.security_headers
    if not headers.is_file() or digest not in headers.read_text(encoding="utf-8"):
        print(
            f"sync.py: {slots.security_headers} does not allow the pre-paint script: add {digest} to "
            "script-src, in every location, in the same change",
            file=sys.stderr,
        )
        return 1
    print(f"hash found in {slots.security_headers}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("site", type=Path, help="the site's directory, an absolute path")
    site = parser.parse_args().site.expanduser()
    if not site.is_absolute():
        print(
            f"sync.py: {site} is relative; mise runs this from the skill, so give an absolute path",
            file=sys.stderr,
        )
        return 2
    try:
        return sync(site)
    except (SyncError, OSError, ValueError) as error:
        print(f"sync.py: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
