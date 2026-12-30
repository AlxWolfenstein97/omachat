#!/usr/bin/env bash
# Self-check for OmaChat. Builds into throwaway folders; never touches your
# Discord clients. Needs Dart Sass (OMACHAT_SASS, or sass on PATH) and the
# network once. With OmaWeb (OMACHAT_OMAWEB_LIB, or the installed plugin) it
# also checks the recipe copy.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fail=0
pass() { printf 'ok   %s\n' "$1"; }
bad()  { printf 'FAIL %s\n' "$1"; fail=1; }

[[ -x $here/bin/omachat ]] && pass "omachat is executable" || bad "omachat not executable"
python3 -c "import json,sys; json.load(open(sys.argv[1]))" "$here/manifest.json" && pass "manifest parses" || bad "manifest.json"
grep -qF 'omachat:managed-hook' "$here/omarchy/theme-set-hook" && pass "hook carries its marker" || bad "hook marker"
bash -n "$here/install.sh" "$here/uninstall.sh" "$here/omarchy/theme-set-hook" && pass "shell scripts parse" || bad "shell syntax"

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export XDG_CONFIG_HOME="$tmp/config" XDG_DATA_HOME="$tmp/data" XDG_STATE_HOME="$tmp/state"
export XDG_CACHE_HOME="${OMACHAT_TEST_CACHE:-$tmp/cache}"

python3 - "$here" "$tmp" <<'PY' || fail=1
import json, os, re, shutil, subprocess, sys
from pathlib import Path
here, tmp = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(here / "lib"))
import omachat as o

bad = []
def check(ok, name):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        bad.append(name)

src = o.upstream()
check((src / "src/_theme.scss").is_file(), "Catppuccin for Discord at the pinned commit")

# Catppuccin's own palette, as data: the stand-in palette files are built from it.
MOCHA = {"rosewater": "#f5e0dc", "flamingo": "#f2cdcd", "pink": "#f5c2e7", "mauve": "#cba6f7", "red": "#f38ba8", "maroon": "#eba0ac", "peach": "#fab387", "yellow": "#f9e2af", "green": "#a6e3a1", "teal": "#94e2d5", "sky": "#89dceb", "sapphire": "#74c7ec", "blue": "#89b4fa", "lavender": "#b4befe", "text": "#cdd6f4", "subtext1": "#bac2de", "subtext0": "#a6adc8", "overlay2": "#9399b2", "overlay1": "#7f849c", "overlay0": "#6c7086", "surface2": "#585b70", "surface1": "#45475a", "surface0": "#313244", "base": "#1e1e2e", "mantle": "#181825", "crust": "#11111b"}

def compile_entry(text, roles, name):
    d = tmp / name
    d.mkdir()
    o.palette_scss(roles, d / "shadow")
    (d / "entry.scss").write_text(text)
    (d / "_omarchy-fixes.scss").write_text("")
    out = d / "out.css"
    subprocess.run([o.sass(), "-I", str(d / "shadow"), "-I", str(src / "lib"), "-I", str(src / "src"),
                    "--no-charset", "--no-source-map", "--style=compressed", "--quiet",
                    str(d / "entry.scss"), str(out)], check=True)
    return re.sub(r"/\*.*?\*/", "", out.read_text(), flags=re.S).strip()

# Parity: OmaChat's entry, given Catppuccin Mocha, compiles to upstream's own
# Mocha dark block.
dark = ".visual-refresh.theme-dark,\n.visual-refresh .theme-dark {"
theirs = (src / "src/catppuccin-mocha.theme.scss").read_text()
theirs = theirs[:theirs.index("\n.visual-refresh.theme-light")]
ours = re.sub(r"\.visual-refresh\.theme-dark,\n\.visual-refresh \.theme-dark,\n\.visual-refresh\.theme-light,\n\.visual-refresh \.theme-light \{",
              dark, (here / "theme/omachat.theme.scss").read_text())
