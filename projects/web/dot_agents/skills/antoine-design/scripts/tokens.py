# /// script
# requires-python = ">=3.15"
# dependencies = ["pyyaml==6.0.4"]
# ///
"""Generate tokens.css and CONTRAST.md from the DESIGN.md front matter; fail on any broken rule.

The front matter's `colors` hold one role per key: unprefixed for Mocha, `latte-` for Latte. Its
`contrast` map says how each role is checked, glass included, and `palette` holds the two Catppuccin
flavours every role must come from. Ratios are WCAG 2 contrast (G18), compared unrounded with their
threshold, so 4.499 fails 4.5. It also checks the type scale (Departure Mono at multiples of 11 px),
the 4 px grid, and the system's stylesheets: the link colour each surface sets, the glass rules, and
durations that come from the motion tokens only.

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
from itertools import product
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
# The stylesheets a site copies, for the rules on how they draw: everything under css/ but the
# generated fonts.css.
SHIPPED_CSS = "css/**/*.css"
COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
# A declaration block: the selector since the last brace, and declarations without nested blocks.
RULE = re.compile(r"([^{}]+)\{([^{}]*)\}")
COLOUR_VAR = re.compile(r"^var\(--color-([\w-]+)\)$")
TIME = re.compile(r"(?<![\w.#-])\d*\.?\d+m?s\b")
PX = re.compile(r"(-?\d*\.?\d+)px")
GRID_PX = 4
PIXEL_PX = 11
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
class Glass:
    opacity: float  # the panel tone's share, 0 to 1
    text: tuple[str, ...]
    ui: tuple[str, ...]
    backdrops: dict[str, tuple[tuple[str, ...], tuple[str, ...]]]  # name -> (panel tones, drawn roles)


@dataclass(frozen=True)
class GlassPair:
    theme: str
    role: str
    colour: Colour
    backdrop: str
    panel: str
    draw: str
    composite: str  # the panel over the drawn colour, as hex
    kind: str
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
    effects: dict[str, str]
    glass: Glass
    components: dict[str, dict[str, str]]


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
    nowhere = sorted(role for group in (text, ui) for role, on in group.items() if not on)
    if nowhere:
        raise DesignError(f"contrast: text or ui roles drawn on no surface, so never checked: {nowhere}")
    return surfaces, text, ui, decorative


def role_list(value: object, where: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not value:
        raise DesignError(f"{where}: expected a non-empty list of roles")
    return tuple(str(role) for role in value)


def parse_glass(data: dict, roles: set[str], text: dict, ui: dict, surfaces: tuple[str, ...]) -> Glass:
    """contrast.glass: the roles allowed on glass, and each background's panel tones and colours."""
    glass = (data.get("contrast") or {}).get("glass")
    if not isinstance(glass, dict):
        raise DesignError("contrast.glass: missing, and the system draws glass over its backgrounds")
    share = str((data.get("effects") or {}).get("glass-opacity", ""))
    if not share.endswith("%") or not 0 < float(share.removesuffix("%")) <= 100:
        raise DesignError(f"effects.glass-opacity: expected a percentage, got {share!r}")
    on_glass = {kind: role_list(glass.get(kind), f"contrast.glass.{kind}") for kind in ("text", "ui")}
    for kind, group in (("text", text), ("ui", ui)):
        outside = sorted(set(on_glass[kind]) - set(group))
        if outside:
            raise DesignError(f"contrast.glass.{kind}: not {kind} roles of the contrast map: {outside}")
    backdrops = {}
    for name, backdrop in (glass.get("backdrops") or {}).items():
        where = f"contrast.glass.backdrops.{name}"
        panels = role_list((backdrop or {}).get("panels"), f"{where}.panels")
        draws = role_list((backdrop or {}).get("draws"), f"{where}.draws")
        if not set(panels) <= set(surfaces):
            raise DesignError(
                f"{where}.panels: panel tones must be surfaces: {sorted(set(panels) - set(surfaces))}"
            )
        if not set(draws) <= roles:
            raise DesignError(f"{where}.draws: roles not in colors: {sorted(set(draws) - roles)}")
        backdrops[str(name)] = (panels, draws)
    if not backdrops:
        raise DesignError("contrast.glass.backdrops: no background to check")
    return Glass(float(share.removesuffix("%")) / 100, on_glass["text"], on_glass["ui"], backdrops)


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
    glass = parse_glass(data, set(roles["mocha"]), text, ui, surfaces)
    version = str(data.get("designVersion") or "")
    if not version:
        raise DesignError("designVersion: missing")
    styles = parse_styles(data)
    spacing = group(data, "spacing")
    rounded = group(data, "rounded")
    strokes = group(data, "strokes")
    motion = group(data, "motion")
    layers = group(data, "layers")
    effects = group(data, "effects")
    fonts = parse_fonts(data, styles)
    components = {
        str(name): {str(key): str(value) for key, value in (properties or {}).items()}
        for name, properties in (data.get("components") or {}).items()
    }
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
        effects,
        glass,
        components,
    )


