# /// script
# requires-python = ">=3.15"
# dependencies = ["pillow==13.0.0", "pyyaml==6.0.4"]
# ///
"""Install or update antoine-design in a site under the web contract: one command, a plain copy.

1. Checks everything before writing anything: the site's AGENTS.md is on contract version 2, its
   Design system slot says antoine-design, its Tokens slot names both themes, its CSS slot declares
   the system's @layer order; docs/DESIGN-SYSTEM.md exists with at most one version line; every
   destination, and every path in the manifest of the last sync, lies inside the site. In the skill,
   tokens.css and CONTRAST.md must be current and every rule must hold (scripts/tokens.py --check),
   and icons/ must match what scripts/favicon.py draws: the sync writes nothing in the skill.
2. Copies the system into the paths the site's Contract slots name: tokens.css to the Tokens slot;
   base, layout and utilities next to it; every component stylesheet and fonts.css into its
   components/ (the starter's main-css.html bundles them all); the shared JS into
   assets/js/antoine-design/; the default icons into assets/antoine-design/icons/; the pre-paint
   script and the partials into layouts/_partials/antoine-design/; the fonts and their licences into
   static/fonts/; the sprites into static/sprites/. The system owns these files and overwrites them; a
   site keeps its deviations in files of its own.
3. Removes what the last sync copied and the system no longer has, from the manifest it keeps in
   assets/antoine-design/manifest.txt, and writes the new manifest. With no manifest yet, it removes
   nothing.
4. Writes or updates the line "antoine-design version: X" in docs/DESIGN-SYSTEM.md.
5. Warns about what the starter's own theme system left behind (SKILL.md, "On first adoption").
6. Prints the sha256 of the pre-paint script and fails if the Security headers file lacks it.

Usage:
    uv run scripts/sync.py /absolute/path/to/site     # or: mise -C <skill> run sync -- <site>
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import importlib.util
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTRACT_VERSION = "2"
DESIGN_SYSTEM = "antoine-design"
LAYERS = "@layer tokens, base, layout, components, utilities"
VERSION_LINE = "antoine-design version:"
JS_DIR = Path("assets/js/antoine-design")
ICONS_DIR = Path("assets/antoine-design/icons")
MANIFEST = Path("assets/antoine-design/manifest.txt")
PARTIALS_DIR = Path("layouts/_partials/antoine-design")
PARTIAL = PARTIALS_DIR / "theme-init.html"
FONTS_DIR = Path("static/fonts")
SPRITES_DIR = Path("static/sprites")
DESIGN_DOC = Path("docs/DESIGN-SYSTEM.md")
SHARED_JS = ("theme-switch.js", "backdrop.js", "life-divider.js", "field.js")
NEXT_TO_TOKENS = ("base.css", "layout.css", "utilities.css")
SLOT_ROW = re.compile(r"^\|\s*([^|]+?)\s*\|\s*(.*?)\s*\|\s*$")
BACKTICKED = re.compile(r"`([^`]+)`")
SINGLE_THEME = re.compile(r"\b(light|dark) only\b")
MANIFEST_HEADER = (
    "# Written by the antoine-design sync: the files it copied, one per line. The next sync removes\n"
    "# those the system no longer has. Never edit it by hand.\n"
)
# The new-site starter's own theme system, which the system replaces (SKILL.md, "On first
# adoption"). Keyed on names that outlive the starter's edits: the partial, the module, the class.
STARTER_PARTIAL = Path("layouts/_partials/theme-script.html")
STARTER_TEMPLATE = ROOT.parent / "new-site" / "template"
STARTER_MAIN_JS = Path("assets/js/main.js")
PARTIAL_CALL = re.compile(r"partial(?:Cached)?\s+\"theme-script\.html\"")
INLINE_SCRIPT = re.compile(r"<script[^>]*>(.*?)</script>", re.DOTALL)
# A custom property read with no fallback, and one declared: the lookbehind keeps a BEM modifier
# before a pseudo-class (.button--icon:hover) from passing for a declaration.
CSS_READ = re.compile(r"var\(\s*(--[\w-]+)\s*\)")
CSS_DECLARED = re.compile(r"(?<![\w-])(--[\w-]+)\s*:")
# The starter's partials that read a token's value from tokens.css, and their "--name" arguments.
TOKEN_PARTIAL = re.compile(r"partial(?:Cached)?\s+\"token-(?:colors|value)\.html\"")
TOKEN_ARGUMENT = re.compile(r"\"(--[\w-]+)\"")
STARTER_TEXT = {
    DESIGN_DOC: (
        (re.compile(r"`\.(?:light|dark)`"), "the starter's .light and .dark theme classes"),
        (re.compile(r"\b44 ?px\b"), "the starter's 44 px target, where the system's is 24 px"),
        (re.compile(r"theme-script\.html"), "the starter's pre-paint script"),
    ),
    Path("AGENTS.md"): (
        (re.compile(r"no infinite animation"), "the starter's ban on infinite animation"),
        (re.compile(r"`\.(?:light|dark)`"), "the starter's .light and .dark theme classes"),
        (re.compile(r"theme-script\.html"), "the starter's pre-paint script"),
    ),
}


class SyncError(Exception):
    """The site or the skill can't take a sync as it is: nothing has been written yet."""


