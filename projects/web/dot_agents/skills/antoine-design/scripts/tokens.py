# /// script
# requires-python = ">=3.15"
# dependencies = ["pyyaml==6.0.4"]
# ///
"""Generate tokens.css and CONTRAST.md from the DESIGN.md front matter; fail on any broken rule.

The front matter's `colors` hold one role per key: unprefixed for Mocha, `latte-` for Latte. Its
`contrast` map says how each role is checked, and `palette` holds the two Catppuccin flavours every
role must come from. Ratios are WCAG 2 contrast (G18), compared unrounded with their threshold, so
4.499 fails 4.5.

tokens.css follows the web contract (CONTRACT.md, section 6, and the new-site starter's
tests/test_tokens.py): `--palette-latte-*` and `--palette-mocha-*` hold the only hex values, each
role is `--color-<role>: light-dark(<Latte>, <Mocha>)` with its contrast annotation on the line
above, and `color-scheme: light dark` on `:root` follows the system until `data-theme` pins it.

Usage:
    uv run scripts/tokens.py           # writes tokens.css and CONTRAST.md, exits 1 on a broken rule
    uv run scripts/tokens.py --check   # writes nothing, exits 1 if a generated file is stale too
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DESIGN = ROOT / "DESIGN.md"
CONTRAST = ROOT / "CONTRAST.md"
TOKENS = ROOT / "tokens.css"
# Where the system's own files use tokens: every custom property they read must be a token of
# tokens.css or declared in one of these stylesheets (a component's own variable).
USAGE_GLOBS = ("css/**/*.css", "js/**/*.js", "preview/**/*.css", "preview/**/*.js", "preview/**/*.html")
USES = re.compile(r"var\(\s*(--[\w-]+)|(?:getPropertyValue|token)\(\s*\"(--[\w-]+)\"")
DECLARES = re.compile(r"(?<![\w-])(--[\w-]+)\s*:")
REFERENCE = re.compile(r"^\{([\w-]+)\.([\w-]+)\}$")
# The Stitch spec's sections, in its order when present; the system's own follow, the agent guide
# last. A repeated heading makes the file invalid.
SECTIONS = (
    "Overview",
    "Colors",
    "Typography",
    "Layout",
    "Elevation & Depth",
    "Shapes",
    "Components",
    "Do's and Don'ts",
    "Themes",
    "Motion",
    "Game of Life (and other motifs)",
    "Agent Prompt Guide",
)

THEMES = ("mocha", "latte")
# light-dark() takes the light value first: Latte, then Mocha.
CSS_THEME_ORDER = ("latte", "mocha")
THEME_SCHEMES = {"latte": "light", "mocha": "dark"}
LAYERS = "@layer tokens, base, layout, components, utilities;"
LATTE_PREFIX = "latte-"
ROOT_FONT_PX = 16
GENERIC_FAMILIES = frozenset(
    {"serif", "sans-serif", "monospace", "cursive", "fantasy", "system-ui", "ui-serif", "ui-sans-serif"}
    | {"ui-monospace", "ui-rounded", "math", "emoji", "fangsong"}
)
TEXT_MINIMUM = 4.5
LARGE_MINIMUM = 3.0
UI_MINIMUM = 3.0
# WCAG large-scale text: 18 pt, or 14 pt bold (Understanding SC 1.4.3), in CSS pixels.
LARGE_PX = 18 * 4 / 3
LARGE_BOLD_PX = 14 * 4 / 3
BOLD = 700
# Latte (DESIGN.md, ## Colors): text and links only in these; mauve and red only on base. No other
# accent may draw text or a thin UI line. The one exception, settled with Antoine: a label in base on a
# solid mauve fill (the primary button), 4.788:1.
LATTE_TEXT_ANYWHERE = frozenset({"text", "subtext1"})
LATTE_TEXT_ON_BASE = frozenset({"mauve", "red"})
LATTE_LABEL_ON_FILL = {"base": frozenset({"mauve"})}
LATTE_ACCENTS = frozenset(
    {"rosewater", "flamingo", "pink", "mauve", "red", "maroon", "peach", "yellow", "green", "teal"}
    | {"sky", "sapphire", "blue", "lavender"}
)
# Typography properties of the Stitch spec, and the custom property suffix each one becomes.
TYPE_PROPERTIES = {
    "fontSize": "size",
    "lineHeight": "leading",
    "fontWeight": "weight",
    "letterSpacing": "tracking",
    "fontFeature": "features",
    "fontVariation": "variations",
}


class DesignError(Exception):
    """The front matter is malformed: the generator stops before computing anything."""


@dataclass(frozen=True)
class Colour:
    name: str  # Catppuccin name, for example "mauve"
    hex: str


@dataclass(frozen=True)
class Pair:
    theme: str
    role: str
    colour: Colour
    surface: str
    background: Colour
    kind: str  # "text" or "ui"
    minimum: float
    ratio: float

    @property
    def passes(self) -> bool:
        return self.ratio >= self.minimum


@dataclass(frozen=True)
class TypeStyle:
    name: str
    family: str
    size_px: float
    weight: int
    properties: dict[str, object]

    @property
    def large(self) -> bool:
        return self.size_px >= LARGE_PX or (self.size_px >= LARGE_BOLD_PX and self.weight >= BOLD)

    @property
    def minimum(self) -> float:
        return LARGE_MINIMUM if self.large else TEXT_MINIMUM


@dataclass(frozen=True)
class Design:
    version: str
    palette: dict[str, dict[str, str]]  # theme -> Catppuccin name -> hex, in palette order
    roles: dict[str, dict[str, Colour]]  # theme -> role -> colour
    surfaces: tuple[str, ...]
    text: dict[str, tuple[str, ...]]
    ui: dict[str, tuple[str, ...]]
    decorative: dict[str, str]
    styles: tuple[TypeStyle, ...]
    fonts: dict[str, tuple[str, ...]]
    spacing: dict[str, str]
    rounded: dict[str, str]
    strokes: dict[str, str]
    motion: dict[str, str]
    layers: dict[str, str]


def read_front_matter(path: Path) -> dict:
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != "---":
        raise DesignError(f"{path.name}: the front matter must open on the first line with ---")
    try:
        end = lines.index("---", 1)
    except ValueError as error:
        raise DesignError(f"{path.name}: the front matter has no closing ---") from error
    data = yaml.safe_load("\n".join(lines[1:end]))
    if not isinstance(data, dict):
        raise DesignError(f"{path.name}: the front matter is not a YAML mapping")
    return data


def parse_palette(data: dict) -> dict[str, dict[str, str]]:
    palette = data.get("palette") or {}
    flavours = {
        theme: {name: str(value).lower() for name, value in (palette.get(theme) or {}).items()}
        for theme in THEMES
    }
    if not all(flavours.values()):
        raise DesignError("palette: needs both mocha and latte")
    if set(flavours["mocha"]) != set(flavours["latte"]):
        raise DesignError("palette: mocha and latte must name the same colours")
    return flavours


def parse_roles(data: dict, palette: dict[str, dict[str, str]]) -> dict[str, dict[str, Colour]]:
    colours = data.get("colors") or {}
    split = {
        "mocha": {key: value for key, value in colours.items() if not key.startswith(LATTE_PREFIX)},
        "latte": {
            key.removeprefix(LATTE_PREFIX): value
            for key, value in colours.items()
            if key.startswith(LATTE_PREFIX)
        },
    }
    unpaired = set(split["mocha"]) ^ set(split["latte"])
    if unpaired:
        raise DesignError(f"colors: each role needs a Mocha and a latte- value: {sorted(unpaired)}")
    return {
        theme: {role: to_colour(theme, role, value, palette[theme]) for role, value in split[theme].items()}
        for theme in THEMES
    }


def to_colour(theme: str, role: str, value: object, flavour: dict[str, str]) -> Colour:
    hex_value = str(value).lower()
    names = [name for name, candidate in flavour.items() if candidate == hex_value]
    if not names:
        raise DesignError(f"colors: {role} is {hex_value}, not a Catppuccin {theme.capitalize()} colour")
    return Colour(names[0], hex_value)


def parse_contrast(data: dict, roles: set[str]) -> tuple[tuple[str, ...], dict, dict, dict[str, str]]:
    contrast = data.get("contrast") or {}
    surfaces = tuple(contrast.get("surfaces") or ())
    text = {role: tuple(on) for role, on in (contrast.get("text") or {}).items()}
    ui = {role: tuple(on) for role, on in (contrast.get("ui") or {}).items()}
    decorative = {role: str(why) for role, why in (contrast.get("decorative") or {}).items()}
    groups = [set(surfaces), set(text), set(ui), set(decorative)]
    classified = [role for group in groups for role in group]
    twice = sorted({role for role in classified if classified.count(role) > 1})
    if twice:
        raise DesignError(f"contrast: roles in more than one group: {twice}")
    unknown = sorted(set(classified) - roles)
    if unknown:
        raise DesignError(f"contrast: roles not in colors: {unknown}")
    unclassified = sorted(roles - set(classified))
    if unclassified:
        raise DesignError(f"contrast: roles with no group (surfaces, text, ui or decorative): {unclassified}")
    backgrounds = {on for group in (text, ui) for ons in group.values() for on in ons}
    stray = sorted(backgrounds - roles)
    if stray:
        raise DesignError(f"contrast: drawn on roles that don't exist: {stray}")
    return surfaces, text, ui, decorative


def parse_px(value: object, where: str) -> float:
    text = str(value)
    if not text.endswith("px"):
        raise DesignError(f"{where}: expected a px value, got {text!r}")
    return float(text.removesuffix("px"))


def parse_styles(data: dict) -> tuple[TypeStyle, ...]:
    return tuple(
        TypeStyle(
            name,
            str(style["fontFamily"]),
            parse_px(style["fontSize"], f"typography.{name}"),
            int(style["fontWeight"]),
            dict(style),
        )
        for name, style in (data.get("typography") or {}).items()
    )


def parse_fonts(data: dict, styles: tuple[TypeStyle, ...]) -> dict[str, tuple[str, ...]]:
    fonts = {key: tuple(str(name) for name in stack) for key, stack in (data.get("fonts") or {}).items()}
    families = {stack[0] for stack in fonts.values() if stack}
    orphans = sorted({style.family for style in styles} - families)
    if orphans:
        raise DesignError(f"fonts: no stack starts with {orphans}")
    return fonts


def group(data: dict, name: str) -> dict[str, str]:
    return {str(key): str(value) for key, value in (data.get(name) or {}).items()}


def check_references(data: dict) -> None:
    """Every {group.token} reference of a component points to a token of the front matter."""
    for component, properties in (data.get("components") or {}).items():
        for name, value in (properties or {}).items():
            match = REFERENCE.match(str(value))
            if str(value).startswith("{") and not match:
                raise DesignError(f"components.{component}.{name}: malformed reference {value!r}")
            if match and match.group(2) not in (data.get(match.group(1)) or {}):
                raise DesignError(f"components.{component}.{name}: {value} is not a token")


def load(path: Path) -> Design:
    data = read_front_matter(path)
    check_references(data)
    palette = parse_palette(data)
    roles = parse_roles(data, palette)
    surfaces, text, ui, decorative = parse_contrast(data, set(roles["mocha"]))
    version = str(data.get("designVersion") or "")
    if not version:
        raise DesignError("designVersion: missing")
    styles = parse_styles(data)
    spacing = group(data, "spacing")
    rounded = group(data, "rounded")
    strokes = group(data, "strokes")
    motion = group(data, "motion")
    layers = group(data, "layers")
    fonts = parse_fonts(data, styles)
    return Design(
        version,
        palette,
        roles,
        surfaces,
        text,
        ui,
        decorative,
        styles,
        fonts,
        spacing,
        rounded,
        strokes,
        motion,
        layers,
    )


def luminance(hex_value: str) -> float:
    channels = (int(hex_value[index : index + 2], 16) / 255 for index in (1, 3, 5))
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(first: str, second: str) -> float:
    lighter, darker = sorted((luminance(first), luminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def pairs(design: Design) -> list[Pair]:
    groups = (("text", design.text, TEXT_MINIMUM), ("ui", design.ui, UI_MINIMUM))
    return [
        Pair(
            theme,
            role,
            colours[role],
            surface,
            colours[surface],
            kind,
            minimum,
            contrast(colours[role].hex, colours[surface].hex),
        )
        for theme, colours in design.roles.items()
        for kind, group, minimum in groups
        for role, surfaces in group.items()
        for surface in surfaces
    ]


def latte_problems(design: Design) -> list[str]:
    latte = design.roles["latte"]
    problems = []
    for role, surfaces in design.text.items():
        name = latte[role].name
        on_base = all(latte[surface].name == "base" for surface in surfaces)
        on_fill = name in LATTE_LABEL_ON_FILL and all(
            latte[surface].name in LATTE_LABEL_ON_FILL[name] for surface in surfaces
        )
        if name in LATTE_TEXT_ANYWHERE or (name in LATTE_TEXT_ON_BASE and on_base) or on_fill:
            continue
        where = "on base only" if name in LATTE_TEXT_ON_BASE else "never"
        problems.append(
            f"Latte {role} is {name}, which draws text {where}, but is drawn on {', '.join(surfaces)}"
        )
    for role in design.ui:
        name = latte[role].name
        if name in LATTE_ACCENTS and name not in LATTE_TEXT_ON_BASE:
            problems.append(f"Latte {role} is {name}: of the accents, only mauve and red may draw UI")
    return problems


def link_problems(design: Design) -> list[str]:
    """Links: mauve on Latte base; the text colour, underlined, on Latte mantle and crust (## Colors)."""
    latte = design.roles["latte"]
    expected = {"base": "mauve", "mantle": "text", "crust": "text"}
    return [
        f"Latte {role} is {latte[role].name} on {surface} ({latte[surface].name}), "
        f"the link rule wants {expected.get(latte[surface].name)}"
        for role, surfaces in design.text.items()
        if role.startswith("link")
        for surface in surfaces
        if expected.get(latte[surface].name) != latte[role].name
    ]


def coverage_problems(design: Design) -> list[str]:
    """The focus ring is drawn on every surface, so it is checked on each of them."""
    missing = [surface for surface in design.surfaces if surface not in design.ui.get("focus", ())]
    return [f"focus is not checked on {', '.join(missing)}"] if missing else []


def lowest_text_ratio(computed: list[Pair], theme: str) -> Pair:
    return min(
        (pair for pair in computed if pair.theme == theme and pair.kind == "text"),
        key=lambda pair: pair.ratio,
    )


def style_problems(design: Design, computed: list[Pair]) -> list[str]:
    return [
        f"{style.name} ({style.family} {style.size_px:g} px) needs {style.minimum}, but {lowest.role} "
        f"on {lowest.surface} is {truncate(lowest.ratio)} in {theme.capitalize()}"
        for style in design.styles
        for theme in THEMES
        if (lowest := lowest_text_ratio(computed, theme)).ratio < style.minimum
    ]


def truncate(ratio: float) -> str:
    """Three decimals, cut rather than rounded, so a failing ratio never reads as its threshold."""
    return f"{math.floor(ratio * 1000) / 1000:.3f}"


def colour_cell(colour: Colour) -> str:
    return f"{colour.name} `{colour.hex}`"


def row(*cells: object) -> str:
    return "| " + " | ".join(str(cell) for cell in cells) + " |"


def verdict_cell(passes: bool) -> str:
    return "pass" if passes else "**FAIL**"


def pair_table(computed: list[Pair], theme: str) -> list[str]:
    rows = [row("Role", "Colour", "On", "Ratio", "Minimum", "Result"), row(*["---"] * 6)]
    rows += [
        row(
            pair.role,
            colour_cell(pair.colour),
            f"{pair.surface} ({pair.background.name})",
            truncate(pair.ratio),
            f"{pair.minimum:g} ({pair.kind})",
            verdict_cell(pair.passes),
        )
        for pair in computed
        if pair.theme == theme
    ]
    return rows


def style_table(design: Design, computed: list[Pair]) -> list[str]:
    lowest = {theme: lowest_text_ratio(computed, theme) for theme in THEMES}
    head = ("Style", "Face", "Size", "Weight", "Large text", "Minimum")
    rows = [row(*head, "Lowest text pair, Mocha", "Lowest text pair, Latte", "Result"), row(*["---"] * 9)]
    for style in design.styles:
        verdict = all(lowest[theme].ratio >= style.minimum for theme in THEMES)
        cells = [
            f"{truncate(lowest[theme].ratio)} ({lowest[theme].role} on {lowest[theme].surface})"
            for theme in THEMES
        ]
        large = "yes" if style.large else "no"
        size = f"{style.size_px:g} px"
        rows.append(
            row(
                style.name,
                style.family,
                size,
                style.weight,
                large,
                f"{style.minimum:g}",
                *cells,
                verdict_cell(verdict),
            )
        )
    return rows


def role_table(design: Design, roles: list[str], why: dict[str, str] | None = None) -> list[str]:
    extra = ["Why no ratio"] if why else []
    rows = [row("Role", "Mocha", "Latte", *extra), row(*["---"] * (3 + len(extra)))]
    for role in roles:
        cells = [colour_cell(design.roles[theme][role]) for theme in THEMES]
        rows.append(row(role, *cells, *([why[role]] if why else [])))
    return rows


def render_contrast(design: Design, computed: list[Pair], problems: list[str]) -> str:
    failing = [pair for pair in computed if not pair.passes]
    verdict = (
        f"{len(computed)} pairs and {len(design.styles)} type styles, all passing; "
        "no Latte or link rule broken."
        if not (failing or problems)
        else f"{len(failing)} failing pairs and {len(problems)} broken rules: see below."
    )
    lines = [
        "# Contrast",
        "",
        f"Generated by `scripts/tokens.py` from the DESIGN.md front matter (designVersion {design.version}).",
        "Never edit it by hand: change the front matter and run `mise run tokens`.",
        "",
        "WCAG 2 contrast ratios (G18), computed against every role each colour is drawn on, in both",
        "themes. Text needs 4.5:1, UI components and focus rings 3:1. Ratios are compared unrounded,",
        "and printed cut to three decimals, never rounded up.",
        "",
        f"Result: {verdict}",
        "",
    ]
    if problems:
        lines += ["## Broken rules", "", *[f"- {problem}" for problem in problems], ""]
    for theme in THEMES:
        lines += [f"## {theme.capitalize()}", "", *pair_table(computed, theme), ""]
    lines += [
        "## Type styles",
        "",
        "The ratio a style needs depends on its size and weight: large text (24 px, or 18.67 px at",
        "weight 700) needs 3:1, everything else 4.5:1. Departure Mono has one weight, 400, so at 11 and",
        "22 px it is normal text. Every text role must pass in every style, so the lowest text pair of",
        "each theme decides.",
        "",
        *style_table(design, computed),
        "",
        "## Surfaces",
        "",
        *role_table(design, list(design.surfaces)),
        "",
        "## Decorative roles",
        "",
        "Never text, never a thin UI line, never the only carrier of a meaning.",
        "",
        *role_table(design, list(design.decorative), design.decorative),
        "",
    ]
    return "\n".join(lines)


def rem(value: str, where: str) -> str:
    px = parse_px(value, where)
    return "0" if px == 0 else f"{px / ROOT_FONT_PX:g}rem"


def css_length(value: str, where: str) -> str:
    """px becomes rem, so sizes follow the reader's font size; any other unit stays as written."""
    return rem(value, where) if value.endswith("px") else value


def css_family(name: str) -> str:
    return name if name in GENERIC_FAMILIES else f'"{name}"'


def annotation(design: Design, role: str, computed: list[Pair]) -> str:
    """The comment tests/test_tokens.py reads: surface, decorative: why, or on: with the ratios."""
    if role in design.surfaces:
        return "surface"
    if role in design.decorative:
        return f"decorative: {design.decorative[role]}"
    on = design.text.get(role) or design.ui[role]
    ratios = {
        theme: " ".join(f"{pair.ratio:.2f}" for pair in computed if pair.theme == theme and pair.role == role)
        for theme in THEMES
    }
    flag = " | ui" if role in design.ui else ""
    return f"on: {' '.join(on)} | {ratios['latte']} | {ratios['mocha']}{flag}"


def palette_lines(design: Design) -> list[str]:
    used = {theme: {colour.name for colour in design.roles[theme].values()} for theme in THEMES}
    return [
        f"    --palette-{theme}-{name}: {hex_value};"
        for theme in CSS_THEME_ORDER
        for name, hex_value in design.palette[theme].items()
        if name in used[theme]
    ]


def colour_lines(design: Design, computed: list[Pair]) -> list[str]:
    lines = []
    for role in design.roles["mocha"]:
        latte, mocha = (design.roles[theme][role].name for theme in CSS_THEME_ORDER)
        value = f"light-dark(var(--palette-latte-{latte}), var(--palette-mocha-{mocha}))"
        lines += [f"    /* {annotation(design, role, computed)} */", f"    --color-{role}: {value};"]
    return lines


def type_lines(design: Design) -> list[str]:
    stacks = [
        f"    --font-{key}: {', '.join(css_family(name) for name in stack)};"
        for key, stack in design.fonts.items()
    ]
    family_key = {stack[0]: key for key, stack in design.fonts.items()}
    styles = []
    for style in design.styles:
        prefix = f"    --text-{style.name}"
        styles.append(f"{prefix}-font: var(--font-{family_key[style.family]});")
        for property_name, suffix in TYPE_PROPERTIES.items():
            if property_name not in style.properties:
                continue
            raw = str(style.properties[property_name])
            where = f"typography.{style.name}.{property_name}"
            value = css_length(raw, where) if property_name in ("fontSize", "lineHeight") else raw
            styles.append(f"{prefix}-{suffix}: {value};")
    return [*stacks, "", *styles]


def space_lines(design: Design) -> list[str]:
    return [f"    --{key}: {css_length(value, f'spacing.{key}')};" for key, value in design.spacing.items()]


def verbatim_lines(values: dict[str, str]) -> list[str]:
    return [f"    --{key}: {value};" for key, value in values.items()]


def radius_lines(design: Design) -> list[str]:
    return [
        f"    --radius-{key}: {'0' if parse_px(value, f'rounded.{key}') == 0 else value};"
        for key, value in design.rounded.items()
    ]


TOKENS_HEADER = """\
/* Generated by scripts/tokens.py from the antoine-design DESIGN.md front matter (designVersion
 * {version}): never edit it by hand. In the skill, run `mise run tokens`; a site gets a new copy from
 * the sync script.
 *
 * The only file with hex values. In order:
 *   1. Palette: the Catppuccin Latte and Mocha colours the roles use (catppuccin/palette v1.8.0).
 *   2. Colour roles: light-dark(<Latte>, <Mocha>) pairs of palette tokens, each with the annotation
 *      tests/test_tokens.py recomputes, alone on the line above it:
 *        surface                                   a background other roles render on
 *        on: <surfaces> | <ratios Latte> | <ratios Mocha> [| ui]
 *                                                  text needs 4.5, ui 3, on each --color-<surface>
 *        decorative: <why>                         no contrast requirement
 *   3. Type: the font stacks and the type styles.
 *   4. Space on the 4 px grid, the reading measure and the wide band.
 *   5. Radii: square structure, 8 px on controls, 12 px on cards and panels.
 *   6. Strokes, focus and underlines, in px.
 *   7. Motion: durations and easings.
 *   8. Layers: z-index values.
 * The page follows the system's scheme; data-theme="latte" or "mocha" on <html> pins it.
 */"""


def render_tokens(design: Design, computed: list[Pair]) -> str:
    root = [
        "  :root {",
        "    color-scheme: light dark;",
        "",
        "    /* 1. Palette */",
        *palette_lines(design),
        "",
        "    /* 2. Colour roles */",
        *colour_lines(design, computed),
        "",
        "    /* 3. Type */",
        *type_lines(design),
        "",
        "    /* 4. Space */",
        *space_lines(design),
        "",
        "    /* 5. Radii */",
        *radius_lines(design),
        "",
        "    /* 6. Strokes */",
        *verbatim_lines(design.strokes),
        "",
        "    /* 7. Motion */",
        *verbatim_lines(design.motion),
        "",
        "    /* 8. Layers */",
        *verbatim_lines(design.layers),
        "  }",
    ]
    pins = [
        line
        for theme, scheme in THEME_SCHEMES.items()
        for line in ("", f'  :root[data-theme="{theme}"] {{', f"    color-scheme: {scheme};", "  }")
    ]
    header = TOKENS_HEADER.format(version=design.version)
    return "\n".join([LAYERS, "", header, "", "@layer tokens {", *root, *pins, "}", ""])


def section_problems(path: Path) -> list[str]:
    """The ## sections: each once, in the order of SECTIONS, none other."""
    headings = [
        line[3:].strip() for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("## ")
    ]
    repeated = sorted({heading for heading in headings if headings.count(heading) > 1})
    unknown = [heading for heading in headings if heading not in SECTIONS]
    ordered = [heading for heading in SECTIONS if heading in headings]
    problems = [f"{path.name}: section {heading!r} repeats" for heading in repeated]
    problems += [f"{path.name}: unknown section {heading!r}" for heading in unknown]
    if [heading for heading in headings if heading in SECTIONS] != ordered and not repeated:
        problems.append(f"{path.name}: sections out of order: {headings}")
    return problems


def usage_problems(tokens_css: str) -> list[str]:
    """Custom properties the skill's CSS, JS and previews read but nothing declares."""
    files = sorted({path for pattern in USAGE_GLOBS for path in ROOT.glob(pattern)})
    texts = {path: path.read_text(encoding="utf-8") for path in files}
    declared = set(DECLARES.findall(tokens_css))
    declared |= {
        name for path, text in texts.items() if path.suffix == ".css" for name in DECLARES.findall(text)
    }
    used = {
        (name or other, path.relative_to(ROOT).as_posix())
        for path, text in texts.items()
        for name, other in USES.findall(text)
    }
    return sorted(
        f"{where} reads {name}, which no token or stylesheet declares"
        for name, where in used
        # A name ending in "-" is a prefix a script completes (var(--color-${name})).
        if name not in declared and not name.endswith("-")
    )


def stale(path: Path, content: str) -> bool:
    return not path.exists() or path.read_text(encoding="utf-8") != content


def run(check: bool) -> int:
    try:
        design = load(DESIGN)
    except (DesignError, KeyError, ValueError, yaml.YAMLError) as error:
        print(f"tokens.py: {error}", file=sys.stderr)
        return 1
    computed = pairs(design)
    problems = (
        latte_problems(design)
        + link_problems(design)
        + coverage_problems(design)
        + style_problems(design, computed)
    )
    tokens_css = render_tokens(design, computed)
    problems += usage_problems(tokens_css) + section_problems(DESIGN)
    outputs = {CONTRAST: render_contrast(design, computed, problems), TOKENS: tokens_css}
    status = 0
    for path, content in outputs.items():
        if not check:
            path.write_text(content, encoding="utf-8")
        elif stale(path, content):
            print(f"tokens.py: {path.name} is stale: run mise run tokens", file=sys.stderr)
            status = 1
    failures = [
        f"{pair.theme} {pair.role} on {pair.surface}: {truncate(pair.ratio)} < {pair.minimum:g}"
        for pair in computed
        if not pair.passes
    ]
    for failure in failures + problems:
        print(f"tokens.py: {failure}", file=sys.stderr)
    return 1 if failures or problems else status


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--check",
        action="store_true",
        help="write nothing, fail if a generated file is stale",
    )
    return run(parser.parse_args().check)


if __name__ == "__main__":
    sys.exit(main())