def channels(hex_value: str) -> tuple[float, float, float]:
    red, green, blue = (int(hex_value[index : index + 2], 16) / 255 for index in (1, 3, 5))
    return red, green, blue


def luminance(hex_value: str) -> float:
    return channel_luminance(channels(hex_value))


def channel_luminance(rgb: tuple[float, float, float]) -> float:
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(first: str, second: str) -> float:
    return luminance_contrast(luminance(first), luminance(second))


def luminance_contrast(first: float, second: float) -> float:
    lighter, darker = sorted((first, second), reverse=True)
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


def composite(panel: str, drawn: str, share: float) -> tuple[float, float, float]:
    """A panel tone at `share` over a drawn colour, blended as the browser does, in sRGB."""
    red, green, blue = (
        share * tone + (1 - share) * under
        for tone, under in zip(channels(panel), channels(drawn), strict=True)
    )
    return red, green, blue


def to_hex(rgb: tuple[float, float, float]) -> str:
    return "#" + "".join(f"{round(channel * 255):02x}" for channel in rgb)


def glass_pairs(design: Design) -> list[GlassPair]:
    """Each role allowed on glass, against every panel tone over every colour its background draws."""
    glass = design.glass
    groups = (("text", glass.text, TEXT_MINIMUM), ("ui", glass.ui, UI_MINIMUM))
    found = []
    for theme, colours in design.roles.items():
        for (kind, roles, minimum), (backdrop, (panels, draws)) in product(groups, glass.backdrops.items()):
            for role, panel, drawn in product(roles, panels, draws):
                mixed = composite(colours[panel].hex, colours[drawn].hex, glass.opacity)
                ratio = luminance_contrast(luminance(colours[role].hex), channel_luminance(mixed))
                found.append(
                    GlassPair(
                        theme,
                        role,
                        colours[role],
                        backdrop,
                        panel,
                        drawn,
                        to_hex(mixed),
                        kind,
                        minimum,
                        ratio,
                    )
                )
    return found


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


def type_problems(design: Design) -> list[str]:
    """Departure Mono only at multiples of 11 px, its line heights whole pixels on the 4 px grid."""
    pixel = (design.fonts.get("pixel") or ("",))[0]
    problems = []
    for style in design.styles:
        if style.family != pixel:
            continue
        if style.size_px % PIXEL_PX:
            problems.append(
                f"typography.{style.name}: {pixel} at {style.size_px:g} px, not a multiple of 11 px"
            )
        leading = str(style.properties.get("lineHeight", ""))
        if not leading.endswith("px") or parse_px(leading, f"typography.{style.name}") % GRID_PX:
            problems.append(f"typography.{style.name}: line height {leading}, not whole px on the 4 px grid")
    return problems


