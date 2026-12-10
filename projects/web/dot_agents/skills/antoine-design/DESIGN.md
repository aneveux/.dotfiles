---
version: alpha
name: antoine-design
description: >-
  Antoine Neveux's design system for his personal sites: a sharp, modern base in pure Catppuccin,
  Mocha by night and Latte by day, with pixel, Linux and cute accents, and Conway's Game of Life as
  the ambient motif.
designVersion: 0.4.0
colors:
  # Mocha, the default (night) theme. Each latte- token below holds the same role in Latte.
  bg: "#1e1e2e"
  surface: "#181825"
  surface-inset: "#11111b"
  on-surface: "#cdd6f4"
  muted: "#a6adc8"
  primary: "#cba6f7"
  on-primary: "#11111b"
  secondary: "#b4befe"
  tertiary: "#fab387"
  neutral: "#45475a"
  link: "#cba6f7"
  link-on-surface: "#cba6f7"
  focus: "#cba6f7"
  border: "#6c7086"
  info: "#89b4fa"
  success: "#a6e3a1"
  warning: "#f9e2af"
  error: "#f38ba8"
  glow: "#cba6f7"
  brand-from: "#cba6f7"
  brand-to: "#b4befe"
  motif-dim: "#45475a"
  motif-bright: "#cdd6f4"
  motif-1: "#cba6f7"
  motif-2: "#89b4fa"
  motif-3: "#f5c2e7"
  motif-4: "#fab387"
  motif-5: "#94e2d5"
  # Latte, the day theme.
  latte-bg: "#eff1f5"
  latte-surface: "#e6e9ef"
  latte-surface-inset: "#dce0e8"
  latte-on-surface: "#4c4f69"
  latte-muted: "#5c5f77"
  latte-primary: "#8839ef"
  latte-on-primary: "#eff1f5"
  latte-secondary: "#4c4f69"
  latte-tertiary: "#fe640b"
  latte-neutral: "#bcc0cc"
  latte-link: "#8839ef"
  latte-link-on-surface: "#4c4f69"
  latte-focus: "#8839ef"
  latte-border: "#6c6f85"
  latte-info: "#1e66f5"
  latte-success: "#40a02b"
  latte-warning: "#df8e1d"
  latte-error: "#d20f39"
  latte-glow: "#8839ef"
  latte-brand-from: "#8839ef"
  latte-brand-to: "#4c4f69"
  latte-motif-dim: "#bcc0cc"
  latte-motif-bright: "#6c6f85"
  latte-motif-1: "#8839ef"
  latte-motif-2: "#1e66f5"
  latte-motif-3: "#ea76cb"
  latte-motif-4: "#fe640b"
  latte-motif-5: "#179299"
typography:
  headline-xl:
    fontFamily: Geist
    fontSize: 49px
    fontWeight: 600
    lineHeight: 1.1
  headline-lg:
    fontFamily: Geist
    fontSize: 39px
    fontWeight: 600
    lineHeight: 1.15
  headline-md:
    fontFamily: Geist
    fontSize: 31px
    fontWeight: 600
    lineHeight: 1.2
  headline-sm:
    fontFamily: Geist
    fontSize: 25px
    fontWeight: 600
    lineHeight: 1.25
  headline-xs:
    fontFamily: Geist
    fontSize: 20px
    fontWeight: 600
    lineHeight: 1.3
  body-md:
    fontFamily: Geist
    fontSize: 16px
    fontWeight: 400
    lineHeight: 1.6
  body-sm:
    fontFamily: Geist
    fontSize: 14px
    fontWeight: 400
    lineHeight: 1.5
  # The site's name in the header, heavy enough to carry the gradient in its letters.
  brand:
    fontFamily: Geist
    fontSize: 25px
    fontWeight: 800
    lineHeight: 1
    letterSpacing: -0.02em
  # Labels of buttons and controls.
  label-md:
    fontFamily: Geist
    fontSize: 16px
    fontWeight: 600
    lineHeight: 1.5
  code:
    fontFamily: Geist Mono
    fontSize: 15px
    fontWeight: 400
    lineHeight: 1.6
  # Departure Mono is pixel-perfect only at multiples of 11 px, and has one weight. Its line heights
  # are whole pixels on the 4 px grid, so the baseline never lands between two pixels.
  pixel-11:
    fontFamily: Departure Mono
    fontSize: 11px
    fontWeight: 400
    lineHeight: 16px
  pixel-22:
    fontFamily: Departure Mono
    fontSize: 22px
    fontWeight: 400
    lineHeight: 24px
  pixel-33:
    fontFamily: Departure Mono
    fontSize: 33px
    fontWeight: 400
    lineHeight: 40px
  pixel-44:
    fontFamily: Departure Mono
    fontSize: 44px
    fontWeight: 400
    lineHeight: 48px
rounded:
  none: 0px
  sm: 8px
  md: 12px
spacing:
  space-1: 4px
  space-2: 8px
  space-3: 12px
  space-4: 16px
  space-6: 24px
  space-8: 32px
  space-12: 48px
  space-16: 64px
  space-24: 96px
  space-32: 128px
  # About 68 characters of Geist body text, in em so the swap from the fallback face keeps it.
  measure: 30.5em
  wide: 1200px
  # The smallest block and inline size of a control (WCAG 2.5.8).
  target-min: 24px
  # The side margin of the page, and the space between major sections.
  gutter: clamp(16px, 5vw, 48px)
  section: clamp(64px, 10vw, 128px)
