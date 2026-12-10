# Deployment: __DOMAIN__

Single source of truth for the infrastructure. Other docs point here. The `static-hosting` skill
sets up the server side; record here what it did for this site (the host, the paths, the dates).

## Overview

Pull-based: a tag builds the site on GitHub Actions, the VPS pulls the release. No secret on the
GitHub side, no inbound SSH from CI.

```text
git tag vX.Y.Z && git push origin vX.Y.Z
  -> .github/workflows/deploy.yml (workflow "Release")
       mise run check (lint, site checks, production build, links)
       public/version.txt = "<tag> <commit>"
       site.tar.gz attached to the vX.Y.Z release
  -> VPS: __SLUG__-deploy.timer, every 15 minutes
       vps/deploy-pull.sh compares the latest release tag with /var/lib/__SLUG__-deploy/current-tag
       downloads site.tar.gz with a read-only token, checks it holds index.html and version.txt,
       rsyncs it into the web root
  -> nginx (Let's Encrypt) serves it, headers and 404 page from vps/nginx-security.conf
```

| Component | Provided by |
| --- | --- |
| Web server, HTTPS | nginx and Let's Encrypt on the VPS (`static-hosting` skill) |
| Static site | the web root that `WEBAPP_PATH` names |
| Backups | to record |

## DNS

| Type | Name | Value |
| --- | --- | --- |
| A (and AAAA if the VPS has IPv6) | __DOMAIN__ | VPS |
| A or CNAME | www.__DOMAIN__ | VPS, or __DOMAIN__ |

`www` redirects to the apex with a 301 that keeps the path.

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

With `curl`, `jq` and `rsync` installed, and the files in `/tmp/` (above):

```bash
install -d -m 755 /opt/__SLUG__
install -m 755 /tmp/deploy-pull.sh /opt/__SLUG__/deploy-pull.sh
install -m 644 /tmp/__SLUG__-deploy.service /tmp/__SLUG__-deploy.timer /etc/systemd/system/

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
it before it expires. Rotating it is the `read` and `printf` lines again.

The timer runs as soon as it is enabled, so the first deploy goes by hand, its log in front of you:
it ends with `Deployed vX.Y.Z`. A curl error 401 or 404 means the token doesn't cover the
repository or lacks Contents read.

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
curl -sI https://www.__DOMAIN__/ | grep -iE '^HTTP|location' # redirect to the apex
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

The deploy ships the site only. When a release changes `vps/nginx-security.conf` (a new inline
script hash, an origin), run the deploy by hand and install the include right after: the pages and
the CSP hashes change together.

## Operations

```bash
systemctl status __SLUG__-deploy.timer
journalctl -u __SLUG__-deploy.service -n 50
cat /var/lib/__SLUG__-deploy/current-tag
```

Rolling back: publish a new tag from the commit to restore (`git tag v1.2.4 <commit>`), the timer
deploys it like any release. The deploy only ever follows the latest release.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| A tag doesn't deploy | `site.tar.gz` in the release? The token expired? The script refuses an archive without `index.html` and `version.txt` |
| Pages without styles, assets answer 404 | The include sits at server level instead of inside the site's `location /` |
| An unknown URL shows nginx's 404 page, not the site's | Another `error_page 404` loaded before the include: nginx keeps the first one |
| `nginx -t` fails on the include | A regex holding `{` or `;` must be quoted, as the fingerprinted-assets location is |
| The console reports a blocked inline script | The include on the server is older than the release: install the one of the deployed tag |
