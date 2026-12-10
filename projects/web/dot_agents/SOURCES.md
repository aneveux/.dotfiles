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
| `chrome-devtools`, `a11y-debugging`, `debug-optimize-lcp`, `chrome-devtools-troubleshooting` (upstream `troubleshooting`, renamed to avoid a generic ID) | npm `chrome-devtools-mcp`, `skills/` | 1.15.0, the version the MCP server is pinned to | Apache-2.0 |

`hugo`, `new-site`, `static-hosting` and `web-stack-updates` are ours. The npm package also ships
`chrome-devtools-cli`, `cookie-debugging`, `inspect-in-devtools` and `memory-leak-debugging`, not
vendored: they cover tools these sites don't use.

## Local patches

Changes to vendored files, re-applied after every update and dropped once upstream fixes them.

| File | Change | Why |
| --- | --- | --- |
| `web-quality-audit/scripts/analyze.sh` | The viewport check accepts an unquoted `name=viewport` | Hugo's minifier strips attribute quotes, so every page of a minified build was reported without a viewport |

Every other vendored file is byte-identical to its source, apart from the added `LICENSE.txt`
(checked on 2026-12-10).

## Updating

`web-stack-updates` runs the checks and the whole procedure. By hand:

```bash
# modern-web-guidance, at a commit
gh api 'repos/GoogleChrome/modern-web-guidance/contents/skills/modern-web-guidance/SKILL.md?ref=<commit>' --jq .content | base64 -d > skills/modern-web-guidance/SKILL.md

# frontend-design, at a commit
gh api 'repos/anthropics/skills/contents/skills/frontend-design/SKILL.md?ref=<commit>' --jq .content | base64 -d > skills/frontend-design/SKILL.md

# web-quality-skills, at a commit
gh api repos/addyosmani/web-quality-skills/tarball/<commit> > /tmp/opencode/wqs.tgz

# chrome-devtools-mcp skills, with the MCP pin in ~/projects/web/opencode.jsonc
curl -fsSL "$(curl -fsS https://registry.npmjs.org/chrome-devtools-mcp/<version> | jq -r .dist.tarball)" | tar -xz -C /tmp/opencode   # package/skills/
```

Run them from the chezmoi source, `~/.local/share/chezmoi/projects/web/dot_agents/`, never from the
live tree, which the next `chezmoi apply` overwrites. Antoine reviews `chezmoi diff` and applies.
