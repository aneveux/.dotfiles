---
name: web-stack-updates
description: Check the shared web layer (~/projects/web) for upstream updates and spot what changed (the vendored skills (modern-web-guidance, frontend-design, web-quality-skills, the chrome-devtools-mcp skills), the Chrome DevTools MCP pin, Hugo against the hugo skill and the sites' pins, the new-site starter's tool pins, the antoine-design upstreams (Geist and Departure Mono releases, the Catppuccin palette, its scripts' Python pins), the starter's action and mise pins, each site's contract version and tool pins), then review the changes and apply them through the chezmoi source. Also lists project learnings worth promoting to the shared LEARNINGS.md. Use when asked to check for updates, refresh, upgrade or audit the web stack, or on a schedule.
---

# Web stack updates

The layer lives in the chezmoi source `~/.local/share/chezmoi/projects/web/` (`dot_agents/`,
`dot_opencode/`). Read the live tree, `~/projects/web`, to see what is in use; change the source,
never the live files. Antoine reviews `chezmoi diff` and runs `chezmoi apply`.

To check a change before he applies it, `<base directory>/scripts/render.sh` renders the source
into a new directory under `/tmp/opencode/`, laid out like `~/projects/web` (chezmoi's names
applied, scripts executable), and prints it. chezmoi can't do it for an agent: the policies allow
only `diff`, `status`, `cat`, `managed` and `source-path`.

## 1. Report

```bash
<base directory>/scripts/check.sh              # upstreams, sites, learnings
<base directory>/scripts/check.sh --projects   # plus `mise outdated --bump --no-global` in every site
```

It prints one row per component (in use, latest, `current`, `behind` or `unknown`): the vendored
skills, the MCP, the `hugo` skill, the antoine-design upstreams from `SOURCES.md` ("Third-party
material", latest GitHub release, prereleases left out) and its scripts' PEP 723 pins against
PyPI, the `new-site` starter's tool pins against `mise latest`, its workflows' action pins against
each action's latest release and the mise they install against mise's. Then one row per site (Hugo pin, contract version; a
directory with a Hugo config or an agent file but no `AGENTS.md` shows as without a contract) and
one for the starter (its Hugo pin and the contract version of its `AGENTS.template.md`), the project
learnings newer than the last harvest, and the count of what is behind. It changes nothing.
`unknown` means a source didn't answer: rerun, or check `gh auth status`. `WEB_LAYER=<dir>` points
it at another tree: `WEB_LAYER=$(<base directory>/scripts/render.sh)` checks the source.

## 2. Read what changed

Look at every change before taking it: a vendored skill is instructions an agent follows.

| Component | What changed | Look for |
| --- | --- | --- |
| modern-web-guidance | `gh api repos/GoogleChrome/modern-web-guidance/contents/skills/modern-web-guidance/SKILL.md --jq .content \| base64 -d \| diff <local> -` | A new `--skill-version`, changed commands or permissions advice. The CLI runs `@latest` by choice: its guides change without a skill update |
| frontend-design | `gh api 'repos/anthropics/skills/commits?path=skills/frontend-design'`, then the file at the new commit | Advice that would now clash with the layer's `AGENTS.md` (fonts from a CDN, a framework) |
| web-quality-skills | `gh api 'repos/addyosmani/web-quality-skills/commits?path=skills/'` since the recorded commit, then the tarball at the new commit, `diff -r` against the six skills | New skills, renamed files, tools that need npm |
| chrome-devtools-mcp | `gh api 'repos/ChromeDevTools/chrome-devtools-mcp/releases?per_page=10' --jq '.[] \| "### \(.tag_name)\n\(.body)"'`; unpack the new tarball (`SOURCES.md`) and `diff -r package/skills` against the four skills | Removed or renamed CLI flags (grep the package for each flag `opencode.jsonc` passes), new tools, privacy defaults, new skills in `package/skills/` |
| Hugo | `gh api 'repos/gohugoio/hugo/releases?per_page=20' --jq '.[] \| "### \(.tag_name)\n\(.body)"'` since the skill's version | Deprecations, removals, changed defaults: what the `hugo` skill and the sites' templates rely on |
| Geist, Departure Mono | The release notes, `gh api repos/<repo>/compare/<old>...<new> --jq '.files[].filename'`, then the faces `fonts.py` reads, compared table by table with fontTools (`TTFont(...).reader[tag]`) | Changed glyphs, metrics or features (`glyf`, `gvar`, `hmtx`, `GSUB`, `GPOS`, `OS/2`). A release that only touches `packages/` (npm) or the `head` timestamp is not taken: record it as `checked` in `SOURCES.md` |
| Catppuccin palette | `palette.json` at the new tag (the `jq` line in `SOURCES.md`) against the front matter's `palette` in `antoine-design/DESIGN.md` | A changed hex value; new colours alone change nothing |
| Python pins of the antoine-design scripts | The package's changelog on PyPI or GitHub | Breaking changes in what the scripts call (PyYAML `safe_load`, fontTools `subset` and `instancer`, Pillow `ImageDraw` and the ICO writer) |
| Actions in the starter's workflows | The action's release notes between the two tags | Changed inputs or defaults the workflows rely on (mise-action's `version`, `cache`, `install_args`); a new SHA goes in with its version comment, as the sites' Dependabot does |
| Contract | The changelog at the end of `~/projects/web/CONTRACT.md` | What a site on an older version misses |

## 3. Apply

- A vendored group updates whole, from one tag or commit, as `SOURCES.md` says: replace the files
  in `dot_agents/skills/` under their chezmoi names (`executable_` for a script, `dot_` for a
  leading dot, the renames of "Local patches"), keep each `LICENSE.txt`, re-apply every patch of
  `SOURCES.md` "Local patches" (drop it if upstream fixed it), then update the version cell. Leave
  the `commit` cell format alone: `check.sh` parses it. `chezmoi status` must run clean after it.
- The chrome-devtools-mcp skills and the MCP pin move together. Policies deny edits to any
  `opencode.jsonc`, the source included: write the updated file to
  `~/.opencode/plan/web/opencode.jsonc` and tell Antoine to copy it to
  `~/.local/share/chezmoi/projects/web/opencode.jsonc` before applying.
- Hugo: the `hugo` skill names the version it was checked against and keeps its own upgrade
  reference. Update them from the release notes, checking each new claim against the binary or the
  docs, never from memory. The starter's pin (`new-site/template/mise.toml`) moves with the skill:
  scaffold a site from the `new-site` skill of a fresh `render.sh` and run `mise run check` in it. A site's pin is
  that site's change: bump it in its `mise.toml` (`mise upgrade --bump hugo`), run
  `mise run check`, fix the deprecations, and diff the production build of both pins
  (`mise exec hugo@<old> -- hugo build --minify --environment production --destination
  /tmp/opencode/old`, the same with the new pin into `new`, then `diff -rq`): identical output
  needs no visual check. Record it in the site's `docs/LEARNINGS.md` when something broke.
- Tools pinned in a site (`--projects`): the same, one site at a time, `mise run check` after
  each bump.
- The starter's tool pins: bump them in `new-site/template/mise.toml` and the same tools in
  `antoine-design/mise.toml` together (`check.sh` reports a mismatch), then scaffold a site from a
  fresh `render.sh` and run `mise run check` in it. The starter's action pins: the SHA and its
  version comment in the template's workflows, then the same scaffold check. The mise the workflows
  install moves the same way: its `version` and `sha256` (of the bare `mise-v<version>-linux-x64`
  binary, from the release's `SHASUMS256.txt`: the action checks the binary, not an archive) in both
  workflows, with the starter's `mise.lock` written again by the scaffold.
- antoine-design: a font release goes into `scripts/fonts.py` (the URL, and the sha256 GitHub gives
  as the asset's digest) and the version text of its docstring and fonts.css header, then `mise -C
  <skill> run fonts`; a palette release into the front matter's `palette` and its comment, then
  `mise -C <skill> run tokens` (it fails if a role's colour left the palette or a pair lost its
  contrast); a Python pin into the script's PEP 723 header. Then `tokens:check`, `favicon:check`,
  `previews:check` and `lint`, bump `designVersion` (the skill's `SKILL.md` says where else), update
  the row of `SOURCES.md`, and sync each personal site, one at a time, with `mise run check`.
- A site behind the contract, or without one: the `new-site` skill's adopt flow
  (`contract-check.sh`) lists what it misses; each gap is a change in that site.
- After any change to a skill or an agent: rerun `check.sh` against a fresh rendering
  (`WEB_LAYER=$(<base directory>/scripts/render.sh)`), and say what waits for `chezmoi apply`.

## 4. Harvest learnings

`check.sh` counts, per site, the `docs/LEARNINGS.md` entries dated after the `Harvested up to:`
line of `~/projects/web/LEARNINGS.md`. Read each one: an entry that holds for any site (a CSS
trap, a browser verification quirk, a CI or agent tooling lesson) is rewritten without the
project's file names and added under the right heading, `- YYYY-MM-DD (site) | ...`. Hugo traps go
to the `hugo` skill, server traps to `static-hosting`. Then move `Harvested up to:` to the newest
date reviewed. The project keeps its own entry.

## 5. Report back

A table: component, from, to, what changed in one line, applied or proposed. Then what waits for
Antoine (`chezmoi apply`, a draft in `~/.opencode/plan/web/`, a site's bump), and what you didn't
check.

To run this on a schedule, an automation job that loads this skill monthly and reports is enough:
`check.sh` needs no state.
