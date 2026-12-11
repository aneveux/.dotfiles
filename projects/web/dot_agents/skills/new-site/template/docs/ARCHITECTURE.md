# __DOMAIN__: Architecture

What a maintainer needs to change the site safely: where things live, the contracts between them,
and what the checks hold. The design intent is in `docs/DESIGN-SYSTEM.md`, the infrastructure in
`docs/DEPLOYMENT.md`, the reasons in `docs/DECISIONS.md`. Keep this file in step with the code.

## Overview

Static site built with Hugo and served by nginx on a VPS. Content and code live in git. A tag
builds the site on GitHub Actions; the VPS pulls the release. The output is plain HTML, CSS and JS:
no server logic at request time, no database.

## Tooling

`mise.toml` pins every tool and holds the tasks; `mise tasks` lists them with their description,
and `README.md` has the table. `mise.lock` holds each tool's download URL and checksum for
`linux-x64`, so CI installs exactly those (`--locked`); `mise lock --platform linux-x64` refreshes
it after a bump. CI, the release workflow and the agents call the same tasks. Python
(`pyproject.toml`, `uv.lock`) is dev tooling only, in two groups: `checks` (the default, all CI
installs) and `shots` (Playwright, installed by `mise run shots`).

### Site checks (`tests/`)

`conftest.py` builds the site once per session per fixture, each into a temporary directory, with
`--panicOnWarning` left out so that `test_build.py` reports a warning as one failure:

| Fixture | Build |
| --- | --- |
| `site` | the production site, from `content/` and the real `hugo.toml` |
| `fixtures` | a copy of `content/` plus the test pages of `tests/fixtures/content/`: a page with a code block, a code fence without a language and an aligned table, its alias, an unlisted page |
| `build` | every build the shared checks run on: `site` (id `production`) and `fixtures` |

