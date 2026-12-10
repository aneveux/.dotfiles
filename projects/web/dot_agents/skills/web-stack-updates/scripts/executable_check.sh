#!/usr/bin/env bash
# Report what the shared web layer uses against the latest upstream versions, the sites' Hugo pins
# and contract versions, and the project learnings not yet harvested. Read-only: it changes nothing,
# and a source it can't reach shows as "unknown".
#
# Usage: check.sh [--projects]
#   --projects   also print `mise outdated --bump` for every site
# Environment: WEB_LAYER (default ~/projects/web), the layer to read.
set -euo pipefail

layer="${WEB_LAYER:-$HOME/projects/web}"
skills="$layer/.agents/skills"
sources="$layer/.agents/SOURCES.md"
projects=false
behind=0
status=unknown

for arg in "$@"; do
	case "$arg" in
	--projects) projects=true ;;
	-h | --help)
		sed -n '2,9p' "$0"
		exit 0
		;;
	*)
		echo "unknown argument: $arg" >&2
		exit 2
		;;
	esac
done

for tool in gh jq curl; do
	command -v "$tool" >/dev/null || {
		echo "$tool is required" >&2
		exit 2
	}
done

row() {
	printf '%-30s %-26s %-26s %s\n' "$1" "$2" "$3" "$4"
}

# Sets $status to current, behind or unknown, and counts what is behind. Called directly, never in
# $(...): a subshell would lose the count.
judge() {
	local in_use="$1" latest="$2" same="$3"
	if [[ -z $in_use || -z $latest ]]; then
		status=unknown
	elif [[ $same == true ]]; then
		status=current
	else
		status=behind
		behind=$((behind + 1))
	fi
}

same_commit() {
	[[ -n $1 && -n $2 && ($2 == "$1"* || $1 == "$2"*) ]] && echo true || echo false
}

same_value() {
	[[ $1 == "$2" ]] && echo true || echo false
}

source_commit() {
	# shellcheck disable=SC2016 # literal backticks of the Markdown table
	grep -F "$1" "$sources" | grep -oE 'commit `[0-9a-f]{7,40}`' | grep -oE '[0-9a-f]{7,40}' | head -1 || true
}

latest_commit() {
	gh api "repos/$1/commits?path=$2&per_page=1" --jq '.[0].sha' 2>/dev/null || true
}

# Files changed under a path between a commit and the default branch's head: "<commits> <files>".
drift() {
	local repo="$1" from="$2" path="$3" branch
	branch=$(gh api "repos/$repo" --jq .default_branch 2>/dev/null || true)
	[[ -n $branch && -n $from ]] || return 0
	gh api "repos/$repo/compare/$from...$branch" \
		--jq "\"\(.ahead_by) \([.files[]?.filename | select(startswith(\"$path\"))] | length)\"" \
		2>/dev/null || true
}

npm_latest() {
	curl -fsS "https://registry.npmjs.org/$1/latest" 2>/dev/null | jq -r '.version // empty' 2>/dev/null || true
}

short() {
	printf '%s' "${1:0:7}"
}

echo "Upstreams"
row "component" "in use" "latest" "status"

mwg_local=$(grep -oE -- '--skill-version [^ ]+' "$skills/modern-web-guidance/SKILL.md" | head -1 | cut -d' ' -f2 || true)
mwg_latest=$(gh api repos/GoogleChrome/modern-web-guidance/contents/skills/modern-web-guidance/SKILL.md --jq .content 2>/dev/null |
	base64 -d 2>/dev/null | grep -oE -- '--skill-version [^ ]+' | head -1 | cut -d' ' -f2 || true)
judge "$mwg_local" "$mwg_latest" "$(same_value "$mwg_local" "$mwg_latest")"
row "modern-web-guidance skill" "$mwg_local" "$mwg_latest" "$status"
row "modern-web-guidance CLI" "@latest" "$(npm_latest modern-web-guidance)" "runs latest"

