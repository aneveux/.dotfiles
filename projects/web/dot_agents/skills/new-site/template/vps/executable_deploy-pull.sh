#!/usr/bin/env bash
# Pull-based deploy for __DOMAIN__, run by __SLUG__-deploy.service (its timer, every 15 minutes).
#
# Reads the latest GitHub release of __REPO__. When its tag differs from the one deployed, downloads
# site.tar.gz and refuses it unless it holds regular files and directories only, an index.html, and
# a version.txt that names that tag and the commit the tag points to (read from the API, through an
# annotated tag). Then extracts it into a release directory of its own and swaps the web root, a
# symlink, to it in one rename: nginx serves the old release or the new one, never a mix. The
# release before stays for a rollback by hand (docs/DEPLOYMENT.md), older ones are removed.
# Outbound only: no inbound SSH, no secret on GitHub's side.
#
# Layout, in the web root's parent (My Webapp: /var/www/my_webapp__N):
#   www -> releases/<tag>.<random>   WEBAPP_PATH, a symlink after the first deploy, which moves the
#                                    directory it finds there to releases/ as the release before
#   releases/                        the current release and the one before
#
# Environment, from /etc/default/__SLUG__-deploy:
#   GITHUB_TOKEN  fine-grained token, Contents: read-only on __REPO__
#   WEBAPP_PATH   absolute path nginx serves the site from. The unit's ReadWritePaths= must name its
#                 parent, which the web server's user must be able to traverse: My Webapp makes it
#                 root:root 750 with an ACL for www-data, and this script leaves it as it is.
#   WEBAPP_OWNER  owner:group of the deployed files (My Webapp: my_webapp__N:www-data): directories
#                 750, files 640, so the group is the one nginx runs as.
set -euo pipefail

readonly REPO="__REPO__"
readonly API="https://api.github.com/repos/${REPO}"
# systemd sets STATE_DIRECTORY from the unit's StateDirectory=.
readonly STATE_FILE="${STATE_DIRECTORY:-/var/lib/__SLUG__-deploy}/current-tag"
readonly TAG_FORMAT='^v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$'

# The download, and a release directory until it is live: removed on any exit.
work=""
incoming=""
trap 'rm -rf -- ${work:+"$work"} ${incoming:+"$incoming"}' EXIT

fail() {
	echo "ERROR: $*, nothing deployed" >&2
	exit 1
}

# GitHub API call: github <accept> <url> [curl options]. The token goes in a header read from
# stdin, so it never shows in the process list.
github() {
	local accept="$1" url="$2"
	shift 2
	curl --fail --silent --show-error --proto '=https' --proto-redir '=https' \
		--connect-timeout 10 --max-time 300 --retry 3 \
		--header @- --header "Accept: ${accept}" --header "X-GitHub-Api-Version: 2022-11-28" \
		"$@" "$url" <<<"Authorization: Bearer ${GITHUB_TOKEN}"
}

# The commit a tag points to, through any annotated tag objects.
tag_commit() {
	local object type sha hops
	object=$(github application/vnd.github+json "${API}/git/ref/tags/$1")
	for hops in 1 2 3 4; do
		type=$(jq -r '.object.type // empty' <<<"$object")
		sha=$(jq -r '.object.sha // empty' <<<"$object")
		[[ $sha =~ ^[0-9a-f]{40}$ ]] || return 1
		case "$type" in
		commit)
			printf '%s' "$sha"
			return 0
			;;
		tag) object=$(github application/vnd.github+json "${API}/git/tags/${sha}") ;;
		*) return 1 ;;
		esac
	done
	echo "tag $1: more than $hops annotated tags in a row" >&2
	return 1
}