check(ours.count(dark) == 1, "OmaChat's entry has the expected shape")
# The family puts the theme's accent in Catppuccin's mauve role and uses it as
# Discord's brand color; upstream's brand is blue. Same palette otherwise.
check("$brand: $mauve;" in ours, "brand color is the theme's accent (the mauve role)")
a = compile_entry(theirs, MOCHA, "upstream")
b = compile_entry(ours.replace("$brand: $mauve;", "$brand: $blue;"), MOCHA, "ours")
check(a == b and len(a) > 50000, "Catppuccin Mocha builds the same CSS as upstream's own Mocha")

lib = Path(os.environ.get("OMACHAT_OMAWEB_LIB") or Path.home() / ".config/omarchy/plugins/io.github.alxwolfenstein97.omaweb/lib")
if (lib / "omaweb/roles.py").is_file():
    check((lib / "omaweb/roles.py").read_bytes() == (here / "lib/roles.py").read_bytes(),
          "lib/roles.py is an exact copy of OmaWeb's color recipe")
else:
    print("skip recipe copy check: no OmaWeb here")

# A full build in a custom theme's colors, with the overlay.
palette = o.roles
loud = {"accent": "#FF3D9A", "background": "#0B0618", "foreground": "#F2E8FF", "color0": "#070412",
        "color1": "#FF3355", "color2": "#3DFF9A", "color3": "#FFD400", "color4": "#5B7CFF",
        "color5": "#FF3D9A", "color6": "#00E8FF", "color7": "#F2E8FF", "color8": "#5A4A78"}
roles = palette.roles_for(loud, "dark")
css = o.build(roles, "dark")
left = set(re.findall(r"#[0-9a-f]{6}\b", css.lower())) & set(MOCHA.values()) - {v.lower() for v in roles.values()}
check(not left, "a custom theme leaves no Catppuccin color behind")
check("numberBadge_" in css and roles["crust"].lower() in css.lower(), "badge overlay: crust on the accent")
check(css.startswith("/**\n * @name OmaChat\n"), "the theme starts with the header BetterDiscord needs")
light = o.build(palette.roles_for(palette.read_colors(here / "tests/reference/themes/latte/colors.toml")[0], "light"), "light")
check(light != css and len(light) > 50000, "light themes build with the light tweaks")

# Placing: clients found, the Vencord family switched on, the port for OmaWeb.
cfg = Path(os.environ["XDG_CONFIG_HOME"])
(cfg / "vesktop/settings").mkdir(parents=True)
(cfg / "vesktop/settings/settings.json").write_text(json.dumps({"enabledThemes": ["mine.css"]}))
(cfg / "BetterDiscord/data/stable").mkdir(parents=True)
(cfg / "BetterDiscord/data/stable/themes.json").write_text(json.dumps({"Mine": True}))
(Path(os.environ["XDG_DATA_HOME"]) / "omaweb").mkdir(parents=True)
os.environ["OMACHAT_COLORS"] = str(here / "tests/reference/themes/mocha/colors.toml")
o.sync(enable=True)
s = json.loads((cfg / "vesktop/settings/settings.json").read_text())
check(s["enabledThemes"] == ["mine.css", o.THEME_FILE], "Vesktop: theme written and switched on, yours kept")
bd = json.loads((cfg / "BetterDiscord/data/stable/themes.json").read_text())
check((cfg / "BetterDiscord/themes" / o.THEME_FILE).is_file() and bd == {"Mine": True, "OmaChat": True},
      "BetterDiscord: theme written and switched on, yours kept")
