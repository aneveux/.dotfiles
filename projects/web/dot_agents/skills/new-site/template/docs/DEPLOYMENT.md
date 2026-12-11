# Deployment: __DOMAIN__

Single source of truth for the infrastructure. Other docs point here. The `static-hosting` skill
sets up the server side; record here what it did for this site (the host, the paths, the dates).

## Overview

Pull-based: a tag builds the site on GitHub Actions, the VPS pulls the release. No secret on the
GitHub side, no inbound SSH from CI.

```text
git tag vX.Y.Z && git push origin vX.Y.Z
  -> .github/workflows/deploy.yml (workflow "Release")
       refuses a tag other than vX.Y.Z, or one on a commit that isn't on __BRANCH__
       mise run check (lint, site checks, production build, links)
       public/version.txt = "<tag> <commit>"
       the vX.Y.Z release created with site.tar.gz in one step, marked latest
  -> VPS: __SLUG__-deploy.timer, every 15 minutes
       vps/deploy-pull.sh compares the latest release tag with /var/lib/__SLUG__-deploy/current-tag,
       downloads site.tar.gz with a read-only token, refuses it unless it holds files and
       directories only, index.html, and a version.txt naming the tag and the commit the API gives
       for it; extracts it into releases/<tag>.<random> and swaps the web root's symlink to it
  -> nginx (Let's Encrypt) serves it, headers and 404 page from vps/nginx-security.conf
```

| Component | Provided by |
| --- | --- |
| Web server, HTTPS | nginx and Let's Encrypt on the VPS (`static-hosting` skill) |
| Static site | `WEBAPP_PATH`, a symlink to the live release in `releases/` next to it |
| Backups | to record |

## DNS

| Type | Name | Value |
| --- | --- | --- |
| A (and AAAA if the VPS has IPv6) | __DOMAIN__ | VPS |
| A or CNAME | www.__DOMAIN__ | VPS, or __DOMAIN__ |

`www` redirects to the apex and keeps the path. On YunoHost the Redirect app answers a 302; a 301
needs an nginx include of our own (`static-hosting` skill).

## Security headers and the 404 page

The commands here and in "Deploy units" run as root on the VPS, with the `vps/` files copied to
`/tmp/` from a checkout of the tag being deployed (`scp vps/* <vps>:/tmp/`): the include allows that
build's inline scripts by hash.

```bash
install -m 640 /tmp/nginx-security.conf <include directory of the site's location />/security.conf
nginx -t && systemctl reload nginx
```

The include goes inside the `location /` that serves the site, so its nested locations inherit that
location's `root` or `alias`. At server level, next to it, the regex locations would win over `/`
and serve from nginx's default root: every stylesheet, script and image would answer 404. Run
`nginx -t` on every change before a reload; a regex holding `{` must be quoted.

## Deploy units

With `curl`, `jq` and GNU `tar` installed, and the files in `/tmp/` (above). `WEBAPP_PATH` is the
directory nginx serves (My Webapp: `/var/www/my_webapp__N/www`); the first deploy turns it into a
symlink and keeps what was there in `releases/`, next to it. The unit's sandbox makes the whole file
system read-only but its state directory: the drop-in names the web root's parent, where the
releases go.

```bash
install -d -m 755 /opt/__SLUG__
install -m 755 /tmp/deploy-pull.sh /opt/__SLUG__/deploy-pull.sh
install -m 644 /tmp/__SLUG__-deploy.service /tmp/__SLUG__-deploy.timer /etc/systemd/system/
install -d -m 755 /etc/systemd/system/__SLUG__-deploy.service.d
printf '[Service]\nReadWritePaths=%s\n' <web root's parent> > /etc/systemd/system/__SLUG__-deploy.service.d/paths.conf

read -rs GITHUB_TOKEN    # paste the token: not echoed, kept out of the history and the process list
(umask 077; printf 'GITHUB_TOKEN=%s\nWEBAPP_PATH=<web root>\nWEBAPP_OWNER=<owner>:www-data\n' "$GITHUB_TOKEN" > /etc/default/__SLUG__-deploy)
unset GITHUB_TOKEN

systemctl daemon-reload
systemctl start __SLUG__-deploy.service
journalctl -u __SLUG__-deploy.service -n 20 --no-pager
systemctl enable --now __SLUG__-deploy.timer
```

The token: GitHub, Settings, Developer settings, Fine-grained tokens. Repository access `__REPO__`
only, permission Contents: read-only, the longest expiry allowed, and a calendar reminder to rotate
it before it expires. Rotating it is the `read` and `printf` lines again. The script hands it to
curl on stdin, never as an argument.

