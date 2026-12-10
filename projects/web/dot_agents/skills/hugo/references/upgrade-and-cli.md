# Upgrade and CLI

Breaking changes v0.146 to v0.172, how to upgrade, the CLI, install and CI, deploy, troubleshooting.

## How deprecations fail on v0.172

Policy (`troubleshooting/deprecation.md`): INFO for 3 minor releases, WARN for 12 more, then ERROR
(build fails), then removal six or more minors later. The v0.172 binary follows it exactly, so a
construct deprecated in v0.X turns ERROR around v0.(X+15). Checked on scratch builds:

- Deprecated in v0.156 or earlier: ERROR now, build exits 1 with no flag.
- v0.158 to v0.169: WARN, build succeeds, `--panicOnWarning` fails it.
- v0.171 and v0.172: INFO, invisible without `--logLevel info`, never fails a build, even with
  `--panicOnWarning`.

```text
ERROR deprecated: .Site.Data was deprecated in Hugo v0.156.0 and subsequently removed.
  Use hugo.Data instead.
WARN  deprecated: .Page.IsNode was deprecated in Hugo v0.163.0 and will be removed in a
  future release. Use .Page.IsBranch or not .Page.IsPage instead.
INFO  deprecated: hugo.IsExtended was deprecated in Hugo v0.171.0 and will be removed in a
  future release. It now always returns true ...
```

Each is one line in the real log, wrapped here.

- Removed outright (no deprecation text left): parse error `function "getJSON" not defined`, or
  `can't evaluate field Author in type page.Site`.
- Each construct is logged once per build, whatever the number of uses. `--panicOnWarning` stops
  at the first WARN: fix and rerun until clean, or read the full list at `--logLevel info` first.
- Logs go to stderr (v0.140+). The docs' `hugo build --logLevel info | grep deprecate` matches
  nothing; use `2>&1`.
- Inference from the policy: the v0.158 language keys go ERROR around v0.173, `IsNode` and global
  `imaging.quality` around v0.178, `PostProcess` v0.179, root `cleanDestinationDir` v0.182,
  `.Params.<reserved>` v0.184. Fix WARNs now.

## Migration table, newest first

`*` = behaviour checked on a v0.172 scratch build. "silent" means no log line at any level.

