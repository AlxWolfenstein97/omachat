#!/usr/bin/env bash
#
# OmaChat installer. Safe to re-run.
#   (no flags)  asks before Dart Sass and the theme-set hook
#   --yes       says yes to both
#   --quiet     the shell service at start: puts back a hook you said yes to,
#               installs nothing, asks nothing
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Update notice: asked in a terminal; --yes counts as yes; the quiet start-up
# only restores an earlier yes.
case " $* " in
  *" --quiet "*) "$here/bin/oma-update-notice" --restore io.github.alxwolfenstein97.omachat >/dev/null 2>&1 || true ;;
  *" --yes "*|*" -y "*) "$here/bin/oma-update-notice" --arm io.github.alxwolfenstein97.omachat || true ;;
  *) "$here/bin/oma-update-notice" --offer io.github.alxwolfenstein97.omachat || true ;;
esac
quiet=0
yes=0
for arg in "$@"; do
  case $arg in
    --yes|-y) yes=1 ;;
    --quiet) quiet=1 ;;
  esac
done

note() { ((quiet)) || printf 'omachat: %s\n' "$1"; }
warn() { printf 'omachat: %s\n' "$1" >&2; }
ask() {
  ((yes)) && return 0
  printf 'omachat: %s [Y/n] ' "$1"
  local a; read -r a || a=
  case ${a:-Y} in [nN]|[nN][oO]) return 1 ;; *) return 0 ;; esac
}

hooks="$HOME/.config/omarchy/hooks/theme-set.d"
hook="$hooks/omachat"
state="${XDG_STATE_HOME:-$HOME/.local/state}/omarchy/omachat"
omaweb="$HOME/.config/omarchy/plugins/io.github.alxwolfenstein97.omaweb"
mkdir -p "$state"
chmod 755 "$here/bin/omachat" "$here/omarchy/theme-set-hook" "$here/install.sh" "$here/uninstall.sh" "$here/check.sh" 2>/dev/null || true

hook_is_ours() { [[ -f $hook ]] && grep -qF 'omachat:managed-hook' "$hook"; }
place_hook() {
  mkdir -p "$hooks"
  if [[ -f $hook ]] && ! hook_is_ours; then
    mv -f "$hook" "$hook.bak-$(date +%s)"
    warn "moved someone else's theme-set.d/omachat aside"
  fi
  install -m 755 "$here/omarchy/theme-set-hook" "$hook"
}

if ((quiet)); then
  [[ -f $state/uninstalled ]] && exit 0
  [[ -f $state/armed-theme-hook ]] && place_hook
  # After an update, build once with the new version. In the background.
  setsid nice -n 10 "$here/bin/omachat" refresh >/dev/null 2>&1 </dev/null &
  exit 0
fi
rm -f "$state/uninstalled"

[[ -f $omaweb/lib/omaweb/reader.py ]] ||
  note "without OmaWeb, the Discord web app keeps its own colors; desktop clients are themed"
if ! command -v sass >/dev/null 2>&1; then
  if ask "Building the theme needs Dart Sass. Install it now?"; then
    omarchy pkg add dart-sass
    # The ledger: uninstall offers to drop only what this install added.
    printf '%s\n' dart-sass >>"$state/pkgs-installed"
  else
    warn "no Dart Sass, no theme. Run this again when you want it."
    exit 1
  fi
fi

if hook_is_ours || [[ -f $state/armed-theme-hook ]] || ask "Rebuild the Discord theme on every theme switch (a theme-set hook)?"; then
  touch "$state/armed-theme-hook"
  place_hook
else
  rm -f "$state/armed-theme-hook"
fi

# The command, on PATH like the rest of the family's.
mkdir -p "$HOME/.local/bin"
if [[ ! -e $HOME/.local/bin/omachat || $(readlink "$HOME/.local/bin/omachat") == "$here/bin/omachat" ]]; then
  ln -sfn "$here/bin/omachat" "$HOME/.local/bin/omachat"
fi

note "fetching Catppuccin for Discord and building your theme"
"$here/bin/omachat" on
exit 0
