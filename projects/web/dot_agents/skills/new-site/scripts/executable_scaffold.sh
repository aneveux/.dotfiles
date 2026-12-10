#!/usr/bin/env bash
# Create a new site from the new-site starter template: copy it, fill its placeholders, then set up
# git, mise and the Python lock.
#
# Usage:
#   scaffold.sh <target-dir> --name "<Site name>" --domain <example.org> --repo <owner/name> \
#     --lang <fr|en|...> --description "<120 to 160 characters>" [--slug <slug>] [--branch <main>]
set -euo pipefail

# Character counts (the description's length) need a UTF-8 locale.
export LC_ALL=C.UTF-8

TEMPLATE="$(cd "$(dirname "${BASH_SOURCE[0]}")/../template" && pwd)"
readonly TEMPLATE

usage() {
	sed -n '5,7s/^# \{0,1\}//p' "${BASH_SOURCE[0]}" >&2
	exit 2
}

fail() {
	echo "scaffold.sh: $*" >&2
	exit 1
}

target=""
name=""
domain=""
repo=""
lang=""
description=""
slug=""
branch="main"

while (($# > 0)); do
	case "$1" in
	--name | --domain | --repo | --lang | --description | --slug | --branch)
		(($# >= 2)) || fail "$1 needs a value"
		case "$1" in
		--name) name="$2" ;;
		--domain) domain="$2" ;;
		--repo) repo="$2" ;;
		--lang) lang="$2" ;;
		--description) description="$2" ;;
		--slug) slug="$2" ;;
		--branch) branch="$2" ;;
		esac
		shift 2
		;;
	-h | --help) usage ;;
	-*) fail "unknown option $1" ;;
	*)
		[[ -z "$target" ]] || fail "one target directory only"
		target="$1"
		shift
		;;
	esac
done

[[ -n "$target" && -n "$name" && -n "$domain" && -n "$repo" && -n "$lang" && -n "$description" ]] || usage

if [[ -e "$target" ]]; then
	[[ -d "$target" ]] || fail "$target exists and is not a directory"
	[[ -z "$(ls -A "$target")" ]] || fail "$target is not empty"
fi

[[ "$domain" =~ ^([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}$ ]] || fail "--domain $domain is not a lowercase domain name"
[[ "$repo" =~ ^[A-Za-z0-9-]+/[A-Za-z0-9._-]+$ ]] || fail "--repo $repo is not owner/name"
[[ "$lang" =~ ^[a-z]{2,3}$ ]] || fail "--lang $lang is not a two- or three-letter language code"
[[ "$branch" =~ ^[A-Za-z0-9._/-]+$ ]] || fail "--branch $branch is not a branch name"
if [[ -z "$slug" ]]; then
	slug="${domain%%.*}"
fi
[[ "$slug" =~ ^[a-z0-9][a-z0-9-]*$ ]] || fail "--slug $slug must be lowercase [a-z0-9-]"

# The name and the description sit in double-quoted TOML strings (hugo.toml).
for value in "$name" "$description"; do
	[[ "$value" != *[\"\\]* ]] || fail "the name and the description cannot hold a double quote or a backslash"
	[[ "$value" != *$'\n'* ]] || fail "the name and the description fit on one line"
done
((${#description} >= 120 && ${#description} <= 160)) ||
	fail "--description is ${#description} characters, it needs 120 to 160"

case "$lang" in
fr) og_locale="fr_FR" ;;
en) og_locale="en_US" ;;
*) og_locale="${lang}_${lang^^}" ;;
esac

declare -A placeholders=(
	[__SITE_NAME__]="$name"
	[__DOMAIN__]="$domain"
	[__REPO__]="$repo"
	[__SLUG__]="$slug"
	[__LANG__]="$lang"
	[__OG_LOCALE__]="$og_locale"
	[__DESCRIPTION__]="$description"
	[__BRANCH__]="$branch"
	[__YEAR__]="$(date +%Y)"
)

# Bash 5.2 expands & in a pattern substitution's replacement unless it is quoted; quoting the value
# below is enough, and this makes it explicit.
shopt -u patsub_replacement 2>/dev/null || true

fill() {
	local file="$1" content key
	IFS= read -r -d '' content <"$file" || true
	for key in "${!placeholders[@]}"; do
		content="${content//"$key"/"${placeholders[$key]}"}"
	done
	printf '%s' "$content" >"$file"
}

mkdir -p "$target"
cp -a "$TEMPLATE/." "$target/"
target="$(cd "$target" && pwd)"
# Stored under another name, so that OpenCode doesn't load the starter's placeholders as
# instructions when an agent reads the template.
mv "$target/AGENTS.template.md" "$target/AGENTS.md"

while IFS= read -r -d '' file; do
	fill "$file"
done < <(grep -rlIZ --exclude-dir=.git -e '__[A-Z_]*__' "$target")

for unit in "$target"/vps/__SLUG__-deploy.*; do
	[[ -e "$unit" ]] || continue
	mv "$unit" "${unit/__SLUG__/$slug}"
done

if [[ ! -f "$target/i18n/$lang.toml" ]]; then
	cp "$target/i18n/en.toml" "$target/i18n/$lang.toml"
	untranslated=1
fi

leftover="$(grep -rlI --exclude-dir=.git -e '__[A-Z_]*__' "$target" || true)"
[[ -z "$leftover" ]] || fail "placeholders left in: $leftover"

cd "$target"
git init --quiet -b "$branch"
mise trust --quiet
mise exec -- uv lock --quiet

cat <<EOF
Created $name in $target.

Next steps:
  cd $target
  mise install                 # the pinned tools (Hugo, Python, uv, linters)
  uv sync                      # the site checks' dependencies
  mise run check               # lint, tests, production build, links: must pass
  git add -A && git commit -m "🎉 Start $name from the new-site starter"
  gh repo create $repo --private --source . --remote origin --push   # or --public
Then set up the server with the static-hosting skill (docs/DEPLOYMENT.md), and release with a
vX.Y.Z tag.
EOF
if [[ -n "${untranslated:-}" ]]; then
	echo "i18n/$lang.toml is a copy of i18n/en.toml: translate its strings."
fi