# Lines and the pixel grid, in px so they stay crisp.
strokes:
  # The Game of Life cell and the star, on the 4 px grid.
  cell: 8px
  border-thin: 1px
  border-thick: 2px
  focus-width: 2px
  focus-offset: 2px
  underline-thickness: 1px
  underline-thickness-hover: 2px
  underline-offset: 0.2em
# Stacking, for what sits above the page.
layers:
  z-skip-link: 20
  z-backdrop-control: 2
# Glass over a live background: a panel at this share of its tone, the background blurred behind.
# contrast.glass checks the text on it.
effects:
  glass-opacity: 80%
# Smooth, quick easing for the structure. The pixel accents step instead of easing (ease-step).
motion:
  duration-fast: 120ms
  duration-base: 200ms
  duration-slow: 400ms
  tick: 400ms
  ease-out: cubic-bezier(0.16, 1, 0.3, 1)
  ease-step: step-end
  # The shine: a light band that sweeps through letters or a button, three times on load for the
  # main title after a short delay, once per hover for the primary button.
  duration-shine: 1500ms
  delay-shine: 300ms
  duration-shine-hover: 800ms
  # The terminal cursor: one blink per period, five periods, the 5 s an accent may run.
  duration-blink: 1000ms
  # The theme switch: the new theme grows as a circle from the switch, and the switch's icon spins.
  duration-reveal: 700ms
  ease-in-out: cubic-bezier(0.65, 0, 0.35, 1)
  duration-spin: 600ms
  ease-spring: cubic-bezier(0.34, 1.56, 0.64, 1)
# The components, as Stitch component tokens. References point to the Mocha role; each role takes its
# latte- twin in Latte (## Themes). States other than hover are rules in ## Components.
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    typography: "{typography.label-md}"
    rounded: "{rounded.sm}"
    padding: 12px 24px
  button-secondary:
    backgroundColor: "{colors.bg}"
    textColor: "{colors.secondary}"
    typography: "{typography.label-md}"
    rounded: "{rounded.sm}"
    padding: 12px 24px
  icon-button:
    textColor: "{colors.on-surface}"
    rounded: "{rounded.sm}"
    size: 32px
  icon-button-hover:
    backgroundColor: "{colors.neutral}"
  badge:
    backgroundColor: "{colors.surface-inset}"
    textColor: "{colors.on-surface}"
    typography: "{typography.pixel-11}"
    rounded: "{rounded.none}"
    padding: 4px 8px
  badge-status:
    backgroundColor: "{colors.surface-inset}"
    textColor: "{colors.on-surface}"
    typography: "{typography.pixel-11}"
    rounded: "{rounded.none}"
    padding: 4px 12px
  tag:
    textColor: "{colors.on-surface}"
    typography: "{typography.pixel-11}"
    rounded: "{rounded.none}"
    padding: 4px 8px
  card:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.on-surface}"
    rounded: "{rounded.md}"
    padding: 24px
  card-highlight:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.on-surface}"
    rounded: "{rounded.md}"
    padding: 24px
  code-block:
    backgroundColor: "{colors.surface-inset}"
    textColor: "{colors.on-surface}"
    typography: "{typography.code}"
    rounded: "{rounded.none}"
    padding: 16px
  callout:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.on-surface}"
    rounded: "{rounded.none}"
    padding: 16px 24px
  table-header:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.on-surface}"
    typography: "{typography.pixel-11}"
  input:
    backgroundColor: "{colors.surface-inset}"
    textColor: "{colors.on-surface}"
    typography: "{typography.body-md}"
    rounded: "{rounded.none}"
    height: 40px
  site-header:
    backgroundColor: "{colors.bg}"
    textColor: "{colors.on-surface}"
  site-name:
    textColor: "{colors.brand-from}"
    typography: "{typography.brand}"
  nav-link:
    textColor: "{colors.on-surface}"
    typography: "{typography.pixel-11}"
  title:
    textColor: "{colors.on-surface}"
    typography: "{typography.headline-xl}"
  theme-switch:
    textColor: "{colors.on-surface}"
    rounded: "{rounded.sm}"
    size: 40px
  site-footer:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.on-surface}"
    typography: "{typography.body-sm}"
# The CSS font stacks: the web face, its metric-matched fallback face (css/fonts.css), then generic
# families. Every typography fontFamily is the first name of one stack.
fonts:
  sans: [Geist, Geist Fallback, system-ui, sans-serif]
  mono: [Geist Mono, Geist Mono Fallback, ui-monospace, monospace]
  pixel: [Departure Mono, Departure Mono Fallback, ui-monospace, monospace]
