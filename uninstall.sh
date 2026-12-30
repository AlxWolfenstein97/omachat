#!/usr/bin/env bash
# OmaChat uninstaller: the theme leaves every Discord client and the web app,
# the hook and cache go. Your Discord clients stay; Dart Sass goes only if
# this install added it.
set -uo pipefail

# --yes also drops the packages the install added (its ledger); without it, asks.
yes=0
for arg in "$@"; do case $arg in --yes|-y) yes=1 ;; esac; done

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
"$here/bin/oma-update-notice" --disarm io.github.alxwolfenstein97.omachat >/dev/null 2>&1 || true
hook="$HOME/.config/omarchy/hooks/theme-set.d/omachat"
state="${XDG_STATE_HOME:-$HOME/.local/state}/omarchy/omachat"

mapfile -t pulled < <(grep -v '^[[:space:]]*$' "$state/pkgs-installed" 2>/dev/null | sort -u)
grep -qF 'omachat:managed-hook' "$hook" 2>/dev/null && rm -f "$hook"
off=0; "$here/bin/omachat" off 2>/dev/null && off=1
[[ $(readlink "$HOME/.local/bin/omachat") == "$here/bin/omachat" ]] && rm -f "$HOME/.local/bin/omachat"
# Only what OmaChat fetched: another plugin called OmaChat keeps files in this folder too.
cache="${XDG_CACHE_HOME:-$HOME/.cache}/omachat"
rm -rf "$cache"/discord-*
rmdir "$cache" 2>/dev/null || true
mkdir -p "$state"
rm -f "$state/armed-theme-hook" "$state/pkgs-installed" "$state/theme"
# Once the old look is back, nothing here is needed; else keep what remembers it.
((off)) && find "$state" -mindepth 1 -delete 2>/dev/null
touch "$state/uninstalled"
echo "omachat: removed; Discord clients and the web app have their own colors again."
if ((${#pulled[@]})); then
  if ((yes)); then
    omarchy pkg drop "${pulled[@]}"
  else
    printf 'omachat: this install added %s. Remove it too? [y/N] ' "${pulled[*]}"
    read -r a || a=
    case $a in [yY]|[yY][eE][sS]) omarchy pkg drop "${pulled[@]}" ;; esac
  fi
fi
