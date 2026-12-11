---
name: new-site
description: Create a new website under ~/projects/web that meets the web project contract (Hugo, vanilla CSS and JS, site checks, CI, pull-based deploy), or adopt an existing site that moves in from elsewhere by checking it against the contract and closing the gaps. Also how the contract itself evolves. Use when starting a site, moving one into ~/projects/web, or when a site is behind the contract.
---

# New site

Every site under `~/projects/web` meets `~/projects/web/CONTRACT.md`. This skill creates one from
the starter in `template/`, or brings an existing one up to the contract. Read `CONTRACT.md` first:
the starter and `scripts/contract-check.sh` implement it, nothing more.

## Create

1. Settle the inputs, from the brief or by asking Antoine in one question: site name, domain,
   GitHub repo (`owner/name`), language (`fr`, `en`), a 120-160 character description in that
   language, whether it is one of his personal sites, the `og:locale` for a language other than
   `fr` (default `fr_FR`) or `en` (default `en_US`), slug (default: the whole domain, dots as
   hyphens, so `blog.a.org` and `blog.b.org` never share the VPS units), default branch (default
   `main`).
2. Scaffold into `~/projects/web/<slug>`:

   ```bash
   <base directory>/scripts/scaffold.sh ~/projects/web/<slug> --name "<name>" --domain <domain> \
     --repo <owner/name> --lang <lang> --description "<description>" [--og-locale <ll_CC>] \
     [--slug <slug>] [--branch <branch>]
   ```

   It copies the starter, puts in the page copy of the site's language, fills the placeholders,
   renames the deploy units, runs `git init`, `mise trust`, `mise lock` and `uv lock`, and prints
   the next steps.
3. In the new directory: `mise install`, `uv sync`, `mise run check` (it passes on a fresh
   scaffold), `mise run shots -- /` and look at the four images. Then `mise outdated --bump
   --no-global`: the starter's pins are those of the day it was last checked (exact pins never show
   as behind without `--bump`), and a new site takes the latest: `mise upgrade --bump <tool>`, `mise
   lock --platform linux-x64`, `biome migrate` after a Biome bump, and the mise `version` and
   `sha256` of both workflows when mise itself moves.
