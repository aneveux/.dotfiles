---
name: static-hosting
description: "Serving a static site from ~/projects/web on a YunoHost VPS: the nginx include (security headers, CSP, cache rules, 404 page), pull-based deploys of GitHub releases by a systemd timer, DNS and certificates, Umami analytics, checks after a deploy, troubleshooting. Use for anything in a project's vps/ directory or docs/DEPLOYMENT.md, a new site's server setup, or a release that changes the CSP."
---

# Static hosting

The sites under `~/projects/web` are static Hugo builds served by nginx on a YunoHost VPS. The
project's `docs/DEPLOYMENT.md` holds its own values (domain, app id, paths, token expiry); this
skill holds what is the same for every site. Commands on the VPS run as root. Never run one from an
agent: write it out for Antoine, who runs it and reports back.

## Model

```text
git tag vX.Y.Z && git push origin vX.Y.Z          (/release)
  -> .github/workflows/deploy.yml: refuses a tag other than vX.Y.Z or a commit off the default
     branch, mise run check, public/version.txt = "<tag> <commit>", the GitHub release created with
     site.tar.gz in one step (never uploaded to again), marked latest
  -> VPS: <slug>-deploy.timer every 15 minutes runs deploy-pull.sh: latest release tag vs
     /var/lib/<slug>-deploy/current-tag, download with a read-only token, refuse an archive with
     anything but files and directories, without index.html, or whose version.txt doesn't name the
     tag and the commit the API gives for it; extract it into releases/<tag>.<random> next to the
     My Webapp www, and swap www, a symlink, to it in one rename
  -> nginx (YunoHost, Let's Encrypt) serves it, headers and 404 from vps/nginx-security.conf
```

Pull, never push: no secret on GitHub's side, no inbound SSH from CI. The deploy follows
`releases/latest`, which GitHub ranks by the date of the tag's commit unless a release says
otherwise: the release workflow passes `--latest`, so the newest tag always wins. Rolling back is a
new tag on the commit to restore (`git tag v1.2.4 <commit>`, on the default branch), released and
deployed like any other. The server keeps the release before the current one: pointing `www` back
to it (`ln -s releases/<it> www.new && mv -T www.new www`) is the emergency rollback, followed by
the tag so GitHub and the server agree.

Turn on immutable releases in each site's repository (Settings, General, Releases): a published
release's assets and tag can't change any more, so the archive the server checks against
`version.txt` and the tag's commit is the one CI built. The workflow's one-step `gh release create`
drafts, uploads, then publishes, which immutable releases allow.

| Piece | Where |
| --- | --- |
| Security and cache headers, 404 | `vps/nginx-security.conf`, installed as an include |
| Deploy | `vps/deploy-pull.sh`, `vps/<slug>-deploy.service`, `vps/<slug>-deploy.timer` |
| Token and paths | `/etc/default/<slug>-deploy` on the VPS, never in the repo |
| Writable paths | `/etc/systemd/system/<slug>-deploy.service.d/paths.conf`: `ReadWritePaths=` the web root's parent |
| Releases | `releases/` next to the web root: the live one and the one before |
| State | `/var/lib/<slug>-deploy/current-tag` (`StateDirectory=`) |

The `new-site` template ships all of these.

## The nginx include

- YunoHost owns nginx and the certificates. Never edit the main vhost or the app's own file, never
  install another web server: add an include.
- My Webapp includes `/etc/nginx/conf.d/<domain>.d/<app>.d/*.conf` inside its
  `location / { alias .../www/; }`, so nested locations inherit the alias: the include goes there
  (`<app>` is `my_webapp__N`). One level up, in `<domain>.d/`, its regex locations sit next to the
  webapp's location with no `root`, win over it, and answer 404 for every asset they match.
- `add_header` in a location drops every header of the enclosing block: each location repeats the
  headers it needs, and the CSP is identical everywhere (`tests/test_csp.py` checks both).
- A regex holding `{` or `;` must be quoted: `location ~* "\.[0-9a-f]{64}\.(css|js|mjs)$"`. An
  unquoted `{` opens a block and `nginx -t` fails.
- Two `error_page` lines for one code both pass `nginx -t`, and nginx keeps the first; a glob include
  loads files in alphabetical order. My Webapp's `custom_error_file` writes `error-code.conf`
  (`error_page 404 /error/404.html`), which then beats the site's own: install with
  `custom_error_file=0`, or set it to 0 and delete the file by hand (its config panel fails with
  `changed[with_sftp]: unbound variable`).
- YunoHost adds server-level headers of its own (a second CSP with `upgrade-insecure-requests`,
  duplicate `X-Frame-Options` and `X-Content-Type-Options`). A browser enforces both CSPs, so neither
  loosens the other.
- Test a new include in an `nginx:stable` container that reproduces My Webapp's location before the
  VPS, and run `nginx -t` before every reload.

Cache rules, by location:

| Files | `Cache-Control` |
| --- | --- |
| Fingerprinted CSS and JS (`\.[0-9a-f]{64}\.`), WOFF2, versioned vendor paths | `public, max-age=31536000, immutable` |
| Images | `public, max-age=604800` |
| Downloads that can be republished (PDFs) | `public, max-age=86400` |
| HTML | `public, max-age=3600, must-revalidate` |
| `/version.txt` | `no-cache` |

## CSP

- Start from `default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:;
  font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self';
  frame-ancestors 'self'`, and widen only for what a page loads, listed in the project's Third-party
  origins slot. Add `'unsafe-inline'` to `style-src` only when inline `style` attributes are
  unavoidable; never to `script-src`.
- An inline script is allowed by its sha256. Write it in the Hugo minifier's output form so the dev
  server and the production build give the same bytes; `tests/test_csp.py` prints the hash to add.
- WebAssembly needs `'wasm-unsafe-eval'`, a worker `worker-src 'self'`, analytics its origin in both
  `script-src` and `connect-src`.
- The deploy ships the site, not the include, so a release that changes the CSP takes the include
  by hand, in the order that never blocks a page. A release that only adds to it (a new hash, an
  origin): install its include first, then deploy; the old pages don't mind the extra allowance. A
  release that only removes (a hash or an origin no page uses any more): deploy first, then install
  the include. One that does both: split it in two releases, or deploy by hand and install the
  include right after.
- No inline `style` attribute or `<style>` element under `style-src 'self'`: Hugo writes both
  unless told otherwise (`markup.highlight.noClasses = false`, a table render hook with classes; the
  `hugo` skill), and `tests/test_csp.py` checks the built pages.

## A new site on the VPS

1. DNS: A (and AAAA) for the apex and `www`, plus any subdomain (analytics). If the site publishes
   addresses: MX, SPF, DKIM and DMARC from the mail host, and a test message to each address
   (`dkim=pass`, `spf=pass` in its headers).
2. Domain, certificate and app:

   ```bash
   yunohost domain add <domain>
   yunohost domain cert install <domain>
   yunohost app install my_webapp --args "domain=<domain>&path=/&with_sftp=0&init_main_permission=visitors&phpversion=none&database=none&custom_error_file=0"
   ```

   Note the app id (`my_webapp__N`) and its `www` path (`/var/www/my_webapp__N/www`).
3. `www`: a domain added without an app answers a 302 to the SSO portal. Install the Redirect app
   on it (`redirect_type=redirect`, target without a trailing slash: it appends `$request_uri`). It
   answers 302; a 301 needs an include of our own, and a check of the certificate renewal after.
4. From a checkout of the tag being deployed (`scp vps/* <vps>:/tmp/`), with `curl`, `jq` and GNU
   `tar` on the VPS:

   ```bash
   install -m 640 /tmp/nginx-security.conf /etc/nginx/conf.d/<domain>.d/my_webapp__N.d/security.conf
   nginx -t && systemctl reload nginx

   install -d -m 755 /opt/<slug>
   install -m 755 /tmp/deploy-pull.sh /opt/<slug>/deploy-pull.sh
   install -m 644 /tmp/<slug>-deploy.service /tmp/<slug>-deploy.timer /etc/systemd/system/
   install -d -m 755 /etc/systemd/system/<slug>-deploy.service.d
   printf '[Service]\nReadWritePaths=/var/www/my_webapp__N\n' > /etc/systemd/system/<slug>-deploy.service.d/paths.conf
   read -rs GITHUB_TOKEN
   (umask 077; printf 'GITHUB_TOKEN=%s\nWEBAPP_PATH=/var/www/my_webapp__N/www\nWEBAPP_OWNER=my_webapp__N:www-data\n' "$GITHUB_TOKEN" > /etc/default/<slug>-deploy)
   unset GITHUB_TOKEN
   systemctl daemon-reload
   systemctl start <slug>-deploy.service
   journalctl -u <slug>-deploy.service -n 20 --no-pager
   systemctl enable --now <slug>-deploy.timer
   ```

   The token is fine-grained: this repository only, Contents read-only (it reads the release, its
   asset and the tag's ref), the longest expiry, and a reminder to rotate it (the `read` and
   `printf` lines again). `read -rs` keeps it out of the history and the process list, and the
   script hands it to curl on stdin, never as an argument. The first deploy runs by hand and ends
   with `Deployed vX.Y.Z`; a curl 401 or 404 means the token doesn't cover the repository.

   The swap fits My Webapp: its nginx location is `alias /var/www/my_webapp__N/www/`, and nginx
   follows a symlink there (`disable_symlinks` is off by default), resolving it per request. Its
   install script creates `www` once; its upgrade only runs `chown -R my_webapp__N:www-data` on the
   app directory, which doesn't follow the symlink, and leaves `www` alone. The app directory stays
   `root:root 750` with an ACL that lets `www-data` traverse it; the script creates `releases/` in it
   as `my_webapp__N:www-data 750`, files 640, and never touches the app directory's own mode. Both
   releases sit inside the app directory, so a YunoHost backup of the app holds the live one. The
   first deploy moves the `www` directory the app created into `releases/`: the only moment the
   path serves nothing, between two renames.

   The unit is sandboxed: `ProtectSystem=strict` and the drop-in's `ReadWritePaths=` (systemd
   expands no variable from the environment file there), private `/tmp` and devices, no new
   privileges, three capabilities (chown, DAC override, fowner), a system call filter. A deploy the
   drop-in doesn't cover fails with "not a writable directory" before touching anything.

