---
name: hugo
description: Hugo static sites. Use for any change to layouts/, content/, assets/, data/, i18n/, archetypes/, static/, themes/ or hugo.toml in a Hugo project, and for template lookup, partials, shortcodes, render hooks, front matter, cascade, URLs, menus, taxonomies, multilingual, module mounts, output formats, Hugo Pipes (css.Build, js.Build, minify, fingerprint, SRI), image processing, the built-in search, builds, debugging a build, and Hugo version upgrades. Load modern-web-guidance as well for the HTML/CSS/JS inside templates.
---

# Hugo

Checked against the Hugo v0.172.0 binary, with scratch builds, and the gohugo.io docs of
2026-12-10.

## Version first

- Run `hugo version` in the project directory: a mise pin there wins over the global binary.
- Newer than v0.172.0: read the release notes since v0.172.0 before relying on this skill:
  `gh api 'repos/gohugoio/hugo/releases?per_page=20' --jq '.[] | "### \(.tag_name)\n\(.body)"'`.
- Older: anything marked (v0.1xx+) doesn't exist on that pin yet, and
  `references/upgrade-and-cli.md` lists what changed after it. Write for the pinned version and
  propose a bump rather than use a newer construct.
- Your training data lags Hugo by dozens of releases, and names from memory are often gone:
  `.Site.Data`, `getJSON`, `resources.ToCSS`, `_build`, `cascade._target` and `.Exif` now fail the
  build, `paginate` is ignored without a word, `_default/single.html` is the legacy layout. Check a
  function, method or config key in the docs before using it.

## Docs, for anything this skill doesn't settle

`<base directory>/scripts/docs.sh` (the base directory is printed when the skill loads) prints the
path of a local mirror of the gohugo.io source, gohugoio/hugoDocs, refreshed daily (6 MB). Grep it
instead of guessing:

| Path under the mirror | Holds |
| --- | --- |
| `content/en/functions/<namespace>/<Name>.md` | every template function (`css/Build.md`, `collections/Where.md`) |
| `content/en/methods/<type>/<Name>.md` | page, site, pages, resource, menu, shortcode methods |
| `content/en/configuration/<key>.md` | every config section, with defaults |
| `content/en/templates/`, `render-hooks/`, `content-management/`, `hugo-pipes/` | guides |
| `content/en/quick-reference/glossary/` | exact meaning of terms (page kind, sites matrix, ...) |
| `content/en/troubleshooting/` | deprecation policy, logging, inspection, performance, audit |
| `data/docs.yaml` | generated from the binary: config defaults, function signatures, media types, output formats |

- `{{< new-in 0.167.0 >}}` and `deprecated-in` markers in a page give the release.
- The docs are wrong in places: the lookup-order table (see `references/templates.md`), `#` in
  file names, deprecations that now fail the build. When it matters, the binary decides.
- The project's real state beats any doc: `hugo config --format json` (effective config, defaults
  included), `hugo config mounts`, `hugo list all` (CSV of every page with its kind, dates, draft
  state and permalink).
- Without a shell (read-only reviewers): read `https://gohugo.io/<same path, lowercased, no .md>/`.
- Lookup order, escaping and precedence questions are settled fastest by a scratch project:
  `hugo new project /tmp/opencode/hugo-scratch`, three files, `hugo build`, read `public/`. Print
  `{{ templates.Current.Name }}` to see which template rendered.

## References

Read the one that matches the work before writing code. Each is dense and assumes this file.

| File | Read for |
| --- | --- |
| `references/templates.md` | layouts and the real lookup rules, base templates, partials, shortcodes, render hooks, embedded templates, Go template gotchas, page and collection methods, template debugging |
| `references/content-config.md` | bundles and resources, front matter, dates, cascade, URLs and aliases, menus, taxonomies, pagination, content adapters, multilingual and the sites matrix, `hugo.toml`, mounts, output formats, markup, security, built-in search |
| `references/assets.md` | resources, `css.Build`, `js.Build` and ES modules, Sass, PostCSS, minify, fingerprint and SRI, `GetRemote`, image processing, responsive images, highlighting styles, caches |
| `references/upgrade-and-cli.md` | how each deprecation fails today, every breaking change since v0.146, the upgrade procedure, CLI flags and defaults, CI, deploy, troubleshooting, performance |

## Rules that always apply

- Never hand-edit `public/` or `resources/`: both are regenerated. Override a theme or module file
  by copying it to the same relative path in the project.
- Current template layout (v0.146+): `layouts/home.html`, `page.html`, `section.html`,
  `baseof.html`, `_partials/`, `_shortcodes/`, `_markup/`. Don't add legacy names
  (`_default/single.html`, `partials/`) to a project on the new layout, or mix the two.
- Current names: `.Title`, `.Date`, `.Description` and the other page methods, never
  `.Params.<reserved>` or `.Param "description"` (v0.169); `hugo.Data`, `hugo.Sites` (v0.156);
  `.IsBranch` (v0.163); `locale`, `site.Language.Name` and `.Locale` (v0.158); `cascade.target`;
  `build` in front matter; `.Meta` on images; `[pagination] pagerSize`.
- Guard a feature on the data it needs (`{{ with .Params.pdf }}`), never on
  `.OutputFormats.Get "X"`: a cascade that adds the format makes it non-nil on every target page.
- A front matter field read in several templates: grep the templates and the content for its exact
  name (`number` vs `numero` breaks silently).
- Fixing one template: grep its siblings and its output-format variants (`page.html` and
  `page.reader.html`, `home.html` and `home.rss.xml`) for the same pattern.
- Declaring any `[[module.mounts]]` drops the default mount of that component: list `assets` (or
  `content`, `static`...) again next to the new one.
- Templates are trusted, content is not. Turn on `markup.goldmark.renderer.unsafe` or widen
  `security.allowContent` only when every author is trusted and content goes through review.
- CSS and JS go through Hugo Pipes with `fingerprint` and an `integrity` attribute. Minifying and
  fingerprinting an ES module that imports another breaks the import: bundle with `js.Build`
  (`references/assets.md`).

## Build and verify

- Production: `hugo build --minify --environment production --cleanDestinationDir --panicOnWarning
  --printPathWarnings`. Without `--cleanDestinationDir`, `public/` keeps stale files from earlier
  builds (drafts, deleted pages). A missing template only warns and drops the page:
  `--panicOnWarning` turns that into a failure.
- Hugo logs a deprecation at INFO for three minor releases, then WARN for twelve, then fails the
  build. Logs go to stderr: after a template or config change, and before calling an upgrade done,
  run `hugo build --logLevel info 2>&1 | rg -i deprecated`.
- `hugo server` writes to `public/` by default, the directory a production build or a check run
  cleans. Give it its own: `hugo server --destination /tmp/opencode/<name>-dev` (or
  `--renderToMemory`). Restart it after creating a file under `assets/` that a template already
  looked up, and before trusting a stale-looking bundle or a 404.
- `-D`, `-F`, `-E` include drafts, future and expired content: preview only, never production.
- Inspect output without touching the project:
  `hugo build --minify --destination /tmp/opencode/<name>-public`. The minifier strips attribute
  quotes (`class=card`, `data-n=61`): don't grep `public/` for the quoted form. Fingerprinted names
  match `\.[a-f0-9]{64}\.` (with `.min` only when piped through `minify`).
- Look at the rendered page, not only the HTML: the Chrome DevTools MCP, or
  `google-chrome --headless=new --window-size=1280,900 --screenshot=/tmp/opencode/shot.png <url>`,
  at 1280 and 375 px wide, light and dark.
