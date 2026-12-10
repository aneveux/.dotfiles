# Templates

Template system and lookup (v0.146+), base templates, partials, shortcodes, render hooks, embedded
templates, Go template gotchas, misused page methods and template debugging, for Hugo v0.172.0.

## Layout tree

```text
layouts/
  baseof.html            base template (blocks)
  home.html              home page
  page.html              regular pages
  section.html           section pages
  taxonomy.html          list of terms (/tags/)
  term.html              one term (/tags/x/)
  single.html list.html  fallbacks: single for page, list for home/section/taxonomy/term
  all.html               fallback for every kind
  <layout>.html          pages with `layout: <layout>` in front matter
  page.<layout>.html     regular pages with that layout only
  blog/page.html         directories mirror the content path (or `type`)
  _partials/             root of layouts/ only
  _shortcodes/ _markup/  any level; a nested one applies to that subtree
  _views/                any name: templates for .Render (not reserved)
```

- Name parts are separated by dots, so custom layout and partial names use hyphens
  (`foo-bar.html`, `layout: foo-bar`). Identifiers are lowercase (`page.en-us.html`).
- `section.json` and `section.json.json` are equivalent; when two equivalent names exist in one
  directory, the one with fewer identifiers wins, even a module's over the project's.
- Suffix-only templates (`home.xml`, `list.xml`) serve every output format with that suffix
  (v0.171+): one `home.xml` now renders both RSS and a custom Atom format. Name the format
  (`home.rss.xml`) to split them. Sitemap, sitemap index and `robots.txt` are only selected by
  output format name: `all.txt` no longer renders `robots.txt` (v0.171+).
- Prefixed identifiers (v0.161+): `_kind_<k>_`, `_layout_<l>_`, `_outputformat_<f>_`,
  `_language_<key>_`, `_role_<r>_`, `_version_<v>_`, e.g. `page._layout_contact_.html`,
  `page._version_v1.0.0_.de.html`. Needed for roles and versions; elsewhere they only make intent
  explicit.
- A subdirectory of `layouts/` is a content path, never a kind: `layouts/section/` targets
  `content/section/`. With `type: misc` in front matter, `layouts/misc/` replaces the top-level
  section in the path (`content/films/action/x.md` -> `layouts/misc/action/`).
- Dot files and temp files in `layouts/` are skipped; a non-hook file in `_markup/` is skipped
  with a warning.

Legacy names still build on v0.172.0 with no warning, even at `--logLevel info`, and map as
follows. Don't mix both styles in one project.

| Legacy | Current |
| --- | --- |
| `_default/{single,list,baseof}.html` | `single.html`, `list.html`, `baseof.html` |
| `index.html` | `home.html` |
| `_default/terms.html` | `taxonomy.html` (list of terms) |
| `_default/taxonomy.html` | `term.html`: same file name, other kind |
| `section/blog.html` | `blog/section.html` |
| `partials/`, `shortcodes/`, `_default/_markup/` | `_partials/`, `_shortcodes/`, `_markup/` |
| `{{ template "_internal/opengraph.html" . }}` | `{{ partial "opengraph.html" . }}` |

The `taxonomy.html` meaning flip is the one that bites when porting a theme file by file.

## Lookup rules (verified in the binary)

The docs table (`templates/lookup-order.md`) ranks custom layout > kind > single/list > output
format > all > language > media type > page path > type, as a strict order. The binary doesn't
follow it (`tpl/tplimpl/templatedescriptor.go`, `isBetter` in `templatestore.go`):

1. A template is a candidate only if every identifier it has matches: a `section.html` never
   renders a page, `page.contact.html` needs `layout: contact`, `page.de.html` only German pages.
2. Within one directory the highest score wins, scores add up: custom layout 6, kind 5, single/list
   4, output format name 4, all 2, media type 1, language/role/version 1 (plus 1 base).
   `page.reader.html` (11) beats `contact.html` (8) for the `reader` output of a `layout: contact`
   page.
