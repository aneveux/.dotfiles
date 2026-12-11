# __SITE_NAME__ (__DOMAIN__)

Website of __SITE_NAME__, described in `hugo.toml` as "__DESCRIPTION__". Static Hugo site served
by nginx from a VPS that pulls each release. GitHub repo: `__REPO__`; domain: `__DOMAIN__`. Started
from the `new-site` starter (ADR-001): rewrite this paragraph once the site has a purpose of its own.

## Read first

| File | When |
| --- | --- |
| `docs/VISION.md` | Before proposing features: purpose, principles, non-goals |
| `docs/DECISIONS.md` | Before changing anything an ADR covers |
| `docs/ARCHITECTURE.md` | Before touching structure, output formats, checks, deploy |
| `docs/DESIGN-SYSTEM.md` | Before any visual work: themes, tokens, type, motion, components |
| `docs/LEARNINGS.md` | Before working on an area that has entries |
| `docs/DEPLOYMENT.md` | Anything on the VPS, DNS or nginx |

## Commands

```bash
mise run dev       # hugo server with drafts on 127.0.0.1:1313; flags after -- override its own
mise run build     # production build, fails on any warning
mise run test      # site checks (tests/, pytest) on their own build
mise run lint      # ruff, Biome, shellcheck, actionlint, zizmor
mise run check     # everything CI runs: run it before calling a change done
mise run shots -- / /about/   # 1280 and 375 px, light and dark, into /tmp/opencode/__SLUG__-shots
```

## Contract

Contract version: 2

| Slot | Value |
| --- | --- |
| Site | __SITE_NAME__, `https://__DOMAIN__/`, GitHub `__REPO__`, default branch `__BRANCH__` |
| Language | `lang="__LANG__"`, copy in `__LANG__`, no editorial skill |
| Design system | own |
| Tokens | `assets/css/tokens.css` |
| CSS | `@layer tokens, base, layout, components, utilities`; breakpoints 640, 768 and 1024 px, mobile first; BEM (`.block__element--modifier`) |
| Security headers | `vps/nginx-security.conf`; an inline script is allowed by its sha256 in `script-src`, the hash `tests/test_csp.py` prints |
| Third-party origins | none |
| Variants | none |
| Audit pages | a missing URL, for the 404 page (`layouts/404.html`) |
| Release | push a `vX.Y.Z` tag on a commit of `__BRANCH__`: `.github/workflows/deploy.yml` publishes the release with `site.tar.gz`, marked latest, and the VPS timer deploys it within 15 minutes; check `https://__DOMAIN__/version.txt` |

A single-theme site writes `light only` or `dark only` after the Tokens path; `tests/test_tokens.py`
reads it (`docs/DESIGN-SYSTEM.md`, Themes).

## Review checks

None yet: add one bullet per project rule a reviewer should quote.

## Language

- Pages and copy in `__LANG__` (`hugo.toml`). Interface strings live in `i18n/__LANG__.toml`, never
  in templates.
- Code, variables, template logic, config keys, commit messages and technical docs in English.

## Stack and conventions

- Hugo pinned in `mise.toml`, current template layout (`layouts/_partials/`, `home.html`,
  `page.html`, `section.html`). Vanilla CSS and JS through Hugo Pipes (`minify | fingerprint`, SRI
  on every tag). No framework, no npm, no preprocessor, no third-party origin.
- Python (`tests/`, `scripts/`) is dev tooling: nothing of it reaches `public/`.
- Content front matter in YAML. Use `.Title`, `.Date`, `.Description`, `hugo.Data`, never
  `.Params.title` or `site.Data`.
- Every value is a custom property token; hex values only in `assets/css/tokens.css`, every colour
  token a `light-dark()` pair with its contrast annotation (`docs/DESIGN-SYSTEM.md`).
- Motion follows the layer's rules (`~/projects/web/AGENTS.md`, Accessibility).
- With the starter's own design system, the theme switch sets `.light` or `.dark` on `<html>` and
  the early script in `layouts/_partials/theme-script.html` applies a stored choice before first
  paint. A site whose Design system slot is `antoine-design` follows that skill instead.
- Markdown renders without inline styles: highlighted code carries classes
  (`components/highlight.css`), a table's alignment too (`layouts/_markup/render-table.html`).
- An unlisted page sets `build: {list: never}`, `sitemap: {disable: true}` and
  `params: {robots: noindex}` in its front matter (`docs/ARCHITECTURE.md`, Content).

## Working rules

- A change that adds a script or an origin updates the CSP in `vps/nginx-security.conf` in the same
  commit, and the Third-party origins slot with `THIRD_PARTY_ORIGINS` in `tests/conftest.py`.
- Add a check in `tests/` only for what broke before or can break silently, never for what a
  screenshot shows.
- When something costs time to figure out, add it to `docs/LEARNINGS.md`. Record significant
  choices as ADRs in `docs/DECISIONS.md`, and keep `docs/ARCHITECTURE.md` in step with the code.

## Verification

- `mise run check` passes: lint, site checks, a production build with no warning and no
  deprecation, links.
- Visual check before calling UI done: `mise run shots` or the Chrome DevTools MCP, at 1280 and
  375 px, light and dark, keyboard and reduced motion.
- The minifier strips attribute quotes in `public/`: grep for `class=card`, not `class="card"`.

## Git

- Branch `__BRANCH__`, remote `origin` (`__REPO__`). Commits: gitmoji glyph, imperative subject
  under 72 characters (✨ feature, 🐛 fix, ♻️ refactor, 🧹 chore, 📝 docs, 👷 CI, 🔖 release,
  ✅ tests, ⬆️ dependencies).
- Releases: push a `vX.Y.Z` tag on a commit of `__BRANCH__`; `deploy.yml` builds and publishes the
  release with `site.tar.gz`, the VPS deploys it within 15 minutes. Don't create releases by hand: a
  published release is never uploaded to again, a fix is a new tag.