def grid_lengths(value: str) -> list[str]:
    """The px lengths of a value; of a clamp(), its bounds only, the middle being fluid."""
    if value.startswith("clamp(") and value.endswith(")"):
        bounds = [bound.strip() for bound in value.removeprefix("clamp(").removesuffix(")").split(",")]
        return PX.findall(f"{bounds[0]} {bounds[-1]}")
    return PX.findall(value)


def grid_problems(design: Design) -> list[str]:
    """Spacing tokens and the components' padding and sizes sit on the 4 px grid."""
    values = {f"spacing.{key}": value for key, value in design.spacing.items()}
    values |= {
        f"components.{name}.{key}": value
        for name, properties in design.components.items()
        for key, value in properties.items()
        if key in ("padding", "size", "height")
    }
    return [
        f"{where}: {value} is off the 4 px grid"
        for where, value in values.items()
        if any(float(length) % GRID_PX for length in grid_lengths(value))
    ]


def stylesheet_rules() -> list[tuple[str, str, dict[str, str]]]:
    """Each declaration block of the shipped stylesheets: file, selector, declarations."""
    rules = []
    for path in sorted(ROOT.glob(SHIPPED_CSS)):
        text = COMMENT.sub("", path.read_text(encoding="utf-8"))
        for match in RULE.finditer(text):
            declarations = {}
            for declaration in match.group(2).split(";"):
                name, colon, value = declaration.partition(":")
                if colon:
                    declarations[name.strip()] = " ".join(value.split())
            rules.append((path.relative_to(ROOT).as_posix(), " ".join(match.group(1).split()), declarations))
    return rules


def colour_role(value: str) -> str | None:
    match = COLOUR_VAR.match(value)
    return match.group(1) if match else None


def surface_problems(design: Design, rules: list[tuple[str, str, dict[str, str]]]) -> list[str]:
    """A rule that sets --surface-fill sets --link-color to a role the contrast map checks there, so
    a link on that surface never falls back to a colour checked only on bg."""
    problems = []
    for where, selector, declarations in rules:
        if "--surface-fill" not in declarations:
            continue
        surface = colour_role(declarations["--surface-fill"])
        link = colour_role(declarations.get("--link-color", ""))
        if surface not in design.surfaces:
            problems.append(
                f"{where} {selector}: --surface-fill is {declarations['--surface-fill']}, no surface"
            )
        elif link is None:
            problems.append(f"{where} {selector}: sets --surface-fill but no --link-color")
        elif surface not in design.text.get(link, ()):
            problems.append(
                f"{where} {selector}: links in {link} on {surface}, a pair the contrast map doesn't check"
            )
    return problems


def glass_rule_problems(design: Design, rules: list[tuple[str, str, dict[str, str]]]) -> list[str]:
    """A glass rule (backdrop-filter) mixes its tone at --glass-opacity, and sets links and muted text
    to roles checked on glass."""
    problems = []
    for where, selector, declarations in rules:
        if declarations.get("backdrop-filter", "none") == "none":
            continue
        if "var(--glass-opacity)" not in declarations.get("background-color", ""):
            problems.append(
                f"{where} {selector}: glass whose background-color doesn't use var(--glass-opacity)"
            )
        for variable in ("--link-color", "--color-muted"):
            if colour_role(declarations.get(variable, "")) not in design.glass.text:
                allowed = ", ".join(design.glass.text)
                problems.append(f"{where} {selector}: glass must set {variable} to one of {allowed}")
    return problems


