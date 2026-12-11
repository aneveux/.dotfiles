# Learnings

What a site under `~/projects/web` would trip on again, whatever its subject. Each project keeps its
own `docs/LEARNINGS.md`; an entry moves here once it holds for any site. Hugo traps live in the
`hugo` skill, server and deploy traps in the `static-hosting` skill.

Format: `- YYYY-MM-DD (site) | lesson, and how to check it`, under the right heading. Replace an
entry that turns out wrong instead of appending a correction.

Harvested up to: 2026-12-09 (the date of the newest project entry reviewed for promotion; the
`web-stack-updates` skill lists newer ones).

## CSS and theming

- 2026-07-23 (cheloniens) | A text token checked only against `--bg` regressed four times: it also
  rendered on `--surface` and `--bg-alt`. Check every text token against every surface it sits on,
  in both themes, and write the ratios next to it so a check can recompute them.
- 2026-05-12 (cheloniens) | A palette duplicated per theme in a media query drifted. Each token holds
  both themes in one `light-dark()`.
- 2026-12-06 (mondetortues) | `<meta name="color-scheme" content="light dark">` alone flashes a stored
  light choice dark on a dark system: the browser paints its first frame from the meta, before the
  stylesheets apply a `.light` class. The early theme script sets the meta's content to the stored
  value as well as the class; once the CSS loads, `:root`'s `color-scheme` wins.
- 2026-12-06 (mondetortues) | The theme switch writes `localStorage` only on a click: storing on load
  pins the OS preference for good. The early script and the switch share the key and the values.
- 2026-12-06 (mondetortues) | A panel forced to `color-scheme: only light` or `only dark` must set its
  own `color` and `background-color` again: an inherited colour arrives already resolved in the
  page's scheme. Unregistered custom properties re-resolve their `light-dark()` per element, so the
  tokens used inside follow the forced scheme.
- 2026-12-06 (mondetortues) | An element painted over a coloured field but placed outside it keeps the
  page tokens (a skip link, child of `<body>`, drew 1.4:1 over a dark header). Anything fixed or
  absolutely placed over a field belongs inside that field's element.
- 2026-12-06 (mondetortues) | `:where(.a) + :where(.b)` has zero specificity and loses to `.b`'s own
  declaration in the same layer. Keep one real class on a side. A block mixed into another
  (`.kicker`, `.lead`) declared inside `:where()` always yields to the host's own rule; without it,
  two single classes in one layer fall back to source order, which a bundle sorted by file name
  decides.
- 2026-12-09 (mondetortues) | `text-wrap: balance` on a wrapper never reaches its paragraphs when a base
  rule sets `text-wrap: pretty` on `p`: the element's own declaration beats inheritance. Balance the
  paragraphs themselves. To find weak breaks, group a Range's client rects into lines in the browser
  and flag a last line under a third of the widest.
- 2026-12-06 (mondetortues) | A measure in `ch` changes width when the web font replaces its fallback
  (`ch` is the zero of whichever face draws), and reflows paragraphs. Set it in `em`. Check a
  fallback by overriding the font family tokens in DevTools and comparing box sizes: a throttled
  reload shows nothing once fonts are preloaded.
- 2026-12-06 (mondetortues) | `hyphens: auto` on display headings let the narrower fallback face
  hyphenate differently from the real one. Enable hyphenation only where a long word would overflow
  320 px.
