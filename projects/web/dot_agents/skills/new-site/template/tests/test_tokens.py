"""Design tokens: colour annotations, WCAG ratios in both themes, hex values in the palette only.

tokens.css annotates every token that holds a colour with the comment on the line above it:
`surface`, `decorative[: why]`, or `on: <surfaces> | <ratios light> | <ratios dark> [| ui | large]`,
one ratio per surface, each surface a `--color-<name>` token. The checks below resolve the
light-dark() and var() values down to the palette, recompute each ratio, and fail when one is under
4.5 (3 with ui or large) or differs from the written one by more than 0.01.

A single-theme site (`light only` or `dark only` in the Tokens slot of AGENTS.md) writes one group
of ratios, `on: <surfaces> | <ratios> [| ui | large]`, sets that one scheme in color-scheme, and
gives both values of every light-dark() pair the same colour.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from conftest import ROOT, SINGLE_THEME, Build

CSS = ROOT / "assets" / "css"
TOKENS = CSS / "tokens.css"
# The shared stylesheet, in the order layouts/_partials/main-css.html concatenates it.
BUNDLE = [
    TOKENS,
    CSS / "base.css",
    CSS / "layout.css",
    *sorted((CSS / "components").glob("*.css")),
    CSS / "utilities.css",
]
COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")
DECLARATION = re.compile(r"(--[\w-]+)\s*:\s*([^;{}]+);")
COLOR_SCHEME = re.compile(r"(?<![\w-])color-scheme\s*:\s*([^;{}]+)")
# The annotation is a comment alone on the line right above the declaration.
ANNOTATION = re.compile(r"\n[ \t]*/\*((?:(?!\*/).)*)\*/[ \t]*\n[ \t]*\Z", re.DOTALL)
COLOUR_VALUE = re.compile(
    r"#[0-9a-fA-F]{3,8}\b|\b(?:rgba?|hsla?|oklch|oklab|lab|lch|color-mix|light-dark)\(|"
    r"\bcurrentColor\b|var\(\s*--(?:color|palette)-",
    re.IGNORECASE,
)
# The themes the site renders, each with its index in light-dark(<light>, <dark>).
THEMES = ("light", "dark") if SINGLE_THEME is None else (SINGLE_THEME,)
INDEX = {"light": 0, "dark": 1}
MINIMUM = {None: 4.5, "ui": 3.0, "large": 3.0}
TOLERANCE = 0.01


@dataclass(frozen=True)
class Token:
    name: str
    value: str
    annotation: str | None


@dataclass(frozen=True)
class OnAnnotation:
    surfaces: tuple[str, ...]
    ratios: tuple[tuple[float, ...], ...]
    flag: str | None


def parse_tokens(text: str) -> dict[str, Token]:
    """Return the custom properties declared in `text`, each with its annotation if it has one."""
    comments = [match.span() for match in COMMENT.finditer(text)]
    found: dict[str, Token] = {}
    previous = 0
    for match in DECLARATION.finditer(text):
        if any(start <= match.start() < end for start, end in comments):
            continue
        gap = text[previous : match.start()]
        annotation = ANNOTATION.search(gap)
        name = match.group(1)
        found[name] = Token(
            name, " ".join(match.group(2).split()), annotation and annotation.group(1).strip()
        )
        previous = match.end()
    return found


def parse_on(annotation: str, themes: tuple[str, ...] = THEMES) -> OnAnnotation | str:
    """Parse an `on:` annotation, one group of ratios per theme, or return why it does not parse."""
    fields = [field.strip() for field in annotation.removeprefix("on:").split("|")]
    if len(fields) not in (1 + len(themes), 2 + len(themes)):
        return f"expected {1 + len(themes)} or {2 + len(themes)} fields, got {len(fields)}"
    surfaces = tuple(fields[0].split())
    flag = fields[1 + len(themes)] if len(fields) == 2 + len(themes) else None
    if flag not in MINIMUM:
        return f"unknown flag {flag!r}"
    try:
        ratios = tuple(
            tuple(float(value) for value in field.split()) for field in fields[1 : 1 + len(themes)]
        )
    except ValueError:
        return "ratios must be numbers"
    if not surfaces or any(len(theme) != len(surfaces) for theme in ratios):
        return "one ratio per surface and per theme"
    return OnAnnotation(surfaces, ratios, flag)


def _arguments(value: str) -> list[str]:
    """Split the arguments of a function call at its top-level commas."""
    inner = value[value.index("(") + 1 : value.rindex(")")]
    parts, depth, start = [], 0, 0
    for index, character in enumerate(inner):
        depth += {"(": 1, ")": -1}.get(character, 0)
        if character == "," and depth == 0:
            parts.append(inner[start:index].strip())
            start = index + 1
    parts.append(inner[start:].strip())
    return parts


def resolve(tokens: dict[str, Token], value: str, theme: int, depth: int = 0) -> str | None:
    """Return the six-digit hex colour of `value` in a theme (0 light, 1 dark), or None."""
    value = value.strip()
    if depth > 8:
        return None
    if value.startswith("light-dark("):
        themes = _arguments(value)
        return resolve(tokens, themes[theme], theme, depth + 1) if len(themes) == 2 else None
    if match := re.fullmatch(r"var\(\s*(--[\w-]+)\s*\)", value):
        token = tokens.get(match.group(1))
        return resolve(tokens, token.value, theme, depth + 1) if token else None
    if re.fullmatch(r"#[0-9a-fA-F]{6}|#[0-9a-fA-F]{3}", value):
        digits = value[1:].lower()
        return "#" + (digits if len(digits) == 6 else "".join(2 * c for c in digits))
    return None


def token_colours(name: str, text: str | None = None) -> tuple[str, str]:
    """Return the light and dark hex values of a token of tokens.css."""
    tokens = parse_tokens(TOKENS.read_text(encoding="utf-8") if text is None else text)
    assert name in tokens, f"{name} is not defined in tokens.css"
    light, dark = (resolve(tokens, tokens[name].value, theme) for theme in (0, 1))
    assert light, f"{name} does not resolve to a hex value in light"
    assert dark, f"{name} does not resolve to a hex value in dark"
    return light, dark


def luminance(colour: str) -> float:
    channels = [int(colour[index : index + 2], 16) / 255 for index in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(first: str, second: str) -> float:
    lighter, darker = sorted((luminance(first), luminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def _holds_colour(token: Token) -> bool:
    return token.name.startswith("--color-") or bool(COLOUR_VALUE.search(token.value))


def annotation_problems(text: str, themes: tuple[str, ...] = THEMES) -> list[str]:
    """Every token that holds a colour, palette aside, carries a valid annotation."""
    problems = []
    for token in parse_tokens(text).values():
        if token.name.startswith("--palette-") or not _holds_colour(token):
            continue
        note = token.annotation or ""
        if note == "surface" or note == "decorative" or note.startswith("decorative:"):
            continue
        if note.startswith("on:"):
            parsed = parse_on(note, themes)
            if isinstance(parsed, str):
                problems.append(f"{token.name}: {parsed}")
            continue
        problems.append(f"{token.name}: no surface, decorative or on: annotation above it")
    return problems


def contrast_problems(text: str, themes: tuple[str, ...] = THEMES) -> list[str]:
    """Recompute every annotated ratio; surfaces resolve to hex in every theme of the site."""
    tokens = parse_tokens(text)
    problems = []
    for token in tokens.values():
        if token.annotation == "surface":
            for theme in themes:
                if resolve(tokens, token.value, INDEX[theme]) is None:
                    problems.append(f"{token.name}: surface does not resolve in {theme}")
        if not (token.annotation or "").startswith("on:"):
            continue
        parsed = parse_on(token.annotation, themes)
        if isinstance(parsed, str):
            continue  # reported by annotation_problems
        minimum = MINIMUM[parsed.flag]
        for theme, written_ratios in zip(themes, parsed.ratios, strict=True):
            foreground = resolve(tokens, token.value, INDEX[theme])
            if foreground is None:
                problems.append(f"{token.name}: does not resolve to a hex value in {theme}")
                continue
            for surface, written in zip(parsed.surfaces, written_ratios, strict=True):
                surface_token = tokens.get(f"--color-{surface}")
                background = surface_token and resolve(tokens, surface_token.value, INDEX[theme])
                if not background:
                    problems.append(f"{token.name}: surface --color-{surface} does not resolve")
                    continue
                ratio = contrast(foreground, background)
                where = f"{token.name} on --color-{surface}, {theme}"
                if ratio < minimum:
                    problems.append(f"{where}: {ratio:.2f} is under {minimum}")
                if abs(ratio - written) > TOLERANCE:
                    problems.append(f"{where}: written {written}, computed {ratio:.2f}")
    return problems


def hex_problems(files: dict[str, str]) -> list[str]:
    """Hex values appear in tokens.css only, and there only in --palette-* declarations."""
    problems = []
    for name, text in files.items():
        css = COMMENT.sub("", text)
        if name != TOKENS.name:
            problems.extend(f"{name}: {value}" for value in HEX.findall(css))
            continue
        for token in parse_tokens(css).values():
            if not token.name.startswith("--palette-"):
                problems.extend(f"{name}: {token.name} holds {value}" for value in HEX.findall(token.value))
        outside = DECLARATION.sub("", css)
        problems.extend(f"{name}: {value} outside a declaration" for value in HEX.findall(outside))
    return problems


def scheme_problems(files: dict[str, str], single: str | None = SINGLE_THEME) -> list[str]:
    """color-scheme follows the Tokens slot: `light dark` on a two-theme site; on a single-theme
    site that one scheme everywhere, and both values of every light-dark() pair the same colour."""
    schemes = {
        (name, " ".join(value.split()))
        for name, text in files.items()
        for value in COLOR_SCHEME.findall(COMMENT.sub("", text))
    }
    if single is None:
        if not any(value == "light dark" for _, value in schemes):
            return ["no `color-scheme: light dark`: declare it on :root (tokens.css)"]
        return []
    problems = [
        f"{name}: color-scheme: {value} on a {single}-only site"
        for name, value in sorted(schemes)
        if value not in (single, f"only {single}")
    ]
    if not schemes:
        problems.append(f"no `color-scheme: {single}`: declare it on :root (tokens.css)")
    tokens = parse_tokens(files.get(TOKENS.name, ""))
    for token in tokens.values():
        if "light-dark(" not in token.value:
            continue
        light, dark = (resolve(tokens, token.value, theme) for theme in (0, 1))
        if light is None or dark is None:
            light, dark = _arguments(token.value[token.value.index("light-dark(") :])[:2]
        if light != dark:
            problems.append(
                f"{token.name}: light-dark() pair differs ({light}, {dark}) on a {single}-only site"
            )
    return problems


def _stylesheets() -> dict[str, str]:
    return {
        path.relative_to(CSS).as_posix(): path.read_text(encoding="utf-8")
        for path in sorted(CSS.rglob("*.css"))
    }


def test_every_colour_token_is_annotated() -> None:
    problems = annotation_problems(TOKENS.read_text(encoding="utf-8"))
    assert not problems, "\n".join(problems)


def test_ratios_are_met_and_current() -> None:
    problems = contrast_problems(TOKENS.read_text(encoding="utf-8"))
    assert not problems, "\n".join(problems)


def test_hex_values_only_in_the_palette() -> None:
    problems = hex_problems(_stylesheets())
    assert not problems, "\n".join(problems)


def test_theme_color_metas_carry_the_bg_token(build: Build) -> None:
    # head.html reads them through _partials/token-colors.html, which follows the same references.
    expected = dict(zip(("light", "dark"), token_colours("--color-bg"), strict=True))
    problems = []
    for page in build.pages():
        metas = build.soup(page).find_all("meta", attrs={"name": "theme-color"})
        found = {
            meta.get("media", "").removeprefix("(prefers-color-scheme: ").rstrip(")"): meta.get("content")
            for meta in metas
        }
        if found != expected:
            problems.append(f"{build.url(page)}: {found}")
    assert not problems, "\n".join(problems)


def test_color_scheme_matches_the_tokens_slot(site: Build) -> None:
    problems = scheme_problems(_stylesheets())
    expected = "light dark" if SINGLE_THEME is None else SINGLE_THEME
    for page in site.pages():
        meta = site.soup(page).find("meta", attrs={"name": "color-scheme"})
        if meta is None or meta.get("content") != expected:
            problems.append(f"{site.url(page)}: the color-scheme meta should say {expected!r}")
    assert not problems, "\n".join(problems)


def test_every_stylesheet_is_in_the_bundle() -> None:
    # A file under assets/css that main-css.html does not concatenate never reaches a page.
    stray = sorted(path.relative_to(CSS).as_posix() for path in set(CSS.rglob("*.css")) - set(BUNDLE))
    assert not stray, f"not in the bundle of _partials/main-css.html: {stray}"


def test_the_bundle_declares_the_layer_order_first(site: Build) -> None:
    # Layers rank in the order they first appear: tokens.css must open the bundle.
    bundles = sorted((site.public / "css").glob("main.min.*.css"))
    assert len(bundles) == 1, f"expected one css/main bundle, found {bundles}"
    first = TOKENS.read_text(encoding="utf-8").splitlines()[0]
    assert first.startswith("@layer "), "tokens.css must start with the @layer statement"
    layers = [name.strip() for name in first.removeprefix("@layer ").rstrip(";").split(",")]
    assert bundles[0].read_text(encoding="utf-8").startswith(f"@layer {','.join(layers)};")
