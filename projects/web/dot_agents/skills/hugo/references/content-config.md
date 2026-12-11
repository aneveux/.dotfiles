# Content and configuration

Content model, front matter, URLs, collections, multilingual and the sites matrix, configuration
and merging, mounts, output formats, markup, security and built-in search, for Hugo v0.172.0.

## Project structure

- `content/`, `layouts/`, `assets/` (Hugo Pipes inputs), `static/` (copied verbatim), `data/`,
  `i18n/`, `archetypes/` are mounts of one unified file system (`hugo config mounts`); a project
  file at the same relative path overrides a theme's. Never hand-edit `public/` or `resources/`.

## Content organization

- Leaf bundle: a directory with `index.md`, kind `page`, no descendant pages at any depth; every
  other file in it, Markdown included, is a resource. Branch bundle: `_index.md`, kind `home`,
  `section`, `taxonomy` or `term`; its other content files are pages. A top-level directory is a
  section even without `_index.md`, a nested one only with it.
- A Markdown file next to `index.md` is a resource (type `page`), never a page: `.Resources.Get
  "edito.md"` gives `.Title`, `.Params` (its `params:` plus custom top-level keys) and `.Content`
  (rendered, typographer applied). Not published, not in `site.Pages`. Checked on v0.172.
- `content/index.md` turns the home page into a leaf bundle: every other content file becomes its
  resource and `site.RegularPages` is empty. Hugo only warns ("Using index.md in your content's
  root directory..."). Use `content/_index.md`.
- Headless bundle: `build: {list: never, render: never, publishResources: false}`, read with
  `site.GetPage` (it returns pages whatever their build options). `headless: true` only sets `list`
  and `render`: the bundle's files are still published (checked on v0.172).
- `content/tags/blue.md` is a regular page; a term page needs `content/tags/blue/_index.md`.
- Resources: `.Resources.Get "a.jpg"` (exact path), `.GetMatch "*.jpg"` (first match), `.Match
  "img/*"` (all), `.ByType "image"`; globs are case-insensitive, relative to the bundle. Front
  matter `resources: [{src: "*.pdf", name: "doc-:counter", title: "Doc #:counter", params: {...}}]`
  applies in order: first match wins for `name` and `title`, `params` of all matches merge. Put
  the most specific `src` first; `Get` and `Match` then accept the new `name`.
- URL paths come from file names: spaces -> `-`, most punctuation dropped, lower-cased unless
  `disablePathToLower`; `removePathAccents = true` maps `Ça va` to `ca-va`. Resource names and `url`
  are not sanitized (`Team Photo.jpg` -> `Team%20Photo.jpg`).
- `#` is stripped from published names (v0.171+): `content/docs/c#.md` -> `/docs/c/` on v0.172,
  although the table in `content-management/organization.md` still shows `/posts/c%23/`.
- A leading `_` means nothing outside `_index.*` and `_content.gotmpl`: `content/_draft.md`
  publishes to `/_draft/` (checked on v0.172). Exclude with `ignoreFiles` or a mount `files` filter.

## Front matter

- Delimiters pick the format: `---` YAML, `+++` TOML, `{` JSON. One format per project.
- YAML is goccy/go-yaml since v0.152 (YAML 1.2): unquoted `yes`, `no`, `on`, `off`, `y`, `n` are
  strings. Anchors, aliases and `<<:` merge keys work (all checked on v0.172). PyYAML in Python
  tests reads YAML 1.1 and disagrees: write `true`/`false`.
- Reserved: `aliases build cascade date description draft expiryDate headless isCJKLanguage
  keywords lastmod layout linkTitle markup menus outputs params publishDate resources sitemap
  sites slug summary title translationKey type url weight`, aliases `unpublishdate`, `modified`,
  `pubdate`, `published`, `menu`, plus every taxonomy name. Custom fields go under `params:`.
- Read reserved fields through methods (`.Title`, `.Date`, `.Description`, `.Draft`, `.Lastmod`,
  `.Slug`, `.Type`, `.Weight`, `.Keywords`, `.LinkTitle`, `.RawSummary`...). `.Params.title`,
  `where ... "Params.title"` and `ByParam "title"` warn as deprecated since v0.169, unless the
  value was set under `params:`.
- `kind`, `lang`, `path` in front matter (deprecated v0.144) are ignored on v0.172 with no message;
  they only land in `.Params`. `_build` is gone: `build`.
- `build`: `list = always | local | never` (`local`: only the parent's `.Pages`), `render = always
  | link | never` (`link`: URL, no file; `never`: no file, out of every collection),
  `publishResources = false` (a resource is published only when a template calls its
  `Permalink`, `RelPermalink` or `Publish`).
- Unlisted page reachable by URL: `build: {list: never}`, `sitemap: {disable: true}` (also
  `changefreq`, `priority`) and a `params.robots: noindex` the head partial reads. On v0.172,
  `list: never` alone already keeps the page out of the sitemap (checked); `sitemap.disable` is what
  takes a listed page out.

### Cascade

```toml
[[cascade]]
  outputs = ['html', 'reader']           # any front matter key, not only params
  [cascade.params]
    color = 'red'
  [cascade.target]
    path = '{/numeros,/numeros/**}'      # '/numeros/**' alone misses the section page
    environment = 'production'
    sites.matrix.languages = ['fr']      # v0.153+, replaces target.lang
```

- `cascade._target` is a build ERROR on v0.172 (deprecated v0.156, removed). Use `target`.
- A page's own front matter beats a closer ancestor's cascade, which beats a farther one. Config
  `cascade` (`configuration/cascade.md`) avoids repeating it in each language's `_index.md`.
- Glob engine v1.0 (v0.166+): `**` crosses `/`, but `**/x` needs the literal `/` (no match for a
  bare `x`) and `a/**/b` misses `a/b`: write `{**/,}x`. An unclosed `{` or empty `[]` is a syntax
  error, `\` escapes. Same engine for mount `files`, `keepFiles`, segments, deployment matchers.

### Dates

- Parsable: `2026-06-29`, `2026-06-29T10:00:00`, with `Z`, `+02:00` or `+0200`, and `29 Jun 2026`.
  No offset -> `timeZone` (e.g. `'Europe/Paris'`, per language allowed), else UTC.
- Defaults, from `hugo config`:

  ```toml
  [frontmatter]
    date        = ['date', 'publishdate', 'pubdate', 'published', 'lastmod', 'modified']
    publishdate = ['publishdate', 'pubdate', 'published', 'date']
    lastmod     = [':git', 'lastmod', 'modified', 'date', 'publishdate', 'pubdate', 'published']
    expirydate  = ['expirydate', 'unpublishdate']
  ```

  With `enableGitInfo = true` the Git author date beats a hand-written `lastmod`: move `'lastmod'`
  first if editors set it. In CI, Git dates need a full clone (`fetch-depth: 0`). Other tokens:
  `:filename` (`2026-06-29-slug.md` or `YYYY-MM-DD-HH-MM-SS`, v0.148+; sets the slug when it
  wins), `:fileModTime` (meaningless after a checkout), `:default`.
- `.Date` feeds RSS, sitemap and JSON-LD: keep the real publication date and put display labels
  (`date_label: "Juin 2026"`) in a param. Future `publishDate` and past `expiryDate` hide a page
  unless `--buildFuture` / `--buildExpired`.

## URLs

- `slug` replaces the last segment. On a section, taxonomy or term page it also applies to every
  descendant and its resources (v0.167+): `products/_index.md` with `slug: shop` gives `/shop/` and
  `/shop/tv/`. A matching permalink pattern beats an inherited slug.
- `url` replaces the whole path, is not sanitized, does not cascade, beats `slug`. Multilingual:
  `url: /about` skips the language prefix, `url: about` keeps it.
- A title with `/` gives a one-segment slug (v0.166+): `Watch/listen to this` -> `:slug` =
  `watch-listen-to-this` (checked on v0.172).
- Permalinks: map form `[permalinks.page] posts = '/:year/:slug/'` (per top-level section, also
  `section`, `taxonomy`, `term`), or the array form with page matchers (v0.161+, first match wins,
  a final entry without `target` is the fallback):

  ```toml
  [[permalinks]]
    pattern = '/blog/:year/:month/:slug/'
    target = { path = '/articles/**', kind = 'page' }
  ```

  Tokens: `:year :month :monthname :day :weekday :yearday :section :title`, `:sections` with
  slices (`:sections[1:]`, `:sections[last]`), `:sectionslug(s)` (v0.149+, slug else title),
  `:slug` (slug else title), `:contentbasename`, `:slugorcontentbasename` (v0.144+), Go layouts
  (`:06`). `:filename` and `:slugorfilename` are deprecated.
- Aliases: a leading `/` is site-relative since v0.155 (language, role, version prefix added);
  otherwise page-relative, `../` allowed. The embedded alias page is a meta refresh plus canonical,
  no `noindex` since v0.149, written only for formats with `isHTML` and `permalinkable`. Two
  aliases on one path, or an alias over a page, produce whichever wins the race:
  `--printPathWarnings --panicOnWarning` in CI catches both (alias-over-page since v0.171). For
  server redirects, generate `_redirects` or nginx rules from `.Aliases` and set `disableAliases`.
- `uglyURLs = true` or per section (`[uglyURLs] books = true`).
- Don't enable `relativeURLs` or `canonifyURLs`: post-render search and replace that also rewrites
  content, and `canonifyURLs` is marked legacy. Use `.RelPermalink`, `relURL`, `absURL`.

## Summaries, menus, taxonomies, pagination, related

- Summary precedence: `<!--more-->` on its own line > front matter `summary` (Markdown rendered,
  no shortcodes, no `<p>`) > automatic (`summaryLength`, default 70 words, paragraph boundary,
  extended past an open list or blockquote since v0.167). `.Truncated` says if there is more.
- Menus: `pageRef` (logical path, resolved like `GetPage`, per language) for internal entries,
  `url` for external ones only. `.IsMenuCurrent` and `.HasMenuCurrent` need front matter entries
  or `pageRef`. Front matter `pre`/`post` are HTML-escaped since v0.169 (warning
  `warning-menu-pre-post-html-escaped`) unless `allowContent` allows `text/html`; config entries
  stay raw. `sectionPagesMenu = 'main'` adds top-level sections.
- Taxonomies: defaults `tags`, `categories`; a `[taxonomies]` table replaces both (checked).
  No taxonomies: `disableKinds = ['taxonomy', 'term']`. `.GetTerms "tags"` returns term pages,
  `.Params.tags` the raw strings.
- Pagination: `[pagination] pagerSize = 10, path = 'page'`. Root `paginate` and `paginatePath`
  (removed v0.156) are ignored silently on v0.172. `.Paginate`/`.Paginator` is computed once per
  page and cached: a second call with another collection returns the first result.
- Related: `[related]` with `threshold`, `includeNewer`, `toLower` and `[[related.indices]]`
  (`name`, `weight`, `type = 'basic' | 'fragments'`, `pattern` for dates); declaring it replaces
  the default `keywords` and `date` indices (checked). `tokenize = true` plus `minTokenLength`
  (v0.166+) indexes the words of a string param such as `title`.

## Content adapters and data

- `content/<section>/_content.gotmpl` adds pages at build time:

  ```go-html-template
  {{ with try (resources.GetRemote "https://example.org/books.json") }}
    {{ with .Err }}{{ errorf "%s" . }}{{ else with .Value }}
      {{ range . | transform.Unmarshal }}
        {{ $.AddPage (dict "path" .slug "title" .title "kind" "page"
          "dates" (dict "date" (time.AsTime .date)) "params" (dict "tags" .tags)
          "content" (dict "mediaType" "text/markdown" "value" .summary)) }}
      {{ end }}
    {{ end }}
  {{ end }}
  ```

- Taxonomies go in `params`; `path` has no leading `/` and no `..` (rejected since v0.171.1).
  `.AddResource` takes `path` and `content` (a string, or a resource, published from the site
  root). `.Site.Pages` is not available yet. It runs once, for the first site of the matrix:
  `.EnableAllLanguages` or `.EnableAllDimensions`, `.Store` to share state. It can create the home
  page (v0.148+). `text/html` content from an adapter fails the build on `security.allowContent`
  (checked on v0.172).
- Data files (`data/**/*.{toml,yaml,json,xml,csv}`) via `hugo.Data.<dir>.<file>.<key>` (v0.156+;
  `site.Data` deprecated); module data merges in.
- `transform.Unmarshal` on a resource (cached) or a string; CSV options `delimiter`, `comment`,
  `lazyQuotes`, `targetType = slice | map` (v0.146.7+), and `format` (v0.149+) for extensionless
  input. `resources.GetRemote` replaces `getJSON`/`getCSV` (removed v0.156); it is gated by
  `security.http` below, the rest is in `assets.md`.

## Multilingual and the sites matrix

- Since v0.153 a site is one combination of language, version and role, each a dimension with
  `weight` ordering. Languages:
  `[languages.fr] locale = 'fr-FR', label = 'Français', direction = 'ltr', weight = 1`.
  `languageCode`, `languageName`, `languageDirection` and `.Site.LanguageCode` are deprecated
  (v0.158): `.Site.Language.Locale`, `.Language.Label`, `.Language.Direction`.
- `defaultContentLanguageInSubdir = true` publishes the default language under `/fr/`; otherwise
  Hugo writes `/fr/` as a redirect to `/`. `disableDefaultSiteRedirect` (v0.154.5+) turns that
  redirect off for language, role and version; `disableDefaultLanguageRedirect` is deprecated in
  v0.172 (INFO only).
- Versions and roles: `[versions."v1.0.0"]`, `defaultContentVersion(InSubdir)`; `[roles.member]`,
  `defaultContentRole(InSubdir)`. See `configuration/versions.md`, `configuration/roles.md`.
- Assign content by file name: `about.de.md` (lower-case key, `about.en-us.md`), or (v0.161+)
  `about._language_de_.md`, `about._role_member_.md`, `about._version_v1.0.0_.md`, combinable. The
  file-name identifier beats the mount since v0.171, a fix for role resources leaking to every
  role. Or front matter / mounts / cascade and permalink targets, with glob slices:
  `[sites.matrix] languages = ['fr', 'en'], versions = ['! v1.2.3', 'v1.*.*']`, and
  `[sites.complements]` to fill another site's gaps with this content.
- Templates: `.Translations` (other languages), `.AllTranslations` (with self), `.Rotate
  "language" | "version" | "role"` (v0.153+, with self, by weight), `hugo.Sites` (`.Site.Sites`
  deprecated v0.156), `.Site.IsDefault`, `hugo.IsMultilingual`. Pages are translations when their
  logical paths match, or via `translationKey`.
- Shared resources (no language in the name) of Markdown pages publish once, with the default
  language, in single-host projects.
- i18n: `i18n/fr-FR.toml` or `i18n/fr.toml`, looked up by locale, key, then the default language's
  locale and key. `T "key"`, `T "key" 3` for plurals. `--printI18nWarnings` prints
  `i18n|MISSING_TRANSLATION|fr|key` only for keys missing from every table: falling back to the
  default language is silent (checked on v0.172).

## Configuration

- `hugo.toml`, `hugo.yaml` or `hugo.json` (that precedence), or `config/_default/` then
  `config/<environment>/` (environment wins; files may be split per category, `params.toml`,
  `menus.fr.toml`; `cascade` and `permalinks` files must repeat the key). No config at all builds
  since v0.167 with `baseURL = 'https://example.org/'`: always set `baseURL`.
- `hugo --config a.toml,b.toml`: later wins, tables merge key by key, lists are replaced whole.
  Checked on v0.172: one `[[module.mounts]]` in `b.toml` replaced the whole mount list of `a.toml`.
  Repeat every mount and cascade entry in the extra file.
- Theme and module config merges per category through `_merge` (`none`, `shallow`, `deep`).
  Defaults: `params` deep; `menus`, `mediaTypes`, `outputFormats`, `search` shallow; everything else
  (`markup`, `security`, `outputs`, `permalinks`, `cascade`) none. A root `_merge = 'deep'`
  (v0.147+) changes the default everywhere: trusted modules only. Slices never merge. Themes'
  `module.replacements` are ignored (v0.168).
- Env vars: `HUGO_BASEURL`, `HUGO_ENABLEGITINFO`. `_` nests: `HUGO_PARAMS_API_KEY` sets
  `params.api.key`. For an underscore in a key, the character after `HUGO` is the delimiter:
  `HUGOxPARAMSxAPI_KEY` sets `params.api_key` (both checked). Precedence: defaults < config and
  modules < env vars < flags (flags over env since v0.170, `--environment` included).
- `hugo config` (TOML, lower-cased keys, zero values hidden unless `--printZero`), `--format json`,
  `hugo config mounts`: check the effective value before trusting a default.
- Custom settings live under `[params]` (`site.Params.x`); unknown root keys are not exposed.
- `[build.cleanDestinationDir] enable = true` (v0.167+, replaces the root key, same flag). Its
  `keepFiles` (default `{**/,}.{git,gitignore,gitattributes}`) and `keepDirs` (`{**/,}.*`) replace
  the defaults: repeat them when adding `CNAME`.
- `enableRobotsTXT` defaults to false; `disableKinds` takes `404 home page robotstxt rss section
  sitemap taxonomy term`. Default outputs: `html` + `rss` for home, section, taxonomy, term, `html`
  for pages; no section feeds: `[outputs] section = ['html']`.
- `privacy` and `services` only drive embedded templates: `services.googleAnalytics.id`,
  `services.disqus.shortname`, `services.rss.limit`, `services.x.disableInlineCSS`,
  `privacy.youtube.privacyEnhanced`, `privacy.{vimeo,x,instagram,disqus,googleAnalytics}`.

## Module mounts

- Declaring any project mount for a component drops that component's default mount. Checked on
  v0.172: mounting `extra` to `assets/extra` made `resources.Get "css/main.css"` nil. Re-declare it:

  ```toml
  [[module.mounts]]
    source = 'assets'
    target = 'assets'
  [[module.mounts]]
    source = 'brand/logos'
    target = 'assets/logos'
  ```

  In a module, any mount drops all its defaults. Don't combine mounts with `assetDir`,
  `contentDir` and the other `*Dir` keys.
- `files` (v0.153+) replaces `includeFiles`/`excludeFiles`: a glob slice relative to the source,
  `'! drafts/**'` excludes. `**/*.md` misses a top-level `a.md`, and on v0.172 a comma inside braces
  fails here ("glob: syntax error ... unclosed `{`" for `{**/,}*.md` and `{a,b}.md`), although it
  works in cascade targets and `keepFiles`. Use separate entries: `files = ['*.md', '**/*.md']`.
- Project mounts may be absolute or symlinks; module mounts must stay inside the module, except
  `node_modules/...`, looked up in the module then the project (v0.152.2+). Symlinked mount roots in
  modules are dropped (v0.166).
- Modules need Go and Git: `hugo mod init`, `[[module.imports]] path = '...'` with `version`
  (v0.150+, a Go version query), `hugo mod get -u`, `hugo mod tidy`, `hugo mod vendor` (`_vendor/`
  wins over the network). `module.replacements` for local work, project only.

## Output formats and media types

```toml
[outputFormats.Reader]
  mediaType = 'text/html'
  baseName = 'index'
  path = 'lire'
  isHTML = true          # LiveReload, aliases
  notAlternative = true  # not in .AlternativeOutputFormats
```

- `path` is root-relative: `/numeros/n1/` gets `/lire/numeros/n1/`, never `/numeros/n1/lire/`
  (checked on v0.172); the nested form needs a real sub-page or a server rewrite. Template
  `page.reader.html`. In it `.RelPermalink` is the HTML URL unless `permalinkable = true`: use
  `(.OutputFormats.Get "reader").RelPermalink`.
- Other keys: `isPlainText` (text/template, no escaping, partials return `string`; for JSON, CSV,
  `llms.txt`), `permalinkable`, `noUgly`, `ugly`, `root`, `rel`, `protocol`, `weight`. A new suffix
  needs a media type first: `[mediaTypes.'application/atom+xml'] suffixes = ['atom']`.
- Assign per kind (`[outputs] page = ['html', 'reader']` replaces that kind's list), per page in
  front matter, or per subtree with cascade. An undefined format name is an error.
- `.AlternativeOutputFormats` for `<link rel="alternate">`, `.OutputFormats.Canonical`.
- Since v0.171 `robots.txt`, `sitemap.xml` and `sitemapindex.xml` are picked by output format
  (`layouts/robots.txt`, not `all.txt`), and a suffix-only template like `list.xml` serves every
  format with that suffix.

## Markup

- `markup.goldmark.renderer.unsafe = true` renders raw HTML in Markdown (otherwise `<!-- raw HTML
  omitted -->`): only when every author is trusted and reviewed. Separately,
  `security.allowContent` gates whole formats: `text/html` content (`.html` files, adapter HTML)
  denied since v0.162, `text/org` since v0.166; opt in with a regex list.
- The typographer only touches Markdown. Strings in templates, data files and `site.Params` print
  as typed: checked on v0.172, `"quoted"` from `data/x.toml` kept straight quotes, the same text
  through `markdownify` got the configured ones. French quotes:

  ```toml
  [markup.goldmark.extensions.typographer]
    apostrophe = '&rsquo;'
    leftDoubleQuote = '&laquo;&nbsp;'
    rightDoubleQuote = '&nbsp;&raquo;'
  ```

  It adds no space before `: ; ! ?`: type U+00A0 in the source.
- Extensions: `footnote` (`enable`, `backlinkHTML`, `enableAutoIDPrefix` for unique IDs when
  several pages render on one, v0.151+); `extras` (`==mark==`, `++ins++`, `H~2~O` needs
  `strikethrough = false`); `passthrough` for LaTeX, HTML-escaped when no passthrough render hook
  exists (v0.170+, unless `unsafe`); `parser.attribute.block = true` for `{.class}` on blocks
  (headings have it by default); `parser.autoDefinitionTermID` gives `dt` IDs.
- Heading IDs: `autoIDType = 'github' | 'github-ascii' | 'blackfriday'` (also `anchorize`), or
  `## Title {#id}`. TOC: `[markup.tableOfContents] startLevel = 2, endLevel = 3, ordered`.
- `[markup.highlight]`: `noClasses = true` by default (inline styles; CSS classes in `assets.md`),
  `lineNos = true | false | 'inline' | 'table'` (v0.156+), `guessSyntax`, `style`.
- Embedded link and image render hooks: `useEmbedded = 'fallback'` by default since v0.171, used
  only when the project has none. Hook templates are in `templates.md`.

## Security config

- Threat model: templates, config and imported modules are trusted, content (front matter
  included) is not. Defaults, from `hugo config`:

  ```toml
  [security]
    allowContent = ['! ^text/html$', '! ^text/org$']
    enableInlineShortcodes = false
    exec.allow = ['^(dart-)?sass$', '^go$', '^git$', '^node$', '^postcss$']
    funcs.getenv = ['^HUGO_', '^CI$']
    http.methods = ['(?i)GET|POST']
    http.urls = ['(?i)^https?://[a-z0-9]', '! (?i)^https?://\d+\.', '! (?i)localhost',
                 '! (?i)^https?://[^/?#]*@']
    node.permissions.allowRead = ['.']
  ```

- `'! regex'` denies and wins (v0.161+); only deny rules -> everything else allowed; `'none'`
  disables the feature; an empty list rejects everything.
- With the default `http.urls`, Hugo checks the resolved IP at dial time (no loopback, private,
  link-local, CGNAT, v0.166+) and every redirect (v0.162+). Overriding `urls` disables the IP
  check: keep it a narrow allowlist. `HTTP(S)_PROXY` is ignored unless
  `http.proxyFromEnvironment = true`.
- `exec.allow`: Tailwind left the defaults in v0.165, add `'^tailwindcss$'`. `funcs.getenv` limits
  `os.Getenv`.
- `node.permissions` (v0.161+): PostCSS, Babel and Tailwind run under `node --permission` (Node
  22+), reading `allowRead`, the assets dirs and their `node_modules`; per-tool `allowWrite`,
  `allowWorker`, `allowChildProcess`, `allowAddons`; `disable = true` opts out. A symlink resolving
  outside the allowed paths fails the build.
- Never `_merge` `security` or `markup` from modules you don't trust.

## Built-in search (v0.172+, experimental)

A static index per site, chunked, with an ES module client, built with the site. Keys and the
client API may change. Checked on v0.172 (French and English sites, client queried from Node):

```toml
[search]
  enable = true
  fragments = true      # one record per heading or dt with an id, results get an anchor
  facets = ['tags']     # taxonomies or params usable as filters
  [[search.includes]]   # default: kinds page, section, home
    kind = 'page'
  [[search.excludes]]   # wins over includes
    path = '/legal/**'
  # [search.fields] weights: title 5, headings 3, keywords 3, description 2, summary 2, content 1
```

```go-html-template
{{ with site.SearchClient }}
  {{ $c := . }}{{ if not hugo.IsDevelopment }}{{ $c = $c | minify | fingerprint }}{{ end }}
  <label>Search <input type="search" data-search-client="{{ $c.RelPermalink }}"></label>
{{ end }}
```

```js
const input = document.querySelector('[data-search-client]');
let client;
input?.addEventListener('input', async () => {
  client ??= import(input.dataset.searchClient).then((m) => m.createSearch());
  const { total, results } = await (await client).search(input.value, { limit: 20 });
  // results[i]: url, anchor, title, snippet (plain text), hierarchy, score
});
```

- Output: `<site>/_search/meta.json` (the whole index inline while under `chunkSize`, 80 KiB) plus
  chunks, and `client.*.js`, published only once `RelPermalink` is called. Each language gets its
  own index, stemmer and client with its base path baked in (`/sub/en/_search/` under a sub-path
  `baseURL`): pass the URL per page instead of bundling the client.
- `search(q, {limit, offset, filters: {tags: ['mer']}, groupByPage})`, `filters()` for facet
  counts, `init()` to preload. `positions = true` (default) enables phrase search. The index is
  built from the `outputFormat` (default `html`) rendering. `createSearch({base, fetchJSON})`
  exists in the client source (undocumented), handy to test an index from Node.
- Not tested in a browser (inference): a strict CSP needs `script-src 'self'` for the `import()`
  and `connect-src 'self'` for the JSON, and a dynamic `import()` carries no SRI.
- Prefer it to a JSON output format plus Lunr, Fuse or Pagefind when Hugo builds the whole site and
  stemming, chunked loading or facets matter. Keep the JSON route for a stable API, ranking you
  control, an index other tools consume, or a Hugo pinned below v0.172.