| Since | Old | New | Failure mode on v0.172 |
| --- | --- | --- | --- |
| 0.172 | `disableDefaultLanguageRedirect` | `disableDefaultSiteRedirect` (0.154.5+) | INFO* |
| 0.171.1 | Shortcode output raw inside an HTML tag | Escaped | silent |
| 0.171.1 | Themes read or write outside their dir | Confined | error on access |
| 0.171.1 | `..` in content adapter paths and slugs | Rejected | error |
| 0.171.1 | Org `#+SETUPFILE` read | Ignored | silent |
| 0.171 | `truncate` returns `template.HTML` | `string` for string input | silent, escaping changes |
| 0.171 | Embedded link/image hooks on per language setup | `useEmbedded = "fallback"` default, `"never"` to drop | silent |
| 0.171 | `hugo.IsExtended` | Remove, always `true` (was `false` in 0.170) | INFO* |
| 0.171 | `all.txt` etc. rendered robots.txt, sitemaps | Select by output format (`robots.txt`, `sitemap.xml`) | silent |
| 0.171 | `#` kept in published paths | Stripped from page paths; `static/` copied as is* | silent* |
| 0.171 | `list.xml` used by first format with suffix | Used by every format sharing the suffix | silent |
| 0.171 | Same-weight languages in arbitrary order | Sorted by `Lang` | silent |
| 0.170 | Extended edition, `hugo_extended_*` archives | Standard binary; alias archives for now | none yet |
| 0.170 | `css.Sass` `transpiler = "libsass"` | Dart Sass, the only transpiler | error* |
| 0.170 | `module.hugoVersion.extended` | Remove | silent, no effect* |
| 0.170 | `HUGO_*` env vars beat flags | Flags beat env vars | silent* |
| 0.170 | `time.Time` lose zone name, `eq` by value | Zone kept; `eq ne in uniq` compare instants | silent |
| 0.170 | `resources.Match` lowercased dir casing | Casing preserved | silent |
| 0.170 | Passthrough without hook emits raw HTML | Escaped unless `renderer.unsafe` | silent |
| 0.169 | `.Params.title` (any reserved field) | `.Title`, `.Date`, ..., `.RawSummary` | WARN* |
| 0.169 | `.Param "description"`, `where "Params.title"` | `.Description`, `where ... "Title"` | WARN* |
| 0.169 | `plainify`, `emojify` return `template.HTML` | `string` unless input is `template.HTML` | silent* |
| 0.169 | Front matter menu `pre`/`post` raw HTML | Escaped unless `text/html` allowed | WARN* with ignoreLogs ID |
| 0.168 | `module.replacements` in a theme | Project config only | silent, ignored |
| 0.167 | `baseURL` default empty | `https://example.org/`* | silent |
| 0.167 | Root `cleanDestinationDir` | `build.cleanDestinationDir.enable` | WARN* |
| 0.167 | Clean wiped `.git` in publish dir | `keepDirs`/`keepFiles` keep dot dirs, `.git*`* | silent |
| 0.167 | `eq 1 1.0` false, set funcs via float64 | Exact numeric compare across types | silent |
| 0.167 | Summary cut at `summaryLength` | Extended to close lists, blockquotes | silent |
| 0.167 | Embedded table hook beat the user's | User `render-table` wins | silent |
| 0.167 | Sass/ESBuild imports outside allowed roots | Rejected (`security.allowRead`) | error |
| 0.166 | Old glob engine | glob v1.0: `**/x` no longer matches `x`, use `{**/,}x` | error if malformed, else silent |
| 0.166 | `{{ return $x }}` outside a partial ignored | `return with a value is only supported in partials` | error* |
| 0.166 | `.org` content | Denied, opt in via `security.allowContent` | error* |
| 0.166 | GetRemote to private IPs, `HTTPS_PROXY` used | Rejected; `security.http.proxyFromEnvironment` | error |
| 0.166 | Symlinked mount roots, Node symlinks out | Dropped; Node tools fail | silent, error |
| 0.166 | Title `a/b` gave nested derived slug | One segment `a-b` | silent |
| 0.166 | KaTeX CSS 0.16 with `transform.ToMath` HTML | KaTeX CSS >= 0.18.4 | silent, bad rendering |
| 0.165 | `tailwindcss` in `security.exec.allow` | Removed (runs as Node package) | error |
| 0.164 | `resources.PostProcess` | `templates.Defer` | WARN* |
| 0.164 | `.Render "missing"` rendered nothing | `error calling Render: template "nope" not found`* | error* |
| 0.164 | Template names case-sensitive | Case-insensitive | silent |
| 0.163 | `.IsNode` | `.IsBranch` or `not .IsPage` | WARN* |
| 0.163 | `imaging.quality`, `.hint`, `.compression` | `imaging.{jpeg,webp,avif}.*` | WARN* |
| 0.163 | AVIF quality 75 | 60 | silent |
| 0.162 | `.html` content files | Denied, opt in via `security.allowContent` | error* |
| 0.162 | `resources.Get` follows symlinks | Rejected | error |
| 0.162 | `css.Build` file-loader URLs relative | Absolute to web root | silent |
| 0.161 | Node tools unrestricted, Tailwind standalone | Node >= 22 `--permission`; Tailwind npm CLI | error |
| 0.161 | Loose default `security.http.urls` | Stricter, `! ` negation | error |
| 0.161 | Aliases of unrendered pages written | Not written | silent |
| 0.161 | i18n file picked by language key | `Language.Locale` primary key | silent |
| 0.159.2 | `javascript:` URLs in Markdown links | Escaped by embedded rendering | silent |
| 0.159 | `npm pack` wrote into `package.json` | `packages/hugoautogen/` workspace | silent |
| 0.158 | `languageCode`, `languages.X.languageName` | `locale`, `label`, `direction` | WARN* |
| 0.158 | `.Site.LanguageCode`, `.Language.LanguageName` | `.Site.Language.Locale`, `.Language.Label` | WARN* |
| 0.156 | `site.Data`, `.Site.Data` | `hugo.Data` | error* |
| 0.156 | `.Site.Sites`, `.Page.Sites`, `.Sites.First` | `hugo.Sites`, `hugo.Sites.Default` | error* |
| 0.156 | `.Site.AllPages`, `.BuildDrafts`, `.Languages` | `hugo.Sites`, `site.Language` (discourse 56732) | error* |
| 0.156 | `cascade._target` | `cascade.target` | error* |
| 0.156 | `getJSON`, `getCSV` | `resources.GetRemote` + `transform.Unmarshal` | parse error* |
| 0.156 | `resources.ToCSS`, `.PostCSS`, `.Babel` | `css.Sass`, `css.PostCSS`, `js.Babel` | error* |
| 0.156 | `.Site.Author(s)`, `.Social`, `.LastChange` | `.Site.Params.*`, `.Site.Lastmod` | error* |
| 0.156 | `.Site.IsMultiLingual`, `crypto.FNV32a` | `hugo.IsMultilingual`, `hash.FNV32a` | error* |
| 0.156 | `.NextPage`, `.PrevPage`, `.Paginator.PageSize` | `.Next`, `.Prev`, `.PagerSize` | error* |
| 0.156 | `paginate`, `paginatePath` | `pagination.pagerSize`, `pagination.path` | silent, ignored* |
| 0.156 | `gist`, `twitter`, `tweet`, `twitter_simple` | `x` shortcode; own gist shortcode | error* |
| 0.155 | Alias `/x` server-relative | Site-relative (multilingual single host) | silent |
| 0.155 | `.Exif` | `.Meta` | error* |
| 0.153 | Mount `lang` | Mount `sites.matrix` | error* |
| 0.153 | Mount `includeFiles`, `excludeFiles` | Mount `files` (`! ` negates) | error* |
| 0.153 | Segment `lang`, cascade target `lang` | `sites.matrix` | error*, segments only with `--renderSegments` |
| 0.153 | Build starts with default language | Sorted dimensions | silent |
| 0.153 | Google Analytics `respectDoNotTrack = false` | `true` | silent |
| 0.152 | YAML 1.1 `yes no on off y n` booleans | Strings: write `true`/`false` | silent*, `draft: yes` publishes |
| 0.152 | Theme mounts with `../` sources | Local only; `node_modules` special case | error |
| 0.149 | CSS minifier targets CSS2 | CSS3 | silent |
| 0.148 | `renderHooks.{link,image}.enableDefault` | `useEmbedded` | error* |
| 0.148 | `.GitInfo.Ancestor` | `.GitInfo.Parent`, `.Ancestors` | error* |
| 0.148 | uglyURLs, `outputFormat.path` on branches | Paths fixed | silent |
| 0.146 | `_default/`, `partials/`, `shortcodes/` | `home/page/section/all.html`, `_partials/`, `_shortcodes/` | silent, legacy still builds* |
| 0.145 | `_build` front matter | `build` | error* |
| 0.144 | `kind`, `lang`, `path` front matter | File name and placement | silent: kept in `.Params`, no effect* |
| 0.144 | `:filename`, `:slugorfilename` | `:contentbasename`, `:slugorcontentbasename` | silent, still works* |

