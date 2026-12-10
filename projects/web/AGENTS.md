# Web projects

Shared layer for every site under `~/projects/web`: these conventions, the contract every site
meets (`CONTRACT.md`), learnings that hold for any site (`LEARNINGS.md`), skills (`.agents/`),
agents and commands (`.opencode/`), and the Chrome DevTools MCP (`opencode.jsonc`). It names no
site: what one site needs lives in that site, in its `AGENTS.md`. The layer is versioned with
chezmoi: change it in the source, `~/.local/share/chezmoi/projects/web/`, never the live files. To
check a change before Antoine applies it, `.agents/skills/web-stack-updates/scripts/render.sh`
renders the source into a new directory laid out like this one.

## Precedence

The project's `AGENTS.md` wins over this file, and this file wins over every skill. The
third-party skills give generic advice that can contradict both (a Google Fonts preconnect, an
`npm install`, a CDN): follow the project and this file.

## Contract

Every site meets `CONTRACT.md` (version 2), and nothing shared assumes more:

- its `AGENTS.md` fills the `## Contract` slots (Site, Language, Design system, Tokens, CSS,
  Security headers, Third-party origins, Variants, Audit pages, Release) and lists its
  `## Review checks`;
- `mise run dev`, `build`, `test`, `lint`, `check` and `shots` exist and mean the same everywhere;
  `check` is the definition of done;
- `docs/` holds VISION, DECISIONS, ARCHITECTURE, DESIGN-SYSTEM, LEARNINGS and DEPLOYMENT;
- `tests/` holds the baseline site checks.

Read a path, an origin or a breakpoint from the slots, never from memory. A new site, or one that
moves in from elsewhere, goes through the `new-site` skill.

## Skills

- `modern-web-guidance`: run it before writing HTML, CSS or client-side JS.
- `frontend-design`: aesthetic direction, typography and layout for new or reshaped UI on a site
  whose Design system slot is `own`. The site's brand guidelines or an explicit brief always win
  over its defaults.
- `antoine-design`: the design system of Antoine's personal sites, those whose Design system slot
  is `antoine-design`. Read it before UI work on one; the files its sync copies into a site are
  changed in the skill, never in the site.
- `hugo`: any change in a Hugo project.
- `new-site`: create a site that meets the contract, or check and adopt an existing one.
- `static-hosting`: the server side: the nginx include (headers, CSP, cache), pull-based deploys,
  DNS, analytics, checks after a deploy.
- `web-stack-updates`: what changed upstream in this layer (vendored skills, the MCP, Hugo, the
  starter's tools, antoine-design's fonts and palette) and in the sites (pins, contract version),
  and the learnings to promote.
- `web-quality-audit` (with `accessibility`, `performance`, `core-web-vitals`, `seo`,
  `best-practices`): measurement-first audits, Lighthouse through the Chrome DevTools MCP.
- `chrome-devtools`, `a11y-debugging`, `debug-optimize-lcp`, `chrome-devtools-troubleshooting`:
  driving the Chrome DevTools MCP.

Third-party skills are listed with their version, licence and local patches in
`.agents/SOURCES.md`.

## Agents, commands and MCP

- `web-implementer` and `web-reviewer` (`.opencode/agents/`): the web specialists bureau uses as
  implementer and reviewer, also usable as subagents.
- `/audit [paths or URL]`: a quality audit by `web-reviewer` of a production build served locally
  (or of a URL), the sitemap plus the Audit pages slot.
- `/release [patch|minor|major]`: full check, next tag, push, watch the release, per the Release
  slot. A project's own command of the same name wins over these.
- Chrome DevTools MCP (`opencode.jsonc`, headless, isolated, no usage statistics, no CrUX):
  screenshots, emulated light and dark schemes, accessibility tree, Lighthouse, performance traces.

## Browser support

Baseline widely available features freely. Newly available ones only as progressive enhancement,
behind `@supports` or a feature test, with a fallback under 20 lines and no polyfill or dependency.
`modern-web-guidance` gives each feature's Baseline status.

## Accessibility