3. Hugo walks from `layouts/` down to the page's directory. A deeper template replaces the current
   best unless it is weaker on one of: language/role/version match, layout group (custom layout >
   kind, single, list or all), or format match (named output format > suffix only). Its score is
   ignored.

Scratch-site results (page `content/blog/post.md`):

| Templates present | Winner |
| --- | --- |
| `page.html`, `blog/all.html` | `blog/all.html` (docs say kind wins: wrong) |
| `page.html`, `blog/single.html` | `blog/single.html` |
| `section.html`, `blog/list.html` (section page) | `blog/list.html` |
| `page.de.html`, `blog/page.html` (German page) | `page.de.html` (as documented) |
| `contact.html`, `blog/page.html` (`layout: contact`) | `contact.html` |
| `page.reader.html`, `blog/page.html` (reader format) | `page.reader.html` |
| `all.de.html`, `blog/all.html` (German page) | `all.de.html` |
| same plus root `page.html` | `blog/all.html`: the root winner changed to `page.html` |

The last row shows the ordering is not transitive: adding a root template can change which section
template wins. Keep each override in the directory of the template it overrides, and check with a
marker (`{{ templates.Current.Name }}`) when root language or format variants coexist with section
directories.

- `layout` in front matter is tried first and falls back to the normal lookup when no template
  matches.
- A section with no `section.html`, `list.html` or `all.html` on the path gets `WARN found no layout
  file for "html" for kind "section"` on v0.172.0, exit code 0, and no `index.html`: the page is
  silently missing. Same for any kind. Gate CI with `--panicOnWarning`.
- Partials ignore kind, path, language and output format of the page; `partial "footer.de.html"`
  tries `footer.de.html` then `footer.html`. A partial's own extension picks its format:
  `partial "x.json"` returns a `string`, `partial "x.html"` a `template.HTML`, even from a JSON
  template.
- Template name lookup is case-insensitive (v0.164+): `partial "CASED.HTML"` finds `cased.html`.

## Base templates and blocks

- Hugo applies a base template only when the template contains nothing but `define` actions,
  whitespace and `{{/* */}}` comments. Any other byte (an HTML comment, a stray tag) makes it
  standalone; a standalone template made only of `define`s renders an empty page with no warning.
- `baseof` lookup uses the same rules, but kind and layout identifiers in a base template's name
  match the template file name, not the page: `baseof.section.html` wraps `section.html`, never a
  `list.html` that renders a section. `blog/baseof.html` wraps every template used under `blog/`.