## After a deploy

```bash
site=https://<domain>
curl -s $site/version.txt                                   # the tag and commit just released
curl -sI $site/ | grep -iE 'content-security|x-frame|referrer|permissions|cache-control'
curl -sI $site/does-not-exist/ | head -1                    # 404
curl -s $site/does-not-exist/ | grep -o '<title>[^<]*'      # the site's own 404 page
curl -sI $site/version.txt | grep -i cache-control          # no-cache
curl -sI $site/$(curl -s $site/ | grep -o 'css/main[^ >"]*' | head -1) | grep -iE '^HTTP|cache-control'
curl -sI http://<domain>/ | grep -iE '^HTTP|location'       # 301 to https
curl -sI https://www.<domain>/ | grep -iE '^HTTP|location'  # 302 to the apex (Redirect app)
```

`hugo server` serves `.wasm` and `.js` with the right types whatever nginx does: check MIME types
of anything unusual with `curl -sI` on the live site. Then every page in a browser, phone and
desktop, both themes, and the analytics realtime view if there is one.

## Analytics (Umami on YunoHost)

- Cookieless and self-hosted, on its own subdomain. The tracker carries no SRI: its hash changes on
  every server upgrade and broke tracking silently three times. The CSP scopes the origin instead,
  and the site's `tests/test_assets.py` lists it as an origin without SRI.
- `yunohost app install umami --args "domain=stats.<domain>&path=/"`, then change the default
  password and add the website; its id goes in `hugo.toml`.
- The package splits access into `main` (dashboard), `api`, `script` and `recorder`. The last three
  must be granted to `visitors` or tracking needs SSO: `yunohost user permission list umami --full`.
  From outside: `/api/heartbeat` answering 200 and a GET on `/api/send` answering 405 mean the API
  reaches Umami; a 302 to `/yunohost/sso` means it sits behind the SSO.
- Take a dump before any upgrade (`sudo -u postgres pg_dump umami > ~/umami-$(date +%F).sql`).
  Package `3.3.1~ynh1` failed to upgrade and its rollback failed too, which deregistered the app:
  record such a recovery in the site's `docs/DEPLOYMENT.md`, where the next upgrade finds it.
- The tracker listens to `click` only: a middle click or "save link as" sends nothing, and a direct
  request for a file never reaches Umami (only nginx logs see it). It intercepts a link only when a
  before-send hook is set, otherwise `download` keeps working. Events go out with `keepalive` and
  survive the navigation. History changes count as page views, the hash ignored;
  `data-exclude-search="true"` drops the query string.

## Operations and troubleshooting

```bash
systemctl status <slug>-deploy.timer
journalctl -u <slug>-deploy.service -n 50
cat /var/lib/<slug>-deploy/current-tag
ls -l /var/www/my_webapp__N /var/www/my_webapp__N/releases   # www -> the live release
systemctl start <slug>-deploy.service      # deploy now instead of within 15 minutes
yunohost backup create                     # or --apps umami
```

| Symptom | Check |
| --- | --- |
| My Webapp's "It works!" page | The deploy hasn't run yet: `journalctl -u <slug>-deploy.service` |
| A tag doesn't deploy | Is its release the latest? `site.tar.gz` on it? Token expired? The journal names what the script refused: a link or a device in the archive, no `index.html`, a `version.txt` that isn't `<tag> <commit>` |
| "not a writable directory: the unit's ReadWritePaths=" | The drop-in `paths.conf` is missing or names another directory: `systemctl cat <slug>-deploy.service` |
| Pages without styles, assets answer 404 | The include sits in `<domain>.d/` instead of `<domain>.d/my_webapp__N.d/` |
| nginx's 404 page instead of the site's | `error-code.conf` in `my_webapp__N.d/` |
| `https://www` answers a 302 to `/yunohost/sso` | No app on the domain: install the Redirect app |
| `nginx -t` fails on the include | An unquoted regex holding `{` or `;` |
| Analytics don't track | `curl -I https://stats.<domain>/script.js` must answer 200. A 302 to the SSO on every path: no app bound to the domain, usually after a failed upgrade |

Testing the deploy script or its unit away from the VPS (checked on 2026-12-11):

- `systemd-analyze verify <unit>` and `systemd-analyze security --offline=yes <unit>` judge a unit
  file without loading it; the starter's scores 2.2 (OK).
- The script reads its state directory from `$STATE_DIRECTORY`, which `StateDirectory=` exports, so
  a test can run it unprivileged with that variable pointing into `/tmp/opencode/`.
- A harness that sources the script must not define a function named after a command the script
  calls (an `install` stub shadowed `install`), and a stub function sees the caller's `local`
  variables.