- Semantic HTML for structure, DOM order matches visual order. ARIA only fills gaps that native
  elements can't, never replaces them.
- Contrast at least 4.5:1 for body text, 3:1 for large text and UI components, checked against the
  actual background the element renders on, in both themes. Never convey meaning by colour alone.
- Full keyboard operability with a visible focus indicator: never remove outlines. A skip link
  first in the tab order, to a `main` that takes focus. Every form control has a label.
- Targets at least 24 by 24 px (WCAG 2.2, 2.5.8), more where the project's Tokens file sets a
  larger target size.
- `lang` on `<html>` matches the copy; a passage in another language carries its own `lang`.
- Honour `prefers-reduced-motion` for every animation. A small accent animation (a blinking
  cursor, a hover or focus effect, a scroll-into-view reveal) runs 5 s at most, then settles,
  whatever triggered it; a loader runs only while a load is in progress. Only an ambient animation
  with a pause control (a live background) runs longer (WCAG 2.2.2). Layout reflows at 320 px wide
  and 200 % zoom.

## Security and privacy

- Nothing loads from an origin the Third-party origins slot doesn't list. Fonts are self-hosted
  or system stacks, never from a third-party origin or a CDN.
- Every same-origin stylesheet and script goes through `minify | fingerprint` with `integrity`.
- A new script, worker or inline script updates the CSP of the Security headers file in the same
  change. Inline scripts are allowed by their sha256, never by `'unsafe-inline'` in `script-src`.
- Analytics are self-hosted and cookieless, or absent: no cookie, so no banner.
- No secret, token or unpublished address in the repo or the markup. Photos are stripped of EXIF
  before they are published unprocessed.

## Performance

- `width` and `height` on every image. Raster images go through Hugo's image processing (resized,
  WebP, `srcset` where the rendered size varies). Pixel art is the exception, under the rule of the
  site's design system (`antoine-design` states one). The LCP image is eager with
  `fetchpriority="high"`, every other image lazy.
- Fonts: WOFF2 subsets, `font-display: swap`, metric-matched fallbacks, preloads only for the faces
  of the first paint.
- One CSS bundle, JS as deferred modules, no layout shift from late content.

## SEO

- One `h1` per page, a unique `<title>`, a 120-160 character description, an absolute canonical,
  Open Graph with an image whose dimensions come from the processed file.
- A sitemap and `robots.txt`. A page reachable by URL only (the 404 included) is `noindex` and out
  of the sitemap.
- `date` is the real publication date; JSON-LD only where it describes the page.

## Style

- Design tokens as CSS custom properties: no inline styles, and no hex values in CSS or markup
  outside the token block. Illustration and sprite files (SVG, PNG) may hold hex values when every
  colour is from the site's own palette; monochrome icons and motifs use `currentColor` or CSS
  variables, so they follow the theme.
- Mobile-first, on a fixed spacing scale (4 px grid). Reuse existing components before adding one.
- Code, comments, commit messages and technical docs in English; site copy in the language of the
  Language slot.

## Verification

- `mise run check` passes before a change is called done.
- Check UI visually on a running build, not only by reading the code: the Chrome DevTools MCP, or
  `mise run shots`, at 1280 and 375 px, in light and dark, with the keyboard and reduced motion.
- Headless Chrome has no hover, denies the clipboard and catches transitions mid-way:
  `LEARNINGS.md`, "Browser verification".

## Learnings

- `LEARNINGS.md` holds what any site would trip on again: CSS and theming, accessibility, images
  and fonts, browser verification, CI, site checks, agent tooling. Read the matching section before
  working in that area. Hugo traps live in the `hugo` skill, server traps in `static-hosting`.
- A learning goes into the project's `docs/LEARNINGS.md`. When it holds for any site, it also goes
  here, rewritten without the project's file names, through the chezmoi source; inside a bureau run,
  flag it in the report instead. `web-stack-updates` lists the project entries not yet reviewed.

## References

- WCAG 2: https://www.w3.org/WAI/standards-guidelines/wcag/
- MDN Accessibility: https://developer.mozilla.org/en-US/docs/Web/Accessibility
- Baseline: https://web.dev/baseline