- A template that only defines `main` can't add to `<head>`. Give `baseof.html` an empty
  `{{ block "head" . }}{{ end }}` inside `<head>` and `define "head"` where needed. A standalone
  template (one that doesn't extend `baseof`) brings its own head: robots meta, early theme script,
  CSS, analytics.

## Partials

```go-html-template
{{ partial "card.html" (dict "page" . "label" "Read" "root" $) }}
{{ partialCached "footer.html" . .Section site.Language.Name }}  {{/* variant keys */}}
{{ partial "./item.html" . }}  {{/* relative to the calling partial (v0.167+) */}}
```

- `partialCached NAME CONTEXT [VARIANT...]`: the first call per name + variants (per site) is
  cached and reused even when the context differs. The partial can't see the variants. Concurrent
  first calls may run it more than once, so no side effects.
- A partialCached partial that calls itself through `partialCached` fails with "circular call stack
  detected" whatever the variants; recurse with `partial`. `templates.Defer` inside a partialCached
  partial, directly or transitively, fails the build (v0.162+).
- `./` and `../` only work from a partial; from any other template or outside `_partials/` it is a
  build error ("relative partial path ... can only be used from within a partial").
- Inline partials: `{{ define "_partials/x.html" }}...{{ end }}` in any template, registered
  globally.
- `templates.Exists "_partials/headers/x.html"` takes the path from `layouts/`, extension included.

### return (v0.166+)

- `return` follows flow control: any number, inside `if`/`range`, executed only when reached. A bare
  `{{ return }}` stops any template (page, shortcode, hook); execution continues in the caller.
- `return VALUE` only in partials. Elsewhere: "return with a value is only supported in partials".
  Returning a value discards anything the partial printed before it.
- `{{ return $x | upper }}` fails: "return must be the last command in a pipeline". Write
  `{{ return upper $x }}` or assign first.
- A partial with no `return` returns `template.HTML` (or `string` for plain-text formats).

### Decorators and inner (v0.154+)

Calling a partial with `with` makes it a wrapper; `templates.Inner` (alias `inner`) renders the
caller's block, zero or more times, with the given context.

```go-html-template
{{ with partial "components/grid.html" (dict "items" site.RegularPages) }}
  <a href="{{ .RelPermalink }}">{{ .LinkTitle }}</a>
{{ end }}

{{/* layouts/_partials/components/grid.html */}}
<ul>{{ range .items }}<li>{{ templates.Inner . }}</li>{{ end }}</ul>
```

- The block is a new scope: outer variables are invisible, so pass data through the context. Inside
  the block `.` is whatever the partial passed to `inner`. See `templates/partial-decorators.md`.

### try

```go-html-template
{{ with try (resources.GetRemote $url) }}
  {{ with .Err }}{{ warnf "%s" . }}
  {{ else with .Value }}<img src="{{ .RelPermalink }}" alt="">{{ end }}
{{ end }}
```

`try` turns an error into `.Err` (string) and `.Value`; inside the `with`, `.` is the TryValue, use
`$` for the page. A 404 from `GetRemote` is no error: `.Value` is nil.

## Shortcodes

- `{{< sc >}}` runs after Markdown rendering: output is spliced in as HTML, `.Inner` is raw text
  (use `.Inner | .Page.RenderString`), headings inside don't reach `.TableOfContents`. `{{% sc %}}`
  runs before Goldmark: output is parsed as Markdown, headings join the TOC. Use `{{% %}}` for a
  shortcode that produces a link or image destination, since hooks only see a placeholder for
  `{{< >}}`.
- Order: all `{{% %}}` calls, then Markdown, then `{{< >}}` calls; nested shortcodes render inside
  out, the parent gets the rendered children as `.Inner`.
- `.Get "name"` or `.Get 0`; one call can't mix named and positional (`.IsNamedParams` to support
  both). `.Params` is a map or a slice. Arguments are scalars only; quote values with spaces, use
  backticks for multiline. `.InnerDeindent` strips indentation (shortcodes inside list items).
- Also `.Page`, `.Parent` (enclosing shortcode, for nesting), `.Ordinal`, `.Name`, `.Position` (for
  `errorf "... %s" .Position`), `.Store`. `.Page.HasShortcode "x"` in `baseof` loads assets
  conditionally.
- A `.txt` shortcode only renders in HTML output through `{{% %}}`. Non-HTML output formats use
  `sc.rss.xml` if present, else the HTML one.
- Inline shortcodes (`{{< x.inline >}}`) need `enableInlineShortcodes = true`.
- Embedded: `details`, `figure`, `highlight`, `instagram`, `param`, `qr`, `ref`, `relref`, `vimeo`,
  `vimeo_simple`, `x`, `x_simple`, `youtube`. `gist`, `twitter`, `tweet`, `twitter_simple` are
  build errors (v0.156+); `comment` warns. Use `x` for posts on X.
- v0.171.1+: with `unsafe = false`, `{{< >}}` output that lands inside an HTML tag (a Markdown link
  destination or title) is HTML-escaped and a dangerous URL becomes `#ZgotmplZ`:
  `[d]({{< param foo >}})` with `javascript:` gives `href="#ZgotmplZ"`. `ref` and plain URLs are
  unaffected. With `unsafe = true` nothing is escaped, including raw `<span title="{{< x >}}">`.

## Render hooks