@dataclass(frozen=True)
class Slots:
    tokens: Path
    security_headers: Path
    css: str


@dataclass(frozen=True)
class Plan:
    copies: dict[Path, Path]  # source in the skill -> destination in the site
    partial: Path
    partial_text: str
    manifest: list[str]  # site-relative paths, sorted
    stale: list[Path]  # files the last sync copied that the system no longer has
    docs: Path
    docs_text: str
    version: str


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
    design = slots.get("Design system", "").strip("` ")
    if not design:
        raise SyncError(f"{agents.name}: no Design system slot, which contract version 2 requires")
    if design == "own":
        raise SyncError(
            f"{agents.name}: the Design system slot says own, so the site keeps its own design system "
            f"and the sync installs nothing; set it to {DESIGN_SYSTEM} to adopt this one"
        )
    if design != DESIGN_SYSTEM:
        raise SyncError(
            f"{agents.name}: the Design system slot says {design!r}, the sync installs {DESIGN_SYSTEM}"
        )
    if single := SINGLE_THEME.search(slots.get("Tokens", "")):
        raise SyncError(
            f"{agents.name}: the Tokens slot says {single.group(0)}, but {DESIGN_SYSTEM} ships both themes "
            "and a theme switch"
        )

    def first_path(slot: str) -> str:
        found = BACKTICKED.search(slots.get(slot, ""))
        if not found:
            raise SyncError(f"{agents.name}: the {slot} slot names no path in backticks")
        return found.group(1)

    css = first_path("CSS")
    if css.rstrip(";") != LAYERS:
        raise SyncError(f"{agents.name}: the CSS slot declares {css!r}, the system needs {LAYERS!r}")
    return Slots(
        inside(site, Path(first_path("Tokens")), "the Tokens slot"),
        inside(site, Path(first_path("Security headers")), "the Security headers slot"),
        css,
    )


def inside(site: Path, path: Path, what: str) -> Path:
    """The path, resolved, if it lies inside the site; an absolute or ../ path that escapes it fails."""
    resolved = (site / path).resolve()
    if not resolved.is_relative_to(site) or resolved == site:
        raise SyncError(f"{what} points outside the site: {path}")
    return resolved


def load_script(name: str):
    # The skill lives in the chezmoi source: no __pycache__ next to the scripts, and nothing written.
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    if spec is None or spec.loader is None:
        raise SyncError(f"scripts/{name}.py can't be loaded")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_tokens() -> None:
    if load_script("tokens").run(check=True) != 0:
        raise SyncError(
            "the skill's generated files are stale or a rule is broken: run mise run tokens in the skill"
        )


def check_icons() -> None:
    stale = [
        path.relative_to(ROOT)
        for path, content in load_script("favicon").render().items()
        if not path.is_file() or path.read_bytes() != content
    ]
    if stale:
        raise SyncError(f"{', '.join(map(str, stale))} stale: run mise run favicon in the skill")


