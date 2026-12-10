# Assets

Hugo Pipes and everything under `assets/`: resources, CSS and JS bundling, Sass and Node tools,
minify, fingerprint and SRI, remote resources, image processing, highlighting styles, caches.

## Resources

| Call | Scope | Behaviour |
| --- | --- | --- |
| `resources.Get "css/a.css"` | `assets/`, mounts included | exact path; `nil` on a miss or `""` |
| `resources.GetMatch "images/hero.*"` | `assets/` | first match, case-insensitive glob |
| `resources.Match "css/c/*.css"` | `assets/` | `*` stops at `/`, `**` crosses it |
| `.Resources.Get`, `.GetMatch`, `.Match` | page bundle | sorted by file path |

- A miss is `nil`, never an error. Guard with `with`: `resources.Get "x" | minify` on a missing
  file fails with "invalid memory address or nil pointer dereference".
- `Match` keeps directory casing in paths (v0.170+). A `.md` beside `index.md` is a resource.
- Files outside `assets/` need a mount, and declaring any `[[module.mounts]]` drops the default
  `assets` mount: list it again (`content-config.md`).
- `resources.Concat TARGET SLICE`: `resource.Resources` or `[]any` (v0.170+, e.g.
  `apply (slice "a.css" "b.css") "resources.Get" "."`), one media type. `Concat` and
  `resources.Copy TARGET RES` are cached by target path: reusing a path with other inputs returns
  the first result.
- `resources.FromString PATH STRING`; `resources.ExecuteAsTemplate TARGET CONTEXT RES` runs an
  asset as a Go template.