A variant build (another config through `extra_config`, a copy of `content/` with test pages
through `content_dir`) is a session fixture of its own in `conftest.py`, added to the params of
`build`. An extra config replaces the lists of `hugo.toml` (mounts, menus) as a whole.
`Build.pages()` leaves out redirect stubs (Hugo's alias pages, a meta refresh and nothing else);
`Build.files()` has them.

| File | Checks |
| --- | --- |
| `test_404.py` | the 404 page is built, `noindex`, with no canonical and no `og:url`; the sitemap exists and lists no `noindex` page; the home page stays indexable |
| `test_assets.py` | SRI on every same-origin stylesheet and script; nothing from an origin `THIRD_PARTY_ORIGINS` doesn't list, in the markup (`src`, `srcset`, `poster`, `data`, loading and hint `<link>`s) or in the built CSS (`url()`, `@import`) |
| `test_build.py` | no warning, error or deprecation in the build log |
| `test_csp.py` | one CSP in `vps/nginx-security.conf`, read with CSP's fallbacks (`default-src` alone works); `'self'` and no `'unsafe-inline'` in `script-src`; every inline script, import map and speculation rules allowed by its sha256 (a failure prints it) and no stale hash; every external script by its origin; every origin of `THIRD_PARTY_ORIGINS` by the directives `THIRD_PARTY_DIRECTIVES` names, and what the markup loads by its directive; no `style` attribute or `<style>` element unless `style-src` allows it |
| `test_images.py` | every `<img>` has `width`, `height` and `alt` |
| `test_pages.py` | `lang` from `hugo.toml`, a title, a 120-160 character description, an absolute canonical URL and an Open Graph image (`og:image`, its width and height as the file has them, its alt) on every indexable page |
| `test_tokens.py` | colour annotations, WCAG ratios in both themes (in the one theme of a single-theme site), hex only in the palette, `color-scheme` as the Tokens slot says, `theme-color` from `--color-bg`, every stylesheet in the bundle, the `@layer` order first |
| `test_tooling.py` | the `$schema` of `biome.json` names the Biome that `mise.toml` pins |
| `test_workflows.py` | actions pinned to a commit SHA with a version comment (a Docker action to an image digest), mise pinned with its sha256, `permissions: {}`, checkouts without persisted credentials, no tool cache in the release, a release only for a vX.Y.Z tag on the default branch, created once with its asset and marked latest |

## Build and deploy

```text
push to __BRANCH__ or pull request -> .github/workflows/ci.yml: mise run check
git tag vX.Y.Z && git push origin vX.Y.Z
  -> .github/workflows/deploy.yml (Release): refuses any other tag or a commit off __BRANCH__,
     mise run check, public/version.txt = "<tag> <commit>", the release created with site.tar.gz,
     marked latest
  -> VPS timer every 15 minutes: vps/deploy-pull.sh checks the archive and its version.txt against
     the tag's commit, extracts it into a release directory and swaps the web root's symlink to it
  -> nginx, headers and the 404 page from vps/nginx-security.conf
```

Both workflows check out with `persist-credentials: false`, the release with the whole history for
its guard. Actions are pinned by commit SHA, mise by version and sha256; Dependabot updates the
actions and the Python lock weekly, with a 7-day cooldown. No workflow reads a secret: the release
publishes with `github.token`. Everything on the VPS: `docs/DEPLOYMENT.md`.

## Content (`content/`)

- `_index.md`, the home page; `about/index.md`, a leaf bundle that adds itself to the main menu
  (`menus: main` in its front matter).
- `archetypes/default.md` for `hugo new`. A page without a `description` takes the site's
  (`params.description` in `hugo.toml`).
- An unlisted page, reachable by its URL only, sets all three in its front matter: `build: {list:
  never}` (out of every list, section pages included), `sitemap: {disable: true}` (out of the
  sitemap) and `params: {robots: noindex}` (the robots meta `head.html` writes).
- A page's own Open Graph image: `params: {image: <file>, imageAlt: <text>}`, the file a resource of
  its bundle or under `assets/`; without one, the site's card (`_partials/og-image.html`).
- Write code as fenced blocks: Hugo gives their `pre` a `tabindex`, so a keyboard can scroll a long
  line, which an indented block doesn't get.

## Configuration (`hugo.toml`)

`baseURL`, `locale` and `defaultContentLanguage`, the title, the default description and
`params.ogLocale`. Taxonomies are off, and so is RSS: home and sections render HTML only.
`markup.highlight.noClasses = false`: Chroma writes classes, not the inline styles the CSP blocks.
`enableRobotsTXT` renders `layouts/robots.txt`, which points to the sitemap.

## Templates (`layouts/`)

| File | Renders |
| --- | --- |
| `baseof.html` | the document: `lang`, head, header, the `main` block, footer, scripts; an empty `head` block for per-page tags |
| `home.html`, `page.html`, `section.html` | the home page, regular pages, any section (a section with content and no section template makes Hugo panic) |
| `404.html` | the not-found page, `noindex`, with no canonical, out of the sitemap |
| `_markup/render-table.html` | Markdown tables in a focusable scroll region named by the header row, alignment as a class |
| `_partials/head.html` | charset, viewport, the color-scheme meta then the theme script, title, description, the stylesheet, `theme-color` for both schemes, Open Graph with its image, canonical (none on the 404), robots |
| `_partials/og-image.html` | the Open Graph image: the page's own, cropped to 1200x630, or the site's card drawn on `assets/images/og-base.png` in the token colours |
| `_partials/theme-script.html` | the early theme script, constant, in Hugo minifier form so `hugo server` and the production build give the same bytes and one sha256 |
| `_partials/main-css.html` | the stylesheet bundle (`resources.Concat`, `minify`, `fingerprint`), returned to `head.html` |
| `_partials/scripts.html` | `main.js` as a module, with `integrity` |
| `_partials/header.html`, `footer.html` | the skip link, the site title, the main menu and the theme switch; the copyright line |
| `_partials/token-colors.html`, `token-value.html` | the light and dark hex values of a token of `tokens.css`, for `theme-color` and the Open Graph card |

Interface strings come from `i18n/<lang>.toml` (`i18n/en.toml`, `i18n/fr.toml`).

## Assets (`assets/`)

`css/` holds `tokens.css`, `base.css`, `layout.css`, one file per block in `components/` and
`utilities.css`, concatenated in that order (components by file name) into `css/main.css`.
`tokens.css` opens with the `@layer` statement, so the layer order holds whatever the file order.
`components/highlight.css` styles Chroma's classes from the code tokens. `js/main.js` is the theme
switch. `images/og-base.png` is the transparent 1200x630 base of the Open Graph card.

## Themes

`color-scheme: light dark` on `:root` and `light-dark()` tokens follow the system. The early script
reads `localStorage` `theme` (`light` or `dark`) and sets the class on `<html>` and the content of
the color-scheme meta before the stylesheet loads, so a stored choice never flashes the other
scheme. `main.js` reveals the switch (`role="switch"`, `aria-checked`, a static label), applies a
click and stores it; it never writes on load, which would pin the system's scheme for good. Until
then the switch keeps its room, invisible (`@media (scripting: enabled)`), so the reveal shifts
nothing; without script it takes none.

## SEO

Title `Page | Site` (the site name alone on the home page), a description of 120 to 160
characters, an absolute canonical URL, Open Graph type, title, description, URL, site name, locale
(`params.ogLocale`) and image with its size and alt, a sitemap and `robots.txt`. The 404 page has
no canonical and no `og:url`: it answers every missing URL.

## Security headers

`vps/nginx-security.conf` sets `error_page 404 /404.html`, X-Frame-Options, X-Content-Type-Options,
Referrer-Policy, Permissions-Policy and a CSP limited to `'self'`. The theme script is allowed by its
sha256, never by `'unsafe-inline'`; `style-src 'self'` allows no inline style, so templates and
render hooks use classes. A `location` that sets a header drops the enclosing ones, so each cache
location repeats what it needs. After an edit of the theme script, paste the hash `test_csp.py`
prints into every CSP line and remove the old one. The cache rules: a year, immutable, for
fingerprinted CSS and JS and fonts; a week for images; `no-cache` for `version.txt`; an hour for
HTML.

## Boundaries

- Everything is static. No server-side code, no database, no forms.
- Vanilla CSS and JS only: no framework, no npm, no preprocessor. Python is dev tooling and never
  reaches `public/`.
- No third-party origin: fonts are system stacks, nothing loads from elsewhere.