def copies(site: Path, slots: Slots) -> dict[Path, Path]:
    """Every file to copy, source to destination."""
    css_dir = slots.tokens.parent
    plan = {ROOT / "tokens.css": slots.tokens}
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


def design_version() -> str:
    lines = (ROOT / "DESIGN.md").read_text(encoding="utf-8").splitlines()
    for line in lines[1 : lines.index("---", 1)]:
        if line.startswith("designVersion:"):
            return line.split(":", 1)[1].strip()
    raise SyncError("DESIGN.md has no designVersion")


def recorded_docs(site: Path, version: str) -> tuple[Path, str]:
    """docs/DESIGN-SYSTEM.md with the version line written or updated, not yet saved."""
    path = site / DESIGN_DOC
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
    return path, "\n".join(lines) + "\n"


def previous_manifest(site: Path) -> list[Path]:
    """The files the last sync copied, each checked to lie inside the site; none on a first sync."""
    path = site / MANIFEST
    if not path.is_file():
        return []
    entries = [line.strip() for line in path.read_text(encoding="utf-8").splitlines()]
    return [
        inside(site, Path(entry), f"{MANIFEST} entry")
        for entry in entries
        if entry and not entry.startswith("#")
    ]


def plan_sync(site: Path, slots: Slots) -> Plan:
    version = design_version()
    docs, docs_text = recorded_docs(site, version)
    planned = {
        source: inside(site, destination.relative_to(site), "a destination")
        for source, destination in copies(site, slots).items()
    }
    partial = inside(site, PARTIAL, "a destination")
    written = {*planned.values(), partial}
    manifest = sorted(path.relative_to(site).as_posix() for path in written)
    stale = sorted(path for path in previous_manifest(site) if path not in written and path.is_file())
    script = (ROOT / "js" / "theme-init.js").read_text(encoding="utf-8")
    return Plan(planned, partial, f"<script>{script}</script>\n", manifest, stale, docs, docs_text, version)


def write_if_changed(path: Path, data: bytes) -> bool:
    if path.is_file() and path.read_bytes() == data:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return True


def apply(site: Path, plan: Plan) -> list[str]:
    """Write the plan; return what changed, one line each."""
    outputs = {destination: source.read_bytes() for source, destination in plan.copies.items()}
    outputs[plan.partial] = plan.partial_text.encode()
    outputs[site / MANIFEST] = (MANIFEST_HEADER + "".join(f"{entry}\n" for entry in plan.manifest)).encode()
    outputs[plan.docs] = plan.docs_text.encode()
    changed = [
        f"wrote    {path.relative_to(site)}" for path, data in outputs.items() if write_if_changed(path, data)
    ]
    for path in plan.stale:
        path.unlink()
        changed.append(f"removed  {path.relative_to(site)}")
    return changed


def script_hash(script: str) -> str:
    digest = hashlib.sha256(script.encode()).digest()
    return "'sha256-" + base64.b64encode(digest).decode() + "'"


def starter_hashes(site: Path) -> set[str]:
    """The starter's pre-paint script, from the site's copy of the partial and from the starter itself."""
    partials = [site / STARTER_PARTIAL, STARTER_TEMPLATE / STARTER_PARTIAL]
    return {
        script_hash(match.group(1))
        for path in partials
        if path.is_file()
        for match in INLINE_SCRIPT.finditer(path.read_text(encoding="utf-8"))
    }


