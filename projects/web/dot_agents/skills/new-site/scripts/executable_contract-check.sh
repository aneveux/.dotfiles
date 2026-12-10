#!/usr/bin/env bash
# Check a site against the web project contract (~/projects/web/CONTRACT.md). Read-only. Prints one
# line per requirement, ok or missing, and exits 1 when anything is missing.
#
# Usage: contract-check.sh [project-dir]   (default: the current directory)
# Environment: WEB_LAYER, the layer holding CONTRACT.md (default: the one this script lives in).
set -euo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
layer="${WEB_LAYER:-$(cd "$here/../../../.." && pwd)}"
project=$(cd "${1:-.}" && pwd)
missing=0

ok() {
	printf '  ok       %s\n' "$1"
}

miss() {
	printf '  missing  %s\n' "$1"
	missing=$((missing + 1))
}

check() {
	local label="$1"
	shift
	if "$@" >/dev/null 2>&1; then ok "$label"; else miss "$label"; fi
}

section() {
	printf '%s\n' "$1"
}

# The text of one "## " section of AGENTS.md.
agents_section() {
	awk -v title="$1" '
		/^## / { inside = ($0 == "## " title) ; next }
		inside { print }
	' "$project/AGENTS.md"
}

# The first backticked path in a slot's row of the Contract table.
slot_path() {
	# shellcheck disable=SC2016 # literal backticks of the Markdown table
	agents_section Contract | grep -E "^\| *$1 *\|" | head -1 | grep -oE '`[^`]+`' | head -1 | tr -d '`' || true
}

slot_value() {
	agents_section Contract | grep -E "^\| *$1 *\|" | head -1 | cut -d'|' -f3 | sed 's/^ *//; s/ *$//' || true
}

task_defined() {
	grep -qE "^\[tasks\.\"?$1\"?\]" "$project/mise.toml"
}

contract=$(grep -oE '^Version [0-9]+' "$layer/CONTRACT.md" | grep -oE '[0-9]+' || true)
[[ -n $contract ]] || {
	echo "no contract version in $layer/CONTRACT.md" >&2
	exit 2
}
echo "Contract v$contract, $project"

section "AGENTS.md"
if [[ ! -f $project/AGENTS.md ]]; then
	miss "AGENTS.md"
else
	previous=0
	for title in "Read first" "Commands" "Contract" "Review checks" "Verification" "Git"; do
		line=$(grep -nxF "## $title" "$project/AGENTS.md" | head -1 | cut -d: -f1 || true)
		if [[ -z $line ]]; then
			miss "section ## $title"
		elif ((line < previous)); then
			miss "section ## $title in the contract's order"
		else
			ok "section ## $title"
			previous=$line
		fi
	done
	version=$(agents_section Contract | grep -oE '^Contract version: [0-9]+' | grep -oE '[0-9]+' || true)
	if [[ -z $version ]]; then
		miss "Contract version line"
	elif [[ $version != "$contract" ]]; then
		miss "contract version: v$version, current is v$contract (CONTRACT.md, Changelog)"
	else
		ok "contract version v$version"
	fi
	for slot in "Site" "Language" "Tokens" "CSS" "Security headers" "Third-party origins" "Variants" "Audit pages" "Release"; do
		value=$(slot_value "$slot")
		if [[ -z $value ]]; then miss "slot: $slot"; else ok "slot: $slot"; fi
	done
	for slot in "Tokens" "Security headers"; do
		path=$(slot_path "$slot")
		[[ -z $path ]] && continue
		check "$slot file exists: $path" test -f "$project/$path"
	done
fi

section "Tasks (mise.toml)"
if [[ ! -f $project/mise.toml ]]; then
	miss "mise.toml"
else
	check "hugo pinned in [tools]" grep -qE '^hugo = "[0-9]+\.[0-9]+\.[0-9]+"' "$project/mise.toml"
	for task in dev build test lint check shots; do
		check "task $task" task_defined "$task"
	done
	check "build fails on warnings (--panicOnWarning)" grep -q -- '--panicOnWarning' "$project/mise.toml"
fi
check "pyproject.toml and uv.lock" test -f "$project/pyproject.toml" -a -f "$project/uv.lock"

section "Docs"
for doc in VISION DECISIONS ARCHITECTURE DESIGN-SYSTEM LEARNINGS DEPLOYMENT; do
	check "docs/$doc.md" test -f "$project/docs/$doc.md"
done

section "Site checks"
for test_file in test_build test_assets test_csp test_pages test_404 test_images test_tokens test_workflows; do
	check "tests/$test_file.py" test -f "$project/tests/$test_file.py"
done

section "Delivery"
workflows="$project/.github/workflows"
check "a workflow runs mise run check" grep -rqs 'mise run check' "$workflows"
check "a workflow runs on v* tags" grep -rqsE "tags: *\[? *[\"']?v\*" "$workflows"
check "the release writes public/version.txt" grep -rqs 'version.txt' "$workflows"
unpinned=$(grep -rhsE '^\s*-?\s*uses:' "$workflows" | grep -vE '@[0-9a-f]{40}' | grep -vE 'uses:\s*\./' || true)
if [[ -d $workflows && -z $unpinned ]]; then
	ok "every action pinned to a commit SHA"
else
	miss "every action pinned to a commit SHA${unpinned:+: $(echo "$unpinned" | tr -s ' ' | head -3 | tr '\n' ' ')}"
fi
check "Dependabot with a cooldown" grep -qs 'cooldown' "$project/.github/dependabot.yml"

section "Front end"
check "layouts/_partials/ (current template layout)" test -d "$project/layouts/_partials"
if [[ -d $project/layouts/partials || -d $project/layouts/_default ]]; then
	miss "no legacy layouts/partials/ or layouts/_default/"
else
	ok "no legacy layouts/partials/ or layouts/_default/"
fi
tokens=$([[ -f $project/AGENTS.md ]] && slot_path Tokens || true)
if [[ -n $tokens && -f $project/$tokens ]]; then
	check "light-dark() tokens in $tokens" grep -q 'light-dark(' "$project/$tokens"
fi
check "color-scheme: light dark in assets/css" grep -rqs 'color-scheme: light dark' "$project/assets/css"
ignored() {
	grep -qsE '^/?public/?$' "$project/.gitignore" && grep -qsE '^/?resources(/_gen)?/?$' "$project/.gitignore"
}
check "public/ and resources/_gen/ ignored" ignored

echo
if ((missing)); then
	echo "$missing missing"
	exit 1
fi
echo "meets contract v$contract"