`layouts/_markup/render-<kind>.html`, selected with the normal lookup (kind, layout, output format,
language, path, `type`): `render-link.rss.xml`, `docs/_markup/render-image.html`.

| Hook | Variants by type | Key fields |
| --- | --- | --- |
| `render-link` | | `Destination`, `Text` (HTML), `PlainText`, `Title` |
| `render-image` | | as link plus `IsBlock`, `Attributes` |
| `render-heading` | | `Level`, `Anchor`, `Text`, `PlainText`, `Attributes` |
| `render-codeblock` | `-mermaid`, `-go-html-template` | `Type`, `Inner`, `Options`, `Attributes` |
| `render-blockquote` | `-alert`, `-regular` | `Type`, `Text`, `AlertType`, `AlertTitle` |
| `render-table` | | `THead`, `TBody` (cells: `Alignment`, `Text`), `Attributes` |
| `render-passthrough` | `-block`, `-inline` | `Type`, `Inner`, `Attributes` (block only) |

- Every hook has `Page`, `PageInner` (the included page under `RenderShortcodes`; resolve links and
  resources against it), `Ordinal` and `Position` (all hooks v0.160+; `Position` is costly, call it
  only when logging).
- Link and image hooks render inline: trim with `{{-`/`-}}` and end the file with
  `{{- /* chomp */ -}}`, or a newline becomes a space before the next comma.
- `IsBlock` and a `figure` image hook need
  `markup.goldmark.parser.wrapStandAloneImageWithinParagraph = false`; `Attributes` on images and
  blocks need `parser.attribute.block = true`.
- Embedded link and image hooks: `renderHooks.{link,image}.useEmbedded` is `fallback` by default for
  every project (v0.171+; `auto` is an alias): used unless the project or a module has its own hook.
  `always` forces it over yours, `never` disables it. The link hook resolves a destination to a
  page, then a page resource, then a global resource (`/p.md#h` -> `/p/#h`); the image hook to a
  page resource, then a global resource, with no processing. Neither warns on a miss.
- URL safety of the embedded hooks: `javascript:`, `vbscript:`, `file:` and `data:` become
  `#ZgotmplZ` (images keep `data:` PNG, GIF, JPEG and WebP); `mailto:`, `tel:`, `sms:` pass
  (v0.172 allows safe non-HTTP schemes). Goldmark without hooks escapes dangerous URLs since
  v0.159.2. A custom hook is your responsibility: `href="{{ .Destination }}"` turns `tel:` into
  `#ZgotmplZ` (html/template only trusts http, https, mailto), and `| safeURL` passes
  `javascript:` too. Allowlist schemes with `urls.Parse` before `safeURL`.
- A user table hook wins over the embedded one (v0.167+). The embedded code block hook only handles
  `goat`, and wins over your generic `render-codeblock.html` for `goat` blocks.
- With no passthrough hook, passthrough content is HTML-escaped unless `unsafe = true` (v0.170+).
- Code block hook default rendering: `{{ transform.HighlightCodeBlock . }}`; guard unknown
  languages with `transform.CanHighlight .Type`. Mermaid: `{{ .Inner | htmlEscape | safeHTML }}` in
  `<pre class="mermaid">`, and set a page flag with `.Page.Store.Set` to load the script.
- A hook that sets `.Page.Store` is read reliably in `baseof` only after `{{ $noop := .Content }}`.

## Embedded templates

`{{ partial "<name>.html" . }}` with `opengraph`, `schema`, `twitter_cards`, `pagination`,
`google_analytics`, `disqus`. Override by copying the source to `layouts/_partials/<name>.html`.
`rss.xml`, `sitemap.xml`, `sitemapindex.xml`, `robots.txt` (`enableRobotsTXT = true`), `alias.html`
and `404.html` are overridden at the root of `layouts/`. See `templates/embedded.md`.