# Checks an archive and installs it as the live release: install_release <archive> <tag> <commit>.
install_release() {
	local archive="$1" tag="$2" commit="$3"
	local parent releases previous="" link listing odd entry version live
	parent=$(dirname "$WEBAPP_PATH")
	releases="$parent/releases"
	[[ -d $parent && -w $parent ]] ||
		fail "${parent} is not a writable directory: the unit's ReadWritePaths= must name it (docs/DEPLOYMENT.md)"

	# Only regular files and directories: a symlink or a hard link would let nginx serve any file
	# the web server can read, and a device node has nothing to do in a site. Listed before
	# extracting, then checked again on the extracted tree.
	listing=$(tar --list --verbose --gzip --file "$archive") || fail "release ${tag}: site.tar.gz is not a gzipped tar"
	if grep -qv '^[-d]' <<<"$listing"; then
		fail "release ${tag}: site.tar.gz holds something other than files and directories"
	fi

	install -d -m 750 -o "${WEBAPP_OWNER%%:*}" -g "${WEBAPP_OWNER##*:}" "$releases"
	incoming=$(mktemp -d "$releases/${tag}.XXXXXX")
	tar --extract --gzip --file "$archive" --directory "$incoming" --no-same-owner --no-same-permissions
	odd=$(find "$incoming" -mindepth 1 \( \( ! -type f ! -type d \) -o \( -type f -links +1 \) \) -print -quit)
	[[ -z $odd ]] || fail "release ${tag}: ${odd#"$incoming"/} is neither a file nor a directory"

	[[ -f $incoming/index.html && -s $incoming/index.html ]] || fail "release ${tag} has no index.html"
	[[ -f $incoming/version.txt ]] || fail "release ${tag} has no version.txt"
	version=$(head -c 200 "$incoming/version.txt")
	[[ ${version%$'\n'} == "${tag} ${commit}" ]] ||
		fail "release ${tag}: version.txt says '${version%$'\n'}', the tag is '${tag} ${commit}'"

	find "$incoming" -type d -exec chmod 750 {} +
	find "$incoming" -type f -exec chmod 640 {} +
	chown -R "$WEBAPP_OWNER" "$incoming"

	if [[ -L $WEBAPP_PATH ]]; then
		previous=$(basename "$(readlink "$WEBAPP_PATH")")
	elif [[ -d $WEBAPP_PATH ]]; then
		# First deploy: the web root is still a directory. It moves to releases/ as the release
		# before, and the path serves nothing for the instant between the two renames.
		previous="initial.$(date +%Y%m%d%H%M%S)"
		mv -T "$WEBAPP_PATH" "$releases/$previous"
	fi
	link="$WEBAPP_PATH.new"
	rm -f "$link"
	ln -s "releases/$(basename "$incoming")" "$link"
	mv -T "$link" "$WEBAPP_PATH"
	live=$(basename "$incoming")
	incoming=""

	for entry in "$releases"/*; do
		case "$(basename "$entry")" in
		"$live" | "$previous") ;;
		*) rm -rf -- "$entry" ;;
		esac
	done
}

main() {
	: "${WEBAPP_PATH:?WEBAPP_PATH must be set}" "${WEBAPP_OWNER:?WEBAPP_OWNER must be set}"
	: "${GITHUB_TOKEN:?GITHUB_TOKEN must be set}"
	[[ $WEBAPP_PATH == /*/* && $WEBAPP_PATH != */ ]] || fail "WEBAPP_PATH ${WEBAPP_PATH} is not an absolute path below /"
	[[ $WEBAPP_OWNER == ?*:?* ]] || fail "WEBAPP_OWNER ${WEBAPP_OWNER} is not owner:group"

	local release tag current="" asset_url commit
	release=$(github application/vnd.github+json "${API}/releases/latest")
	tag=$(jq -r '.tag_name // empty' <<<"$release")
	[[ $tag =~ $TAG_FORMAT ]] || fail "the latest release of ${REPO} has no vX.Y.Z tag (${tag:-none})"
	if [[ -f $STATE_FILE ]]; then
		current=$(<"$STATE_FILE")
	fi
	if [[ $tag == "$current" ]]; then
		exit 0
	fi

	asset_url=$(jq -r '[.assets[] | select(.name == "site.tar.gz")] | if length == 1 then .[0].url else empty end' <<<"$release")
	[[ -n $asset_url ]] || fail "release ${tag} has no single site.tar.gz"
	commit=$(tag_commit "$tag") || fail "release ${tag}: the tag's commit could not be read from the API"

	echo "Deploying ${current:-nothing} -> ${tag} (${commit})"
	work=$(mktemp -d)
	github application/octet-stream "$asset_url" --location --output "$work/site.tar.gz"
	install_release "$work/site.tar.gz" "$tag" "$commit"

	mkdir -p "$(dirname "$STATE_FILE")"
	printf '%s\n' "$tag" >"$STATE_FILE.new"
	mv -f "$STATE_FILE.new" "$STATE_FILE"
	echo "Deployed ${tag}"
}

# Sourced (the dry run of docs/DEPLOYMENT.md calls install_release), it only defines the functions.
if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
	main "$@"
fi
