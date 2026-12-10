#!/usr/bin/env bash
# Render the web layer's chezmoi source into a new directory laid out as `chezmoi apply` would lay
# it out under ~/projects/web, for what needs the applied tree before Antoine applies: check.sh with
# WEB_LAYER=, a scaffold from the new-site template. chezmoi can't do it for an agent: the policies
# allow only diff, status, cat, managed and source-path. It handles the names the layer uses
# (dot_, executable_, private_, readonly_, empty_) and stops on anything else chezmoi would
# interpret (a template, a symlink, a script). Entries starting with "." are skipped, as chezmoi
# skips them.
#
# Usage: render.sh            # prints the new directory, under /tmp/opencode
# Environment: WEB_LAYER_SOURCE (default ~/.local/share/chezmoi/projects/web), the source to render.
set -euo pipefail

source_dir="${WEB_LAYER_SOURCE:-$HOME/.local/share/chezmoi/projects/web}"

case "${1:-}" in
-h | --help)
	sed -n '2,11p' "$0"
	exit 0
	;;
"") ;;
*)
	echo "unknown argument: $1" >&2
	exit 2
	;;
esac

[[ -d $source_dir ]] || {
	echo "no source at $source_dir" >&2
	exit 2
}

unsupported=$(find "$source_dir" -name '.*' -prune -o \( -name '*.tmpl' -o -name 'symlink_*' -o -name 'run_*' \
	-o -name 'modify_*' -o -name 'create_*' -o -name 'literal_*' -o -name 'encrypted_*' \) -print)
if [[ -n $unsupported ]]; then
	echo "render.sh can't render these chezmoi entries:" >&2
	echo "$unsupported" >&2
	exit 1
fi

mkdir -p /tmp/opencode
destination=$(mktemp -d /tmp/opencode/web-layer.XXXXXX)

# One path component of the source, as chezmoi names its target; sets $executable for a file.
target_name() {
	local name="$1" prefix
	executable=false
	for prefix in private_ readonly_ empty_ executable_; do
		if [[ $name == "$prefix"* ]]; then
			[[ $prefix == executable_ ]] && executable=true
			name=${name#"$prefix"}
		fi
	done
	[[ $name == dot_* ]] && name=".${name#dot_}"
	printf '%s' "$name"
}

while IFS= read -r -d '' file; do
	relative=${file#"$source_dir"/}
	target=$destination
	IFS=/ read -ra parts <<<"$relative"
	for part in "${parts[@]}"; do
		target+="/$(target_name "$part")"
	done
	mkdir -p "$(dirname "$target")"
	cp "$file" "$target"
	target_name "${parts[-1]}" >/dev/null
	if [[ $executable == true ]]; then
		chmod +x "$target"
	fi
done < <(find "$source_dir" -mindepth 1 -name '.*' -prune -o -type f -print0)

echo "$destination"
