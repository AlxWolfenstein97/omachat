"""OmaChat: Catppuccin for Discord, built in the Omarchy theme's colors.

Catppuccin's Discord theme is Sass that reads its colors from Catppuccin's
palette. OmaChat compiles it against a palette holding the Omarchy theme's
roles instead (as OmaWeb maps them), then puts the result where Discord
clients look for themes, and where OmaWeb looks for the web app.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import roles  # noqa: E402  (the family's color recipe; an exact copy of OmaWeb's)

HERE = Path(__file__).resolve().parent.parent
THEME_FILE = "omachat.theme.css"

# Catppuccin for Discord, at the commit OmaChat was checked against.
DISCORD_REPO = "https://github.com/catppuccin/discord"
DISCORD_COMMIT = "b9b5547f0b32296d2389716ef606de87b3c1e7c7"
# Its code-block colors, from npm.
HIGHLIGHT_URL = "https://registry.npmjs.org/@catppuccin/highlightjs/-/highlightjs-1.0.1.tgz"
HIGHLIGHT_SHA256 = "b13ab4be56fedece1b6e9115d060851e79e8808d84690464f46aae9b51be00c3"
HIGHLIGHT_MAX = 1 << 20  # it's about 6 KB

META = """/**
 * @name OmaChat
 * @author AlxWolfenstein97
 * @description Catppuccin for Discord, in your Omarchy theme's colors
 * @source https://github.com/AlxWolfenstein97/omachat
**/
"""

# Clients that load theme files from a folder, each tested with this plugin:
# folder under ~/.config, and how the theme is switched on there.
CLIENTS = {
    "Vesktop": ("vesktop", "vencord"),
    "Vencord": ("Vencord", "vencord"),
    "Equibop": ("equibop", "vencord"),
    "BetterDiscord": ("BetterDiscord", "betterdiscord"),
}

# The web app: OmaWeb paints these pages with this port instead of its reader.
PORT_MATCH = r"https://(canary\.|ptb\.)?discord\.com/(channels|app|activity|store|library|discovery|quest-home|shop)(/.*)?$"


def home() -> Path:
    return Path.home()


def config_home() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or home() / ".config")


def cache_dir() -> Path:
    return Path(os.environ.get("XDG_CACHE_HOME") or home() / ".cache") / "omachat"


def data_home() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME") or home() / ".local/share")


def port_path() -> Path:
    return data_home() / "omaweb/ports/discord.css"


def state_dir() -> Path:
    return Path(os.environ.get("XDG_STATE_HOME") or home() / ".local/state") / "omarchy/omachat"


def current_colors() -> Path:
    return Path(os.environ.get("OMACHAT_COLORS")
                or home() / ".local/state/omarchy/current/theme/colors.toml")


def pinned() -> str:
    """The theme Discord is pinned to, or "auto" to follow the desktop."""
    try:
        return (state_dir() / "theme").read_text().strip() or "auto"
    except OSError:
        return "auto"


def theme_colors() -> tuple[Path, str]:
    name = pinned()
    if name != "auto":
        found = roles.find_theme(name)
        if found:
            return found / "colors.toml", name
    return current_colors(), "auto"


def sass() -> str:
    found = os.environ.get("OMACHAT_SASS") or shutil.which("sass")
    if not found:
        raise SystemExit("omachat: Dart Sass isn't installed (omarchy pkg add dart-sass)")
    return found


# --------------------------------------------------------------------------- upstream

def upstream() -> Path:
    """Catppuccin for Discord's source and the highlight.js palette, fetched
    once at the pinned versions: git checks the commit, a hash the tarball."""
    dest = cache_dir() / f"discord-{DISCORD_COMMIT[:12]}"
    if (dest / "src/_theme.scss").is_file() and (dest / "lib/@catppuccin/highlightjs/sass/_theme.scss").is_file():
        return dest
    cache_dir().mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="discord-", dir=cache_dir()))
    try:
        git = ["git", "-C", str(tmp), "-c", "advice.detachedHead=false"]
        subprocess.run(["git", "init", "-q", str(tmp)], check=True)
        subprocess.run([*git, "fetch", "-q", "--depth", "1", DISCORD_REPO, DISCORD_COMMIT], check=True, timeout=300)
        subprocess.run([*git, "checkout", "-q", "FETCH_HEAD"], check=True)
        got = subprocess.run([*git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
        if got != DISCORD_COMMIT:
            raise SystemExit(f"omachat: Catppuccin for Discord came back as {got}")
        shutil.rmtree(tmp / ".git")
        with urllib.request.urlopen(HIGHLIGHT_URL, timeout=60) as r:  # noqa: S310
            blob = r.read(HIGHLIGHT_MAX + 1)
        if len(blob) > HIGHLIGHT_MAX:
            raise SystemExit("omachat: the highlight.js palette is far too big, so it wasn't used")
        if hashlib.sha256(blob).hexdigest() != HIGHLIGHT_SHA256:
            raise SystemExit("omachat: the highlight.js palette didn't match its hash")
        hl = tmp / "lib/@catppuccin/highlightjs/sass"
        hl.mkdir(parents=True)
        with tarfile.open(fileobj=io.BytesIO(blob)) as tar:
            for m in tar.getmembers():
                if m.isfile() and m.name.startswith("package/sass/") and m.name.endswith(".scss"):
                    (hl / Path(m.name).name).write_bytes(tar.extractfile(m).read())
        for old in cache_dir().glob("discord-*"):
            if old != tmp:
                shutil.rmtree(old, ignore_errors=True)
        tmp.rename(dest)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return dest


# --------------------------------------------------------------------------- build

def palette_scss(theme: dict[str, str], out: Path) -> None:
    """A stand-in for @catppuccin/palette: every flavor holds the theme's roles,
    so whichever flavor a file asks for, it gets the Omarchy theme."""
    d = out / "@catppuccin/palette/scss"
    d.mkdir(parents=True, exist_ok=True)
    flat = "".join(f"${k}: {v};\n" for k, v in theme.items())
    for flavor in ("latte", "frappe", "macchiato", "mocha"):
        (d / f"_{flavor}.scss").write_text(flat)
    entries = ",\n".join(f'    "{k}": {v}' for k, v in theme.items())
    (d / "_catppuccin.scss").write_text(
        "$palette: (\n" + ",\n".join(f'  "{f}": (\n{entries}\n  )' for f in ("latte", "frappe", "macchiato", "mocha")) + "\n);\n")


def build(theme: dict[str, str], mode: str) -> str:
    src = upstream()
    theme = {k: theme[k] for k in roles.ROLE_NAMES}
    with tempfile.TemporaryDirectory(prefix="omachat-") as tmpdir:
        tmp = Path(tmpdir)
        palette_scss(theme, tmp / "shadow")
        tweaks = "light" if mode == "light" else "dark"
        main = (HERE / "theme/omachat.theme.scss").read_text().replace("components/tweaks/dark", f"components/tweaks/{tweaks}")
        (tmp / "omachat.theme.scss").write_text(main)
        shutil.copy(HERE / "theme/_omarchy-fixes.scss", tmp / "_omarchy-fixes.scss")
        out = tmp / THEME_FILE
        subprocess.run([sass(), "-I", str(tmp / "shadow"), "-I", str(src / "lib"), "-I", str(src / "src"),
                        "--no-charset", "--no-source-map", "--style=compressed", "--quiet",
                        str(tmp / "omachat.theme.scss"), str(out)], check=True)
        # The compressed build drops comments, and BetterDiscord knows a theme
        # only by this header.
        return META + out.read_text()


def theme_roles() -> tuple[dict[str, str], str]:
    colors, _ = roles.read_colors(theme_colors()[0])
    mode = roles.theme_mode(colors)
    return roles.roles_for(colors, mode), mode


# --------------------------------------------------------------------------- clients

def write_whole(path: Path, text: str) -> None:
    """Replace another app's file in one step, so a crash can't leave half of
    it. Links and permissions stay."""
    path = path.resolve()
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.chmod(tmp, path.stat().st_mode & 0o7777 if path.exists() else 0o644)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def _settings(path: Path) -> dict[str, Any] | None:
    """A client's settings, or None if they can't be read: then they're left alone."""
    try:
        data = json.loads(path.read_text().strip() or "{}")
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def installed_clients() -> dict[str, Path]:
    return {name: config_home() / folder for name, (folder, _) in CLIENTS.items() if (config_home() / folder).is_dir()}