- Lazy publishing: a file reaches `public/` only when `.RelPermalink`, `.Permalink` or `.Publish`
  is called, or via `resources.Publish` (v0.166+, returns the resource, usable mid-pipeline).
  Checked: an unread `resources.Get | minify` or `ExecuteAsTemplate` result is not published. A
  `resources.Copy` of a page resource is not published by `.RelPermalink` (issue #10584): pipe it
  through `resources.Publish`.
- `.Content` is a `string` (`template.HTML` for page resources): inline with `safeCSS`/`safeJS`, or
  `base64Encode` plus `.MediaType.Type` for a data URL. `.Data.Integrity` exists after
  `fingerprint`.
- `reflect.IsResource`, `reflect.IsImageResource` (v0.154+, also true for SVG and ICO),
  `reflect.IsImageResourceProcessable`, `reflect.IsImageResourceWithMeta` (v0.157+). Guard
  `.Resize` with `IsImageResourceProcessable`.

## CSS with css.Build (v0.158+)

esbuild in-process, no Node. `css.Build [OPTIONS] RESOURCE`; doc `functions/css/Build.md`.

- Inlines `@import` recursively. `layer(name)`, media and `supports()` conditions on an import wrap
  its content. Bare paths resolve from the importing file, then from `assets/`; `/css/x.css` is
  assets-root-relative. A file imported twice is inlined once (v0.171.1); quoted external URLs stay
  as `@import` (v0.171.1). A missing file fails: `Could not resolve "missing.css"`.
- An `@import` after a rule is left in the output as is, with no warning (checked), and the browser
  ignores it. Keep the `@layer` order statement and every `@import` at the top.
- `url()`: the `file` loader handles avif/gif/jpeg/jpg/png/svg/webp and eot/otf/ttf/woff/woff2.
  Checked: `url("/images/logo.svg")` -> `/css/logo-ACF4LSM7.svg`, a content-hashed copy next to
  the CSS, URL from the site root (v0.162+). Other extensions (`.ico`) fail unless mapped:
  `"loaders" (dict ".ico" "dataurl")`.
- `minify` (default false), `sourceMap` (`none`, `linked`, `external`, `inline`), `target` (e.g.
  `slice "chrome115" "firefox116" "safari16.4"`; unset = no lowering, no prefixes), `targetPath`,
  `externals`, `mainFields`.
- Unminified output has `/* ns-hugo-imp:/abs/path/on/build/machine.css */` before each file:
  minify what you publish.
- `charset` (v0.168+): the default `ascii` turns `content: "é"` into `"\e9"`; `utf8` keeps it.
- `vars` (v0.160+): `@import "hugo:vars";` emits `:root{--key: value}`. A nested map is
  `hugo:vars/<lowercased key>` (v0.161+) and takes conditions. Checked with
  `"vars" site.Params.style`, where `[params.style] primary = "#000"` and
  `[params.style.dark] primary = "#fff"`:

  ```css
  @import "hugo:vars";                                   /* :root{--primary: #000} */
  @import "hugo:vars/dark" (prefers-color-scheme: dark); /* @media(...){:root{--primary: #fff}} */
  ```

  `css.Quoted` forces a quoted value. Without values coming from config, a hand-written token block
  is simpler.
- `importContext` (v0.165+, also `js.Build`, `css.Sass`, `css.TailwindCSS`): a slice of resources
  searched before the filesystem, by path relative to `assets/`. Checked: `@import
  "chroma-light.css"` in `css/main.css` matched a resource with target path `css/chroma-light.css`.
- `.Data.Artifacts` (v0.165+): published side files (loader copies, source map) with
  `.RelPermalink`, `.Permalink`, `.MediaType`; still present after `fingerprint` (checked).

  ```go-html-template
  {{ range .Data.Artifacts }}{{ if eq .MediaType.MainType "font" }}
    <link rel="preload" href="{{ .RelPermalink }}" as="font" type="{{ .MediaType.Type }}"
      crossorigin>
  {{ end }}{{ end }}
  ```

  html/template strips HTML comments: `<!-- {{ . }} -->` prints nothing when debugging.

### Many component files: css.Build or Concat

| | `css.Build` of one `main.css` | `resources.Concat \| minify \| fingerprint` |
| --- | --- | --- |
| Order | `@import` order, deduplicated | slice order; `Match` gives path order |
| New file | needs an `@import` line | joins the glob, wanted or not |
| `@layer` | `layer(name)` on the import | each file writes its own block |
| `url()` | rewritten, files copied and hashed | verbatim, resolved from the bundle URL |
| File name | `main.<hash>.css` | `bundle.min.<hash>.css` |

Recommended for a vanilla CSS site (high confidence): one entry file declaring the layer order and
importing tokens and components, built in a cached partial.

```go-html-template
{{/* _partials/css.html, called as {{ partialCached "css.html" . }} */}}
{{ with resources.Get "css/main.css" }}
  {{ $map := cond hugo.IsDevelopment "linked" "none" }}
  {{ with . | css.Build (dict "minify" true "charset" "utf8" "sourceMap" $map) | fingerprint }}
    <link rel="stylesheet" href="{{ .RelPermalink }}" integrity="{{ .Data.Integrity }}">
  {{ end }}
{{ end }}
```

Fingerprint in development too: same tag shape, and the hashed URL defeats the browser cache. A
`linked` map is published unhashed as `css/main.css.map`.

## JavaScript with js.Build

`js.Build [OPTIONS] RESOURCE`, esbuild, no npm for local files. Doc `functions/js/Build.md`.

- `format`: `iife` (default, classic script), `esm` (module), `cjs`. `target`: `es2015`..`es2025`
  (es2025 v0.166+), `esnext` (default) or `chrome115`-style.
- `params` -> `import * as params from "@params"` (small JSON). `defines`, `inject`, `shims` (import
  path -> asset file, e.g. CDN globals in production), `externals` (kept as `import`), `loaders`,
  `platform`, `JSX*`, `charset` (v0.168+), `drop` (v0.144+): one string, `"console"` or
  `"debugger"`. Checked: `drop "console"` removed `console.log` and kept `debugger`.
- Imports: relative, bare from `assets/` (`js/lib/hello`) or `/js/x.js`; js/ts/jsx/tsx extensions
  optional. Anything resolved outside `assets/` must be in `security.node.permissions.allowRead`
  (v0.167+). Module imports make Hugo write `assets/jsconfig.json`; `build.noJSConfigInAssets`.
- `js.Batch ID`: script groups with shared chunks, for scripts added by shortcodes across pages
  (`functions/js/Batch.md`). Overkill for one or two entry points.

### Fingerprinted ES modules

`minify` and `fingerprint` never rewrite import specifiers, so plain `resources.Get | minify |
fingerprint` only suits a script without imports. Checked: `main.min.<hash>.js` still has
`import{x}from"./lib.js"`, and `/js/lib.js` is never published (404). What works:

1. Bundle with `js.Build (dict "format" "esm" "minify" true)`: `./lib.js` is inlined and
   tree-shaken, one file, one SRI hash. The default for first-party code.
2. An import map, when a module must stay separate (lazy `import()`, vendored library).
   html/template JSON-escapes the body of `<script type="importmap">` (`&#34;`, checked), so print
   the tag as a string:

   ```go-html-template
   {{ $lib := resources.Get "js/lib.js" | minify | fingerprint }}
   {{ $map := dict "imports" (dict "/js/lib.js" $lib.RelPermalink)
                   "integrity" (dict $lib.RelPermalink $lib.Data.Integrity) }}
   {{ printf "<script type=\"importmap\">%s</script>" ($map | jsonify) | safeHTML }}
   ```

   `/js/lib.js` matches the resolved URL of `./lib.js` from any module under `/js/` (checked in
   headless Chrome). Place it before the first module script; a CSP needs its hash. The
   `integrity` member is newer than import maps (low confidence on support, check Baseline).
3. Publish the dependency at a stable path (`resources.Get | minify | resources.Publish`) with a
   short cache lifetime: no cache busting, no SRI.

## Sass, PostCSS, Babel, Tailwind

- `css.Sass` is Dart Sass only (v0.170+). Checked: `"transpiler" "libsass"` -> "the libsass
  transpiler was removed in Hugo v0.170.0"; no `sass` on `PATH` -> "Dart Sass not found". Install
  it in CI (or commit `resources/_gen`, below). One Hugo binary since v0.170: drop `extended`.
  Options: `outputStyle`, `includePaths`, `enableSourceMap`, `vars` (`@use "hugo:vars" as v`),
  `silenceDeprecations`, `silenceDependencyDeprecations`, `importContext` (matched as written, with
  Sass partial variants, never relative to the importer).
- `css.PostCSS`, `js.Babel`, `css.TailwindCSS` need Node >= 22: Hugo runs them with `--permission`
  (v0.161+), reads limited to `security.node.permissions.allowRead` (default `["."]`). A symlink
  escaping those roots fails before the tool runs (v0.166+).
- Tailwind v4 only, as the npm package `@tailwindcss/cli`; the standalone binary is unsupported
  since v0.161. Default `security.exec.allow` since v0.165 is
  `['^(dart-)?sass$', '^go$', '^git$', '^node$', '^postcss$']`: add `'^tailwindcss$'`.
- Tailwind reads `hugo_stats.json` (`[build.buildStats] enable = true`, written to the project root
  after rendering), so build its CSS inside `templates.Defer`, mount the stats file with
  `disableWatch = true` and add a cache buster: `functions/css/TailwindCSS.md`. Under
  `hugo server` the stats only grow.
- `resources.PostProcess` is deprecated (v0.164, warning): use `templates.Defer`.

```go-html-template
{{ with (templates.Defer (dict "key" "global")) }}{{ partial "css.html" . }}{{ end }}
```

Defer rules: always set `key` (otherwise one run per call); the block sees no outer variables and
`.` is nil, pass `"data"`; inside a `partialCached` partial, even transitively, the build fails
(v0.162+, checked); avoid it in shortcodes and render hooks.

## Minify

- `hugo --minify` minifies rendered output; the `minify` function or the `minify` option of
  `css.Build`/`js.Build` handles assets. Config `[minify.tdewolff.<type>]`, all defaults in
  `data/docs.yaml` under `config.minify`.
- HTML defaults: `keepDefaultAttrVals`, `keepDocumentTags`, `keepEndTags`, `keepSpecialComments`
  true; `keepQuotes`, `keepComments`, `keepWhitespace` false. `keepTypeAttr` is no Hugo key: unknown
  keys are ignored silently (checked; `type="text/javascript"` survived anyway).
- Attribute quotes go when possible: `class=card`, `data-n=61`, `integrity=sha256-...`. Never grep
  `public/` for the quoted form.
- SVG `keepNamespaces = ['', 'x-bind']` by default (v0.159.1): other namespaces are dropped unless
  listed. CSS minification targets CSS3 (v0.149.1). JS `version = 2022`.
- An inline script allowed by its CSP sha256 must come out of the minifier unchanged, or the dev
  server and the production build need two hashes. Write it in the minifier's output form (one line,
  no spaces the minifier would drop) and check that `hugo build --minify` leaves it byte-identical
  (checked with v0.172.0 on a one-line IIFE).

