# Web projects

Shared conventions for every project under `~/projects/web`. Project rules live in each project's
own `AGENTS.md` and win over this file. This layer (this file, `.agents/`, `.opencode/`,
`opencode.jsonc`) is versioned with chezmoi.

## Skills

Shared skills live in `~/projects/web/.agents/skills` and are discovered from any project below.
Third-party ones are listed with their version and licence in `.agents/SOURCES.md`.

- `modern-web-guidance`: run it before writing HTML, CSS or client-side JS.
- `frontend-design`: aesthetic direction, typography and layout for new or reshaped UI. A brand
  charte or explicit brief always wins over its defaults.
- `hugo`: any change in a Hugo project.
- `web-quality-audit` (with `accessibility`, `performance`, `core-web-vitals`, `seo`,
  `best-practices`): measurement-first audits, Lighthouse through the Chrome DevTools MCP.
- `chrome-devtools`, `a11y-debugging`, `debug-optimize-lcp`, `chrome-devtools-troubleshooting`:
  driving the Chrome DevTools MCP.

## Agents and MCP

- `web-implementer` and `web-reviewer` (`.opencode/agents/`): the web specialists bureau uses as
  implementer and reviewer, also usable as subagents.
- Chrome DevTools MCP (`opencode.jsonc`, headless, isolated, no usage statistics): screenshots,
  emulated light and dark schemes, accessibility tree, Lighthouse, performance traces.

## Browser support

Baseline widely available features freely. Newly available ones only as progressive enhancement,
behind `@supports` or a feature test, with a fallback under 20 lines and no polyfill or dependency.
`modern-web-guidance` gives each feature's Baseline status.

## Accessibility

- Semantic HTML for structure, DOM order matches visual order. ARIA only fills gaps that native
  elements can't, never replaces them.
- Contrast at least 4.5:1 for body text, 3:1 for large text and UI components, checked against the
  actual background the element renders on. Never convey meaning by colour alone.
- Full keyboard operability with a visible focus indicator: never remove outlines. Every form
  control has a label.
- Honour `prefers-reduced-motion` for every animation. Layout reflows at 320 px wide and 200 % zoom.

## Style

- Design tokens as CSS custom properties: no inline styles, no hex values outside the token block.
- Mobile-first, on a fixed spacing scale (4 px grid). Reuse existing components before adding one.

## Verification

- Check UI visually on a running build, not only by reading the code: the Chrome DevTools MCP, or
  headless Chrome screenshots at desktop and 375 px, in light and dark.

## References

- WCAG 2: https://www.w3.org/WAI/standards-guidelines/wcag/
- MDN Accessibility: https://developer.mozilla.org/en-US/docs/Web/Accessibility
- Baseline: https://web.dev/baseline
