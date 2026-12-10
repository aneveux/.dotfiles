---
description: Quality audit of the current site (a local production build or a URL), on security, accessibility, performance, SEO and the project rules
agent: web-reviewer
subagent: true
---

Audit the site of this project. Scope: $ARGUMENTS

Read the project's `AGENTS.md` first: its `## Contract` slots (Site, Design system, Audit pages,
Security headers, Third-party origins, Tokens) and its `## Review checks`.

An empty scope means the local build: every page listed in the sitemap of a fresh `mise run build`,
plus the pages of the Audit pages slot and a missing URL (the 404). A scope can be paths
(`/ /about/`) or a full URL for the live site.

1. Load the `web-quality-audit` skill and follow its workflow; load `accessibility`,
   `performance`, `seo` and `best-practices` as it routes you. Where they contradict
   `~/projects/web/AGENTS.md` or the project's (a third-party font, an npm tool), those win. Its
   `scripts/analyze.sh` runs on the `public/` of the fresh build.
2. For the local build, serve what ships, not the dev build: run `mise run dev -- --buildDrafts=false
   --environment production --minify --disableLiveReload --port 1314 --destination
   /tmp/opencode/audit-dev > /tmp/opencode/audit-dev.log 2>&1` with the shell tool in the background
   and a timeout long enough for the audit (it stops on its own). Audit the address of the "Web
   Server is available at" line of the log. An explicit port is never swapped for another: when the
   log says the address is already in use, run it again on the next port. With the
   Chrome DevTools MCP, for each page: `lighthouse_audit` (accessibility, SEO, best practices), a
   performance trace on the home page and the heaviest page, screenshots at 1280x900 and 375x812 in
   light and dark (look at them), the accessibility tree, a keyboard pass,
   `prefersReducedMotion: reduce`, the console.
3. Check the project's rules against the rendered pages and the sources: the CSP and SRI against
   the Security headers and Third-party origins slots, token contrast in both themes,
   reduced-motion guards, every bullet of `## Review checks`.
4. Keep measured findings apart from hypotheses read in the code.

Report:

- the evidence table (signal, page and conditions, result, source);
- findings by severity (blocker, major, minor), each with the page or file:line, the evidence and
  the fix;
- what you checked and found fine;
- the GitHub issues to file, one per finding worth fixing: title, labels (the project's own set
  when its docs list one, otherwise `bug`, `a11y`, `design`, `seo`, `infra`), milestone if it uses
  them. Don't file them yourself: the session that ran this command files them once Antoine agrees.