def duration_problems(rules: list[tuple[str, str, dict[str, str]]]) -> list[str]:
    """Durations and delays come from the motion tokens: no time literal in a shipped stylesheet."""
    return [
        f"{where} {selector}: {name}: {value} holds a time literal, use a motion token"
        for where, selector, declarations in rules
        for name, value in declarations.items()
        if TIME.search(value)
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


def style_table(design: Design) -> list[str]:
    head = ("Style", "Face", "Size", "Weight", "Large text", "Minimum it could take")
    rows = [row(*head), row(*["---"] * len(head))]
    for style in design.styles:
        large = "yes" if style.large else "no"
        rows.append(
            row(style.name, style.family, f"{style.size_px:g} px", style.weight, large, f"{style.minimum:g}")
        )
    return rows


def glass_table(glassed: list[GlassPair], theme: str) -> list[str]:
    """The lowest pair of each role on each background, the one that decides."""
    rows = [row("Role", "Colour", "On", "Ratio", "Minimum", "Result"), row(*["---"] * 6)]
    lowest: dict[tuple[str, str], GlassPair] = {}
    for pair in glassed:
        key = (pair.role, pair.backdrop)
        if pair.theme == theme and (key not in lowest or pair.ratio < lowest[key].ratio):
            lowest[key] = pair
    rows += [
        row(
            pair.role,
            colour_cell(pair.colour),
            f"{pair.backdrop}: {pair.panel} over {pair.draw} (`{pair.composite}`)",
            truncate(pair.ratio),
            f"{pair.minimum:g} ({pair.kind})",
            verdict_cell(pair.passes),
        )
        for pair in lowest.values()
    ]
    return rows


def role_table(design: Design, roles: list[str], why: dict[str, str] | None = None) -> list[str]:
    extra = ["Why no ratio"] if why else []
    rows = [row("Role", "Mocha", "Latte", *extra), row(*["---"] * (3 + len(extra)))]
    for role in roles:
        cells = [colour_cell(design.roles[theme][role]) for theme in THEMES]
        rows.append(row(role, *cells, *([why[role]] if why else [])))
    return rows


def render_contrast(
    design: Design, computed: list[Pair], glassed: list[GlassPair], problems: list[str]
) -> str:
    failing = [pair for pair in [*computed, *glassed] if not pair.passes]
    verdict = (
        f"{len(computed)} pairs and {len(glassed)} glass pairs, all passing; no rule broken."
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
    share = f"{design.glass.opacity * 100:g} %"
    for theme in THEMES:
        lines += [
            f"## Glass, {theme.capitalize()}",
            "",
            f"A panel at {share} of its tone over a live background. Each role allowed on glass is",
            "checked against every panel tone of a background mixed over every colour that background",
            "draws, unblurred; the table shows the lowest of them for each role and background.",
            "",
            *glass_table(glassed, theme),
            "",
        ]
    lines += [
        "## Type styles",
        "",
        "The ratio a style could take depends on its size and weight: large text (24 px, or 18.67 px",
        "at weight 700) may go down to 3:1, everything else needs 4.5:1. Departure Mono has one weight,",
        "400, so at 11 and 22 px it is normal text. Every text pair above is held to 4.5:1, so any text",
        "role may take any style: the 3:1 of large text is never relied on.",
        "",
        *style_table(design),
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
 *   9. Effects: the share of its tone a glass panel keeps.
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
        "",
        "    /* 9. Effects */",
        *verbatim_lines(design.effects),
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
    glassed = glass_pairs(design)
    rules = stylesheet_rules()
    problems = (
        latte_problems(design)
        + link_problems(design)
        + coverage_problems(design)
        + type_problems(design)
        + grid_problems(design)
        + surface_problems(design, rules)
        + glass_rule_problems(design, rules)
        + duration_problems(rules)
    )
    tokens_css = render_tokens(design, computed)
    problems += usage_problems(tokens_css) + section_problems(DESIGN)
    outputs = {CONTRAST: render_contrast(design, computed, glassed, problems), TOKENS: tokens_css}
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
    failures += [
        f"{pair.theme} {pair.role} on glass ({pair.backdrop}: {pair.panel} over {pair.draw}): "
        f"{truncate(pair.ratio)} < {pair.minimum:g}"
        for pair in glassed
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
