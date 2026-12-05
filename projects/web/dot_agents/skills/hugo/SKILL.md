---
name: hugo
description: Hugo static site work. Use for any change to layouts/, content/, assets/, data/, archetypes/, static/ or hugo.toml in a Hugo project, for template lookup and partials, output formats, cascade, front matter, Hugo Pipes (minify, fingerprint, SRI), builds and Hugo version upgrades. Load modern-web-guidance as well for the HTML/CSS/JS inside templates.
---

# Hugo

Facts below were checked against Hugo v0.171.0 (December 2026). Run `hugo version` first. If the
installed or pinned version is newer, read the release notes since v0.171.0 before relying on
anything here: `gh api 'repos/gohugoio/hugo/releases?per_page=20' --jq '.[] | "### \(.tag_name)\n\(.body)"'`.

Docs: https://gohugo.io/documentation/ (always the latest release). Lookup order:
https://gohugo.io/templates/lookup-order/. Functions: https://gohugo.io/functions/.

## Project structure

- `content/` Markdown and page bundles, `layouts/` templates, `assets/` files processed by Hugo
  Pipes, `static/` copied verbatim, `data/` structured data, `archetypes/` skeletons for `hugo new`,
  `i18n/` translations. Config is a root `hugo.toml`, or `config/_default/` when split per environment.
- Never hand-edit `public/` or `resources/`: both are regenerated.
- To override a theme or module file, copy it to the same relative path in the project.

## Template system (v0.146+)

Use this layout for new code:

```text
layouts/
├── baseof.html        base template (blocks)
├── home.html          home page
├── page.html          regular pages
├── section.html       section list pages
├── all.html           fallback for every kind
├── <section>/page.html, <section>/section.html
├── <layout>.html      pages with `layout: <layout>` in front matter
├── page.<layout>.html regular pages only, with that layout
├── _partials/         must sit at the root of layouts/
├── _shortcodes/       any level
└── _markup/           render hooks (render-link.html, render-image.html...), any level
```

- Identifiers in a file name, by priority: custom layout, page kind, standard layout (single/list),
  output format, `all`, language, media type. The directory (page path or `type`) ranks last.
- Use hyphens, never dots, inside a layout or partial name: a dot separates identifiers.
- Output formats: `<kind>.<format>.<suffix>`, e.g. `page.reader.html`, `home.rss.xml`.
- Partials ignore kind, path, language and output format. `{{ partial "./item.html" . }}` resolves
  relative to the calling partial (v0.167+).
- The legacy layout (`_default/single.html`, `_default/list.html`, `index.html`, `partials/`) still
  builds on v0.171.0 without warnings. Don't mix both styles in one project.

## Recent changes that bite

| Since | Change |
| --- | --- |
| v0.171 | `strings.Truncate` (`truncate`) returns a `string` for string input: no more HTML escaping in plain-text outputs. |
| v0.171 | The embedded link and image render hooks default to `fallback` everywhere (`auto` is an alias). Set `renderHooks.{link,image}.useEmbedded = "never"` to disable them. |
| v0.171 | `hugo.IsExtended` is deprecated and always true. `robots.txt`, sitemap and sitemap index templates are selected by output format only (`all.txt` no longer renders `robots.txt`). |
| v0.171 | `images.Meta` writes copyright, creator, title, description and date as EXIF/XMP into processed images. `--printPathWarnings` also reports aliases that overwrite pages. `#` is stripped from published file names. |
| v0.170 | The extended edition is gone (LibSass removed). One binary. Drop `extended: true` in CI. Aliases for the old `hugo_extended_*` archives are temporary. |
| v0.169 | `.Params.title`, `.Params.date`, `.Params.description` and other reserved fields are deprecated: use `.Title`, `.Date`, `.Description`, `.Draft`, `.Lastmod`, `.Layout`, `.Weight`, `.RawSummary`. Custom fields stay in `.Params`. |
| v0.169 | `plainify` and `emojify` return a `string` unless the input is `template.HTML`. |
| v0.167 | `build.cleanDestinationDir` (with `keepFiles`/`keepDirs`) replaces the root `cleanDestinationDir` key; the `--cleanDestinationDir` flag maps to it. `.git` in the publish dir is kept. |
| v0.167 | `eq`, `in`, `where` compare numbers exactly: `eq 1 1.0` is true. Default `baseURL` is `https://example.org/`, always set it. |
| v0.164 | `resources.PostProcess` is deprecated in favour of `templates.Defer`. |
| v0.163 | `.IsNode` is deprecated, use `.IsBranch`. |
| v0.158 | `languageCode` -> `locale`, `.Site.LanguageCode` -> `.Site.Language.Locale`. |
| v0.156 | `site.Data` -> `hugo.Data`, `.Site.Sites` -> `hugo.Sites`, `cascade._target` -> `cascade.target`. |
| v0.155 | Alias paths starting with `/` are site-relative. |
| v0.145 | The `_build` front matter key is removed, use `build`. |

