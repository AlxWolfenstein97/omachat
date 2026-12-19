#!/usr/bin/env bash
# OmaChat uninstaller: the theme leaves every Discord client and the web app,
# the hook and cache go. Your Discord clients and Dart Sass stay.
set -uo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
hook="$HOME/.config/omarchy/hooks/theme-set.d/omachat"
state="${XDG_STATE_HOME:-$HOME/.local/state}/omarchy/omachat"

grep -qF 'omachat:managed-hook' "$hook" 2>/dev/null && rm -f "$hook"
"$here/bin/omachat" off 2>/dev/null || true
[[ $(readlink "$HOME/.local/bin/omachat") == "$here/bin/omachat" ]] && rm -f "$HOME/.local/bin/omachat"
rm -rf "${XDG_CACHE_HOME:-$HOME/.cache}/omachat"
mkdir -p "$state"
rm -f "$state/armed-theme-hook"
touch "$state/uninstalled"
echo "omachat: removed. Dart Sass stays; remove it with: omarchy pkg drop dart-sass"