## Fingerprint and SRI

- `fingerprint [ALGO]`: `sha256` (default), `sha384`, `sha512`, `md5` (rejected by browsers for
  SRI). One hash names the file and fills `.Data.Integrity` (64 hex for sha256, 96 for sha384); a
  `+` in it may print as `&#43;`, which browsers decode.
- Names, checked: `| minify | fingerprint` -> `main.min.<64 hex>.css`; the `minify` option of
  `css.Build`/`js.Build` -> `main.<64 hex>.css`. Grep `\.[a-f0-9]{64}\.(css|js)`, no `.min`.
- `crossorigin` is unnecessary for a same-origin stylesheet or classic script with SRI. Module
  scripts are always fetched in CORS mode. A preload must match its consumer's CORS mode or the
  file downloads twice (fonts, `as=fetch`); use `rel=modulepreload` for modules. Cross-origin SRI
  needs `crossorigin` plus `Access-Control-Allow-Origin`.
- Fingerprinted files: `Cache-Control: public, max-age=31536000, immutable`. HTML and unhashed
  files (source maps, stable-path modules): short lifetime or `no-cache`.
- A third-party script whose bytes change upstream (analytics) breaks under SRI: vendor it into
  `assets/js/vendor/` through the same pipeline, or ship it without SRI.