4. A personal site of Antoine's: set the Design system slot to `antoine-design`, then run that
   skill's sync on the site as its `SKILL.md` describes, with the changes it asks for in the same
   commit (the pre-paint script's hash in the CSP, the partials in `head.html`). Any other site keeps
   `own`, and its design lives in `docs/DESIGN-SYSTEM.md`.
5. Make it the site's own, with Antoine: `docs/VISION.md` first, then the palette and type
   (`frontend-design`, inside any brand guidelines; ratios recomputed by `tests/test_tokens.py`),
   then the content. Record each significant choice as an ADR in `docs/DECISIONS.md`.
6. Ask before anything outside the directory: creating the GitHub repo
   (`gh repo create <repo> --private --source . --push`), its labels and milestones, turning on
   immutable releases in its settings, the server (`static-hosting` skill: Antoine runs the root
   commands), bureau (`/bureau:setup` with `implementer -> web-implementer` and `web-reviewer` as a
   reviewer; then point `bureau:build` and `bureau:lint` at `mise run build` and `mise run lint` in
   `mise.local.toml`, gitignored, and keep its decision log at `docs/DECISION-LOG.md`, gitignored).
7. `scripts/contract-check.sh ~/projects/web/<slug>` ends with "meets contract v2".

## What the starter holds

| Part | Files |
| --- | --- |
| Agents | `AGENTS.template.md`, renamed `AGENTS.md` by the scaffold: every section and slot of the contract, filled for the starter (Design system `own`) |
| Tasks and tools | `mise.toml` (Hugo, Python, uv, ruff, Biome, lychee, shellcheck, actionlint, zizmor), `mise.lock` written by the scaffold, `pyproject.toml` (groups `checks` and `shots`), `biome.json`, `.editorconfig`, `.gitignore`, `.gitattributes` |
| Site | `hugo.toml`, `layouts/` (current template layout, a skip link, a theme switch, a 404, a class-based table hook, the Open Graph image), `i18n/en.toml` and `fr.toml`, `content/`, `archetypes/` |
| Front end | `assets/css/` (`tokens.css` with annotated `light-dark()` tokens and the layer order, base, layout, components, highlighted code, utilities), `assets/js/main.js` (the theme switch), `assets/images/og-base.png` |
| Checks | `tests/conftest.py`, the eight baseline checks and `test_tooling.py`, the fixture pages of `tests/fixtures/content/`; `scripts/shots.py` |
| Delivery | `.github/workflows/ci.yml` and `deploy.yml` (the tag guard, one-step publish marked latest), `dependabot.yml`, `release.yml` |
| Server | `vps/nginx-security.conf` (headers, CSP with the theme script's hash, cache rules, 404), `vps/deploy-pull.sh` (checks the archive and its `version.txt`, swaps a symlink), the sandboxed systemd service and its timer |
| Docs | `README.md`, `docs/` with the six documents of the contract |

Placeholders, filled by `scaffold.sh` only: `__SITE_NAME__`, `__DOMAIN__`, `__REPO__`, `__SLUG__`,
`__LANG__`, `__OG_LOCALE__`, `__DESCRIPTION__`, `__BRANCH__`, `__DATE__`. The page copy comes in the
site's language for `en` (the template's) and `fr` (`starter-copy/fr/`, laid out as `content/`):
starter text to replace. Another language gets the English copy under its own `lang`, and the
scaffold says to translate it; add a `starter-copy/<lang>/` to fix that for good. Interface strings
come from `i18n/`, and a language other than `fr` or `en` gets a copy of `en.toml` to translate.
`scripts/shots.py` serves the build with Python's server, which has no 404 page: shoot
`/404.html`, not a missing URL.

## Adopt an existing site

For a site that moves in from elsewhere (it keeps its history: move the checkout, don't copy it).

1. `scripts/contract-check.sh <dir>` lists what it misses.
2. Read its docs and its `CLAUDE.md` or `AGENTS.md` before changing anything: the knowledge in them
   moves into the contract's places. Its `AGENTS.md` takes the contract's sections and slots; what
   the old file said that the shared layer now says is dropped, the rest stays. Root-level docs
   move to `docs/`. If a `CLAUDE.md` remains for other tools, it points to `AGENTS.md` instead of
   repeating it.
3. Close each gap from the starter: copy the matching file from `template/`, then adapt it, never
   overwrite the site's own. The checks read the slots and `tests/conftest.py`'s constants
   (`SITE_ORIGIN`, `THIRD_PARTY_ORIGINS`, `THIRD_PARTY_DIRECTIVES`), so most port as they are; a
   check that fails on the real site is a finding to fix or a decision to record, not a check to
   loosen. `contract-check.sh` finds the checks of contract v2 by the starter's test names: keep
   them.
4. A legacy template layout or old Hugo pin: the `hugo` skill's upgrade reference, on its own
   change, with `mise run check` before and after.
5. Each gap is a change in that site, committed the way the site commits, with `mise run check`
   passing. Rerun `contract-check.sh` until it ends with "meets contract".

## Changing the contract

The contract changes when every site should do something differently. In one change of the layer's
chezmoi source: edit `CONTRACT.md`, bump its version and add a changelog line, update `template/`
and `scripts/contract-check.sh` to match, then try the starter for real. The applied tree doesn't
exist yet, so render the source: `~/projects/web/.agents/skills/web-stack-updates/scripts/render.sh`
prints a new directory laid out like `~/projects/web`; scaffold a site with that directory's
`.agents/skills/new-site/scripts/scaffold.sh`, run `mise run check` in it and that directory's
`contract-check.sh` on it (it reads the rendered `CONTRACT.md`). Render again after every round of
changes: it always makes a new directory. Work on the template's files from outside its directory:
mise refuses the untrusted `template/mise.toml` for any command run inside it. Then
`web-stack-updates` lists the sites behind, and each catches up in its own change.
