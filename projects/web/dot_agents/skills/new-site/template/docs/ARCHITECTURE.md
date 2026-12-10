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
and `README.md` has the table. CI, the release workflow and the agents call the same tasks. Python
(`pyproject.toml`, `uv.lock`) is dev tooling only: the checks and `scripts/shots.py`.

### Site checks (`tests/`)

`conftest.py` builds the site once per session per fixture, each into a temporary directory, with
`--panicOnWarning` left out so that `test_build.py` reports a warning as one failure:

| Fixture | Build |
| --- | --- |
| `site` | the production site, from `content/` and the real `hugo.toml` |
| `build` | every build the shared checks run on: `site` (id `production`) for now |

A variant build (another config through `extra_config`, a copy of `content/` with test pages
through `content_dir`) is a session fixture of its own in `conftest.py`, added to the params of
`build`. An extra config replaces the lists of `hugo.toml` (mounts, menus) as a whole.

| File | Checks |
| --- | --- |
| `test_404.py` | the 404 page is built, `noindex` and out of the sitemap; the home page stays indexable |
| `test_assets.py` | SRI on every same-origin stylesheet and script; nothing from an origin `THIRD_PARTY_ORIGINS` doesn't list |
| `test_build.py` | no warning, error or deprecation in the build log |
| `test_csp.py` | one CSP in `vps/nginx-security.conf`, no `'unsafe-inline'` in `script-src`, every inline script allowed by its sha256 (a failure prints it) and no stale hash, every external one by its origin |
| `test_images.py` | every `<img>` has `width`, `height` and `alt` |
| `test_pages.py` | `lang` from `hugo.toml`, a title, a 120-160 character description and an absolute canonical URL on every indexable page |
| `test_tokens.py` | colour annotations, WCAG ratios in both themes, hex only in the palette, `theme-color` from `--color-bg`, every stylesheet in the bundle, the `@layer` order first |
| `test_workflows.py` | actions pinned to a commit SHA with a version comment, `permissions: {}`, checkouts without persisted credentials, no tool cache in the release |

## Build and deploy

```text
push to __BRANCH__ or pull request -> .github/workflows/ci.yml: mise run check
git tag vX.Y.Z && git push origin vX.Y.Z
  -> .github/workflows/deploy.yml (Release): mise run check, public/version.txt,
     site.tar.gz on the release
  -> VPS timer every 15 minutes: vps/deploy-pull.sh rsyncs the latest release into the web root
  -> nginx, headers and the 404 page from vps/nginx-security.conf
```

Both workflows check out with `persist-credentials: false`. Actions are pinned by commit SHA;
Dependabot updates them and the Python lock weekly, with a 7-day cooldown. Everything on the VPS:
`docs/DEPLOYMENT.md`.

## Content (`content/`)

- `_index.md`, the home page; `about/index.md`, a leaf bundle that adds itself to the main menu
  (`menus: main` in its front matter).
- `archetypes/default.md` for `hugo new`. A page without a `description` takes the site's
  (`params.description` in `hugo.toml`), and a page with `robots: noindex` in its front matter gets
  the robots meta.

## Configuration (`hugo.toml`)

`baseURL`, `locale` and `defaultContentLanguage`, the title and the default description. Taxonomies
are off, and so is RSS: home and sections render HTML only. `enableRobotsTXT` renders
`layouts/robots.txt`, which points to the sitemap.

## Templates (`layouts/`)

| File | Renders |
| --- | --- |
| `baseof.html` | the document: `lang`, head, header, the `main` block, footer, scripts; an empty `head` block for per-page tags |
| `home.html`, `page.html`, `section.html` | the home page, regular pages, any section (a section with content and no section template makes Hugo panic) |
| `404.html` | the not-found page, `noindex`, out of the sitemap |
| `_partials/head.html` | charset, viewport, the color-scheme meta then the theme script, title, description, the stylesheet, `theme-color` for both schemes, Open Graph, canonical, robots |
| `_partials/theme-script.html` | the early theme script, constant, in Hugo minifier form so `hugo server` and the production build give the same bytes and one sha256 |
| `_partials/main-css.html` | the stylesheet bundle (`resources.Concat`, `minify`, `fingerprint`), returned to `head.html` |
| `_partials/scripts.html` | `main.js` as a module, with `integrity` |
| `_partials/header.html`, `footer.html` | the skip link, the site title, the main menu and the theme switch; the copyright line |
| `_partials/token-colors.html`, `token-value.html` | the light and dark hex values of a token of `tokens.css`, for `theme-color` |

Interface strings come from `i18n/<lang>.toml` (`i18n/en.toml`, `i18n/fr.toml`).

## Assets (`assets/`)

`css/` holds `tokens.css`, `base.css`, `layout.css`, one file per BEM block in `components/` and
`utilities.css`, concatenated in that order (components by file name) into `css/main.css`.
`tokens.css` opens with the `@layer` statement, so the layer order holds whatever the file order.
`js/main.js` is the theme switch.

## Themes

`color-scheme: light dark` on `:root` and `light-dark()` tokens follow the system. The early script
reads `localStorage` `theme` (`light` or `dark`) and sets the class on `<html>` and the content of
the color-scheme meta before the stylesheet loads, so a stored choice never flashes the other
scheme. `main.js` reveals the switch (`role="switch"`, `aria-checked`, a static label), applies a
click and stores it; it never writes on load, which would pin the system's scheme for good.

## SEO

Title `Page | Site` (the site name alone on the home page), a description of 120 to 160
characters, an absolute canonical URL, Open Graph type, title, description, URL, site name and
locale, a sitemap and `robots.txt`.

## Security headers

`vps/nginx-security.conf` sets `error_page 404 /404.html`, X-Frame-Options, X-Content-Type-Options,
Referrer-Policy, Permissions-Policy and a CSP limited to `'self'`. The theme script is allowed by its
sha256, never by `'unsafe-inline'`. A `location` that sets a header drops the enclosing ones, so
each cache location repeats what it needs. After an edit of the theme script, paste the hash
`test_csp.py` prints into every CSP line and remove the old one. The cache rules: a year, immutable,
for fingerprinted CSS and JS and fonts; a week for images; `no-cache` for `version.txt`; an hour for
HTML.

## Boundaries

- Everything is static. No server-side code, no database, no forms.
- Vanilla CSS and JS only: no framework, no npm, no preprocessor. Python is dev tooling and never
  reaches `public/`.
- No third-party origin: fonts are system stacks, nothing loads from elsewhere.