- `fingerprint` takes any file under `assets/`, `.ico`, `.svg` and `.png` included, and a resource is
  published only when a template uses its `.RelPermalink` (checked with v0.172.0). Files a site may
  not use (default icons, optional assets of a shared system) belong in `assets/` behind a partial,
  not in `static/`, which publishes everything.

## Remote resources

`resources.GetRemote URL [OPTIONS]`; doc `functions/resources/GetRemote.md`.

```go-html-template
{{ with try (resources.GetRemote $url (dict "timeout" "10s")) }}
  {{ with .Err }}{{ warnf "%s" . }}
  {{ else with .Value }}{{ $data = . | transform.Unmarshal }}{{ end }}
{{ end }}
```

- Options: `method` (`GET`, `POST` per `security.http.methods`; add `HEAD` there), `headers`
  (values may be slices), `body`, `key`, `responseHeaders` (read via `.Data.Headers`), `timeout`
  (v0.157+; default 2 min or the `timeout` setting + 30 s, whichever is longer).
- A 404 is not an error: `.Err` and `.Value` are both nil (checked). Uncaught failures fail the
  build. Retries honour `Retry-After` (v0.161.1). Inside embedded templates (built-in shortcodes)
  the errors are warnings with an ID, silenceable via `ignoreLogs` (v0.147.9).