def _enable_vencord(folder: Path) -> None:
    settings = folder / "settings/settings.json"
    data = _settings(settings)
    if data is None:
        return
    themes = data.get("enabledThemes") or []
    if THEME_FILE not in themes:
        data["enabledThemes"] = [*themes, THEME_FILE]
        write_whole(settings, json.dumps(data, indent=4))


def _disable_vencord(folder: Path) -> None:
    settings = folder / "settings/settings.json"
    data = _settings(settings)
    if data is None:
        return
    if THEME_FILE in (data.get("enabledThemes") or []):
        data["enabledThemes"] = [t for t in data["enabledThemes"] if t != THEME_FILE]
        write_whole(settings, json.dumps(data, indent=4))


def _bd_files(folder: Path) -> list[Path]:
    """BetterDiscord's on/off list for each Discord flavor it has set up."""
    return sorted((folder / "data").glob("*/themes.json"))


def _enable_bd(folder: Path, on: bool) -> None:
    for f in _bd_files(folder):
        data = _settings(f)
        if data is None:
            continue
        if on:
            data["OmaChat"] = True
        else:
            data.pop("OmaChat", None)
        write_whole(f, json.dumps(data, indent=4))


def _is_on(name: str, folder: Path) -> bool:
    """Whether the client has the theme switched on, not only in its folder."""
    vencord = CLIENTS[name][1] == "vencord"
    for f in [folder / "settings/settings.json"] if vencord else _bd_files(folder):
        data = _settings(f) or {}
        if (THEME_FILE in (data.get("enabledThemes") or [])) if vencord else data.get("OmaChat"):
            return True
    return False


