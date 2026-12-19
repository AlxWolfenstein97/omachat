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

HERE = Path(__file__).resolve().parent.parent
THEME_FILE = "omachat.theme.css"

# Catppuccin for Discord, at the commit OmaChat was checked against.
DISCORD_REPO = "https://github.com/catppuccin/discord"
DISCORD_COMMIT = "b9b5547f0b32296d2389716ef606de87b3c1e7c7"
# Its code-block colors, from npm.
HIGHLIGHT_URL = "https://registry.npmjs.org/@catppuccin/highlightjs/-/highlightjs-1.0.1.tgz"
HIGHLIGHT_SHA256 = "b13ab4be56fedece1b6e9115d060851e79e8808d84690464f46aae9b51be00c3"

# Clients that load theme files from a folder. The Vencord family also gets the
# theme switched on in its settings.
CLIENTS = {
    "Vesktop": ("vesktop", True),
    "Vencord": ("Vencord", True),
    "Equibop": ("equibop", True),
    "Equicord": ("Equicord", True),
    "BetterDiscord": ("BetterDiscord", False),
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


def omaweb_lib() -> Path:
    return Path(os.environ.get("OMACHAT_OMAWEB_LIB")
                or home() / ".config/omarchy/plugins/io.github.alxwolfenstein97.omaweb/lib")


def _palette():
    lib = omaweb_lib()
    if not (lib / "omaweb/palette.py").is_file():
        raise SystemExit("omachat: OmaWeb isn't installed; it gives OmaChat its colors")
    if str(lib) not in sys.path:
        sys.path.insert(0, str(lib))
    import omaweb.palette as palette  # noqa: PLC0415
    return palette


def current_colors() -> Path:
    return Path(os.environ.get("OMACHAT_COLORS")
                or home() / ".local/state/omarchy/current/theme/colors.toml")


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
        subprocess.run([*git, "fetch", "-q", "--depth", "1", DISCORD_REPO, DISCORD_COMMIT], check=True)
        subprocess.run([*git, "checkout", "-q", "FETCH_HEAD"], check=True)
        got = subprocess.run([*git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
        if got != DISCORD_COMMIT:
            raise SystemExit(f"omachat: Catppuccin for Discord came back as {got}")
        shutil.rmtree(tmp / ".git")
        with urllib.request.urlopen(HIGHLIGHT_URL, timeout=60) as r:  # noqa: S310
            blob = r.read()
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

def palette_scss(roles: dict[str, str], out: Path) -> None:
    """A stand-in for @catppuccin/palette: every flavor holds the theme's roles,
    so whichever flavor a file asks for, it gets the Omarchy theme."""
    d = out / "@catppuccin/palette/scss"
    d.mkdir(parents=True, exist_ok=True)
    flat = "".join(f"${k}: {v};\n" for k, v in roles.items())
    for flavor in ("latte", "frappe", "macchiato", "mocha"):
        (d / f"_{flavor}.scss").write_text(flat)
    entries = ",\n".join(f'    "{k}": {v}' for k, v in roles.items())
    (d / "_catppuccin.scss").write_text(
        "$palette: (\n" + ",\n".join(f'  "{f}": (\n{entries}\n  )' for f in ("latte", "frappe", "macchiato", "mocha")) + "\n);\n")


def build(roles: dict[str, str], mode: str) -> str:
    src = upstream()
    names = _palette().ROLE_NAMES
    roles = {k: roles[k] for k in names}
    with tempfile.TemporaryDirectory(prefix="omachat-") as tmpdir:
        tmp = Path(tmpdir)
        palette_scss(roles, tmp / "shadow")
        tweaks = "light" if mode == "light" else "dark"
        main = (HERE / "theme/omachat.theme.scss").read_text().replace("components/tweaks/dark", f"components/tweaks/{tweaks}")
        (tmp / "omachat.theme.scss").write_text(main)
        shutil.copy(HERE / "theme/_omarchy-fixes.scss", tmp / "_omarchy-fixes.scss")
        out = tmp / THEME_FILE
        subprocess.run([sass(), "-I", str(tmp / "shadow"), "-I", str(src / "lib"), "-I", str(src / "src"),
                        "--no-charset", "--no-source-map", "--style=compressed", "--quiet",
                        str(tmp / "omachat.theme.scss"), str(out)], check=True)
        return out.read_text()


def theme_roles() -> tuple[dict[str, str], str]:
    palette = _palette()
    colors, _ = palette.read_colors(current_colors())
    mode = palette.theme_mode(colors)
    return palette.roles_for(colors, mode), mode


# --------------------------------------------------------------------------- clients

def installed_clients() -> dict[str, Path]:
    return {name: config_home() / folder for name, (folder, _) in CLIENTS.items() if (config_home() / folder).is_dir()}


def _enable_vencord(folder: Path) -> None:
    settings = folder / "settings/settings.json"
    try:
        data = json.loads(settings.read_text())
    except (OSError, ValueError):
        return
    themes = data.get("enabledThemes") or []
    if THEME_FILE not in themes:
        data["enabledThemes"] = [*themes, THEME_FILE]
        settings.write_text(json.dumps(data, indent=4))


def _disable_vencord(folder: Path) -> None:
    settings = folder / "settings/settings.json"
    try:
        data = json.loads(settings.read_text())
    except (OSError, ValueError):
        return
    if THEME_FILE in (data.get("enabledThemes") or []):
        data["enabledThemes"] = [t for t in data["enabledThemes"] if t != THEME_FILE]
        settings.write_text(json.dumps(data, indent=4))


def place(css: str, *, enable: bool = False) -> list[str]:
    """Write the theme for each client found, and the port for OmaWeb."""
    done = []
    for name, folder in installed_clients().items():
        (folder / "themes").mkdir(exist_ok=True)
        (folder / "themes" / THEME_FILE).write_text(css)
        if enable and CLIENTS[name][1]:
            _enable_vencord(folder)
        done.append(name)
    if (data_home() / "omaweb").is_dir():
        port_path().parent.mkdir(parents=True, exist_ok=True)
        header = f"/* ==OmaWebPort==\n@name Discord\n@match regexp {PORT_MATCH}\n==/OmaWebPort== */\n"
        port_path().write_text(header + css)
        done.append("the web app (through OmaWeb)")
    return done


def sync(*, enable: bool = False, fetch: bool = True) -> str:
    if not fetch and not any(cache_dir().glob("discord-*/src")):
        return "omachat: Catppuccin for Discord isn't fetched yet; run omachat sync"
    roles, mode = theme_roles()
    done = place(build(roles, mode), enable=enable)
    if not done:
        return "omachat: no Discord client found, and OmaWeb isn't set up for the web app"
    return f"omachat: {mode} theme for " + ", ".join(done)


def remove() -> None:
    for name, folder in installed_clients().items():
        (folder / "themes" / THEME_FILE).unlink(missing_ok=True)
        if CLIENTS[name][1]:
            _disable_vencord(folder)
    port_path().unlink(missing_ok=True)


def status() -> str:
    lines = []
    for name, folder in installed_clients().items():
        lines.append(f"{name}: " + ("themed" if (folder / "themes" / THEME_FILE).is_file() else "not themed"))
    lines.append("web app: " + ("themed through OmaWeb" if port_path().is_file() else "not themed"))
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else "status"
    if cmd == "sync":
        print(sync(fetch="--no-fetch" not in argv))
    elif cmd == "on":
        print(sync(enable=True))
    elif cmd == "off":
        remove()
        print("omachat: off; Discord clients and the web app have their own colors again")
    elif cmd == "status":
        print(status())
    else:
        print("usage: omachat [status|sync|on|off]", file=sys.stderr)
        return 2
    return 0