- Cache `caches.getresource` (`:cacheDir/:project`, `maxAge = -1`, never expires): set `maxAge` or
  a dated `key` (`print $url (now.Format "2006-01-02")`) to refetch.
- Default `security.http.urls` denies hosts starting with a digit (all IP literals), `localhost`
  and userinfo. Since v0.166 the resolved address is checked at dial time: `lvh.me` -> 127.0.0.1
  was denied (checked), as are private, link-local and CGNAT ranges. A custom `urls` list turns
  that check off. Redirect hops are re-checked (v0.162+). `HTTP(S)_PROXY` is ignored unless
  `security.http.proxyFromEnvironment = true` (v0.166+).
- The response media type must be in Hugo's allowlist (`security.http.mediaTypes` adds entries).
  A published remote file lands at the site root with a hash suffix: `resources.Copy` it.

## Image processing

Processable: JPEG, PNG, GIF, TIFF, BMP, WebP (WASM libwebp v0.153+, animated), AVIF (v0.162+).
HEIC/HEIF: metadata only; SVG, ICO: plain resources. Docs
`content-management/image-processing/index.md`, spec `functions/images/Process.md`.

- `.Resize "600x"` (`x400`; both values may distort), `.Fit "600x400"` (inside, keeps ratio),
  `.Fill "600x400 smart"` (exact size, crops), `.Crop "400x200 TopLeft"` (no scaling),
  `.Process "fill 600x400 webp q70"` (`.Process "webp"` converts only).
- Spec tokens, any order: dimensions, anchor (`TopLeft`..`BottomRight`, `Center`, `Smart`), format
  (`avif bmp gif jpeg png tiff webp`), `q1`..`q100`, filter (`box` default, `lanczos`,
  `catmullRom`, `mitchellNetravali`, `linear`, `nearestNeighbor`), `rDEG` (counter-clockwise,
  applied first), `#rrggbb` background, hint (`photo picture drawing icon text`), `lossy` or
  `lossless`, `firstFrameOnly` (v0.168+).
- `[imaging]` defaults: `anchor = "smart"`, `bgColor = "ffffff"`, `resampleFilter = "box"`;
  `jpeg.quality = 75`; `webp`: quality 75, hint `photo`, method 2, lossy; `avif`: quality 60, hint
  `photo` (4:2:0), `encoderSpeed = 10`, lossy. Top-level `quality`, `hint`, `compression` are
  deprecated (v0.163): set them per format. `firstFrameOnly` and `.FrameCount` (v0.168+) handle
  animations; animated input encoded to AVIF keeps one frame.
- EXIF orientation is ignored: checked on an orientation-6 400x200 JPEG, `.Resize "100x"` -> 100x50
  (sideways, tag dropped), `.Filter images.AutoOrient (images.Process "resize 100x")` -> 100x200.
  Put `images.AutoOrient` first for camera photos; `.Width` reports the raw grid.
- `images.Config PATH` is legacy; `.Colors` returns `images.Color` values printing as `#hex`.

### Filters

`.Filter f1 f2` or `images.Filter (slice ...) $img`; `images.Process SPEC` is the filter form.
Pages under `functions/images/`.

- `images.Padding V1 [V2 V3 V4] [COLOR]`: CSS shorthand order, `#rgb` to `#rrggbbaa`, default
  opaque white; negative values crop. Checked on a transparent PNG: an opaque colour yields an RGB
  PNG with the logo composited onto it (alpha gone, so a dark-mode mail client cannot hide it);
  `#33669980` keeps RGBA.