def port_is_free() -> bool:
    """No Discord port for OmaWeb yet, or it's OmaChat's own."""
    try:
        return "@name OmaChat" in port_path().read_text(errors="replace")
    except OSError:
        return not port_path().exists()


def place(css: str, *, enable: bool = False) -> list[str]:
    """Write the theme for each client found, and the port for OmaWeb."""
    done = []
    for name, folder in installed_clients().items():
        (folder / "themes").mkdir(exist_ok=True)
        (folder / "themes" / THEME_FILE).write_text(css)
        if enable:
            if CLIENTS[name][1] == "vencord":
                _enable_vencord(folder)
            else:
                _enable_bd(folder, True)
        done.append(name)
    if (data_home() / "omaweb").is_dir() and port_is_free():
        port_path().parent.mkdir(parents=True, exist_ok=True)
        header = f"/* ==OmaWebPort==\n@name Discord\n@match regexp {PORT_MATCH}\n==/OmaWebPort== */\n"
        port_path().write_text(header + css)
        done.append("the web app (through OmaWeb)")
    return done


def _text(path: Path) -> str:
    try:
        return path.read_text(errors="replace")
    except OSError:
        return ""


def is_off() -> bool:
    """`omachat off` holds through theme switches and updates, until `omachat on`."""
    return (state_dir() / "off").is_file()


def version() -> str:
    return json.loads((HERE / "manifest.json").read_text())["version"]


def refresh() -> str:
    """At the shell's start: after an update, build once with the new version."""
    try:
        built = (state_dir() / "built").read_text().strip()
    except OSError:
        built = ""
    if is_off() or built == version() or not (
            "@name OmaChat" in _text(port_path())
            or any((f / "themes" / THEME_FILE).is_file() for f in installed_clients().values())):
        return ""
    return sync()


