# Third-party skills

Skills in `skills/` that come from elsewhere, with their version and licence. Update a whole group
at once, from the same tag or commit, and keep the licence file next to each skill.

| Skills | Source | Version | Licence |
| --- | --- | --- | --- |
| `modern-web-guidance` | github.com/GoogleChrome/modern-web-guidance, `skills/modern-web-guidance/SKILL.md` | commit `9eb7c28` (skill version `2026_11_26-0b45137d`) | Apache-2.0 |
| `frontend-design` | github.com/anthropics/skills, `skills/frontend-design` | identical to `main` on 2026-12-04 | Apache-2.0 |
| `web-quality-audit`, `accessibility`, `best-practices`, `core-web-vitals`, `performance`, `seo` | github.com/addyosmani/web-quality-skills, `skills/` | commit `afa8da9` | MIT |
| `chrome-devtools`, `a11y-debugging`, `debug-optimize-lcp`, `chrome-devtools-troubleshooting` (upstream `troubleshooting`, renamed to avoid a generic ID) | npm `chrome-devtools-mcp`, `skills/` | 1.15.0, the version the MCP server is pinned to | Apache-2.0 |

`hugo` is ours.

Updating:

```bash
# modern-web-guidance
gh api repos/GoogleChrome/modern-web-guidance/contents/skills/modern-web-guidance/SKILL.md --jq .content | base64 -d > skills/modern-web-guidance/SKILL.md

# web-quality-skills, at a commit
gh api repos/addyosmani/web-quality-skills/tarball/<commit> > /tmp/opencode/wqs.tgz

# chrome-devtools-mcp skills, with the MCP pin in ~/projects/web/opencode.jsonc
npm pack chrome-devtools-mcp@<version>   # skills/ inside the tarball
```