check("Vesktop: themed" in o.status() and "BetterDiscord: themed" in o.status(), "status: themed when switched on")
# Settings from Vencord's cloud bring their own list of switched-on themes.
(cfg / "vesktop/settings/settings.json").write_text(json.dumps({"enabledThemes": []}))
(cfg / "BetterDiscord/data/stable/themes.json").write_text(json.dumps({"Mine": True}))
check(o.status().count("theme switched off") == 2, "status: says so when a client has the theme switched off")
(cfg / "vesktop/settings/settings.json").write_text(json.dumps({"enabledThemes": ["mine.css"]}))
o.sync(enable=True)
check("switched off" not in o.status(), "omachat on switches it back on")
port = o.port_path().read_text()
check(port.startswith("/* ==OmaWebPort==") and "@match regexp https://(canary" in port, "web app: port for OmaWeb")
# Pinning, against the reference themes, with the desktop on Latte.
os.environ["OMARCHY_PATH"] = str(here / "tests/reference")
os.environ["HOME"] = str(tmp / "pyhome")
desk = tmp / "pyhome/.local/state/omarchy/current"
desk.mkdir(parents=True)
(desk / "theme.name").write_text("latte\n")
os.environ["OMACHAT_COLORS"] = str(here / "tests/reference/themes/latte/colors.toml")
o.theme_command(["use", "mocha"])
vt = (cfg / "vesktop/themes" / o.THEME_FILE).read_text()
check(o.pinned() == "mocha" and "#1e1e2e" in vt, "theme use: Discord pinned to another theme")
o.theme_command(["use", "latte"])
check(o.pinned() == "auto" and "#eff1f5" in (cfg / "vesktop/themes" / o.THEME_FILE).read_text(),
      "theme use with the desktop's own theme follows the desktop")
check(o.theme_command(["use", "../etc"]) == 1, "theme use refuses a name that isn't an installed theme")
# Without OmaWeb's data folder: clients themed, no port written.
o.port_path().unlink()
shutil.rmtree(Path(os.environ["XDG_DATA_HOME"]) / "omaweb")
o.sync()
check(not o.port_path().exists() and (cfg / "vesktop/themes" / o.THEME_FILE).is_file(),
      "without OmaWeb: desktop clients themed, no web app port")
(Path(os.environ["XDG_DATA_HOME"]) / "omaweb").mkdir()
# Someone else's Discord port, and settings that can't be read, are left alone.
o.port_path().parent.mkdir(parents=True)
o.port_path().write_text("/* mine */")
vs = cfg / "vesktop/settings/settings.json"
good = vs.read_text()
vs.write_text('{"enabledThemes": [')
o.sync(enable=True)
o.remove()
check(vs.read_text() == '{"enabledThemes": [', "damaged Vesktop settings left alone")
check(o.port_path().read_text() == "/* mine */", "another Discord port for OmaWeb is left alone")
o.port_path().unlink()
vs.write_text(good); vs.chmod(0o600)
real = vs.with_name("real.json"); vs.rename(real); vs.symlink_to(real)
o.sync(enable=True)
check(vs.is_symlink() and real.stat().st_mode & 0o777 == 0o600 and o.THEME_FILE in json.loads(real.read_text())["enabledThemes"],
      "settings written in one step, link and permissions kept")
# The palette download has a ceiling.
import io as _io
class Endless(_io.RawIOBase):
    sent = 0
    def read(self, size=-1):
        assert size > 0, "read without a limit"
        Endless.sent += size
        return b"x" * size
keep, cache = o.urllib.request.urlopen, os.environ.get("XDG_CACHE_HOME")
run = o.subprocess.run
class Done:
    stdout = o.DISCORD_COMMIT
def fake_git(cmd, **kw):
    if cmd[:2] == ["git", "init"]:
        (Path(cmd[-1]) / ".git").mkdir()
    return Done
os.environ["XDG_CACHE_HOME"] = str(tmp / "emptycache")
o.urllib.request.urlopen, o.subprocess.run = (lambda *a, **k: Endless()), fake_git
try:
    o.upstream(); capped = False
except SystemExit as e:
    capped = "too big" in str(e)