## Upgrade procedure

```sh
PIN=0.171.0   # currently pinned
gh api 'repos/gohugoio/hugo/releases?per_page=50' | jq -r --arg pin "$PIN" \
  '.[] | select((.tag_name|ltrimstr("v")|split(".")|map(tonumber)) > ($pin|split(".")|map(tonumber)))
       | "### \(.tag_name)\n\(.body)"' > /tmp/opencode/hugo-notes.md
```

1. Read every release since the pin, patch releases included (security fixes and behaviour
   changes land there): "Notes", "Deprecations", "Security", "Breaking change".
2. Build the old output first: `mise exec hugo@$PIN -- hugo build --minify -d /tmp/opencode/pub-old`.
3. Bump the pin (`mise.toml`, CI, Dockerfile, `netlify.toml`, `module.hugoVersion.min`).
4. `hugo build --logLevel info --printPathWarnings --printUnusedTemplates -d /tmp/opencode/pub-new 2>&1 | rg 'deprecated|WARN|ERROR'`
5. Fix everything, then gate: `hugo build --panicOnWarning` (CI keeps this flag).
6. Diff the outputs with fingerprints, image hashes, SRI and the generator tag normalised
   (`git diff --no-index` gives readable diffs and `--stat`):

```sh
norm() {  # norm SRC DST: copy SRC to DST with hash churn removed
  rm -rf -- "$2"; mkdir -p -- "$2"
  (cd "$1" && find . -type f) | while IFS= read -r f; do
    n=$(printf '%s' "$f" | sed -E 's/\.[0-9a-f]{64}\./.FP./; s/_hu_[0-9a-f]+\./_hu_H./')
    mkdir -p -- "$2/$(dirname "$n")"
    if grep -Iq . "$1/$f"; then
      sed -E 's/\.[0-9a-f]{64}\./.FP./g; s/_hu_[0-9a-f]+\./_hu_H./g;
              s/sha(256|384|512)-[A-Za-z0-9+\/]+=*/sha-SRI/g; s/Hugo [0-9]+\.[0-9]+\.[0-9]+/Hugo X/g' \
        "$1/$f" > "$2/$n"
    else cp -- "$1/$f" "$2/$n"; fi
  done
}
norm /tmp/opencode/pub-old /tmp/opencode/n-old; norm /tmp/opencode/pub-new /tmp/opencode/n-new
git diff --no-index --stat /tmp/opencode/n-old /tmp/opencode/n-new
git diff --no-index --word-diff /tmp/opencode/n-old /tmp/opencode/n-new
```