def leftovers(site: Path, slots: Slots, headers: str, digest: str) -> list[str]:
    """What the starter's theme system left in place, and what the system's markup needs."""
    found = []
    if (site / STARTER_PARTIAL).is_file():
        found.append(f"{STARTER_PARTIAL} is the starter's pre-paint script: delete it")
    for template in sorted((site / "layouts").rglob("*.html")):
        text = template.read_text(encoding="utf-8")
        where = template.relative_to(site)
        if PARTIAL_CALL.search(text):
            found.append(f"{where} calls theme-script.html: call antoine-design/theme-init.html instead")
        if 'class="theme-switch"' in text and "theme-switch__icon" not in text:
            found.append(f"{where} has a theme switch without the system's markup: take the catalog's")
    main_js = site / STARTER_MAIN_JS
    if main_js.is_file() and "theme-switch" in main_js.read_text(encoding="utf-8"):
        found.append(f"{STARTER_MAIN_JS} binds .theme-switch too: remove the starter's theme code from it")
    headers_file = slots.security_headers.relative_to(site)
    for starter in sorted(starter_hashes(site) - {digest}):
        if starter in headers:
            found.append(f"{headers_file} still allows the starter's pre-paint script {starter}: remove it")
    for relative, markers in STARTER_TEXT.items():
        path = site / relative
        text = path.read_text(encoding="utf-8") if path.is_file() else ""
        found += [f"{relative} still holds {why}" for pattern, why in markers if pattern.search(text)]
    if not re.search(r"img-src[^;\"]*\bdata:", headers):
        found.append(f"{headers_file}: img-src lacks data:, which the Game of Life divider's mask needs")
    found += unresolved_properties(site, slots)
    found += unresolved_template_tokens(site, slots)
    return found


def unresolved_template_tokens(site: Path, slots: Slots) -> list[str]:
    """Templates reading a token through the starter's token-colors.html or token-value.html that the
    system's tokens.css doesn't define: the starter's Open Graph card reads its own text tokens."""
    declared = set(CSS_DECLARED.findall(slots.tokens.read_text(encoding="utf-8")))
    found = []
    for template in sorted((site / "layouts").rglob("*.html")):
        names = {
            name
            for line in template.read_text(encoding="utf-8").splitlines()
            if TOKEN_PARTIAL.search(line)
            for name in TOKEN_ARGUMENT.findall(line)
        }
        missing = sorted(names - declared)
        if missing:
            tokens_file = slots.tokens.relative_to(site)
            found.append(
                f"{template.relative_to(site)} reads {', '.join(missing)} from {tokens_file}, "
                "which the system doesn't define: read its roles instead (SKILL.md, On first adoption)"
            )
    return found


def unresolved_properties(site: Path, slots: Slots) -> list[str]:
    """Site stylesheets reading, with no fallback, a custom property that no stylesheet declares: a
    starter component left behind reads tokens the system's tokens.css no longer has."""
    sheets = sorted(slots.tokens.parent.rglob("*.css"))
    texts = {sheet: sheet.read_text(encoding="utf-8") for sheet in sheets}
    declared = {name for text in texts.values() for name in CSS_DECLARED.findall(text)}
    found = []
    for sheet, text in texts.items():
        missing = sorted(set(CSS_READ.findall(text)) - declared)
        if missing:
            found.append(
                f"{sheet.relative_to(site)} reads {', '.join(missing)}, which no stylesheet declares: "
                "move it onto the system's tokens, or delete it"
            )
    return found


def sync(site: Path) -> int:
    slots = read_slots(site)
    check_tokens()
    check_icons()
    plan = plan_sync(site, slots)
    for line in apply(site, plan) or ["nothing changed"]:
        print(line)
    print(f"recorded {DESIGN_DOC}: {VERSION_LINE} {plan.version}")
    headers = slots.security_headers.read_text(encoding="utf-8") if slots.security_headers.is_file() else ""
    digest = script_hash((ROOT / "js" / "theme-init.js").read_text(encoding="utf-8"))
    sys.stdout.flush()
    for warning in leftovers(site, slots, headers, digest):
        print(f"sync.py: warning: {warning}", file=sys.stderr)
    print(f"pre-paint script hash: {digest}")
    where = slots.security_headers.relative_to(site)
    if digest not in headers:
        print(
            f"sync.py: {where} does not allow the pre-paint script: add {digest} to script-src, in every "
            "location, in the same change",
            file=sys.stderr,
        )
        return 1
    print(f"hash found in {where}")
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
        return sync(site.resolve())
    except (SyncError, OSError, ValueError) as error:
        print(f"sync.py: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
