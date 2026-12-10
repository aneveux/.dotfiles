---
name: antoine-design
description: Antoine Neveux's design system for his personal sites and projects under ~/projects/web (neveux.me, blog.neveux.me and the like) - pure Catppuccin (Mocha by night, Latte by day), Geist and Departure Mono, glowing titles and buttons, glass over backgrounds, pixel creatures, Game of Life and space backgrounds, the motion budget. Use before writing or reshaping any UI of a personal site, and to install or update the system in one. Not for sites built for other people, which define their own.
---

# antoine-design

`DESIGN.md` is the design system, in the Stitch DESIGN.md format: its front matter holds the
normative tokens, its sections the rules and their reasons. Read it before writing UI for one of
Antoine's personal sites. It wins over the `frontend-design` defaults; the layer's `AGENTS.md` and
the project's own `AGENTS.md` win over it.

## Files

| File | What it is |
| --- | --- |
| `DESIGN.md` | The source of truth: tokens in the front matter (Mocha unprefixed, Latte `latte-`), rules and reasons in the sections |
| `tokens.css` | Generated: both themes as `light-dark()` custom properties, in the web contract's form, with contrast annotations |
| `CONTRAST.md` | Generated: every text and UI pair in both themes, with its WCAG ratio and threshold |
| `css/fonts.css` | Generated: the `@font-face` rules and the metric-matched fallback faces |
| `css/base.css`, `css/layout.css`, `css/utilities.css`, `css/components/` | The shared CSS, in `@layer base, layout, components, utilities` |
| `js/theme-init.js` | The pre-paint script, inlined in `<head>` and allowed by its sha256 |
| `js/theme-switch.js`, `js/backdrop.js`, `js/life-divider.js` | The shared JS, deferred modules with no imports |
| `icons/` | Generated: the default site icons, the glider on a Mocha tile (`favicon.svg`, `favicon.ico`, `apple-touch-icon.png`) |
| `partials/` | Hugo partials a site calls as they are: `icons.html` links the default icons |
| `fonts/` | Generated: WOFF2 subsets of Geist, Geist Mono and Departure Mono, each release's licence next to them |
| `sprites/` | The reference creatures, SVG |
| `preview/` | The catalog: `preview.html` (Latte, hand-kept), `preview-dark.html` (Mocha, generated), `spike.html` (the theme switch alone) |
| `scripts/tokens.py` | Writes `tokens.css` and `CONTRAST.md`; fails on a contrast, palette, Latte, section or token-use rule |
| `scripts/fonts.py` | Downloads the pinned font releases, checks their glyphs, subsets them, writes `css/fonts.css` |
| `scripts/favicon.py` | Draws `icons/` from the palette, each size on whole pixels |
| `scripts/previews.py` | Writes `preview/preview-dark.html` from `preview/preview.html` |
| `scripts/sync.py` | Installs or updates the system in a site (below) |
| `mise.toml`, `biome.json`, `ruff.toml` | Pins, tasks and the sites' lint settings |

Generated files are never edited by hand: change the front matter or the script, then regenerate.

## Commands

Run from anywhere; `<base directory>` is printed when the skill loads.

```bash
mise -C <base directory> run tokens        # regenerate tokens.css and CONTRAST.md, fail on a broken rule
mise -C <base directory> run tokens:check  # write nothing, fail if a generated file is stale
mise -C <base directory> run fonts         # rebuild fonts/ and css/fonts.css
mise -C <base directory> run favicon       # redraw icons/ (favicon:check fails if they are stale)
mise -C <base directory> run previews      # rewrite the Mocha catalog from the Latte one
mise -C <base directory> run lint          # Biome as the sites run it, ruff on the scripts
```

To look at the catalog, serve the skill directory over http (localStorage and view transitions need
it), `python3 -m http.server -d <base directory>`, and open `/preview/preview.html`.

The skill lives in the web layer's chezmoi source,
`~/.local/share/chezmoi/projects/web/dot_agents/skills/antoine-design/`: change it there, never in
the live `~/projects/web/.agents/`, and let Antoine run `chezmoi apply`. A change that reaches the
sites bumps `designVersion` in `DESIGN.md` and the version on both catalog pages (`preview.html`,
and the replacement in `scripts/previews.py`). Outside the skill directory, run a script with `mise
exec python@3.15.2 uv@0.13.13 -- uv run <script>`, and ruff with `--no-cache`, or a `.ruff_cache`
lands in the source tree. The upstreams (the font releases, the Catppuccin palette, the scripts'
dependencies) are tracked by `web-stack-updates` and listed in the layer's `.agents/SOURCES.md`.

## In a personal site

Install or update the system with one command, the site's absolute path as argument:

```bash
mise -C <base directory> run sync -- /home/antoine/projects/web/<site>
```

It refuses a site whose `AGENTS.md` is not on contract version 1 or whose CSS slot declares another
`@layer` order than `tokens, base, layout, components, utilities`. Then it regenerates `tokens.css`
and copies, overwriting what the system owns:

| What | Where in the site |
| --- | --- |
| `tokens.css` | the Tokens slot's path |
| `base.css`, `layout.css`, `utilities.css` | next to it |
| every component stylesheet, and `fonts.css` | its `components/`, which the starter's `main-css.html` bundles |
| `theme-switch.js`, `backdrop.js`, `life-divider.js` | `assets/js/antoine-design/` |
| the default icons | `assets/antoine-design/icons/`, published only through `icons.html` |
| the pre-paint script, and the partials | `layouts/_partials/antoine-design/` (`theme-init.html`, `icons.html`) |
| fonts and their licences | `static/fonts/` (stale font files removed) |
| sprites | `static/sprites/` |

It writes the line `antoine-design version: X` in `docs/DESIGN-SYSTEM.md`, prints the pre-paint
script's sha256 and fails until the Security headers file allows it: add the hash to `script-src`
in every location, in the same change. On first adoption, the site's `head.html` calls
`partial "antoine-design/theme-init.html"` right after the `color-scheme` meta and, unless the site
has icons of its own, `partial "antoine-design/icons.html"` in place of the starter's empty
`data:,` icon; its scripts load the shared JS as deferred modules, and its templates take the
system's markup (the catalog shows it). Never edit a synced file: keep the site's deviations in
files of its own, and run `mise run check` in the site after every sync. The system is a plain copy
on purpose, with no npm package or Hugo Module: a site builds offline from its own repository, and a
sync shows up as an ordinary diff.

The site's `docs/DESIGN-SYSTEM.md` refers to this skill instead of repeating it. Under the version
line it records only the site's own choices and deviations: the motifs and backgrounds it uses,
tokens it adds, rules it bends and why. Compare that version with `designVersion` in `DESIGN.md`
to spot a stale copy.