The timer runs as soon as it is enabled, so the first deploy goes by hand, its log in front of you:
it ends with `Deployed vX.Y.Z`. A curl error 401 or 404 means the token doesn't cover the
repository or lacks Contents read.

### Dry run

The checks and the swap run on a laptop against an archive built locally, with no token and no
root: sourced, the script only defines its functions.

```bash
mise run build
printf '%s %s\n' v0.0.0 "$(git rev-parse HEAD)" > public/version.txt
tar -czf /tmp/opencode/__SLUG__-site.tar.gz -C public .
root=$(mktemp -d /tmp/opencode/__SLUG__-deploy.XXXXXX) && mkdir "$root/www"
(WEBAPP_PATH=$root/www WEBAPP_OWNER=$(id -un):$(id -gn); source vps/deploy-pull.sh
 install_release /tmp/opencode/__SLUG__-site.tar.gz v0.0.0 "$(git rev-parse HEAD)")
ls -l "$root" "$root/releases"
```

## After the first deploy

```bash
site=https://__DOMAIN__
curl -s $site/version.txt                                    # the tag and commit just released
curl -sI $site/ | grep -iE 'content-security|x-frame|referrer|permissions|cache-control'
curl -sI $site/about/ | grep -iE 'content-security|cache-control'
curl -sI $site/does-not-exist/ | head -1                     # 404, and the page is the site's
curl -sI $site/version.txt | grep -i cache-control           # no-cache
curl -sI $site/$(curl -s $site/ | grep -o 'css/main[^ >"]*' | head -1) | grep -iE '^HTTP|cache-control'
curl -sI http://__DOMAIN__/ | grep -iE '^HTTP|location'      # 301 to https
curl -sI https://www.__DOMAIN__/ | grep -iE '^HTTP|location' # 302 to the apex (Redirect app)
```

Then in a browser: every page on a phone and a desktop, both themes, and the console free of CSP
errors.

## Releasing

```bash
git tag v1.2.3 && git push origin v1.2.3
gh run list --workflow deploy.yml --branch v1.2.3 --limit 1   # then gh run watch <id>
curl -s https://__DOMAIN__/version.txt
```

The timer deploys within 15 minutes. To deploy at once: `systemctl start __SLUG__-deploy.service`.
Turn on immutable releases once, in the repository's settings (General, Releases): a published
release's assets and tag then can't change, which the server's version check relies on.

The deploy ships the site only, so a release that changes the CSP in `vps/nginx-security.conf`
needs the include installed by hand, in the order that never blocks a page:

- it only adds (a new inline script hash, an origin): install the include first, then deploy. The
  old pages don't mind the extra allowance;
- it removes (an old hash, an origin no page uses any more): deploy first, then install the include.

A change that does both is split into two releases, or deployed by hand with the include installed
right after.

## Operations

```bash
systemctl status __SLUG__-deploy.timer
journalctl -u __SLUG__-deploy.service -n 50
cat /var/lib/__SLUG__-deploy/current-tag
ls -l <web root's parent> <web root's parent>/releases
```

Rolling back: publish a new tag on the commit to restore (`git tag v1.2.4 <commit>`, which must be
on __BRANCH__); the release workflow marks it latest explicitly, since GitHub would rank it by its
older commit date, and the timer deploys it like any release. In an emergency, point the web root
back to the release kept before the current one, then tag as above so GitHub and the server agree:

```bash
cd <web root's parent>
ln -s releases/<the release before> www.new && mv -T www.new www
```

## Troubleshooting

| Symptom | Check |
| --- | --- |
| A tag doesn't deploy | Its release is the latest? `site.tar.gz` on it? The token expired? The journal names what the script refused: a link or a device in the archive, no `index.html`, a `version.txt` that isn't `<tag> <commit>` |
| `... is not a writable directory: the unit's ReadWritePaths=` | The drop-in `paths.conf` is missing or names another directory: `systemctl cat __SLUG__-deploy.service` |
| Pages without styles, assets answer 404 | The include sits at server level instead of inside the site's `location /` |
| An unknown URL shows nginx's 404 page, not the site's | Another `error_page 404` loaded before the include: nginx keeps the first one |
| `nginx -t` fails on the include | A regex holding `{` or `;` must be quoted, as the fingerprinted-assets location is |
| The console reports a blocked inline script | The include on the server is older than the release: install the one of the deployed tag |
