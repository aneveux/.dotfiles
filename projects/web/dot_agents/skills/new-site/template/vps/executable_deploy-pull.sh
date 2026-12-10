#!/usr/bin/env bash
# Pull-based deploy for __DOMAIN__, run by __SLUG__-deploy.timer.
#
# Reads the latest GitHub release of __REPO__. When its tag differs from the one deployed,
# downloads site.tar.gz, checks it holds a site, and rsyncs it into the directory nginx serves.
# Outbound only: no inbound SSH, no secret on GitHub's side.
#
# Environment, from /etc/default/__SLUG__-deploy:
#   GITHUB_TOKEN  fine-grained token, Contents: read-only on __REPO__
#   WEBAPP_PATH   absolute path of the directory nginx serves the site from
#   WEBAPP_OWNER  owner:group of the deployed files (e.g. __SLUG__:www-data)
set -euo pipefail

readonly REPO="__REPO__"
readonly STATE_FILE="/var/lib/__SLUG__-deploy/current-tag"
readonly WEBAPP_PATH="${WEBAPP_PATH:?WEBAPP_PATH must be set}"
readonly WEBAPP_OWNER="${WEBAPP_OWNER:?WEBAPP_OWNER must be set}"
readonly GITHUB_TOKEN="${GITHUB_TOKEN:?GITHUB_TOKEN must be set}"

# GitHub API call; the Accept header picks JSON metadata or the asset's bytes.
github() {
	local accept="$1"
	shift
	curl -fsS --retry 3 \
		-H "Authorization: Bearer ${GITHUB_TOKEN}" \
		-H "Accept: ${accept}" \
		-H "X-GitHub-Api-Version: 2022-11-28" \
		"$@"
}

mkdir -p "$(dirname "$STATE_FILE")"

release="$(github application/vnd.github+json "https://api.github.com/repos/${REPO}/releases/latest")"
latest_tag="$(jq -r '.tag_name // empty' <<<"$release")"
if [[ -z "$latest_tag" ]]; then
	echo "ERROR: no latest release found for ${REPO}" >&2
	exit 1
fi

current_tag=""
if [[ -f "$STATE_FILE" ]]; then
	current_tag="$(<"$STATE_FILE")"
fi
if [[ "$latest_tag" == "$current_tag" ]]; then
	exit 0
fi

asset_url="$(jq -r '.assets[] | select(.name == "site.tar.gz") | .url' <<<"$release")"
if [[ -z "$asset_url" ]]; then
	echo "ERROR: site.tar.gz is missing from release ${latest_tag}" >&2
	exit 1
fi

echo "Deploying ${current_tag:-nothing} -> ${latest_tag}"

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/site"

github application/octet-stream -L "$asset_url" -o "$work/site.tar.gz"
tar -xzf "$work/site.tar.gz" -C "$work/site"

# An empty or broken archive must never replace the live site (rsync --delete).
if [[ ! -s "$work/site/index.html" || ! -s "$work/site/version.txt" ]]; then
	echo "ERROR: release ${latest_tag} has no index.html or version.txt, nothing deployed" >&2
	exit 1
fi

rsync -a --delete "$work/site/" "$WEBAPP_PATH/"
chown -R "$WEBAPP_OWNER" "$WEBAPP_PATH/"
chmod 750 "$(dirname "$WEBAPP_PATH")"
chgrp www-data "$(dirname "$WEBAPP_PATH")"

echo "$latest_tag" >"$STATE_FILE"
echo "Deployed ${latest_tag}"