- 2026-12-06 (mondetortues) | An `isolation: isolate` wrapper paints at the positioned layer, above the
  backgrounds of earlier siblings that aren't positioned. Give the content `position: relative;
  z-index: 1`.
- 2026-12-07 (mondetortues) | Two `transition` declarations on one element don't merge: the later rule
  drops the other's properties. Keep one list per element.
- 2026-06-30 (cheloniens) | An entry animation and a hover effect on one element: animate the entry
  with `scale` (or `translate`) and keep `transform` for hover. `animation-fill-mode: forwards` on
  `transform` makes hover never win.
- 2026-12-07 (mondetortues) | A grid's default `justify-content: normal` stretches `auto` tracks into
  the free space: `auto` next to `minmax(0, <measure>)` widens the `auto` column. Set
  `justify-content: start`.
- 2026-12-06 (mondetortues) | Without a `box-sizing: border-box` reset, a `width: 100%` box with
  padding overflows its grid column.
- 2026-06-16 (cheloniens) | Section padding and divider margins stack (4 rem + 6 rem gave 10 rem).
  Budget vertical spacing once: siblings spaced by a flow rule, blocks without margins of their own.
- 2026-12-07 (mondetortues) | View transitions: `animation: none` on `::view-transition-group()` also
  resets its duration, which old and new inherit, so use `animation-name: none`. Few pseudo-classes
  are allowed after a view transition pseudo-element (`:not(:only-child)` didn't match in Chrome 158):
  set the pair rule, then override with `:only-child`. A custom root animation also applies to every
  same-document transition: type the cross-document one (`@view-transition { types: page }`) and
  select `:root:active-view-transition-type(page)`. Snapshots blend with `plus-lighter`, which only
  sums to 1 for the browser's own fades: with other curves set `mix-blend-mode: normal`.
- 2026-06-29 (cheloniens) | Wrap `::view-transition-*` animations in `prefers-reduced-motion:
  no-preference`, and clear stale `view-transition-name`s before assigning new ones: a name must be
  unique on the page.
- 2026-12-06 (mondetortues) | `pagereveal` fires at the new page's first render, and a deferred script
  at the end of the body may register too late on a fresh load. Name the morphing element in CSS so
  the transition doesn't depend on the script.
- 2026-12-07 (mondetortues) | Easing on a scroll timeline shapes progress, not time: an expo ease-out on
  a 60 % entry range had a block at 97 % opacity a third of the way in. Scroll-linked effects run
  `linear`. A view timeline can be taken on a wrapper and used by a child, and
  `view-timeline-inset` moves where the entry happens. With `fill: both` the block shows its final
  state wherever the timeline is inactive, so a short page needs no fallback.
- 2026-12-06 (mondetortues) | With `vector-effect: non-scaling-stroke`, Chrome draws `stroke-dasharray`
  in screen pixels and ignores `pathLength`: no stroke-draw effect on such shapes.
- 2026-07-24 (cheloniens) | Two near-identical animation blocks diverged on their reduced-motion guard,
  and one ran forever. Deduplicate animation rules so one guard covers them.
- 2026-12-07 (mondetortues) | Biome 2.6 doesn't know the scroll-triggered animation properties
  (`timeline-trigger`, `animation-trigger`, `trigger-scope`) and fails `noUnknownProperty`, inside
  `@supports` too: each declaration and the `@supports` rule carry a `biome-ignore` with the reason.
- 2026-12-06 (mondetortues) | Biome splits a declaration whose trailing comment makes the line too
  long. An annotation a check reads (contrast ratios) goes alone on the line above the token.
- 2026-12-10 (antoine-design) | `filter: drop-shadow()` shadows everything the element paints: on a
  transparent button it drew a coloured copy of the label, and of the focus ring on focus. Give the
  button an opaque fill or put the shadow on a pseudo-element, and look at hover (rule injected) and
  focus.
- 2026-12-10 (antoine-design) | A glow pseudo-element that reaches past its box sideways widened the
  page on phones (329 px of scroll at 320). Spread a glow vertically, or clip it inside its box, and
  check `document.documentElement.scrollWidth` at 320 px.
- 2026-12-11 (antoine-design) | `text-shadow` paints over a `background-clip: text` fill (red clipped
  text with a blue shadow renders purple): glow gradient or clipped text with `filter:
  drop-shadow()`, on an inner element when the element draws a focus ring. Its blur reads about
  twice as wide as `text-shadow`'s for the same length (Chrome 159, Firefox): halve it.
- 2026-12-11 (antoine-design) | A second `startViewTransition` while a Web Animations clip runs on the
  first one's `::view-transition-new(root)` crashed or froze Chrome 159's tab. Cancel the animation
  and `skipTransition()` the running one first, and let a transition's `finished` clean up only if
  it is still the current one.
- 2026-12-11 (antoine-design) | A control that script reveals by removing `hidden` shifts the layout.
  `@media (scripting: enabled) { .x[hidden] { display: <its display>; visibility: hidden } }` keeps
  its box from the first paint, and leaves a hashed inline script alone (`scripting` is Baseline
  widely available since 2026-06-07).
- 2026-12-11 (antoine-design) | `a :not(pre) > code` doesn't match code whose parent is the `a`
  itself. Style inline code with `:not(pre) > code` and code in a link with `a code`, as two rules.
- 2026-12-11 (antoine-design) | Glass contrast: check text against each panel tone at its opacity
  composited over every colour drawn behind it, unblurred, the worst case. `saturate()` in a
  `backdrop-filter` clips colour channels and darkens what's behind, so a check that models only
  the opacity is wrong for it.

## Accessibility

- 2026-07-15 (cheloniens) | Infinite decorative animations fail WCAG 2.2.2 without a pause control.
  Limit iterations or animate on hover and focus only.
- 2026-07-23 (cheloniens) | The skip link target needs `tabindex="-1"` to receive focus.
- 2026-07-23 (cheloniens) | The "opens a new tab" hint of a `target="_blank"` link goes in a
  visually hidden span, not in CSS `::after` content.
- 2026-07-23 (cheloniens) | A static `aria-label` on a `role="status"` live region hides the text
  written into it.
- 2026-04-17 (cheloniens) | Theme toggle: `role="switch"` with `aria-checked` and a static label.
  Give `theme-color` metas for both schemes, and the manifest's `theme_color` the light background.
- 2026-12-09 (mondetortues) | A link around a logo smaller than 44 px gets its target size without
  moving anything: `min-block-size` with padding that reaches past the logo and a negative margin
  that gives the room back.
- 2026-12-06 (mondetortues) | Chrome moves focus to `<body>` when the focused button becomes
  `disabled`. Disable at the bounds only, and move focus to the other control before it is lost.
- 2026-12-06 (mondetortues) | A visually hidden link is an invisible Tab stop. Give it
  `tabindex="-1"` when a visible control already covers keyboard users.
- 2026-07-15 (cheloniens) | Capture arrow keys only when focus isn't in a form control (WCAG 2.1.1).
  A panel without a focus trap is a popover, not `role="dialog"`. A counter reads "Page X of Y": a
  slash is read aloud.
- 2026-12-09 (mondetortues) | In Chrome, Tab never leaves a document in `designMode`: a keyboard trap.
  `contenteditable` on its body edits the same and lets focus move on.
- 2026-12-11 (antoine-design) | Firefox dims `::placeholder` with opacity, so its contrast isn't the
  colour's: set `opacity: 1` with a checked colour.

## Images, fonts and media

- 2026-06-16 (cheloniens) | `width` and `height` on every `<img>`, WebP from Hugo with a JPEG fallback
  in `<picture>` when the audience needs one.
- 2026-06-29 (cheloniens) | `og:image:width` and `og:image:height` must match the real file: read
  them from the processed resource, never type them.
- 2026-12-06 (mondetortues) | Photos can carry GPS EXIF. Check with `identify -verbose <file> | grep -i
  gps`, strip losslessly with `jpegtran -copy none -optimize`. Hugo's processed images carry none,
  but an unprocessed `.RelPermalink` publishes the original bytes.
- 2026-12-05 (mondetortues) | Re-encoding a JPEG can make it larger (860 KB to 947 KB at quality 82).
  `-strip -interlace Plane -sampling-factor 4:2:0` and a lower quality fixed it. Check the size after
  every re-encode.
- 2026-12-04 (mondetortues) | A font may lack a character the copy uses (U+202F, the French narrow
  no-break space, is missing from many faces). Check each face's coverage against every character
  the site renders, in a site check.
- 2026-12-06 (mondetortues) | A display face may lack features (no `tnum`, no italic: an `em` gets a
  synthesized oblique). Read its GSUB features with fontTools (`font["GSUB"].table.FeatureList`)
  before relying on one, and set the missing style in another face with `font-size-adjust`.
- 2026-12-06 (mondetortues) | An inline SVG with no `width` and `height` fills its container (a
  `100dvh` page squeezed to nothing). Size every inline icon.
- 2026-12-10 (antoine-design) | pyftsubset keeps only its default layout features: a stylistic set
  (`ss01` to `ss20`) the design relies on is dropped unless passed with `--layout-features+=`. Read
  the subset's GSUB features after every build.
- 2026-12-10 (antoine-design) | A font release can rebuild every binary with nothing new but the
  `head` table's timestamp (Geist v1.10.0), and the version inside a font needn't follow the tag
  (Geist v1.9.2 says "Version 1.900"). Compare the tables with fontTools before taking a release:
  content-hashed font names would all change, and every cache miss, for nothing.

## Browser verification

- 2026-12-07 (mondetortues) | Headless Chrome reports `hover: none` and `any-hover: none`: rules
  inside `@media (hover: hover)` never apply under the DevTools MCP or Playwright screenshots. Check
  a hover effect by injecting the rule without the media query.
- 2026-12-06 (mondetortues) | A screenshot right after opening a menu catches its fade. Wait for the
  transition (an `evaluate_script` promise of about 400 ms), or emulate reduced motion.
- 2026-12-07 (mondetortues) | To see the middle of a transition, start it, pause the pseudo-element
  animations from `document.getAnimations()`, set `currentTime` and screenshot.
- 2026-12-06 (mondetortues) | Under the DevTools MCP an `initScript` applies to the next navigation
  only, and a request in the network panel may belong to the previous document: check
  `performance.getEntriesByType('resource')` as well. Emulating 1280 px needs `,landscape`, or
  `screen.orientation` reports portrait.
- 2026-12-09 (mondetortues) | `navigator.clipboard.read()` is denied under the DevTools MCP. To check a
  copy, focus a contenteditable and press Control+V (`press_key`): its paste event's `clipboardData`
  holds what was written.
- 2026-12-09 (mondetortues) | The MCP's `click` can't reach into an iframe sandboxed without
  `allow-scripts`: place the caret from the parent with `evaluate_script` (`contentDocument`, a
  Range), then `type_text` and `press_key`. A `beforeunload` dialog is reported by the next call and
  answered with `handle_dialog`.
- 2026-12-06 (mondetortues) | Chrome's issue "Lazy-loaded images should have explicit dimensions" fires
  on a lazy `<img>` that has `width` and `height` as soon as CSS sets one axis to `auto`. Nothing
  shifts: it isn't a layout shift.
- 2026-12-10 (antoine-design) | Headless Firefox leaves the view transition layer out of its
  screenshots: the computed style shows the pseudo-element animating, the image shows the old page.
  Judge a view transition in Firefox in a headed window. Headless Firefox also won't open a window
  narrower than 500 px, and has no Long Tasks API: time jank by the longest gap between
  `requestAnimationFrame` callbacks.
- 2026-12-10 (antoine-design) | The DevTools MCP's Chrome draws a full-screen `clip-path` animation
  slowly: a 700 ms view transition reveal took 770 to 940 ms there, its compositor thread busy in 60
  to 74 ms tasks, and under 750 ms in a separate Chrome. Trust its traces for main-thread tasks, and
  time a compositor-heavy animation in another Chrome (Selenium or Playwright).
- 2026-12-10 (antoine-design) | Headless Chrome never hides a tab, so a pause on `visibilitychange`
  can't be seen under the DevTools MCP: report it unverified, or check it in a headed browser.
- 2026-12-11 (antoine-design) | After a CSS file served by `python3 -m http.server` changes, the MCP's
  Chrome keeps the old one on a plain navigation: reload with `ignoreCache`.
- 2026-12-11 (new-site) | To measure the layout shift of a late reveal in Playwright, hold the script
  back with a route handler that sleeps before `route.continue_()`, and read a buffered
  `layout-shift` observer after the reveal.

## CI and GitHub Actions

- 2026-04-16 (cheloniens) | Actions are pinned to commit SHAs, with the version in a comment;
  Dependabot tracks them.
- 2026-12-04 (mondetortues) | zizmor flags `jdx/mise-action`'s default cache in a tag-triggered
  release workflow (a poisoned cache ships in the archive): `cache: false` there. It also wants a
  Dependabot `cooldown` of at least 7 days.
- 2026-12-05 (mondetortues) | `actions/checkout` with `persist-credentials: false` leaves no token for
  a later `git lfs pull`: check out with `lfs: true` instead where LFS objects are needed, and
  without them elsewhere (GitHub Free meters LFS bandwidth).
- 2026-11-29 (mondetortues) | Hugo 0.170 removed the extended edition: drop `extended: true` from
  any Hugo setup step. Hugo comes from `mise.toml` through `jdx/mise-action`.
- 2026-12-11 (web layer) | A tag push's workflow runs carry the tag as their branch: `gh run list
  --workflow <wf> --branch vX.Y.Z --event push` finds the run of that tag, where `--limit 1` right
  after the push can return the previous one. Retry until it appears.
- 2026-12-11 (new-site) | `jdx/mise-action`'s `sha256` is the hash of the bare mise binary (the
  release's `SHASUMS256.txt` lists it), and setting it replaces the signed-checksum check. The action
  adds `--locked` by itself when a `mise.lock` exists.
- 2026-12-11 (new-site) | `biome ci` reports a `$schema` version that differs from the binary only as
  information and exits 0: only a check of your own (schema version against the mise pin) catches
  the drift.

## Site checks

- 2026-12-05 (mondetortues) | PyYAML follows YAML 1.1 and Hugo 1.2: leading-zero integers and
  `yes`/`no` can parse differently, and a workflow's `on:` loads as the key `True`. Index `jobs`
  only, and join `\` continuations before matching a multi-line command.
- 2026-12-06 (mondetortues) | BeautifulSoup's `select` doesn't descend into `<template>`: use
  `soup.find("template", id=...)` and search inside it.
- 2026-12-06 (mondetortues) | A regex for custom property declarations, `(--[\w-]+)\s*:`, also matched
  a BEM modifier before a pseudo-class (`.btn--labelled:hover`). Add a `(?<![\w-])` lookbehind.
- 2026-12-06 (mondetortues) | A check that finds the site footer with `soup.find("footer")` broke when
  a card used `<footer>`. Find landmarks by a class or a role, or keep components off them.
- 2026-12-05 (mondetortues) | A denylist that reads raw sources misses entity-encoded or
  template-built strings: only a check on the rendered output catches those.
- 2026-12-06 (mondetortues) | A rule stated repo-wide in an ADR must be checked against the whole
  tree: one said no stylesheet may be infinite while another had an infinite spinner.

## Agent tooling

- 2026-12-06 (mondetortues) | `pkill -f "<server command>"` also matches, and kills, the agent's own
  shell, whose command line holds the same string. Use `kill $(pgrep -f "[p]ort 1316")`: the bracket
  keeps the pattern from matching itself.
- 2026-12-11 (antoine-design) | Agents working in parallel share more than files: a broad `pkill -f`
  killed the DevTools MCP's Chrome, a `git stash` in the shared chezmoi tree took another agent's
  edits away for a moment, and a server left on port 8765 answered for the wrong tree. Stop your own
  processes by PID, never stash a shared tree, and pick an unusual port before trusting a 404.
- 2026-12-04 (mondetortues) | A Markdown agent's body replaces OpenCode's base prompt, so the web
  agents restate the harness rules they need.
- 2026-12-04 (mondetortues) | bureau's green check fails when the test task exits non-zero without a
  failing case, and pytest exits 5 when it collects nothing: the site checks are never empty.
- 2026-12-04 (mondetortues) | bureau numbers its decision log entries `## N. Title`: pointed at
  `docs/DECISIONS.md` it would restart at 1 next to the ADRs. Its log is `docs/DECISION-LOG.md`,
  gitignored. After every `/bureau:setup`, point `bureau:build` and `bureau:lint` at `mise run build`
  and `mise run lint` in `mise.local.toml`: the pytest defaults only compile and ruff.