- `opengraph` and `twitter_cards` read `.Description` (fallback `.Summary`, then
  `params.description`), front matter `images` (page resources, then global resources), else a
  resource matching `*feature*`, `*cover*`, `*thumbnail*`, else `params.images[0]`; X handle from
  `params.social.twitter`. `og:type` is `article` for regular pages, `website` otherwise.
- Override when the defaults are wrong for the site: real image dimensions, a Markdown title
  (`markdownify | plainify`), JSON-LD instead of `schema`'s microdata, or analytics other than GA4.
  `google_analytics` respects Do Not Track by default (`privacy.googleAnalytics.respectDoNotTrack`).

## Go and html/template gotchas

- html/template escapes by context. Partials that render HTML return `template.HTML`, printed as
  is in element content, but in an attribute it gets its tags stripped:
  `srcdoc="{{ $msg }}"` gives `Hello x`. `{{ $msg | string }}` gives the escaped markup.
- `ZgotmplZ` means an unsafe value in a URL, CSS or attribute-name context: `href="{{ "tel:1" }}"`
  -> `#ZgotmplZ`, `style="color: {{ "red;}" }}"` -> `ZgotmplZ`. Fix the value or, for trusted
  input only, `safeURL`, `safeCSS`, `safeHTMLAttr` (whole `name="value"`: `{{ printf "%s=%q" $k $v
  | safeHTMLAttr }}`), `safeJS`, `safeHTML`. Never on front matter you don't control.
- Inside `<script>`, `{{ .Title }}` prints a JSON string with quotes (`"Home"`) and a dict prints
  as a JSON object: don't add quotes or `jsonify`.
- `jsonify` in an attribute escapes `"` as `&#34;` with double or single quotes alike; the browser
  decodes it, so `JSON.parse(el.dataset.x)` works either way.
- `{{ else with }}` only follows `with` (or another `else with`); after `if` it is a parse error
  ("unexpected <with>"). Inside `with`/`range`, `.` is rebound; `$` is the template's context. In a
  partial `$` is the partial's context, not the page.
- `range ... else` for empty collections; `break` and `continue` work. `$x =` reassigns an outer
  variable from inside `range`/`with`/`if`; `$x :=` there declares a new one that vanishes at
  `end`.
- `{{-` and `-}}` trim whitespace and need the space; `{{-3}}` is a number.
- `printf "%q"` quotes for attributes and JS; `printf "%T"` shows a type (`template.HTML`, `int`).
- Comparisons: `eq 1 1.0`, `in (slice 1 2) 1.0` are true (v0.167+); `eq "1" 1` is false (no
  string to number). `in "hello" "ell"` is a substring test. `eq`, `ne`, `in`, `uniq` (v0.170) and
  `intersect` (v0.171) compare `time.Time` by instant across time zones. Argument order is
  `in COLLECTION VALUE`.
- `with` treats `0`, `""`, `false`, empty slices and maps and nil as false: `{{ with .Params.n }}`
  skips `n: 0`. Use `isset .Params "n"` for presence.
- `plainify`, `emojify` (v0.169) and `truncate` (v0.171) return `string` for string input, so their
  output is escaped. Pipe through `safeHTML` only for trusted input.
- Markdown in front matter (an italic species name in a title) renders only through
  `{{ .Title | markdownify }}`. In attributes, meta tags and analytics properties use
  `{{ .Title | markdownify | plainify | truncate 160 }}`, or the asterisks leak.

## Page and collection methods