Expect real diffs from the silent rows of the table: summaries, escaping, URL slugs, image bytes.

### Grep for deprecated constructs

Run from the project root; add `themes/` and `_vendor/` when they hold your code.

```sh
# Templates
rg -n -g '*.{html,xml,txt,json}' -g '!public/**' \
  -e '\.Params\.(?i:title|date|description|draft|expirydate|keywords|lastmod|layout|linktitle|publishdate|slug|summary|translationkey|type|weight)\b' \
  -e '\.Param "(?i:title|date|description|draft|keywords|lastmod|layout|linktitle|slug|summary|type|weight)"' \
  -e '"Params\.(?i:title|date|description|draft|lastmod|slug|summary|type|weight)"' \
  -e '(\bsite|\.Site)\.(Data|AllPages|BuildDrafts|Languages|Sites|LanguageCode|Author|Authors|Social|IsMultiLingual|LastChange)\b' \
  -e '\.IsNode\b' -e '\.Language\.Language(Code|Name|Direction)\b' -e '\.(NextPage|PrevPage|Exif)\b' \
  -e '\b(getJSON|getCSV|data\.Get(JSON|CSV)|crypto\.FNV32a|hugo\.IsExtended)\b' \
  -e 'resources\.(ToCSS|PostCSS|Babel|PostProcess)\b' -e '\.Paginator\.PageSize' -e '\.GitInfo\.Ancestor' \
  -e 'libsass' layouts
rg -n -P '(?<!hugo)\.Sites\b' layouts          # .Page.Sites, .Sites.First
rg -n 'return\s+\S' layouts -g '!_partials/**' -g '!partials/**'
# Config (hugo.*, config/**)
rg -n -g '*.{toml,yaml,yml,json}' -g '!public/**' -g '!node_modules/**' \
  -e '^\s*(languageCode|languageName|languageDirection|paginate|paginatePath|disableDefaultLanguageRedirect|cleanDestinationDir|enableDefault|includeFiles|excludeFiles|lang)\s*[=:]' \
  -e '^\s*(quality|hint|compression)\s*[=:]' -e ':(slugor)?filename\b' -e 'extended\s*[=:]\s*true' -e 'libsass' .
# Content
rg -n -g '*.md' -e '^_build:' -e '^\[_build\]' -e '^\s*-?\s*_target:' -e '^(kind|lang|path)\s*[:=]' \
  -e '^\s*\w+:\s*(?i:yes|no|on|off|y|n)\s*$' -e '\{\{[<%]\s*(gist|twitter|tweet|twitter_simple)\b' content
fd -e html -e htm -e org . content            # denied content types
# CI and tooling
rg -n -e 'extended:\s*true' -e 'hugo_extended' -e 'hugo-extended' -e 'withdeploy' .github mise.toml Dockerfile* netlify.toml 2>/dev/null
```