def sync(*, enable: bool = False, fetch: bool = True) -> str:
    if is_off():
        return "omachat: off, so nothing was built; omachat on turns it on"
    if not fetch and not any(cache_dir().glob("discord-*/src")):
        return "omachat: Catppuccin for Discord isn't fetched yet; run omachat sync"
    theme, mode = theme_roles()
    done = place(build(theme, mode), enable=enable)
    state_dir().mkdir(parents=True, exist_ok=True)
    (state_dir() / "built").write_text(version() + "\n")
    if not done:
        return "omachat: no Discord client found, and OmaWeb isn't set up for the web app"
    return f"omachat: {mode} theme for " + ", ".join(done)


def remove() -> None:
    for name, folder in installed_clients().items():
        (folder / "themes" / THEME_FILE).unlink(missing_ok=True)
        if CLIENTS[name][1] == "vencord":
            _disable_vencord(folder)
        else:
            _enable_bd(folder, False)
    if port_is_free():
        port_path().unlink(missing_ok=True)


def status() -> str:
    lines = []
    if is_off():
        lines.append("off (omachat on turns it on)")
    _, name = theme_colors()
    lines.append("theme: " + ("follows the desktop" if name == "auto" else f"pinned to {name}"))
    for client, folder in installed_clients().items():
        if not (folder / "themes" / THEME_FILE).is_file():
            state = "not themed"
        elif _is_on(client, folder):
            state = "themed"
        else:
            state = f"theme switched off (quit {client}, then run omachat on)"
        lines.append(f"{client}: {state}")
    lines.append("web app: " + ("themed through OmaWeb" if port_path().is_file()
                                else "not themed (needs OmaWeb)"))
    return "\n".join(lines)


def theme_command(args: list[str]) -> int:
    sub = args[0] if args else "show"
    if sub == "show":
        path, name = theme_colors()
        print(("auto (the desktop's theme)" if name == "auto" else name) + f": {path}")
    elif sub == "list":
        print("\n".join(roles.theme_names()))
    elif sub == "use" and len(args) == 2:
        if not roles.find_theme(args[1]):
            print(f"omachat: no installed theme called {args[1]}", file=sys.stderr)
            return 1
        state_dir().mkdir(parents=True, exist_ok=True)
        # Using the desktop's own theme follows the desktop again.
        desktop = home() / ".local/state/omarchy/current/theme.name"
        same = desktop.is_file() and desktop.read_text().strip() == args[1]
        (state_dir() / "theme").write_text("auto" if same else args[1])
        print(sync(fetch=False))
    elif sub == "auto":
        (state_dir() / "theme").unlink(missing_ok=True)
        print(sync(fetch=False))
    else:
        print("usage: omachat theme [show|list|use <theme>|auto]", file=sys.stderr)
        return 2
    return 0


HELP = """usage: omachat [status|sync|theme|on|off]

OmaChat: Discord in your Omarchy theme's colors.

commands:
  status    what's on and which theme it follows (the default)
  sync      rebuild for the current theme
  theme     show | list | use <theme> | auto
  on        turn it on (restart Discord if it's open)
  off       turn it off (restart Discord if it's open)"""


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else "status"
    if cmd == "sync":
        print(sync(fetch="--no-fetch" not in argv))
    elif cmd == "theme":
        return theme_command(argv[1:])
    elif cmd == "refresh":
        print(refresh())
    elif cmd == "on":
        (state_dir() / "off").unlink(missing_ok=True)
        print(sync(enable=True))
    elif cmd == "off":
        state_dir().mkdir(parents=True, exist_ok=True)
        (state_dir() / "off").touch()
        remove()
        print("omachat: off; Discord clients and the web app have their own colors again")
    elif cmd == "status":
        print(status())
    elif cmd in ("-h", "--help", "help"):
        print(HELP)
    else:
        print("usage: omachat [status|sync|theme|on|off]", file=sys.stderr)
        return 2
    return 0
