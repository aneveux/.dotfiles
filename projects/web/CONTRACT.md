# Web project contract

Version 2. Every site under `~/projects/web` meets this contract, and the shared agents, skills and
commands rely on nothing else: what is specific to one site lives in that site, in the places named
below. The `new-site` skill creates a site that meets it and checks an existing one against it
(`contract-check.sh`). A change to this file bumps the version and adds a line to the changelog, so
a site on an older version shows what it misses.

## 1. AGENTS.md

The project's `AGENTS.md` holds what an agent needs and can't read from the code. It has these
sections, in this order: the identity paragraph, `## Read first`, `## Commands`, `## Contract`,
`## Review checks`, then the project's own (language, stack, conventions, working rules), and
`## Verification` and `## Git` last.

`## Contract` starts with the line `Contract version: <n>` and fills every slot below in a two-column
table (`| Slot | Value |`), `none` when a slot doesn't apply. Paths go in backticks.

| Slot | What the shared agents do with it |
| --- | --- |
| Site | Name, production URL, GitHub repo, default branch |
| Language | The pages' `lang`, the language of the copy, the editorial skill for it if there is one |
| Design system | `antoine-design` for Antoine's personal sites (the skill, installed by its sync, which owns the files it copies), or `own` (the site's, in `docs/DESIGN-SYSTEM.md`) |
| Tokens | The one stylesheet with raw colour values; it carries the contrast annotations. `light only` or `dark only` after the path for a single-theme site |
| CSS | `@layer` order, breakpoints, class naming |
| Security headers | The file with the CSP and the other headers, and how an inline script is allowed |
| Third-party origins | Every origin a page may load from: what loads, and whether it carries SRI |
| Variants | Templates or output formats that render the same content and take the same fix |
| Audit pages | What `/audit` covers beyond the sitemap: a standalone page, an unlisted one, the 404 |
| Release | How a change reaches production, and how to check that it is live |

`## Review checks` lists the project's own checks, one bullet each, written so that a reviewer can
quote it: a page mapping, a guard on front matter, an editorial rule. `web-reviewer` applies them
after its own list, and `web-implementer` reads them before writing.

## 2. Tasks

`mise.toml` pins every tool (Hugo included) and defines these tasks. CI, the release workflow,
bureau and the agents call them by name:

| Task | Does |
| --- | --- |
| `dev` | `hugo server` with drafts on `127.0.0.1:1313`. Arguments after `--` go to `hugo server` after the task's own, so they override them (`/audit` serves a production build this way) |
| `build` | The production build into `public/`, failing on any warning (`--panicOnWarning`) |
| `test` | The site checks, each on its own build in a temporary directory, never `public/` |
| `lint` | Every linter: Python (ruff), CSS and JS (Biome), shell (shellcheck), workflows (actionlint, zizmor) |
| `check` | Everything CI runs: `lint`, `test`, the production build and its links. The definition of done |
| `shots -- <paths>` | Full-page screenshots at 1280x900 and 375x812, light and dark, reduced motion, into `/tmp/opencode/<slug>-shots/`, one path printed per shot. `--base-url` targets a running server |

Python (`pyproject.toml`, `uv.lock`) is dev tooling for the checks and scripts: nothing of it ships.

## 3. Docs

`docs/` holds `VISION.md` (purpose, principles, non-goals), `DECISIONS.md` (numbered ADRs),
`ARCHITECTURE.md` (structure, output formats, checks, build and deploy), `DESIGN-SYSTEM.md`
(tokens, type, motion, components), `LEARNINGS.md` (dated entries under headings) and
`DEPLOYMENT.md` (hosting, DNS, deploy, operations). `README.md` is for people. A learning that holds
for any site goes to `~/projects/web/LEARNINGS.md` as well.

## 4. Site checks

`tests/` (pytest, BeautifulSoup) checks the built output. Each file below exists and keeps its name,
so `contract-check.sh` and the agents can find it:

| File | Checks |
| --- | --- |
| `test_build.py` | No `WARN`, `ERROR` or deprecation in the build log |
| `test_assets.py` | SRI on every same-origin stylesheet and script; nothing loads from an origin the Third-party origins slot doesn't list, in the markup (`src`, `srcset`, `poster`, `data`, loading and hint `<link>`s) or in the built CSS (`url()`, `@import`) |
| `test_csp.py` | One CSP in the security headers file; `'self'` and no `'unsafe-inline'` in `script-src`; every inline script allowed by its sha256, every external one by its origin; the origins of the Third-party origins slot allowed by the directive that loads them; no `style` attribute or `<style>` element unless `style-src` allows it. A failure prints the hash to add |
| `test_pages.py` | `lang`, a `<title>`, a 120-160 character description and an absolute canonical URL on every indexable page (redirect stubs aside) |
| `test_404.py` | The 404 page is built and `noindex`, with no canonical; the sitemap exists and lists no `noindex` page |
| `test_images.py` | Every `<img>` has `width`, `height` and `alt` |
| `test_tokens.py` | Every colour token is annotated; the WCAG ratios written next to it hold in both themes (in the one theme of a single-theme site); hex values only in the tokens file |
| `test_workflows.py` | Actions pinned to a commit SHA, checkouts without persisted credentials, no tool cache in the release workflow, a release only from a tag on the default branch |

A project adds its own checks next to them, only for what broke before or can break silently.

## 5. Delivery

- GitHub Actions: CI runs `mise run check` on pushes to the default branch and on pull requests. A
  `vX.Y.Z` tag on a commit of the default branch runs the release workflow, which refuses any other
  tag, runs the same check, writes `public/version.txt` (`<tag> <commit>`) and publishes the GitHub
  release with `site.tar.gz`, marked latest. A published release is never uploaded to again.
- Every action is pinned to a commit SHA with its version in a comment; Dependabot tracks actions
  and uv with a 7-day cooldown; workflows declare `permissions: {}` and grant per job.
- The server pulls the latest release, checks that its `version.txt` names that tag and the tag's
  commit, and swaps it in whole; nothing pushes to it, and GitHub holds no deploy secret
  (`static-hosting` skill).

## 6. Front end

- Hugo's current template layout (`layouts/_partials/`, `home.html`, `page.html`), vanilla CSS and
  JS through Hugo Pipes (`minify | fingerprint`, `integrity` on every tag). No framework, no npm, no
  preprocessor.
- Tokens as custom properties, each colour a `light-dark()` pair, `color-scheme: light dark` on
  `:root`. A theme switch, when there is one, applies the stored choice before first paint from an
  inline script allowed by its hash. A single-theme site (the Tokens slot says `light only` or `dark
  only`) sets that one scheme, gives both values of each pair the same colour, and has no switch.
- Fonts self-hosted, or system stacks: never from a third-party origin.

## Changelog

- v2 (2026-12-11): the Design system slot; single-theme sites in the Tokens slot; `dev` forwards its
  arguments; releases only from a tag on the default branch, marked latest and never re-uploaded,
  checked by the server against `version.txt`; `test_assets.py` covers `srcset`, `poster`, `data`,
  link hints and CSS; `test_csp.py` checks `'self'` in `script-src`, the third-party origins per
  directive and inline styles; redirect stubs aside in `test_pages.py`; `test_404.py` checks the
  sitemap itself and the 404's canonical; `test_workflows.py` checks the release's tag guard; fonts
  never from a third-party origin. A v1 site misses all of these.
- v1 (2026-12-10): first version.