The config `lang` and `quality` patterns over-match (`[languages]`, `[imaging.jpeg]`): read the
hits.

## CLI (v0.172)

- `hugo` and `hugo build` are the same command with the same flags; write `hugo build` in scripts.
- `hugo server` (alias `serve`) writes to `publishDir` on disk by default ("Serving pages from
  disk"*). `-M`/`--renderToMemory` keeps everything in memory, `--renderStaticToDisk` serves
  static files from disk and the rest from memory.
- A `hugo build --cleanDestinationDir` in the same tree wipes the files the server serves, which
  then answers 404 for them until restarted. Give the dev server its own dir:
  `hugo server -d /tmp/opencode/<name>-dev`, and restart before trusting a 404.
- Fast render (default) re-renders only the pages open in a browser; lists, menus and other pages
  go stale. `--disableFastRender` when a change has effects across pages. A long-running server
  can also serve fresh HTML with a stale bundle (`partialCached` + `resources.Concat`): restart.
- Server flags: `-p 1313`, `--bind 127.0.0.1` (use `0.0.0.0` in a container or VM), `-b`,
  `--appendPort` (default true; `false` behind a proxy), `--liveReloadPort 443` behind TLS,
  `--disableLiveReload`, `-N`/`--navigateToChanged`, `-O`, `--poll 700ms` (WSL on a Windows
  drive, NFS, SMB), `--noHTTPCache`, `--tlsAuto` with `hugo server trust`, `--pprof`.
- A busy explicit `--port` is never swapped for another: the server exits with "bind: address
  already in use" (checked with v0.172.0). A flag repeated later on the command line overrides the
  earlier one (checked for `--port` and `--destination`), so `--buildDrafts=false --environment
  production --minify` after a task's own flags serves a production build.
- Environment: `server` defaults to `development`, `build` to `production`*; `-e staging` or
  `HUGO_ENVIRONMENT`, flag wins (v0.170+)*. `hugo.IsProduction` is true only for `production`*,
  `hugo.IsServer` only under `hugo server`. The environment picks `config/<env>/`.
- Content filters: `-D` drafts, `-F` future, `-E` expired. Preview only.
  `--clock 2031-01-01T00:00:00Z` fakes "now" to test scheduled and expiring content*, also with
  `hugo list`.
- Output: `--minify`, `--gc` (prune unused cache files after the build), `--cleanDestinationDir`
  (keeps dot dirs and `.git*` by default, v0.167+*), `-d`, `--cacheDir`, `--ignoreCache`,
  `--renderSegments a,b` (only the named `segments`), `--noBuildLock`, `--quiet`.
- Diagnostics: `--logLevel debug|info|warn|error` (default warn), `--panicOnWarning`,
  `--printPathWarnings` (`WARN  Duplicate target paths: posts/a/index.html (2)`*, aliases over
  pages v0.171+), `--printUnusedTemplates` (`WARN  Template /unused.html is unused`*),
  `--printI18nWarnings` (`WARN  i18n|MISSING_TRANSLATION|en|key`*), `--templateMetrics
  --templateMetricsHints`, `--printMemoryUsage`, `--trace file`.
- `hugo list all|drafts|future|expired|published`: CSV on stdout, header
  `path,slug,title,date,expiryDate,publishDate,draft,permalink,kind,section`*.
- `hugo new content posts/x.md [-k kind] [-f] [--editor code]`: archetype from `-k`, else the
  section name, else `default.md`, project before theme. `hugo new theme <name>`,
  `hugo new project <path>` (alias `site`; v0.167+ also builds with no config file).
- `hugo mod init <path>` / `get [-u] [./...] [mod@version]` / `tidy` / `vendor` (into `_vendor/`,
  used before the module cache) / `graph` / `verify` / `clean [--all|--pattern]` /
  `npm pack` (merges module `package.json` deps into `packages/hugoautogen/`, v0.159+).
  Modules need Go and Git.
- `hugo config [--format toml|yaml|json] [--lang fr] [--printZero]`: the merged config with every
  default. `hugo config mounts`: the resolved mounts as JSON, the first thing to check when a file
  "isn't found".
- `hugo env`: version plus Go, libwebp, libavif, dav1d, KaTeX versions.
- `hugo gen chromastyles --style github [--mode dark] [--modeSelector]`, `hugo gen doc`, `gen man`.
- `hugo convert toTOML|toYAML|toJSON -o <dir>`: rewrites front matter, in place without `-o`.
  `hugo import jekyll <src> <dst>`.
- `hugo deploy` is absent from the standard binary: `ERROR the deploy command requires the deploy
  edition`*. Install `hugo_withdeploy_<v>_*` (still published; only `extended_withdeploy` went in
  v0.170) or `CGO_ENABLED=0 go install -tags withdeploy github.com/gohugoio/hugo@latest`.

## Installation and CI

- One standard binary since v0.170, with WebP, AVIF and everything extended had except LibSass.
  v0.172 still publishes `hugo_extended_<v>_{linux-amd64,Linux-64bit,linux-arm64}.tar.gz`,
  `linux-amd64.deb` and `windows-amd64.zip` as aliases: a transition, move to `hugo_<v>_*`.
- mise: `hugo = "0.172.0"` in `mise.toml` (registry `hugo` -> `aqua:gohugoio/hugo`). Replace
  `hugo-extended` (`aqua:gohugoio/hugo/hugo-extended`, rides on the alias archives). In CI,
  `jdx/mise-action`; turn its cache off in tag-triggered release jobs (cache poisoning).
- GitHub Actions: drop `extended: true` from `peaceiris/actions-hugo`, or curl
  `hugo_${HUGO_VERSION}_linux-amd64.tar.gz` as `host-and-deploy/deploy-to-github-pages/` does.
  Set `TZ` for the build time zone, `fetch-depth: 0` when `enableGitInfo` is on.
- Docker `ghcr.io/gohugoio/hugo:v0.172.0`: Alpine with Git, Go, Node, npm and Dart Sass, user
  1000, workdir `/project`, `HUGO_CACHEDIR=/cache`, entrypoint runs `npm i` when `package.json`
  exists and no `node_modules`, then `hugo "$@"`.
  `docker run --rm -u "$(id -u):$(id -g)" -v "$PWD:/project" ghcr.io/gohugoio/hugo:v0.172.0 build`;
  for the server add `-p 1313:1313` and `server --bind 0.0.0.0`.
- Extra tools only when used: Dart Sass (`sass` on `PATH`) for `css.Sass`; Node >= 22 for
  PostCSS, Tailwind (npm package, v0.161+) and Babel; Go and Git for Hugo Modules; Git for GitInfo.
- Env vars: `HUGO_ENVIRONMENT`, any key as `HUGO_<KEY>` (`HUGO_PARAMS_FOO`), lower precedence than
  flags (v0.170+).
- `.hugo_build.lock` is created at the project root on every build: add it to `.gitignore` with
  `public/`, or pass `--noBuildLock` on read-only checkouts.
- CI caching: `getresource` and `modules` caches live in `cacheDir`; processed images and
  `assets` (Sass, PostCSS output) live in `resources/_gen`. Cache both, or images are reprocessed
  every run. With the default `useResourceCacheWhen = "fallback"`, a committed `resources/_gen`
  also lets a runner without Dart Sass or PostCSS build.

## Deployment

- `hugo deploy` (deploy edition) targets `s3://bucket?region=...`, `gs://bucket`,
  `azblob://container?storage_account=...`: config in `[[deployment.targets]]` (globs for
  `include`/`exclude`, glob v1.0 rules) and `[[deployment.matchers]]` (`pattern` is a regexp) for
  `cacheControl`, `gzip`, `contentType`. Compares by MD5, deletes remote orphans (`--maxDeletes 256`
  default), `--dryRun`, `--confirm`, `--invalidateCDN` (default true, CloudFront and Google CDN).
- Every other deploy: build with `hugo build --cleanDestinationDir --gc --minify`, and sync by
  checksum with deletion (`rsync -c --delete`, `rclone sync --checksum`): Hugo rewrites every
  mtime, and stale pages stay online otherwise (`_common/deployment-constraints.md`).
- Host quirks: pages are `dir/index.html` linked as `dir/`, so the host must serve directory
  indexes (S3 REST endpoints and CloudFront origins without a function don't). Hugo lowercases
  paths unless `disablePathToLower`; a case-insensitive dev FS hides broken links that 404 on a
  case-sensitive host. `#` is stripped from page paths (v0.171+) but not from `static/` files*.
  `layouts/404.html` renders `public/404.html`, which GitHub Pages, Netlify and Cloudflare Pages
  serve automatically; nginx needs `error_page 404 /404.html`.
- Cache headers: fingerprinted files (`\.[0-9a-f]{64}\.`, images `_hu_<hash>.`) get
  `Cache-Control: public, max-age=31536000, immutable`; HTML, feeds and sitemaps a short or
  revalidated cache.
- `server.headers` and `server.redirects` (put them in `config/development/server.toml`) apply to
  `hugo server` only. Use them to test a CSP or SPA rewrite locally, then mirror them in the host's
  config (`_headers`, nginx, `[[deployment.matchers]]`). The dev server redirects unknown URLs to
  `/404.html` by default; once you define any redirect, add that 404 rule yourself, last.

## Troubleshooting and performance

- Logging: `--logLevel info` for deprecations and build steps, `debug` for everything. Template
  side: `warnf`, `errorf` (fails the build), `warnidf`/`erroridf` with an ID that `ignoreLogs =
  ['id']` suppresses; Hugo prints the ID to use (e.g. `warning-menu-pre-post-html-escaped`*).
  Deprecation notices carry no ID and can't be silenced. LiveReload: `?debug=LR-verbose`.
- Inspection: `<pre>{{ debug.Dump .Params }}</pre>`, `{{ printf "%[1]v (%[1]T)" $v }}` for the
  type, `templates.Current` for the executing template and its call stack, `debug.Timer`.
- Audit before deploy (`troubleshooting/audit/index.md`): build with comments kept and i18n
  placeholders on, then grep the output.

  ```sh
  HUGO_MINIFY_TDEWOLFF_HTML_KEEPCOMMENTS=true HUGO_ENABLEMISSINGTRANSLATIONPLACEHOLDERS=true \
    hugo build -d /tmp/opencode/audit && \
    grep -inorE '<!-- raw HTML omitted -->|ZgotmplZ|\[i18n\]|\(<nil>\)|\(&lt;nil&gt;\)|hahahugo|%!' \
      /tmp/opencode/audit
  ```

  `raw HTML omitted`: Goldmark dropped HTML (`unsafe` off). `ZgotmplZ`: html/template rejected a
  value in a URL, CSS or attribute context (pipe through `safeURL`/`safeCSS` only if trusted).
  `[i18n] key`: missing translation. `(<nil>)`: `printf` of nil. `hahahugo`: a shortcode placeholder
  that leaked into the output (search case-insensitively). `%!`: a broken `printf` verb
  (`%!s(MISSING)`, `%!d(string=...)`), added here, not in the docs.
- FAQ causes worth checking first: page missing = draft, future `date`/`publishDate`, past
  `expiryDate` (`hugo list` shows which); no descendants = `index.md` where `_index.md` was meant;
  partial renders empty = called without the context `.`; inconsistent builds = path collisions
  (`--printPathWarnings`); watcher blind = `--poll`; empty `.Store` value read before `.Content`
  rendered (`{{ $noop := .Content }}` first).
- Template metrics: `hugo build --templateMetrics --templateMetricsHints`. Sort by cumulative
  duration; "cache potential" 100 on a partial called once per page means `partialCached` (or
  `partialCached "x.html" . $variantKey`) would pay off. It compares output only: a partial with
  `warnf`, `errorf`, `.IsHome`-style logic or `.Store` side effects shows 100 and still must not be
  cached. Cumulative times exceed wall time because pages render in parallel.
- Memory: `--printMemoryUsage`; big image sets benefit from `imaging.firstFrameOnly` (v0.168+)
  and a persisted `resources/_gen`. On Windows, exclude `hugo.exe` from the virus scanner.