- `images.Overlay RES X Y`; `images.Mask RES` (black -> transparent, output AVIF/PNG/WebP or the
  area takes `bgColor`); `images.Opacity 0..1`; `images.Text TEXT (dict "size" 40 "color" "#fff"
  "x" 25 "y" 190 "alignx" "center" "aligny" "center" "font" RES "linespacing" 8)` (`aligny`
  v0.147+); `images.QR TEXT (dict "level" "medium" "scale" 4 "targetDir" "qr" "fgColor" "#369"
  "bgColor" "#ffffff00")` (colours v0.170.1+, returns an image, never resize it); plus
  `GaussianBlur`, `Grayscale`, `UnsharpMask`, `Dither` and the colour adjustments.
- No trim or autocrop exists: trim logos before committing, or cut known margins with negative
  `images.Padding`.

### Metadata and privacy

- `.Meta` (v0.155+): `.Date`, `.Lat`, `.Long`, `.Orientation`, `.Exif`, `.IPTC`, `.XMP`. By default
  GPS and technical fields and the XMP source are excluded (`[imaging.meta] fields`, `sources`), so
  `.Lat` is 0.
- `.Exif` on an image fails the v0.172 build: "Image.Exif was deprecated in Hugo v0.155.0 and
  subsequently removed" (ERROR, checked). Use `.Meta`.
- Processed images carry no source metadata (checked: GPS gone after `.Resize`), but the original's
  `.RelPermalink` publishes its bytes, GPS included (checked). Check with
  `identify -verbose f.jpg | grep -i gps`, strip with `jpegtran -copy none -optimize`.
- `images.Meta (dict "copyright" .. "creator" .. "title" .. "description" .. "date" .. "lat" ..
  "long" ..)` (v0.171+) writes EXIF/XMP into processed AVIF, JPEG, PNG, TIFF, WebP (checked:
  `exif:Artist`, `exif:Copyright`). `.Meta` on the result still reads the source.

## Responsive images

```go-html-template
{{/* _partials/picture.html: dict "img" RES "alt" STR "sizes" STR "widths" SLICE "lcp" BOOL */}}
{{- $img := .img -}}
{{- $widths := .widths | default (slice 480 960 1600) -}}
{{- $sizes := .sizes | default "100vw" -}}
<picture>
{{- range slice "avif" "webp" }}
  {{- $f := . }}{{ $set := slice }}
  {{- range $widths }}{{ if le . $img.Width }}
    {{- with $img.Process (printf "resize %dx %s" . $f) }}
      {{- $set = $set | append (printf "%s %dw" .RelPermalink .Width) }}
    {{- end }}
  {{- end }}{{ end }}
  {{- with $set }}
  <source type="image/{{ $f }}" srcset="{{ delimit . ", " }}" sizes="{{ $sizes }}">{{ end }}
{{- end }}
{{- $set := slice }}{{ $fb := "" }}
{{- range $widths }}{{ if le . $img.Width }}
  {{- $fb = $img.Process (printf "resize %dx jpeg" .) }}
  {{- $set = $set | append (printf "%s %dw" $fb.RelPermalink $fb.Width) }}
{{- end }}{{ end }}
{{- with $fb }}
<img src="{{ .RelPermalink }}" srcset="{{ delimit $set ", " }}" sizes="{{ $sizes }}"
  width="{{ .Width }}" height="{{ .Height }}" alt="{{ $.alt }}"
  {{- if $.lcp }} fetchpriority="high"{{ else }} loading="lazy" decoding="async"{{ end }}>
{{- end }}
</picture>
```

- Checked as written. `width`/`height` come from the processed fallback. For camera photos pass
  `$img.Filter images.AutoOrient`, or the ratio is the sensor's. The `le` guard avoids upscaling;
  a source narrower than every width renders no `<img>`.
- LCP image: `fetchpriority="high"`, never `loading="lazy"`, no `decoding="async"`. Below the fold:
  `loading="lazy" decoding="async"`.
