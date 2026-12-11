#!/usr/bin/env bash
# Check a site against the web project contract (~/projects/web/CONTRACT.md). Read-only. Prints one
# line per requirement, ok or missing, and exits 1 when anything is missing. The site checks of
# contract v2 are found by the names of the starter's tests: a site that ports them keeps the names.
# GitHub holds no deploy secret, so a workflow reads none: the release uses `github.token`.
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
	for slot in "Site" "Language" "Design system" "Tokens" "CSS" "Security headers" "Third-party origins" "Variants" "Audit pages" "Release"; do
		value=$(slot_value "$slot")
		if [[ -z $value ]]; then miss "slot: $slot"; else ok "slot: $slot"; fi
	done
	design=$(slot_value "Design system" | tr -d '`')
	if [[ -n $design ]]; then
		check "Design system slot is antoine-design or own" grep -qE '^(antoine-design|own)\b' <<<"$design"
	fi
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
# The v2 rows of the site checks table, each by the starter's test that implements it.
has_test() {
	grep -qE "^def $2\(" "$project/tests/$1.py"
}
v2_tests=(
	"test_assets|test_the_css_loads_nothing_from_an_unlisted_origin|url() and @import in the built CSS"
	"test_csp|test_script_src_allows_self_without_unsafe_inline|'self' in script-src"
	"test_csp|test_third_party_origins_are_allowed_by_the_directives_that_load_them|third-party origins per directive"
	"test_csp|test_no_inline_style_unless_style_src_allows_it|no inline style unless style-src allows it"
	"test_404|test_404_page_has_no_canonical_url|no canonical on the 404"
	"test_404|test_the_sitemap_lists_no_noindex_page|no noindex page in the sitemap"
	"test_tokens|test_color_scheme_matches_the_tokens_slot|single-theme sites"
	"test_workflows|test_release_runs_only_for_a_version_tag_on_the_default_branch|the release's tag guard"
)
for entry in "${v2_tests[@]}"; do
	IFS='|' read -r test_file name label <<<"$entry"
	check "v2 $test_file: $label" has_test "$test_file" "$name"
done
markup_covered() {
	local attribute
	for attribute in srcset poster data; do
		grep -qE "\"$attribute\"" "$project/tests/test_assets.py" || return 1
	done
}
check "v2 test_assets: srcset, poster and data" markup_covered
check "v2 conftest: redirect stubs left out of the pages" grep -qi 'http-equiv' "$project/tests/conftest.py"

section "Delivery"
workflows="$project/.github/workflows"
release=$(grep -rlsE "tags: *\[? *[\"']?v[*[]" "$workflows" | head -1 || true)
check "a workflow runs mise run check" grep -rqs 'mise run check' "$workflows"
if [[ -n $release ]]; then
	ok "a workflow runs on version tags: ${release#"$project"/}"
	check "the release writes public/version.txt" grep -qs 'version.txt' "$release"
	check "the release refuses a tag other than vX.Y.Z" grep -qsE '\^v.*\[0-9\].*\$' "$release"
	check "the release refuses a commit off the default branch" grep -qs 'git merge-base --is-ancestor' "$release"
	check "the release is marked latest (gh release create --latest)" grep -qsE 'gh release create .*--latest' "$release"
	if grep -qsE 'gh release upload|--clobber' "$release"; then
		miss "a published release is never uploaded to (no gh release upload, no --clobber)"
	else
		ok "a published release is never uploaded to"
	fi
else
	miss "a workflow runs on version tags (tags: v*)"
fi
# A Docker action counts as pinned by its image digest, as tests/test_workflows.py has it.
unpinned=$(grep -rhsE '^\s*-?\s*uses:' "$workflows" | grep -vE '@[0-9a-f]{40}|docker://[^ ]+@sha256:[0-9a-f]{64}' | grep -vE 'uses:\s*\./' || true)
if [[ -d $workflows && -z $unpinned ]]; then
	ok "every action pinned to a commit SHA"
else
	miss "every action pinned to a commit SHA${unpinned:+: $(echo "$unpinned" | tr -s ' ' | head -3 | tr '\n' ' ')}"
fi
secrets=$(grep -rnsE '\bsecrets\.' "$workflows" | head -3 || true)
if [[ -z $secrets ]]; then
	ok "no workflow reads a secret (GitHub holds no deploy secret)"
else
	miss "no workflow reads a secret, use github.token: $(echo "$secrets" | tr '\n' ' ')"
fi
# One entry per ecosystem in dependabot.yml, each with a cooldown before the next entry.
dependabot() {
	awk -v ecosystem="$1" '
		/package-ecosystem:/ { inside = ($NF == ecosystem || $NF == "\"" ecosystem "\""); next }
		inside && /cooldown:/ { found = 1 }
		END { exit !found }
	' "$project/.github/dependabot.yml"
}
for ecosystem in github-actions uv; do
	check "Dependabot tracks $ecosystem with a cooldown" dependabot "$ecosystem"
done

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
single=$([[ -f $project/AGENTS.md ]] && slot_value Tokens | grep -oE '\b(light|dark) only\b' | cut -d' ' -f1 || true)
if [[ -n $single ]]; then
	check "color-scheme: $single in assets/css (a $single-only site)" grep -rqsE "color-scheme: (only )?$single;" "$project/assets/css"
else
	check "color-scheme: light dark in assets/css" grep -rqs 'color-scheme: light dark' "$project/assets/css"
fi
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
