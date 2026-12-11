#!/usr/bin/env bash
# Create a new site from the new-site starter template: copy it, fill its placeholders, put in the
# starter copy of the site's language, then set up git, mise and its lock, and the Python lock.
#
# Usage:
#   scaffold.sh <target-dir> --name "<Site name>" --domain <example.org> --repo <owner/name> \
#     --lang <fr|en|...> --description "<120 to 160 characters>" [--og-locale <ll_CC>] \
#     [--slug <slug>] [--branch <main>]
#
# --og-locale defaults to fr_FR for fr and en_US for en; any other language needs it. --slug
# defaults to the whole domain with its dots as hyphens (blog.example.org: blog-example-org), so
# two sites never share the VPS units and paths it names.
set -euo pipefail

# Character counts (the description's length) need a UTF-8 locale.
export LC_ALL=C.UTF-8

TEMPLATE="$(cd "$(dirname "${BASH_SOURCE[0]}")/../template" && pwd)"
readonly TEMPLATE
# The starter's page copy in other languages than the template's English, one directory per
# language, laid out as content/.
STARTER_COPY="$(cd "$(dirname "${BASH_SOURCE[0]}")/../starter-copy" && pwd)"
readonly STARTER_COPY

usage() {
	sed -n '5,12s/^# \{0,1\}//p' "${BASH_SOURCE[0]}" >&2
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
og_locale=""
slug=""
branch="main"

while (($# > 0)); do
	case "$1" in
	--name | --domain | --repo | --lang | --description | --og-locale | --slug | --branch)
		(($# >= 2)) || fail "$1 needs a value"
		case "$1" in
		--name) name="$2" ;;
		--domain) domain="$2" ;;
		--repo) repo="$2" ;;
		--lang) lang="$2" ;;
		--description) description="$2" ;;
		--og-locale) og_locale="$2" ;;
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
	slug="${domain//./-}"
fi
[[ "$slug" =~ ^[a-z0-9][a-z0-9-]*$ ]] || fail "--slug $slug must be lowercase [a-z0-9-]"

# The name and the description sit in double-quoted TOML strings (hugo.toml).
for value in "$name" "$description"; do
	[[ "$value" != *[\"\\]* ]] || fail "the name and the description cannot hold a double quote or a backslash"
	[[ "$value" != *$'\n'* ]] || fail "the name and the description fit on one line"
done
((${#description} >= 120 && ${#description} <= 160)) ||
	fail "--description is ${#description} characters, it needs 120 to 160"

if [[ -z "$og_locale" ]]; then
	case "$lang" in
	fr) og_locale="fr_FR" ;;
	en) og_locale="en_US" ;;
	*) fail "--og-locale is needed for --lang $lang: its language and territory, such as ${lang}_XX" ;;
	esac
fi
[[ "$og_locale" =~ ^[a-z]{2,3}_[A-Z]{2}$ ]] || fail "--og-locale $og_locale is not language_TERRITORY, such as pt_BR"

declare -A placeholders=(
	[__SITE_NAME__]="$name"
	[__DOMAIN__]="$domain"
	[__REPO__]="$repo"
	[__SLUG__]="$slug"
	[__LANG__]="$lang"
	[__OG_LOCALE__]="$og_locale"
	[__DESCRIPTION__]="$description"
	[__BRANCH__]="$branch"
	[__DATE__]="$(date +%F)"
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
if [[ -d "$STARTER_COPY/$lang" ]]; then
	cp -a "$STARTER_COPY/$lang/." "$target/content/"
elif [[ "$lang" != en ]]; then
	untranslated_copy=1
fi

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
# The tools' download URLs and checksums for CI's platform: jdx/mise-action installs --locked.
mise lock --quiet --platform linux-x64
mise exec -- uv lock --quiet

cat <<EOF
Created $name in $target.

Next steps:
  cd $target
  mise install                 # the pinned tools (Hugo, Python, uv, linters)
  uv sync                      # the site checks' dependencies (mise run shots adds Playwright)
  mise run check               # lint, tests, production build, links: must pass
  git add -A && git commit -m "🎉 Start $name from the new-site starter"
  gh repo create $repo --private --source . --remote origin --push   # or --public
Then set up the server with the static-hosting skill (docs/DEPLOYMENT.md), and release with a
vX.Y.Z tag.
EOF
if [[ -n "${untranslated:-}" ]]; then
	echo "i18n/$lang.toml is a copy of i18n/en.toml: translate its strings."
fi
if [[ -n "${untranslated_copy:-}" ]]; then
	echo "content/ holds the starter's English copy under lang=\"$lang\": translate it."
fi