# How scripts/tokens.py checks each colour role, in both themes. Text needs 4.5:1, or 3:1 for
# large text only; ui needs 3:1. Each role lists the roles it is drawn on.
contrast:
  surfaces: [bg, surface, surface-inset]
  text:
    on-surface: [bg, surface, surface-inset]
    muted: [bg, surface, surface-inset]
    secondary: [bg, surface, surface-inset]
    on-primary: [primary]
    link: [bg]
    link-on-surface: [surface, surface-inset]
    brand-from: [bg]
    brand-to: [bg]
  ui:
    primary: [bg, surface, surface-inset]
    focus: [bg, surface, surface-inset]
    border: [bg, surface, surface-inset]
  decorative:
    tertiary: highlight bars and pixel accents, never text or a thin line
    neutral: hairlines and tonal fills, never the only boundary of a control
    info: status bar beside an icon and a label, which carry the status
    success: status bar beside an icon and a label, which carry the status
    warning: status bar beside an icon and a label, which carry the status
    error: status bar beside an icon and a label, which carry the status
    glow: the glow of the main title and the primary button; the text keeps its own contrast
    motif-dim: Game of Life cells and faint stars, low contrast on purpose
    motif-bright: bright stars and live cells
    motif-1: motif accent (cells, stars, pixel clusters, illustrations)
    motif-2: motif accent (cells, stars, pixel clusters, illustrations)
    motif-3: motif accent (cells, stars, pixel clusters, illustrations)
    motif-4: motif accent (cells, stars, pixel clusters, illustrations)
    motif-5: motif accent (cells, stars, pixel clusters, illustrations)
  # Glass (## Elevation & Depth): the roles allowed on a glass panel, each checked against every
  # panel tone of a background at glass-opacity over every colour that background draws, unblurred:
  # a single cell or star at full strength, the case the blur only softens. Muted text and links
  # take on-surface and link-on-surface there.
  glass:
    text: [on-surface, link-on-surface]
    ui: [focus, primary]
    backdrops:
      life:
        panels: [bg, surface]
        draws: [bg, motif-dim]
      space:
        panels: [surface-inset, surface]
        draws: [surface-inset, motif-dim, motif-bright, motif-1, motif-2, motif-3, motif-4]
# The two Catppuccin flavours the system uses, from catppuccin/palette v1.8.0 (commit 07d02aa,
# palette.json and the npm CSS build, which agree), MIT licence. Every colour above is one of these.
palette:
  mocha:
    rosewater: "#f5e0dc"
    flamingo: "#f2cdcd"
    pink: "#f5c2e7"
    mauve: "#cba6f7"
    red: "#f38ba8"
    maroon: "#eba0ac"
    peach: "#fab387"
    yellow: "#f9e2af"
    green: "#a6e3a1"
    teal: "#94e2d5"
    sky: "#89dceb"
    sapphire: "#74c7ec"
    blue: "#89b4fa"
    lavender: "#b4befe"
    text: "#cdd6f4"
    subtext1: "#bac2de"
    subtext0: "#a6adc8"
    overlay2: "#9399b2"
    overlay1: "#7f849c"
    overlay0: "#6c7086"
    surface2: "#585b70"
    surface1: "#45475a"
    surface0: "#313244"
    base: "#1e1e2e"
    mantle: "#181825"
    crust: "#11111b"
  latte:
    rosewater: "#dc8a78"
    flamingo: "#dd7878"
    pink: "#ea76cb"
    mauve: "#8839ef"
    red: "#d20f39"
    maroon: "#e64553"
    peach: "#fe640b"
    yellow: "#df8e1d"
    green: "#40a02b"
    teal: "#179299"
    sky: "#04a5e5"
    sapphire: "#209fb5"
    blue: "#1e66f5"
    lavender: "#7287fd"
    text: "#4c4f69"
    subtext1: "#5c5f77"
    subtext0: "#6c6f85"
    overlay2: "#7c7f93"
    overlay1: "#8c8fa1"
    overlay0: "#9ca0b0"
    surface2: "#acb0be"
    surface1: "#bcc0cc"
    surface0: "#ccd0da"
    base: "#eff1f5"
    mantle: "#e6e9ef"
    crust: "#dce0e8"
---

# antoine-design

The design system of Antoine Neveux's personal sites, in the Stitch DESIGN.md format. The front
matter holds the normative tokens; the sections below give the rules and their reasons. Generated
from the front matter, never edited by hand: `tokens.css` and `CONTRAST.md` (`scripts/tokens.py`),
`css/fonts.css` and `fonts/` (`scripts/fonts.py`). The live catalog is `preview/preview.html`
(Latte) and `preview/preview-dark.html` (Mocha).

## Overview

A sharp, minimal, modern base with character: generous space, pure Catppuccin colour, and a few
deliberate accents taken from pixel art, Linux terminals, Minecraft-like blocks and cute creatures,
with Conway's Game of Life as the ambient motif. It must feel like Antoine's own system, never
like a template, and never like the current neveux.me or blog.neveux.me.

One influence owns the structure, so the whole never reads as a collage: structure, typography and
layout are clean and modern. The retro, Linux and cute influences appear only as accents: icons,
illustrations, the Game of Life layer, pixel labels, hover and loading states,
empty states. When in doubt, leave the accent out.

The system is for Antoine's personal sites and projects. A site built for someone else defines its
own design system. The web layer's `AGENTS.md` and the project's own `AGENTS.md` win over this file
(accessibility, security, fonts, the 4 px grid, tokens as custom properties).

## Colors

Every colour is Catppuccin, from catppuccin/palette v1.8.0: Mocha by night (the default) and
Latte by day. No derived colour, tint or darkened variant is ever added as a role. A few effects
blend two palette colours on screen, and only these: the glow under the main title and the primary
button (the glow colour, made transparent), the shine that sweeps through them, the gradient in the
site's name (from `brand-from` to `brand-to`), and glass over a live background (the surface made
translucent). The `palette` key of the front matter holds both
flavours, and `scripts/tokens.py` refuses any role whose hex value is not one of them.