- 2026-12-04 (mondetortues) | OpenCode policies deny agents edits under `.opencode/` and to
  `opencode.jsonc`: agents draft those files in `~/.opencode/plan/<project>/` and Antoine installs
  them. This layer's own files change in their chezmoi source, which Antoine applies.
- 2026-12-10 (web layer) | OpenCode runs a formatter after the edit and write tools (shfmt on `.sh`):
  a one-line edit to a vendored script reindented the whole file. Patch vendored files from the
  shell, and check `git diff --ignore-all-space` against a plain `git diff`.
- 2026-12-10 (web layer) | The same formatter runs ruff on every `.py` it writes and leaves a
  `.ruff_cache` next to it, in the chezmoi source too. Git and chezmoi ignore it; run ruff yourself
  with `--no-cache`, and delete the cache after editing Python in the source.
- 2026-12-10 (web layer) | The `new-site` starter's `template/mise.toml` has placeholders and an
  `[env]`, so mise refuses it (untrusted, and it doesn't parse): a shell command that `cd`s into the
  template prints mise errors instead of its output. Read and run the template by absolute path from
  outside it.
- 2026-12-10 (antoine-design) | Code Mode (`execute`) has no timers: `setTimeout` is undefined. Wait
  inside the page instead, with an `evaluate_script` function that returns a promise.
- 2026-12-11 (web layer) | Two source entries for one chezmoi target (a vendored `analyze.sh` next to
  the `executable_analyze.sh` already there) make `chezmoi status` fail with "inconsistent state".
  Give unpacked files their chezmoi names before adding them, and run `chezmoi status` after.

## Content and SEO

- 2026-05-12 (cheloniens) | Meta descriptions are 120 to 160 characters.
- 2026-06-29 (cheloniens) | `date` is the real publication date: it feeds RSS, the sitemap and
  JSON-LD. A display label goes in its own field.
- 2026-12-05 (mondetortues) | A page announcing a feature that isn't live yet words its description
  and body as intent, never as fact: the description is what search engines show.
- 2026-06-29 (cheloniens) | Don't invent legal entities or names: write official names as their
  owners do.
- 2026-04-16 (cheloniens) | An unlisted preview page with hardcoded sample data gets feedback from
  the team before real content exists.