o.urllib.request.urlopen, o.subprocess.run = keep, run
os.environ["XDG_CACHE_HOME"] = cache
check(capped and Endless.sent <= o.HIGHLIGHT_MAX + 1 and not list((tmp / "emptycache/omachat").iterdir()),
      "an endless palette download is cut off and cleaned up")
o.sync()
o.remove()
s = json.loads((cfg / "vesktop/settings/settings.json").read_text())
bd = json.loads((cfg / "BetterDiscord/data/stable/themes.json").read_text())
check(s["enabledThemes"] == ["mine.css"] and bd == {"Mine": True} and not o.port_path().exists()
      and not (cfg / "vesktop/themes" / o.THEME_FILE).exists(), "off: everything OmaChat wrote is gone, yours kept")
ours = [cfg / "vesktop/themes" / o.THEME_FILE, o.port_path()]
o.main(["off"]); o.sync(fetch=False); o.refresh(); o.theme_command(["use", "mocha"]); o.theme_command(["auto"])
check(not any(p.exists() for p in ours) and "off (" in o.status(), "off stays off through theme switches, updates and picks")
o.main(["on"])
check(all(p.is_file() for p in ours) and not o.is_off(), "on: back again")
ours[1].write_text(ours[1].read_text() + "/* old */")
check(o.refresh() == "" and "/* old */" in ours[1].read_text(), "the shell's start builds nothing without an update")
(o.state_dir() / "built").write_text("0.0.1")
o.refresh()
check("/* old */" not in ours[1].read_text(), "after an update it builds once")
o.main(["off"]); (o.state_dir() / "off").unlink()
sys.exit(1 if bad else 0)
PY

export HOME="$tmp/home"
mkdir -p "$HOME"
bash "$here/install.sh" --quiet
[[ ! -e $HOME/.config/omarchy/hooks/theme-set.d/omachat ]] && pass "quiet install writes no hook unasked" || bad "quiet install wrote a hook"
mkdir -p "$XDG_STATE_HOME/omarchy/omachat" && touch "$XDG_STATE_HOME/omarchy/omachat/armed-theme-hook"
bash "$here/install.sh" --quiet
grep -qF 'omachat:managed-hook' "$HOME/.config/omarchy/hooks/theme-set.d/omachat" && pass "quiet install restores an armed hook" || bad "armed hook not restored"

# Uninstall takes its own cache only: another plugin with this name shares the folder.
c="$tmp/uncache/omachat"; mkdir -p "$c/discord-abc" "$c/media"
XDG_CACHE_HOME="$tmp/uncache" bash "$here/uninstall.sh" >/dev/null 2>&1 </dev/null || true
[[ ! -e $c/discord-abc && -d $c/media ]] && pass "uninstall leaves another plugin's cache alone" || bad "uninstall cache"
mkdir -p "$c/discord-abc"; rmdir "$c/media"
XDG_CACHE_HOME="$tmp/uncache" bash "$here/uninstall.sh" >/dev/null 2>&1 </dev/null || true
[[ ! -e $c ]] && pass "uninstall removes the cache folder when it was only ours" || bad "uninstall left its cache folder"

# Uninstall leaves only the empty file the README names.
echo tokyo-night >"$XDG_STATE_HOME/omarchy/omachat/theme"; echo log >"$XDG_STATE_HOME/omarchy/omachat/last.log"
[[ $XDG_STATE_HOME == "$tmp"/* ]] && bash "$here/uninstall.sh" >/dev/null 2>&1 </dev/null || true
left=$(cd "$XDG_STATE_HOME/omarchy/omachat" && find . -mindepth 1)
[[ $left == ./uninstalled ]] && pass "uninstall leaves only its one note" || bad "uninstall left: $left"
[[ ! -e $HOME/.config/omarchy/hooks/theme-set.d/omachat ]] && pass "uninstall removes the hook" || bad "uninstall left the hook"

exit $fail