- Reserved front matter through `.Params` is deprecated (v0.169+, WARN at default log level):
  `.Title`, `.Date`, `.Description`, `.Draft`, `.Lastmod`, `.PublishDate`, `.ExpiryDate`,
  `.Keywords`, `.Layout`, `.LinkTitle`, `.Slug`, `.Type`, `.Weight`, `.TranslationKey`, and
  `.RawSummary` for `summary`. Same in `where` and `sort`: `where $p "Title" ...`, not
  `"Params.title"` (that form doesn't always warn). `.Param "description"` and
  `.Pages.ByParam "weight"` are deprecated the same way: `.Description | default site.Params.x`,
  `.ByWeight`. Custom fields stay in `.Params`.
- `.IsBranch` (or `not .IsPage`) replaces `.IsNode` (deprecated v0.163). `hugo.Data`, `hugo.Sites`
  replace `site.Data`, `.Site.Sites` (v0.156); `Site.AllPages`, `Site.Languages`,
  `Site.BuildDrafts` are deprecated.
- `.Pages` = regular pages plus child sections of this section; `.RegularPages` = regular pages of
  this section only, not subsections; `.RegularPagesRecursive` = all regular pages below. On the
  home page `.RegularPages` is only root-level pages; `site.RegularPages` is every regular page.
- `where site.Pages "Section" "blog"` includes `blog/_index.md` and subsection pages: add
  `.IsPage` or start from `site.RegularPages` when only articles qualify.
- `where` operators: `eq` (default), `ne`, `lt`, `le`, `gt`, `ge`, `in`/`not in` (field in a
  slice), `intersect` (slice field shares an element, e.g. tags), `like` (regex). Types must match:
  `"123"` vs `123` never matches. `"Params.x" "ne" nil` = field present. A quoted or YAML/JSON date
  is a string and never matches a `time.Time`. Portable: `where site.RegularPages "Section" "in"
  site.MainSections`.
- `sort $p "Params.weight" "desc"` (items lacking the key fixed v0.170), `first 5`, `after 5`,
  `.GroupByDate "2006"`, `.GroupByParam "x"`, `.ByWeight`, `.Reverse`; `$p.IndexOf .` (v0.166+).
- `.Store` (also `site.Store`, `hugo.Store`, `newScratch` for local) survives rebuilds in
  `hugo server`. `.Scratch` still runs in v0.172.0 without warning but is gone from the docs; use
  `.Store`.
- `.Render "_views/card" $ctx` takes an optional context (v0.166+), sub paths allowed (v0.164+), and
  errors when the view is missing (v0.164+).
- `.OutputFormats.Get "X"` returns the format whenever the page has it, and a cascade that adds an
  output format makes it non-nil on every targeted page. Never use it as a feature guard; guard on
  the data the feature needs (`{{ with .Params.pdf }}`). `.OutputFormats.Canonical` (v0.154.4+)
  gives the `rel="canonical"` format, for `<link rel=canonical>`.
- `reflect.IsPage`, `IsSite`, `IsResource`, `IsImageResource`, `IsImageResourceProcessable`,
  `IsMap`, `IsSlice` (v0.154+) identify what a partial was given.
- `.Content` is the full rendered body, `.ContentWithoutSummary` drops a manual or automatic summary
  (same as `.Content` when the summary is in front matter), `.Summary` is `template.HTML`. For meta
  tags: `.Description | default (.Summary | plainify) | truncate 160`.
- `.TableOfContents` renders the configured TOC; `.Fragments.ToHTML 2 3 false` picks levels;
  `.Fragments.Identifiers.Contains "h"` validates `#h` in a link hook.
- When a front matter field is read in several templates, grep templates and content for its exact
  name: a `numero` vs `number` mismatch fails silently. When fixing one template, grep its siblings
  and output-format variants for the same pattern.

## Debugging templates

- `{{ templates.Current.Name }}` (or `.Filename`, `.Ancestors`, `.Base`) prints which template
  rendered; the fastest way to settle a lookup question.
- `<pre>{{ debug.Dump . }}</pre>` for maps and slices, `printf "%T"` for types,
  `debug.VisualizeSpaces` for stray whitespace.
- `warnf` logs each unique message once (add `math.Counter` to see all); `warnidf "id" ...` can be
  silenced with `ignoreLogs = ['id']`; `errorf` fails the build after rendering, `erroridf` likewise
  with an id. Put `.Position` in shortcode and hook messages.
- `hugo --printUnusedTemplates` lists templates nothing selected, catching a misnamed override.
  `--templateMetrics --templateMetricsHints` finds slow partials worth `partialCached`.
