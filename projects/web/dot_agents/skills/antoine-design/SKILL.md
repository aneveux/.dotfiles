---
name: antoine-design
description: "Antoine Neveux's design system for his personal sites and projects under ~/projects/web (neveux.me, blog.neveux.me and the like): pure Catppuccin (Mocha by night, Latte by day), Geist and Departure Mono, glowing titles and buttons, glass over backgrounds, pixel creatures, Game of Life and space backgrounds, the motion budget. Use before writing or reshaping any UI of a personal site, and to install or update the system in one. Not for sites built for other people, which define their own."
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
| `js/theme-switch.js`, `js/backdrop.js`, `js/life-divider.js`, `js/field.js` | The shared JS, deferred modules with no imports |
| `icons/` | Generated: the default site icons, the glider on a Mocha tile (`favicon.svg`, `favicon.ico`, `apple-touch-icon.png`) |
| `partials/` | Hugo partials a site calls as they are: `icons.html` links the default icons |
| `fonts/` | Generated: WOFF2 subsets of Geist, Geist Mono and Departure Mono, each release's licence next to them |
| `sprites/` | The reference creatures, SVG |
| `preview/` | The catalog: `preview.html` (Latte, hand-kept), `preview-dark.html` (Mocha, generated), `spike.html` (the theme switch alone) |
| `scripts/tokens.py` | Writes `tokens.css` and `CONTRAST.md`; fails on a contrast, glass, palette, Latte, type, grid, section, token-use or stylesheet rule |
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

It writes nothing until everything checks out. In the site: its `AGENTS.md` is on contract
version 2, its Design system slot says `antoine-design` (a site whose slot says `own` keeps its own
system), its Tokens slot names both themes, its CSS slot declares the `@layer` order `tokens, base,
layout, components, utilities`, `docs/DESIGN-SYSTEM.md` exists with at most one version line, and
every destination lies inside the site, so an absolute or `../` slot path is refused. In the skill:
`tokens.css` and `CONTRAST.md` are current and every rule holds (`tokens:check`); the sync never
writes in the skill, so after a change run `mise run tokens` first. Then it copies, overwriting what
the system owns:

| What | Where in the site |
| --- | --- |
| `tokens.css` | the Tokens slot's path |
| `base.css`, `layout.css`, `utilities.css` | next to it |
| every component stylesheet, and `fonts.css` | its `components/`, which the starter's `main-css.html` bundles |
| `theme-switch.js`, `backdrop.js`, `life-divider.js`, `field.js` | `assets/js/antoine-design/` |
| the default icons | `assets/antoine-design/icons/`, published only through `icons.html` |
| the pre-paint script, and the partials | `layouts/_partials/antoine-design/` (`theme-init.html`, `icons.html`) |
| fonts and their licences | `static/fonts/` |
| sprites | `static/sprites/` |

The sync keeps the list of what it copied in `assets/antoine-design/manifest.txt`, a file it owns
and Hugo never publishes: the next sync removes what the list holds and the system no longer ships
(a dropped component, a font a rebuild renamed), and nothing else; with no list yet, it removes
nothing. It writes the line `antoine-design version: X` in `docs/DESIGN-SYSTEM.md`, warns about
what the starter's theme system left behind (below), prints the pre-paint script's sha256 and fails
until the Security headers file allows it: add the hash to `script-src` in every location, in the
same change. A file is rewritten only when its content changes, so a second sync changes nothing.

Never edit a synced file: keep the site's deviations in files of its own, and run `mise run check`
in the site after every sync. The system is a plain copy on purpose, with no npm package or Hugo
Module: a site builds offline from its own repository, and a sync shows up as an ordinary diff.

### On first adoption

A site made from the `new-site` starter comes with a theme system of its own, which the system
replaces. After the first sync, in the same change:

- `layouts/_partials/head.html`: call `partial "antoine-design/theme-init.html"` right after the
  `color-scheme` meta, in place of `partial "theme-script.html"`, and, unless the site has icons of
  its own, `partial "antoine-design/icons.html"` in place of the empty `data:,` icon. Keep the two
  `theme-color` metas: `theme-switch.js` gives them a pinned theme's tone.
- Delete `layouts/_partials/theme-script.html`, and replace its hash in `script-src`, in every
  location of the Security headers file, with the one the sync prints. Keep `data:` in `img-src`:
  the Game of Life divider's mask is a `data:` image.
- `assets/js/main.js`: remove the starter's theme code (the `.theme-switch` handler and its `theme`
  storage key), which would bind the switch a second time and write the meta too; delete the file if
  nothing is left. `layouts/_partials/scripts.html` loads the system's modules from
  `assets/js/antoine-design/` as deferred modules (`type="module"`, `minify | fingerprint`,
  `integrity`): `theme-switch.js` on every page, `backdrop.js`, `life-divider.js` and `field.js` on
  the pages that have their elements.
- `layouts/_partials/header.html` and the other templates take the system's markup, as the catalog
  shows it: `.site-header__name` around `.site-header__name-text`, `.link-draw` navigation, the
  switch with its two icons and a static `aria-label`.
- `assets/css/components/highlight.css`, the starter's code colours: delete it. It reads code
  tokens the system's `tokens.css` doesn't have, and the system draws code in one tone. Delete
  `components/table-scroll.css` as well: the system's `table.css` styles the same `.table-scroll`
  region, and the starter's `_markup/render-table.html` already gives each table the system's
  `.table` class and its alignment classes, which the system's utilities hold.
- `layouts/_partials/og-image.html`, the starter's default Open Graph card: it reads `--color-text`
  and `--color-text-muted` through `token-colors.html`; read the system's `--color-on-surface` and
  `--color-muted` instead (`--color-bg` is the same in both).
- `AGENTS.md`: the starter's front-end rules (no infinite animation, a `.light` or `.dark` class set
  by `theme-script.html`) give way to the system's: its motion budget, where a live background runs
  behind its pause toggle, and `data-theme` set before first paint by `theme-init.html`.
- `docs/DESIGN-SYSTEM.md`: the starter's text (its tokens, its 44 px target where the system takes
  24 px, its `.light` and `.dark` classes) gives way to a reference to this skill and the site's
  own choices, under the version line.

The sync warns about each leftover it can see: `theme-script.html` still there or still called, a
theme switch without the system's markup, `.theme-switch` in `assets/js/main.js`, the starter's
script hash in the Security headers file, `img-src` without `data:`, the starter's text in
`docs/DESIGN-SYSTEM.md` and `AGENTS.md`, any stylesheet that reads, with no fallback, a custom
property no stylesheet declares (the starter's `highlight.css` does), and any template that reads a
token `tokens.css` doesn't define (the starter's `og-image.html` does).

The site's `docs/DESIGN-SYSTEM.md` refers to this skill instead of repeating it. Under the version
line it records only the site's own choices and deviations: the motifs and backgrounds it uses,
tokens it adds, rules it bends and why. Compare that version with `designVersion` in `DESIGN.md`
to spot a stale copy.