Colours are defined by role. Each unprefixed role holds its Mocha value and its `latte-` twin the
Latte one, so each theme maps a role to colours that pass in it:

| Role | Use | Mocha | Latte |
| --- | --- | --- | --- |
| `bg` | the page | base | base |
| `surface` | panels: header, footer, cards, callouts, table head | mantle | mantle |
| `surface-inset` | code, terminals, inputs, status badges | crust | crust |
| `on-surface` | body text on every surface | text | text |
| `muted` | captions, metadata, hints | subtext0 | subtext1 |
| `primary` | primary button fill, accent UI, link-draw stroke, selection | mauve | mauve |
| `on-primary` | label on a primary fill | crust | base |
| `secondary` | outline button, its label, the terminal prompt | lavender | text |
| `tertiary` | highlight bars, pixel accents | peach | peach |
| `neutral` | hairlines, tonal fills | surface1 | surface1 |
| `link` | links on `bg` | mauve | mauve |
| `link-on-surface` | links on `surface` and `surface-inset` | mauve | text |
| `focus` | the focus ring | mauve | mauve |
| `border` | boundaries of controls (inputs, tags, frames) | overlay0 | subtext0 |
| `info`, `success`, `warning`, `error` | status bars only | blue, green, yellow, red | the same |
| `glow` | the glow of the main title and the primary button | mauve | mauve |
| `brand-from`, `brand-to` | the gradient in the site's name, on `bg` | mauve, lavender | mauve, text |
| `motif-dim`, `motif-bright`, `motif-1` to `motif-5` | cells, stars, illustrations | surface1, text, mauve, blue, pink, peach, teal | surface1, subtext0, the same accents |

Contrast is WCAG 2, computed unrounded on every surface a colour is drawn on, in both themes: 4.5:1
for text, 3:1 for large text (24 px, or 18.67 px bold) and for UI components and the focus ring.
`CONTRAST.md` lists every pair; `mise run tokens` fails on any miss. The front matter's `contrast`
map says how each role is checked (`text`, `ui`, `decorative` with its reason, or a surface); a new
role must join one group or the generator stops.

Latte is calmer on purpose: of its colours, only text and subtext1 pass 4.5:1 on base, mantle and
crust, and mauve and red pass it on base only. So in Latte, text and links use only text, subtext1,
mauve and red, and mauve and red only on base. The one exception is a label in base on a solid
mauve fill (the primary button, the badge), at 4.79:1. Every other Latte accent appears only as a
fill, an illustration, a cell or a decoration, never as text or a thin line. The generator enforces
all of it.

Links are always underlined, so they never rely on colour. On `bg`, a link is mauve in both themes.
On `surface` and `surface-inset`, where Latte mauve misses 4.5:1, it takes `link-on-surface`: the
text colour in Latte, mauve in Mocha; on hover and focus its underline turns mauve and thicker. A
surface component sets `--link-color` for its links, and `--surface-fill` for parts that must match
it; `mise run tokens` fails on a rule that sets `--surface-fill` without a `--link-color` checked on
that surface.

Status (info, success, warning, error) is an icon and a label in `on-surface`, in both themes. The
status colour is only a bar or fill that adds nothing essential. Red is for errors only.

## Typography

| Style | Face | Size / line height | Weight | Use |
| --- | --- | --- | --- | --- |
| `headline-xl` | Geist | 49 / 1.1 | 600 | the page's one `h1` |
| `headline-lg` | Geist | 39 / 1.15 | 600 | `h2` |
| `headline-md` | Geist | 31 / 1.2 | 600 | `h3` |
| `headline-sm` | Geist | 25 / 1.25 | 600 | `h4`, empty state titles |
| `headline-xs` | Geist | 20 / 1.3 | 600 | `h5`, `h6`, card titles |
| `body-md` | Geist | 16 / 1.6 | 400 | running text |
| `body-sm` | Geist | 14 / 1.5 | 400 | captions, footer, hints |
| `label-md` | Geist | 16 / 1.5 | 600 | buttons, field labels |
| `code` | Geist Mono | 15 / 1.6 | 400 | code |
| `pixel-11`, `pixel-22`, `pixel-33`, `pixel-44` | Departure Mono | 11/16, 22/24, 33/40, 44/48 px | 400 | labels, navigation, meta, terminal UI, display accents |

Geist carries the modern structure on a 1.25 ratio. Departure Mono is the pixel accent, kept to
short text where its texture helps and never used for running text or headings. It renders
pixel-perfect only at multiples of 11 px, so it takes no other size, and its line heights are whole
pixels on the 4 px grid so the baseline never falls between two pixels. It has one weight, so at 11
and 22 px it is normal text and needs 4.5:1; only 33 and 44 px count as large. Geist Mono's coding
ligatures stay off, the font's default (stylistic set ss11, left out of the subsets).

The fonts are self-hosted WOFF2 subsets under the SIL Open Font License, their licence files next
to them: Geist and Geist Mono from vercel/geist-font v1.9.2 (binaries 1.900), Geist variable for
upright and italic, Geist Mono Regular only; Departure Mono v1.500. The subsets cover
U+0000-00FF, U+0152-0153, U+0178, U+2000-206F and U+20AC: French with its guillemets, oe and Y
diaeresis, quotes, dashes and the euro. No face has U+202F or U+2009, so French spacing uses
U+00A0, the no-break space.

