# __DOMAIN__: Decisions

Architecture Decision Records. Each entry captures a significant choice, its context and its
consequences.

Format for new entries:

```markdown
## ADR-NNN: Title

**Date:** YYYY-MM-DD
**Status:** proposed | accepted | deprecated | superseded by ADR-XXX

**Context:** What situation or problem prompted this decision?

**Decision:** What did we decide?

**Consequences:** Trade-offs. What becomes easier or harder?
```

---

## ADR-001: Start from the new-site starter

**Date:** __DATE__
**Status:** accepted

**Context:** Every site under `~/projects/web` meets the web project contract
(`~/projects/web/CONTRACT.md`, version 2), so the shared agents and skills work on it without
project-specific setup. The starter is the plumbing of the first sites, generalised.

**Decision:** Start from it as it is:

- Hugo's current template layout, vanilla CSS and JS through Hugo Pipes (`minify | fingerprint`,
  `integrity` on every tag), system font stacks, no framework, no npm, no third-party origin.
- Design tokens in `assets/css/tokens.css`: a paper and ink palette with one accent, each colour a
  `light-dark()` pair annotated with its WCAG ratios, a 4 px spacing scale, a 44 px target size for
  the header's controls.
- Light and dark themes that follow the system; a theme switch, shown once `main.js` runs, stores
  a choice on click only, and an inline script allowed by its sha256 applies it before first paint.
- mise for every tool and task, pytest and BeautifulSoup for the site checks on the built output.
- GitHub Actions for CI and for releases on `vX.Y.Z` tags of the default branch, every action
  pinned to a commit, with a VPS that pulls the release archive, checks it against the tag and
  swaps it in whole: no deploy secret on GitHub.

**Consequences:** `mise run check` holds the contract from the first commit. Anything the starter
chose for a generic site (the palette, system fonts, no feed, no analytics) is a default to revisit
with an ADR of its own, not a constraint.