# A vendored group is behind when a file under its path changed since the recorded commit.
vendored() {
	local label="$1" repo="$2" path="$3" local_commit latest counts files
	local_commit=$(source_commit "$repo")
	latest=$(latest_commit "$repo" "$path")
	counts=$(drift "$repo" "$local_commit" "$path")
	files=${counts#* }
	if [[ -z $counts ]]; then
		judge "" "" false
	else
		judge "$local_commit" "$latest" "$([[ $files == 0 ]] && echo true || echo false)"
	fi
	row "$label" "$(short "$local_commit")" "$(short "$latest")" "$status"
	if [[ $status == behind ]]; then
		echo "  ${counts% *} commits on the default branch since, $files files changed under $path"
	fi
}

vendored frontend-design anthropics/skills skills/frontend-design
vendored web-quality-skills addyosmani/web-quality-skills skills/

cdm_pin=$(grep -oE 'chrome-devtools-mcp@[0-9]+\.[0-9]+\.[0-9]+' "$layer/opencode.jsonc" | head -1 | cut -d@ -f2 || true)
# shellcheck disable=SC2016 # literal backticks of the Markdown table
cdm_skills=$(grep -F 'npm `chrome-devtools-mcp`' "$sources" | grep -oE '\| [0-9]+\.[0-9]+\.[0-9]+' | head -1 | tr -d '| ' || true)
cdm_latest=$(npm_latest chrome-devtools-mcp)
judge "$cdm_pin" "$cdm_latest" "$(same_value "$cdm_pin" "$cdm_latest")"
row "chrome-devtools-mcp (MCP)" "$cdm_pin" "$cdm_latest" "$status"
judge "$cdm_skills" "$cdm_latest" "$(same_value "$cdm_skills" "$cdm_latest")"
row "chrome-devtools-mcp (skills)" "$cdm_skills" "$cdm_latest" "$status"
[[ -n $cdm_pin && $cdm_pin != "$cdm_skills" ]] && echo "  the MCP pin and the vendored skills differ: update them together"

# The skill's anchor line: "Checked against [the] Hugo vX.Y.Z ...".
hugo_skill=$(grep -m1 -iE 'checked against (the )?hugo v[0-9]' "$skills/hugo/SKILL.md" | grep -oE 'v[0-9]+\.[0-9]+\.[0-9]+' | head -1 | cut -c2- || true)
hugo_latest=$(gh api repos/gohugoio/hugo/releases/latest --jq .tag_name 2>/dev/null | sed 's/^v//' || true)
judge "$hugo_skill" "$hugo_latest" "$(same_value "$hugo_skill" "$hugo_latest")"
row "hugo skill" "$hugo_skill" "$hugo_latest" "$status"

# antoine-design's third-party material, as SOURCES.md records it: "release `vX`" in use, and
# "`vY` checked" when a newer release was read and not taken. Prereleases are left out.
material() {
	local label="$1" repo="$2" line in_use checked latest
	line=$(grep -F "github.com/$repo" "$sources" | head -1 || true)
	# shellcheck disable=SC2016 # literal backticks of the Markdown table
	in_use=$(grep -oE 'release `v[^`]+`' <<<"$line" | head -1 | cut -d'`' -f2 || true)
	# shellcheck disable=SC2016 # literal backticks of the Markdown table
	checked=$(grep -oE '`v[^`]+` checked' <<<"$line" | head -1 | cut -d'`' -f2 || true)
	latest=$(gh api "repos/$repo/releases/latest" --jq .tag_name 2>/dev/null || true)
	judge "$in_use" "$latest" "$([[ $latest == "$in_use" || $latest == "$checked" ]] && echo true || echo false)"
	[[ $status == current && -n $checked && $latest == "$checked" ]] && status="current ($checked read, not taken)"
	row "$label" "$in_use" "$latest" "$status"
}

pypi_latest() {
	curl -fsS "https://pypi.org/pypi/$1/json" 2>/dev/null | jq -r '.info.version // empty' 2>/dev/null || true
}

# "<tool> <version>" for each pin of a mise.toml's [tools] table.
tools_of() {
	awk '/^\[tools\]/ { on = 1; next } /^\[/ { on = 0 } on && NF == 3 { gsub(/"/, "", $3); print $1, $3 }' "$1" 2>/dev/null || true
}

design="$skills/antoine-design"
if [[ -d $design ]]; then
	material "Geist fonts" vercel/geist-font
	material "Departure Mono font" rektdeckard/departure-mono
	material "Catppuccin palette" catppuccin/palette
	# The scripts' PEP 723 pins: `# dependencies = ["name==version", ...]`.
	while read -r name version; do
		latest=$(pypi_latest "$name")
		judge "$version" "$latest" "$(same_value "$version" "$latest")"
		row "$name (design script)" "$version" "$latest" "$status"
	done < <(grep -h '^# dependencies = ' "$design"/scripts/*.py 2>/dev/null |
		grep -oE '"[A-Za-z0-9_.-]+==[^"]+"' | tr -d '"' | sed 's/==/ /' | sort -u || true)
	# The skill's tool pins are the starter's: report any that differ.
	starter_tools="$skills/new-site/template/mise.toml"
	while read -r tool pin; do
		starter=$(tools_of "$starter_tools" | awk -v tool="$tool" '$1 == tool { print $2 }')
		[[ -n $starter && $starter != "$pin" ]] && echo "  antoine-design pins $tool $pin, the new-site starter $starter: keep them equal"
	done < <(tools_of "$design/mise.toml")
fi

# The new-site starter's tool pins against mise's latest; Hugo has its own row under Sites. Run from
# /tmp: mise would otherwise parse the config of the current directory.
while read -r tool pin; do
	[[ $tool == hugo ]] && continue
	latest=$(cd /tmp && mise latest "$tool" 2>/dev/null || true)
	judge "$pin" "$latest" "$(same_value "$pin" "$latest")"
	row "$tool (new-site starter)" "$pin" "$latest" "$status"
done < <(tools_of "$skills/new-site/template/mise.toml")

echo
echo "Sites"
row "site" "hugo pin" "contract" "status"
contract=$(grep -oE '^Version [0-9]+' "$layer/CONTRACT.md" | grep -oE '[0-9]+' || true)
sites=()
for dir in "$layer"/*/; do
	dir="${dir%/}"
	name=$(basename "$dir")
	[[ -f $dir/AGENTS.md ]] || continue
	if [[ -f $dir/.git ]]; then
		row "$name" "-" "-" "worktree, skipped"
		continue
	fi
	sites+=("$dir")
	pin=$(grep -oE '^hugo = "[0-9.]+"' "$dir/mise.toml" 2>/dev/null | grep -oE '[0-9.]+' || true)
	version=$(grep -oE '^Contract version: [0-9]+' "$dir/AGENTS.md" | grep -oE '[0-9]+' || true)
	notes=()
	[[ -n $pin && -n $hugo_latest && $pin != "$hugo_latest" ]] && notes+=("hugo $hugo_latest out")
	if [[ -z $version ]]; then
		notes+=("no contract: adopt it (new-site)")
	elif [[ -n $contract && $version != "$contract" ]]; then
		notes+=("contract v$contract out")
	fi
	if ((${#notes[@]})); then
		behind=$((behind + 1))
		row "$name" "${pin:-none}" "${version:-none}" "$(
			IFS=';'
			echo "${notes[*]}"
		)"
	else
		row "$name" "${pin:-none}" "${version:-none}" "current"
	fi
done
starter_pin=$(grep -oE '^hugo = "[0-9.]+"' "$skills/new-site/template/mise.toml" 2>/dev/null | grep -oE '[0-9.]+' || true)
judge "$starter_pin" "$hugo_latest" "$(same_value "$starter_pin" "$hugo_latest")"
row "new-site starter" "${starter_pin:-none}" "$contract" "$status"

echo
harvested=$(grep -oE '^Harvested up to: [0-9]{4}-[0-9]{2}-[0-9]{2}' "$layer/LEARNINGS.md" | grep -oE '[0-9-]{10}' || true)
echo "Learnings newer than the last harvest (${harvested:-never})"
for dir in "${sites[@]}"; do
	file="$dir/docs/LEARNINGS.md"
	[[ -f $file ]] || continue
	count=0
	while read -r date; do
		[[ -z $harvested || $date > $harvested ]] && count=$((count + 1))
	done < <(grep -oE '^- [0-9]{4}-[0-9]{2}-[0-9]{2}' "$file" | cut -c3- || true)
	echo "  $(basename "$dir"): $count"
done

if [[ $projects == true ]]; then
	for dir in "${sites[@]}"; do
		echo
		echo "mise outdated: $(basename "$dir")"
		# --bump: exact pins never show as outdated otherwise; --no-global: the site's pins only.
		mise -C "$dir" outdated --bump --no-global 2>&1 || true
	done
fi

echo
echo "$behind behind"