Each face has a metric-matched fallback in `css/fonts.css`: a local Arial or Courier New (or their
clones, Liberation Sans and Liberation Mono) scaled to the width of a French and English sample
(`size-adjust`), with the web face's vertical metrics, so the swap moves nothing. Every face uses
`font-display: swap`. Preload only the faces of the first paint: Geist upright, and Departure Mono
when the header sets it.

## Layout

Space comes from a 4 px scale: `space-1` 4, `space-2` 8, `space-3` 12, `space-4` 16, `space-6` 24,
`space-8` 32, `space-12` 48, `space-16` 64, `space-24` 96, `space-32` 128 px. Vertical rhythm is
generous: `--section`, 64 to 128 px, between major sections. Generous spacing is most of the
atmosphere; a compact layout loses it.

Reading text is capped at `--measure`, 30.5em, about 68 characters of Geist. It is set in em, never
in ch: Geist's zero is 0.663 em wide, so 68ch would be about 100 characters, and ch changes when
the fallback face swaps. Heroes, backgrounds and grids use the wide band, up to 1200 px
(`.container`), with text kept in the reading column (`.measure`). A single centred column on every
page is calm but bland: let wide elements breathe across the band.

Mobile first. Layout reflows at 320 px wide and at 200 % zoom with no horizontal scroll; wide
content (tables, code) scrolls inside its own keyboard-reachable region. `--gutter` is the page's
side margin (16 to 48 px). Breakpoints follow the content; the system needs none of its own.

A compact density is allowed where a page needs everything on screen (dashboards, dense lists,
reference tables): `.density-compact` moves a block to the smaller steps of the same scale and
changes nothing else.

Every control is at least 24 by 24 px (`--target-min`), inline links in running text aside.

## Elevation & Depth

The design is flat. Depth comes from Catppuccin's tonal layers, `bg`, `surface` and
`surface-inset` (base, mantle, crust), and from 1 px borders in `neutral`. Shadows never convey
depth or elevation: a card that links lifts 4 px and its hairline turns `primary`, with no shadow.

Blur is allowed for light, never for depth, in three places: the soft glow under the main title's
letters and under the primary button (a coloured glow, `glow` made transparent), and glass over a
live background. Glass is a panel or a card at `glass-opacity`, 80 %, of its tone with the
background blurred behind (`backdrop-filter`, Baseline newly available, so behind `@supports`,
solid elsewhere), a faint hairline of the text colour. On glass, muted text takes `on-surface` and
links take `link-on-surface`; those two, the focus ring and a primary fill are all glass allows.
`contrast.glass` checks each of them against every panel tone at 80 % over every colour its
background draws, unblurred, in both themes: the lowest, Latte text over a mauve galaxy cell, is
4.61:1. An outlined control (a secondary button, a tag, an input) stays off glass: its border loses
3:1 over a bright star. On a plain page, panels and cards stay solid, so the colours stay pure.

## Shapes

Structural elements are square (`rounded.none`): the page's bands, inputs, code blocks, tables,
callouts, badges and tags. Controls and panels a visitor touches or reads as one object take soft
corners: `rounded.sm`, 8 px, on buttons and icon buttons; `rounded.md`, 12 px, on cards and on the
panels over a live background. Nothing is pill-shaped, and the pixel character lives in the
labels, icons, motifs and creatures, never in the outline of a control.

## Components

Each component is one stylesheet in `css/components/`, in `@layer components`, BEM-named. The
catalog shows every one in both themes.

- Skip link (`.skip-link`): the first focusable element, off screen until focused, to a `<main>`
  with `tabindex="-1"`.
- Site header (`.site-header`): the site's name, the main navigation and the theme switch, on `bg`
  above a `neutral` hairline. The name is set in `brand` (Geist 800) with a gradient from
  `brand-from` to `brand-to` inside the letters of its inner span (`.site-header__name-text`); on
  hover and keyboard focus it lifts 2 px and glows, a drop shadow of its letters, so the gradient
  stays pure and the focus ring stays crisp. The header sits on `bg` so that Latte's mauve may draw
  text there. Navigation links are `.link-draw` pixel labels: no underline at rest (they sit in a
  nav, where their place says they are links), an underline drawn from the left on hover and
  keyboard focus, drawn back on leave, under the focus outline and never instead of it. The current
  page (`aria-current="page"`) keeps its underline.
- Main title (`.title-glow` on the `h1`): no halo. The letters glow softly in `glow`, a drop shadow
  of the letters (a text shadow would paint over their clipped fill), and a band of `primary` sweeps
  through them three times on load (`duration-shine`, 1.5 s each, after `delay-shine`, 4.8 s in all,
  inside the 5 s rule), then the title rests in `on-surface`. The band passes on `bg` in both themes,
  so the title keeps its contrast at every moment. Under reduced motion the title is solid
  `on-surface` with the glow as a text shadow.
