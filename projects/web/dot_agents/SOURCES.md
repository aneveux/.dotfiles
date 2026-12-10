# Third-party skills

Skills in `skills/` that come from elsewhere, with their version and licence. Update a whole group
at once, from the same tag or commit, keep the licence file next to each skill, and re-apply the
local patches below. The `web-stack-updates` skill reads this table (keep the `commit` cells as
they are) to spot what changed upstream.

| Skills | Source | Version | Licence |
| --- | --- | --- | --- |
| `modern-web-guidance` | github.com/GoogleChrome/modern-web-guidance, `skills/modern-web-guidance/SKILL.md` | commit `583b65a` (skill version `2026_12_03-43a3eefc`); the CLI runs `@latest` | Apache-2.0 |
| `frontend-design` | github.com/anthropics/skills, `skills/frontend-design` | commit `41bbe19` | Apache-2.0 |
| `web-quality-audit`, `accessibility`, `best-practices`, `core-web-vitals`, `performance`, `seo` | github.com/addyosmani/web-quality-skills, `skills/` | commit `afa8da9` | MIT |
| `chrome-devtools`, `a11y-debugging`, `debug-optimize-lcp`, `chrome-devtools-troubleshooting` (upstream `troubleshooting`, renamed: "Local patches") | npm `chrome-devtools-mcp`, `skills/` | 1.16.0, the version the MCP server is pinned to | Apache-2.0 |

`hugo`, `new-site`, `static-hosting`, `web-stack-updates` and `antoine-design` are ours. The npm
package also ships `chrome-devtools-cli`, `cookie-debugging`, `inspect-in-devtools` and
`memory-leak-debugging`, not vendored: they cover tools these sites don't use.

## Third-party material in our skills

What our own skills ship from elsewhere. `web-stack-updates` reads the `release` and `checked` cells
(keep their backticks) to compare them with the latest GitHub release, prereleases left out.

| Material | In | Source | Version | Licence |
| --- | --- | --- | --- | --- |
| Geist, Geist Mono | `antoine-design/fonts/geist/`, WOFF2 subsets | github.com/vercel/geist-font, releases | release `v1.9.2` (binaries 1.900); `v1.10.0` checked on 2026-12-10, not taken: its fonts differ only in the `head` timestamp | OFL-1.1, `OFL.txt` next to the fonts |
| Departure Mono | `antoine-design/fonts/departure-mono/`, a WOFF2 subset | github.com/rektdeckard/departure-mono, releases | release `v1.500` | OFL-1.1, `LICENSE` next to the font |
| Catppuccin Latte and Mocha | `antoine-design/DESIGN.md` (`palette`), and from it `tokens.css`, the sprites and the icons | github.com/catppuccin/palette, releases | release `v1.8.0` | MIT; the hex values only, no file copied |

A font release is taken when its glyphs, metrics or features change, not for a rebuild: the subsets
carry a content hash in their names, so a new timestamp alone would rename every font file in every
site. The scripts' Python dependencies (PEP 723 headers in `antoine-design/scripts/`) are build
tools, never shipped; `web-stack-updates` compares them with PyPI.

## Local patches

Changes to vendored files, re-applied after every update and dropped once upstream fixes them.
Paths are in the chezmoi source (`dot_agents/skills/`).

| File | Change | Why |
| --- | --- | --- |
| `web-quality-audit/scripts/executable_analyze.sh` | The viewport check accepts an unquoted `name=viewport` | Hugo's minifier strips attribute quotes, so every page of a minified build was reported without a viewport |
| `chrome-devtools-troubleshooting/` | Upstream's `troubleshooting/`, renamed, and its `SKILL.md` `name:` set to `chrome-devtools-troubleshooting` | A generic skill ID would clash, and the Agent Skills spec wants the name to match the directory |

Every other vendored file is byte-identical to its source, apart from the added `LICENSE.txt`
(checked on 2026-12-10).

## Updating

`web-stack-updates` runs the checks and the whole procedure. Unpacked files keep upstream's names,
so before replacing a group in the source, give them the chezmoi names: a script becomes
`executable_<name>` (and the old copy goes, or both map to one target), a directory or file that
starts with a dot becomes `dot_<name>`, and the renames of "Local patches" apply. Then
`chezmoi status` must run clean (two source entries for one target make it fail), and
`scripts/render.sh` of `web-stack-updates` must give each script its executable bit. By hand:

```bash
# modern-web-guidance, at a commit
gh api 'repos/GoogleChrome/modern-web-guidance/contents/skills/modern-web-guidance/SKILL.md?ref=<commit>' --jq .content | base64 -d > skills/modern-web-guidance/SKILL.md

# frontend-design, at a commit
gh api 'repos/anthropics/skills/contents/skills/frontend-design/SKILL.md?ref=<commit>' --jq .content | base64 -d > skills/frontend-design/SKILL.md

# web-quality-skills, at a commit
gh api repos/addyosmani/web-quality-skills/tarball/<commit> > /tmp/opencode/wqs.tgz

# chrome-devtools-mcp skills, with the MCP pin in ~/projects/web/opencode.jsonc
curl -fsSL "$(curl -fsS https://registry.npmjs.org/chrome-devtools-mcp/<version> | jq -r .dist.tarball)" | tar -xz -C /tmp/opencode   # package/skills/

# antoine-design fonts: the files a release changed, then the URL and sha256 (the asset's GitHub
# digest) in antoine-design/scripts/fonts.py, and `mise -C <skill> run fonts`
gh api repos/vercel/geist-font/compare/<old>...<new> --jq '.files[].filename'

# antoine-design palette: the hex values at a tag, against the front matter's `palette`
curl -fsSL https://raw.githubusercontent.com/catppuccin/palette/<tag>/palette.json | jq '{latte: .latte.colors | map_values(.hex), mocha: .mocha.colors | map_values(.hex)}'
```

Run them from the chezmoi source, `~/.local/share/chezmoi/projects/web/dot_agents/`, never from the
live tree, which the next `chezmoi apply` overwrites. Antoine reviews `chezmoi diff` and applies.