- Measured on a 6000x4000 JPEG, 20 cores, three widths, `--ignoreCache`: JPEG only 1.6 s; with
  WebP 3.5 s; with AVIF at `encoderSpeed = 10` 3.8 s and 500 MB RSS; AVIF at `encoderSpeed = 5`
  50 s (the docs only warn below 5). Warm-cache rebuild 0.07 s. Keep the default speed, persist the
  image cache in CI, and scale huge originals down before committing. Recommendation (medium
  confidence): AVIF plus a JPEG fallback; WebP on top adds a third file set for a small gain.

## Syntax highlighting styles

- Default `markup.highlight.noClasses = true`, `style = "monokai"`: inline `style` attributes,
  which a CSP without `'unsafe-inline'` blocks. Set `noClasses = false` and ship a stylesheet.
- `css.ChromaStyles (dict "targetPath" "css/chroma.css" "style" "github" "mode" "light")`
  (v0.165+): `mode`, `modeSelector` (scopes under `.dark`/`.light`), `classDark`, `classLight`,
  `omitClassComments`, `highlightStyle`, `lineNumbers*Style`. Light/dark pairs since v0.164:
  `quick-reference/syntax-highlighting-styles.md#modes`. Bundle via `importContext` (checked):

  ```go-html-template
  {{ $o := dict "style" "github" }}
  {{ $l := css.ChromaStyles (merge $o (dict "targetPath" "css/chroma-light.css" "mode" "light")) }}
  {{ $d := css.ChromaStyles (merge $o (dict "targetPath" "css/chroma-dark.css" "mode" "dark")) }}
  {{ $css := resources.Get "css/main.css" | css.Build (dict "importContext" (slice $l $d)) }}
  ```

  with `@import "chroma-light.css"; @import "chroma-dark.css" (prefers-color-scheme: dark);`. For a
  class-based theme toggle, use `modeSelector` instead of the media query.
- CLI: `hugo gen chromastyles --style github --mode dark --modeSelector --omitClassComments`
  (`--omitEmpty` is deprecated).

## Caches

- Defaults: `assets` and `images` in `:resourceDir/_gen` (`resources/_gen`), `getresource` and
  `misc` in `:cacheDir/:project`, `modules` in `:cacheDir/modules`, all `maxAge = -1`. `cacheDir`
  is `$XDG_CACHE_HOME/hugo_cache` or `~/.cache/hugo_cache`, `/opt/build/cache/hugo_cache/` on
  Netlify: `hugo config | grep cachedir`.
- Committing `resources/_gen` spares CI the image encoding and the Dart Sass or PostCSS install
  (`build.useResourceCacheWhen = "fallback"` reads the cache when the tool is missing), at the
  price of binary churn and stale entries in Git. Otherwise gitignore it, set
  `[caches.images] dir = ":cacheDir/images"` and persist that directory in CI.
- `hugo build --gc` prunes unused entries; `--ignoreCache` bypasses the file caches for one build.
  Processed image names are stable across builds since v0.169, so CI caches hit.

### Dev server pitfalls

- Reproduced on v0.172: a `resources.Get` that returned `nil` before the file existed stays `nil`
  after it is created, through template edits and `touch`; piped into `minify` it fails with "nil
  pointer dereference". A file created first and referenced afterwards works. Restart
  `hugo server` after adding a file under `assets/`.
- A served bundle can look stale: the server writes to `public/`, and a build or clean in the same
  directory changes what it serves. Run it with `--destination /tmp/opencode/<name>` (or
  `--renderToMemory`), and before judging CSS `curl` the bundle URL from the page and grep for the
  new rule. Rapid edits, atomic renames and new glob matches left no `Concat` or `css.Build` bundle
  stale in the scratch tests.

## Inspecting rendered output

- `hugo build --minify -d /tmp/opencode/<name>-public --cleanDestinationDir`, then grep the minified
  form (`class=card`) and hashes (`\.[a-f0-9]{64}\.`). Check in a browser too:
  `google-chrome --headless=new --window-size=1280,900 --screenshot=/tmp/opencode/shot.png URL`,
  again at 375 px; `--dump-dom` prints the DOM after scripts ran.