## Dev loop and builds

- `hugo server` serves on :1313 with LiveReload. `-D`, `-F`, `-E` include drafts, future and expired
  content: preview only, never in production.
- Production: `hugo --minify --environment production --cleanDestinationDir`. Without the clean
  flag, `public/` keeps stale files from earlier builds (drafts, deleted pages).
- Useful checks: `--printPathWarnings` (duplicate target paths), `--printUnusedTemplates`,
  `--panicOnWarning` (CI gate), `--logLevel info` (shows deprecations early).
- Build into a scratch dir to inspect output without touching the project:
  `hugo --minify --destination /tmp/opencode/<name>-public`.

## Content authoring

- The front matter delimiter picks the format: `---` YAML, `+++` TOML. One format per project.
- Dates must parse (`2026-06-29` or RFC 3339). `.Date` feeds RSS, sitemap and JSON-LD: it must be the
  real publication date. Keep display labels (`date_label: "Juin 2026"`) in a separate field.
- Reserved names (`type`, `layout`, `title`...) can't hold custom data. Put custom fields under
  `params:` when they risk a clash.
- Leaf bundle `index.md` = a page that owns its resources. Branch bundle `_index.md` = section, home,
  taxonomy. File names become URL slugs.
- Goldmark drops raw HTML unless `markup.goldmark.renderer.unsafe = true`. Only enable it when every
  author is trusted and content goes through review.
- Shortcodes are called from content (`{{< name >}}`), partials from templates. Don't mix them.
- Markdown in front matter (an italic species name in a title) needs `| markdownify` in templates.
  For attributes, meta tags and analytics properties use `| markdownify | plainify | truncate N`.

## Config patterns

- Clean URLs for a secondary HTML output format:

  ```toml
  [outputFormats.Reader]
    mediaType = "text/html"
    baseName = "index"
    path = "lire"
    isHTML = true
    notAlternative = true
  ```

  `path` is root-relative: pages land at `/lire/<section>/<slug>/`, not `/<section>/<slug>/lire/`.
  The nested form needs a real sub-page or a server rewrite.
- Apply outputs or sitemap settings to a whole section with `[[cascade]]` and `[cascade.target]`
  (`path = "/numeros/**"`, `kind = "page"`).
- Hidden page, reachable by URL only: `build: { list: never, render: always }`,
  `sitemap: { disable: true }`, plus a `robots: "noindex, nofollow"` param read in the head partial.
- `disableKinds = ['taxonomy', 'term']` when the site has no tags.

## Template gotchas

- A cascade that adds an output format makes `.OutputFormats.Get "X"` non-nil on every targeted page.
  Never use it as a truthiness guard. Guard on the data the feature needs (`{{ with .Params.pdf }}`).
- `.Site.RegularPages` holds every regular page of every section. Filter:
  `where site.RegularPages "Section" "numeros"`.
- Section `_index.md` pages also match `eq .Section "x"`. Add `.IsPage` when only regular pages qualify.
- When a front matter field is read in several templates, grep both the templates and the content
  for its exact name. A `numero` vs `number` mismatch breaks silently.
- Parameterized partials: pass a dict and include the root context,
  `{{ partial "btn.html" (dict "page" . "label" "Lire" "root" $) }}`.
- `jsonify` in a `data-*` attribute escapes `"` as `&#34;`. Single-quote the attribute; `JSON.parse`
  on the attribute value works since the browser unescapes it.
- A standalone template (one that doesn't extend `baseof.html`) must bring its own head: meta robots,
  early theme script, CSS links, analytics.
- When a fix targets one template, grep sibling templates and output-format variants for the same
  pattern before calling it done.

## Hugo Pipes

```go-html-template
{{ $css := resources.Get "css/main.css" | minify | fingerprint }}
<link rel="stylesheet" href="{{ $css.RelPermalink }}" integrity="{{ $css.Data.Integrity }}">
{{ $js := resources.Get "js/main.js" | minify | fingerprint }}
<script src="{{ $js.RelPermalink }}" integrity="{{ $js.Data.Integrity }}" defer></script>
```

- Fingerprinted files are named `main.min.<64 hex>.css`. Match `\.min\.[a-f0-9]{64}\.` when grepping
  `public/`, and give these files an immutable cache header on the server.
- Vendored libraries go in `assets/js/vendor/` and get the same pipeline, so they get SRI too.

## Inspecting rendered output

- The minifier strips attribute quotes when it can (`class=card`, `data-n=61`). Don't grep `public/`
  for the quoted form.
- Verify the page in a browser, not only the HTML:
  `google-chrome --headless=new --window-size=1280,900 --screenshot=/tmp/opencode/shot.png http://localhost:1313/`
  (repeat at 375 px wide for mobile).
