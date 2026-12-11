# __DOMAIN__: Design system

The starter's design: plain, readable, accessible, meant to be replaced by the site's own direction
(the `frontend-design` skill). What stays whatever the direction: tokens as custom properties, each
colour a `light-dark()` pair with its ratios, the 4 px grid, reduced motion. A personal site of
Antoine's takes the `antoine-design` skill instead (Design system slot in `AGENTS.md`), and this
file then records only its own choices on top of it.

## Themes: light and dark

The theme follows the system through `color-scheme: light dark` and `light-dark()` tokens. The theme
switch sets `.light` or `.dark` on `<html>`, before first paint, which pins `color-scheme`. Without
JavaScript the site follows the system and the switch takes no room; with it, the switch keeps its
room, invisible, until `main.js` reveals it, so nothing moves.

A single-theme site writes `light only` or `dark only` after the path in the Tokens slot, sets that
scheme in `color-scheme` and the color-scheme meta, gives both values of every `light-dark()` pair
the same colour, writes one group of ratios per annotation (`on: bg | 16.15`), and drops the switch
and the theme script. `tests/test_tokens.py` reads the slot.

Ratios are WCAG 2 contrast, computed against every surface the token renders on:

| Token | Light | Dark | On `bg` (light, dark) | On `surface` (light, dark) | Minimum |
| --- | --- | --- | --- | --- | --- |
| `--color-bg` | paper `#fafaf7` | night `#151514` | surface | | |
| `--color-surface` | paper-dim `#eeede7` | night-raised `#24241f` | surface | | |
| `--color-text` | ink `#1d1d1b` | mist `#ecebe5` | 16.15, 15.30 | 14.39, 13.05 | 4.5 |
| `--color-text-muted` | ink-soft `#57564f` | mist-soft `#b0aea5` | 7.05, 8.22 | 6.28, 7.01 | 4.5 |
| `--color-link` | accent `#1d5c9e` | accent-pale `#8bb9ec` | 6.53, 8.92 | 5.82, 7.61 | 4.5 |
| `--color-accent` | accent | accent-pale | 6.53, 8.92 | 5.82, 7.61 | 3 (ui) |
| `--color-border` | stone `#8a8880` | slate `#7d7b73` | 3.40, 4.31 | 3.03, 3.68 | 3 (ui) |
| `--color-focus` | accent | accent-pale | 6.53, 8.92 | 5.82, 7.61 | 3 (ui) |
| `--color-code-keyword` | accent | accent-pale | | 5.82, 7.61 | 4.5 |
| `--color-code-string` | moss `#2e6b34` | moss-pale `#9fcf98` | | 5.48, 8.80 | 4.5 |
| `--color-code-number` | rust `#8f4b1a` | rust-pale `#e4a774` | | 5.61, 7.48 | 4.5 |

`--color-on-accent` (white by day, night by night) is 6.83 and 8.92 on the accent. `--color-rule`
is decorative: a 24 % mix of the current text colour, for separators only. Links share the accent,
so they stand apart from the text by colour as well as by their underline. The code tokens only
render in a code block, on `--color-surface`.

### Token annotations

`assets/css/tokens.css` has two tiers. The palette (`--palette-*`) holds the only hex values of the
site and is referenced only from `tokens.css`. The semantic tokens are `light-dark()` pairs of
palette tokens, and every token whose value holds a colour carries one annotation, the comment alone
on the line above it:

```css
/* on: bg surface | 16.15 14.39 | 15.30 13.05 */
--color-text: light-dark(var(--palette-ink), var(--palette-mist));
```

- `surface`: a background other tokens render on (`bg`, `surface`).
- `on: <surfaces> | <ratios light> | <ratios dark> [| ui | large]`: one WCAG ratio per surface
  named, each surface the token `--color-<name>`; `ui` or `large` lowers the minimum to 3.
- `decorative[: why]`: no contrast requirement.

The annotation sits above the token rather than after it because Biome breaks a declaration with a
long trailing comment over several lines. `tests/test_tokens.py` resolves each value down to the
palette in both themes, recomputes every ratio, and fails when one is below its minimum, when a
written ratio is more than 0.01 off, when a colour token has no annotation, or when a hex value
appears outside the palette.

## Typography

System stacks (`--font-text`, `--font-mono`): no font file, no origin. A fluid scale from `--step--1`
to `--step-4`, from 1rem x 1.2^n at 320 px to 1.125rem x 1.25^n at 1280 px; the body is `--step-0`
(16 to 18 px), `h1` `--step-4`. Body line height 1.6, headings 1.15 and balanced, a measure of
30em on running text (about 65 characters of the body face): in `em`, since a `ch` measure changes
width with the face that draws it.

## Layout and spacing

Mobile first, breakpoints at 640, 768 and 1024 px. Space on a 4 px grid (`--space-1` 4 px to
`--space-24` 96 px); a section's vertical padding (`--space-section`) is the only vertical rhythm
between blocks, and two plain sections in a row share one gap. `.container` caps the width at
`--width-content` inside `--gutter`. The header's links are at least `--size-target` (44 px) tall
and the theme switch 44 px both ways: the starter's own choice, above the 24 px the layer requires
(WCAG 2.5.8). A code block or a table wider than the page scrolls inside itself, so the page
reflows at 320 px.

## Motion

The layer's rules (`~/projects/web/AGENTS.md`, Accessibility): every transition and animation sits
behind `prefers-reduced-motion: no-preference`. Responses to an action take `--duration-fast`
(250 ms) with `--ease-out`. The starter has two: the underline thickening on a link and the theme
switch's thumb.

## CSS architecture

`@layer tokens, base, layout, components, utilities`, declared on the first line of `tokens.css`.
`base.css` sets element defaults inside `:where()`, so any component overrides them, after a
`box-sizing: border-box` reset. One file per BEM block in `components/`, and `highlight.css` for
the classes Chroma writes. Utilities come last and win: `.visually-hidden`, and `.text-left`,
`.text-center`, `.text-right` for a table column's alignment.

## Components

| Block | File | Notes |
| --- | --- | --- |
| `.skip-link` | `components/skip-link.css` | first child of the header, visible on focus; its target `#main-content` has `tabindex="-1"` |
| `.site-header` | `components/site-header.css` | title, menu and switch in the order of the markup at every width: one bar from 640 px, the title above the menu and the switch on a phone |
| `.theme-switch` | `components/theme-switch.css` | `role="switch"`, `aria-checked`, static label; invisible in its place until `main.js` runs; the thumb's position carries the state |
| `.table-scroll` | `components/table-scroll.css` | the region around a Markdown table (`_markup/render-table.html`): scrolls sideways, focusable, named by the header row |
| `.chroma` | `components/highlight.css` | highlighted code: keywords, strings, numbers and constants from the code tokens, comments muted |
| `.site-footer` | `components/site-footer.css` | a surface band with the copyright line |
