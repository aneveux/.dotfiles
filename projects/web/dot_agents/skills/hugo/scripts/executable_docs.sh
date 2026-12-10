#!/usr/bin/env bash
# Prints the path of a local mirror of the Hugo documentation (gohugoio/hugoDocs, the source of
# gohugo.io: content/en and data only, about 6 MB). Clones it on first use, refreshes it once a
# day, and keeps the stale copy when the network is down.
set -euo pipefail

dir="${HUGO_DOCS_DIR:-/tmp/opencode/hugo-docs}"
repo="https://github.com/gohugoio/hugoDocs.git"
stamp="$dir/.git/hugo-docs-fetched"
max_age=86400

clone() {
	mkdir -p "$(dirname "$dir")"
	git clone --quiet --depth 1 --filter=blob:none --sparse "$repo" "$dir"
	git -C "$dir" sparse-checkout set content/en data
	touch "$stamp"
}

refresh() {
	if git -C "$dir" fetch --quiet --depth 1 origin master && git -C "$dir" checkout --quiet --detach FETCH_HEAD; then
		touch "$stamp"
		return
	fi
	echo "hugo-docs: refresh failed, using the existing copy" >&2
}

if [[ ! -d "$dir/.git" ]]; then
	clone || {
		echo "hugo-docs: clone failed, read https://gohugo.io/ instead" >&2; exit 1
	}
elif [[ ! -f "$stamp" ]] || (($(date +%s) - $(stat -c %Y "$stamp") > max_age)); then
	refresh
fi

newest=$(grep -rhoE 'new-in [0-9]+\.[0-9]+\.[0-9]+' "$dir/content/en" | sort -V | tail -1 || true)
echo "hugo-docs: documents Hugo up to ${newest#new-in }" >&2
echo "$dir"