- Links: underlined, mauve on `bg`, `link-on-surface` on panels (## Colors). Inline code inside a
  link keeps the link's underline and takes `link-on-surface`, the link colour checked on its inset
  tone.
- Buttons (`.button`, `.button--secondary`): classic, `rounded.sm`, labels in `label-md`, an
  optional icon first. Primary is a solid `primary` fill with an `on-primary` label and a soft glow
  of `glow` under it; on hover it lifts 2 px, the glow grows, a band sweeps across it once
  (`duration-shine-hover`) and its icon tilts. The band takes `on-surface`, the label's opposite in
  both themes, so the label only gains contrast as it passes. Secondary is an outline in `border`
  with a `secondary` label, filled with `surface-inset` on hover. Keyboard focus shows the ring. Use
  one primary action per view.
- Icon button (`.icon-button`): an icon alone, 32 px, `rounded.sm`, no border, a `neutral` fill on
  hover; its name in `aria-label` or a visually hidden span. It is transparent at rest unless its
  context sets a solid fill (`--icon-button-fill`), as the background pause toggle does.
- Badges and tags (`.badge`, with `--info`, `--success`, `--warning`, `--error`; `.tag`): a badge is
  square, an 8 px pixel icon (its pixels at 1x, the size of the label's) and a `pixel-11` label in
  `on-surface` on `surface-inset`, with a 4 px line of its colour on the start side; a plain badge
  ("New") takes the `primary` line and the sparkles icon. A tag is a square outlined label for a
  topic. None is interactive.
- Cards (`.card`, `.card--highlight`): a `surface` panel, `rounded.md`, with a `neutral` hairline,
  glass over a live background. A card that links (`a.card`, or `.card--link` around its own link)
  lifts 4 px on hover and focus and its hairline turns `primary`. A highlighted card takes a
  `border` hairline and a 4 px `tertiary` bar along its top.
- Code (`code`, `.code-block`, `.terminal`): inline code on `surface-inset`; a block is a scrollable
  region (`tabindex="0"` on the `pre`) with a `pixel-11` caption; a terminal shows a `secondary`
  prompt, the command, muted output, and a block cursor that blinks five times, then stays lit.
- Callouts (`.callout--info`, `--success`, `--warning`, `--error`, `role="note"`): an icon and a
  pixel label, then text, on `surface`, beside a 4 px status bar.
- Table (`.table` in `.table-scroll`): hairline rows, a `surface` header row in pixel labels, numbers
  in tabular figures, aligned end; the wrapper scrolls and is a labelled region.
- Text input (`.field`): label above, hint, input on `surface-inset` with a 1 px `border`, square, at
  least 40 px high and 16 px text, a placeholder in `muted`. An invalid field (`:user-invalid`, or
  `aria-invalid="true"` from the server) shows its message with an icon beside a red bar. The
  message's id goes in the input's `data-error`, never in its `aria-describedby`: `js/field.js`
  lists it there and sets `aria-invalid="true"` only while the field is invalid, as its native
  validity says, and announces a new error once, politely, as the visitor leaves the field. Without
  script, a valid field is never described by its error. A field the server rendered invalid
  carries `aria-invalid="true"` and the error in `aria-describedby` itself, and keeps them until the
  visitor edits it.
- Theme switch (`.theme-switch`): ## Themes.
- Background pause toggle (`.icon-button.backdrop__control`): ## Game of Life (and other motifs).
- Game of Life divider (`hr.life-divider`) and glider loader (`.glider-loader`): ## Game of Life (and
  other motifs).
- Empty and 404 states (`.empty-state`): a pixel creature at a whole scale, a `pixel-33` code for an
  error page, a `headline-sm` title, one muted line, one way out.
- Footer (`.site-footer`): `surface` band, `body-sm` links, a muted `pixel-11` signature line.
- Site icon (`icons/`, linked by `partials/icons.html`): the glider on its 3 by 3 grid, live cells in
  mauve and dead ones in surface0, on a Mocha base tile with 3/16 corners (square and full bleed for
  the touch icon, which iOS rounds itself). One look in both themes: the tile carries its own
  background, so it reads on a light or a dark tab bar. Each size (16, 32, 48 and 180 px) is drawn on
  whole pixels, never scaled. It is the default of a personal site that has no icon of its own.
- Print (`css/utilities.css`, `@media print`): Latte on the paper itself, with no background, glow,
  glass, motion, switch, canvas or pause toggle; a clipped or filled label takes the text around it;
  code wraps instead of scrolling; a link out in running text prints its URL after it.

Components beyond these are added when a site needs them, with the same tokens and rules.

## Do's and Don'ts

- Do keep the structure modern: Geist, square corners, tonal layers, generous space. Don't build a
  retro page: no pixel font for running text or headings, no chunky borders, no hard shadows on
  every surface, no terminal theme throughout.
- Do put pixel, Linux and cute accents only in accent places: icons, labels, illustrations,
  the motif layer, hover and loading states, empty states.
- Do take every colour from the roles. Don't add a colour outside Catppuccin, or a tint of one.
- Don't set Latte text in anything but text, subtext1, mauve or red, and mauve and red on base only.
- Do underline every link in running text. Don't carry meaning, status included, by colour alone:
  an icon and a label carry the status, red only for errors.
- Do keep each page within the motion budget (## Motion). Don't add a scroll reveal to every
  section, or a second ambient background.
- Don't use blur or shadows for depth. Blur belongs to the title's and the primary button's glow,
  and to glass over a live background.
- Don't draw a creature that looks like a franchise character (Pokémon, Minecraft or any other), and
  don't use franchise assets, sprites, logos or fonts: they are inspiration only.
- Do use the Game of Life where it fits; don't force it on a page that doesn't suit it. Decorative
  pieces and small animations use Game of Life patterns; a large background is the Game of Life or
  the pixel space scene, never both on a page.
- Never remove a focus outline. Don't round structural elements, and don't make anything a pill.
- Don't set Departure Mono at a size other than 11, 22, 33 or 44 px.

## Themes

Mocha, the night theme, is the default flavour of the front matter; Latte is the day theme. The
page follows the system: `color-scheme: light dark` on `:root` and every colour role a
`light-dark(<Latte>, <Mocha>)` pair, so Latte shows under `prefers-color-scheme: light` and Mocha
under dark. `tokens.css` is written in the web contract's form: `--palette-latte-*` and
`--palette-mocha-*` hold the only hex values, each role is `--color-<role>`, and each carries the
annotation the sites' `tests/test_tokens.py` recomputes. Values of the other tokens keep their front
matter name: `--text-<style>-size`, `--space-4`, `--duration-base`.

A manual choice wins over the system: `data-theme="latte"` or `"mocha"` on `<html>` pins
`color-scheme`, and the `color-scheme` meta follows it so the browser's first frame matches. The
choice lives in localStorage under `antoine-design:theme`, per site, with no cookie: a choice on one
site doesn't follow the visitor to another. `js/theme-init.js`, inline in `<head>` right after the
meta, applies it before first paint, so the wrong theme never flashes. It is written in the Hugo
minifier's output form, so the dev server and the production build give the same bytes, and the
site's CSP allows it by its sha256. Without script, the page follows the system and the switch
stays hidden; while scripting is on (`@media (scripting: enabled)`, Baseline widely available), its
box is kept, invisible, until the script reveals it, so nothing moves when it appears. The
`theme-color` metas, one per scheme with its `media`, follow the system; while a theme is pinned,
`js/theme-switch.js` gives them all its page tone, on load and on each switch, so a phone's browser
bar matches the page.

The switch (`.theme-switch`, `js/theme-switch.js`) is an icon button, `rounded.sm`, `role="switch"`
with a static `aria-label`, checked while Mocha shows. Its line icon names the other theme, the sun
by night and the moon by day, so its shape tells the state. It has two states, the system's theme
and its opposite: a click back to the system's theme removes the stored value, and a stored value
is never dropped later, even when the system comes to match it. Another tab's choice applies through
the `storage` event.

Switching plays one animation: where same-document view transitions exist (a feature test on
`document.startViewTransition`), the new theme grows over the old one as a circle from the
switch to the farthest corner, 700 ms (`duration-reveal`) on `ease-in-out`, a `clip-path` on
`::view-transition-new(root)` with the default cross-fade and blending off. The icon spins once with
a pop (`duration-spin` on `ease-spring`). Without view transitions, or under reduced motion, the
theme changes at once. The transition is scoped by `data-theme-reveal`, so a site's own view
transitions keep theirs. A click during a reveal ends it (its clip animation cancelled, its
transition skipped) and starts the next from the theme it was showing: two reveals at once froze
Chrome's renderer.

## Motion

| Token | Value | For |
| --- | --- | --- |
| `duration-fast`, `duration-base`, `duration-slow` | 120, 200, 400 ms | responses, hovers, reveals |
| `tick` | 400 ms | one Game of Life generation or star frame |
| `ease-out` | `cubic-bezier(0.16, 1, 0.3, 1)` | structure: menus, link-draw, reveals |
| `ease-step` | `step-end` | the pixel accents: the glider loader, the terminal cursor |
| `duration-shine`, `delay-shine`, `duration-shine-hover` | 1500 ms, 300 ms, 800 ms | the band through the title (three times on load, after the delay), through the primary button (once per hover) |
| `duration-blink` | 1000 ms | one blink of the terminal cursor, five in all |
| `duration-reveal`, `ease-in-out` | 700 ms, `cubic-bezier(0.65, 0, 0.35, 1)` | the theme switch's circle |
| `duration-spin`, `ease-spring` | 600 ms, `cubic-bezier(0.34, 1.56, 0.64, 1)` | the theme switch's icon, its hover |

Smooth, quick easing serves the modern structure and stepped timing the pixel accents; a single
easing everywhere would lose one or the other. Durations and delays come from these tokens only:
`mise run tokens` fails on a time written in a stylesheet.

Each page has a motion budget: at most one ambient background (with its pause toggle), one hero
effect on the main title, and feedback on interactive elements through the shared effects.
Everything else is static; sections don't each get a scroll reveal. A site must not become a
collection of animations.

Small accent animations (a blinking cursor, a twinkle, a hover or focus effect, a scroll-into-view
reveal) run 5 s at most, then settle, whatever triggered them. A loader runs only while something
loads. Only a live background runs indefinitely, behind its pause toggle (WCAG 2.2.2).

Every animation honours `prefers-reduced-motion`: under reduce, movement becomes an instant change,
live backgrounds start paused whatever the stored choice, and pause if reduce comes on while they
play; the divider and the cursor stay still. Wrap each animation in
`@media (prefers-reduced-motion: no-preference)`. Nothing flashes more than three times a second.

The preview catalog is a reference page, exempt from the motion budget: it shows every effect at
once, and its two backgrounds start paused, one playing at a time.

## Game of Life (and other motifs)

Conway's Game of Life is the ambient motif, used where it fits. No site or page has to have one;
some pages will have none. It is decoration and is never interactive, unless a project explicitly
asks for interaction. Each use case has its motif:

- Decorative pieces placed here and there (dividers, accents) use Game of Life patterns.
- Small animated elements use Game of Life patterns (the glider loader).
- A large background is either the Game of Life and its variations or the pixel space scene.

Live backgrounds (`.backdrop`, `js/backdrop.js`, `data-backdrop="life"` or `"space"`): cells and
stars on the 8 px cell grid (`--cell`), at most one per page, low contrast (Game of Life cells in
`motif-dim` on `bg`), one frame per `--tick`, stopped while off screen or the tab is hidden, a still
frame under reduced motion, the canvas `aria-hidden`. A resize redraws once the size has held for a
tick, and seeds a new colony only when the cell grid changes size, so a window drag or a font swap
doesn't restart it. Content over a background sits on a glass panel (## Elevation & Depth), since
text over cells loses its contrast. Every live background has a pause toggle, an icon button with no
border in its corner, on a solid fill of the background's tone so its icon keeps 3:1 over any cell
or star, its name changing between "Pause the background" and "Play the background". The choice is
stored under `antoine-design:motion` (`paused` or `playing`) for the whole site; with none,
backgrounds play. Under reduced motion they start paused whatever is stored, and pause when reduce
comes on; the toggle still plays one for a visitor who asks. `data-start="paused"` holds one paused
on load.

The space scene is pixel-rendered, in the same language as the cells: square stars on the grid
that blink on and off in steps, never smooth glows, and a galaxy of pixel clusters in the motif
accents over `surface-inset`, turning by one step per frame.

The divider (`<hr class="life-divider">`) is a band of still lifes and oscillators, a mask over
`motif-dim`, static. Its mask is a `data:` image, so the site's CSP needs `data:` in `img-src`. The
live variant (`.life-divider--live`, `js/life-divider.js`) runs once in view, a generation per
tick, 5 s at most, then settles. Its band is a bounded universe of three rows: cells outside it are
dead, so the generations are Conway's, and the last one repeats across the width like the static
mask, so a divider that widens later stays filled.

The glider loader (`.glider-loader`, `role="status"`) is a live region that stays in the page,
empty. While something loads, the page shows its glider (`.glider-loader__glider`, `hidden` the
rest of the time) and writes the loading text into `.glider-loader__label`, then empties it: a
region that appears with its text already in it is often not announced. The glider steps through
its four phases only while it shows.

Creatures give "cute" its form: a small cast of original pixel creatures with a simple personality,
for empty states, 404 and error pages, loaders, about pages and the odd section header. Drawing
rules for a new one:

- 16 by 16 (or 32 by 32 for a large one) on the pixel grid, one pixel per cell, no anti-aliasing.
- A one-pixel outline in Mocha crust around the whole silhouette, so it reads on both themes.
- Catppuccin Mocha colours only: one main accent for the body, one or two more for details, crust
  for pupils, text for an eye's shine, pink for blush. Four colours at most, outline aside.
- A face with two eyes of one or two pixels, a tiny mouth or none; the personality is in posture
  and one prop (a glider on a shell, an antenna).
- No likeness of a franchise character. Reference creatures: Glidy, a mauve beetle carrying a glider
  on its back, always off on a diagonal; Tortle, a tortoise who guides the lost (404); Nullbit, a
  square blue monster with one antenna, keeper of empty lists.

Sprites and all pixel art follow one rule. SVG where possible: the sprites are SVG files in
`sprites/` with the palette's hex values, which the layer allows in illustration files. Otherwise
PNG or lossless WebP through Hugo's image processing: `nearestNeighbor`, `webp lossless`, a
`drawing` or `icon` hint, Hugo 0.163.0 or later. Either way, scaled by integer factors only (4x:
64 px, 8x: 128 px for a 16 px sprite), with `image-rendering: pixelated` and `width` and `height`
set in the markup. Monochrome icons and motifs use `currentColor` or a colour token.

## Agent Prompt Guide

Quick reference:

- Page `bg`; panels `surface`; code and inputs `surface-inset`; text `on-surface`; secondary text
  `muted`; accent and primary button `primary`; links `link` on the page, `link-on-surface` on
  panels; focus `focus`; control borders `border`; hairlines `neutral`.
- Geist for everything readable; Departure Mono at 11, 22, 33 or 44 px for labels, navigation and
  display accents; Geist Mono for code.
- Square structure; 8 px corners on buttons and icon buttons, 12 px on cards and glass panels.
- One background, one title effect, hover and focus feedback per page; 5 s for any accent.

Prompts:

- "Build the about page of my site with antoine-design: the site header, a `title-glow` h1, two
  sections of prose in the reading measure, one highlighted card, the footer. No background."
- "Add a Game of Life backdrop behind the hero of the home page, paused under reduced motion, with
  its pause toggle and the hero text on a panel of the backdrop's tone."
- "Make the 404 page an `.empty-state` with Tortle at 8x, a `pixel-33` 404, one line and a
  secondary button home."
- "Draw a new creature for the projects list's empty state, following the creature drawing rules,
  and show it to me before using it."

Install or update the system in a site with the sync script (`SKILL.md`), and record the copied
`designVersion` in the site's `docs/DESIGN-SYSTEM.md`.
