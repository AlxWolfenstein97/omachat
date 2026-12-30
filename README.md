# OmaChat

**Discord keeps its own grays in every Omarchy theme. OmaChat paints it in
your theme instead, in the Discord web app Omarchy ships and in desktop
clients like Vesktop. Switch themes and Discord follows.**

Catppuccin-inspired: it's [Catppuccin for
Discord](https://github.com/catppuccin/discord), built in your theme's colors,
and it works with every Omarchy theme.

![Discord's appearance settings on Hackerman with OmaChat: Hackerman's background, its green on the switches and badges](preview.png)

## Install

Add OmaChat by pasting this into a terminal:

```bash
omarchy plugin add https://github.com/AlxWolfenstein97/omachat.git --enable
~/.config/omarchy/plugins/io.github.alxwolfenstein97.omachat/install.sh
```

The second line asks before it installs Dart Sass (which builds the theme)
and before it keeps Discord in step with theme switches. Add `--yes` to
answer yes to both.

The Discord app in your launcher is a web app: for that one you need
[OmaWeb](https://github.com/AlxWolfenstein97/omaweb) too, which themes it
with OmaChat's colors. Desktop clients need only OmaChat.

## Use it

- **Open Discord as usual.** With OmaWeb, the web app in your launcher is
  themed, and repaints when you switch themes.
- **Switch themes as usual.** Desktop clients pick up the new colors while
  they're open.
- **Light themes work too.** Catppuccin Latte and the other light themes get
  Catppuccin's light look.
- **Mix themes.** Give Discord a different theme than your desktop (a
  quieter one for long chats, say), like the other Oma plugins:

  ```bash
  omachat theme use tokyo-night    # Discord stays Tokyo Night
  omachat theme auto               # follow the desktop again
  ```

  Using your desktop's own theme follows the desktop again too.

## Pick your client

The web app is the easiest way in, and it's what Omarchy ships. A desktop
client gives you more: plugins, better screen sharing, a tray icon. OmaChat
themes each of these and switches the theme on:

| Client | Install |
|---|---|
| [Vesktop](https://github.com/Vencord/Vesktop) (recommended) | `omarchy pkg aur add vesktop-bin` |
| [Equibop](https://github.com/Equicord/Equibop) | `omarchy pkg aur add equibop-bin` |
| [Vencord](https://vencord.dev) in the official Discord app | `omarchy pkg add discord`, start it once, then `omarchy pkg aur add vencord-installer-cli-bin` and `vencordinstallercli -install -location ~/.config/discord/app-*` |
| [BetterDiscord](https://betterdiscord.app) in the official Discord app | `omarchy pkg add discord`, start it once, then `omarchy pkg aur add betterdiscordctl` and `betterdiscordctl install` |

Vencord and BetterDiscord both change the official app, so pick one of the
two. Start a client once before OmaChat themes it, and run `omachat on`
after installing one so it gets the theme switched on (`sync` only rebuilds). If
you switch to a desktop client for good, remove the web app so you don't end
up with two Discords in the launcher:

```bash
omarchy webapp remove Discord
```

## Turn it off or remove it

```bash
omachat off      # the theme leaves every client and the web app
omachat on       # and comes back
~/.config/omarchy/plugins/io.github.alxwolfenstein97.omachat/uninstall.sh
omarchy plugin remove io.github.alxwolfenstein97.omachat
```

Off stays off, through theme switches and updates, until `omachat on`.

If OmaChat's install added Dart Sass, the uninstaller asks whether to remove
it too (`--yes` removes it without asking).

To keep OmaChat but leave the web app to OmaWeb's reader:
`omaweb disable port:discord`.

## Good to know

- **Updating:** `omarchy update` doesn't update plugins; `omarchy plugin
  update` does. So none slips by, the end of `omarchy update` tells you
  (in the terminal and as a notification) when OmaChat or my other plugins
  have a newer version. It only looks, from a post-update hook at
  `~/.config/omarchy/hooks/post-update.d/io.github.alxwolfenstein97.omachat-update-notice`.
  `install.sh` asks first (`--yes` counts as yes); the quiet start-up never
  turns it on by itself, and it leaves alone any hook of that name it didn't
  write.
  Catppuccin for Discord comes with OmaChat at a version its checks passed,
  so it moves when you update OmaChat.
  After updating there's nothing to run: at your next login OmaChat rebuilds
  your theme once with the new version.
- **Why CSS?** Discord has no color settings. Every Discord, the web app and
  the desktop clients alike, is a web page, so a theme is CSS laid over it.
  OmaChat only sets colors, never sizes or positions.
- **When Discord updates and something looks off,** it's usually Discord
  renaming the parts the CSS points at. Those spots fall back to Discord's
  own colors; nothing moves or disappears. Catppuccin for Discord follows
  Discord's changes, and OmaChat moves to its newer versions once they pass
  OmaChat's checks.
- **Gray after getting your settings from Vencord's cloud?** They bring their
  own list of switched-on themes, which can switch OmaChat off. Quit the
  client fully (from the tray), run `omachat on`, and open it again.
  `omachat status` tells you when a client has the theme switched off.
- **Streamer mode** and the rest of a client's settings are the client's
  own; OmaChat only adds a theme.

## Siblings

Same idea for other parts of the desktop, one plugin each:
[Chroma](https://github.com/AlxWolfenstein97/chroma) (GTK apps, matched to
Qt), [OmaBoot](https://github.com/AlxWolfenstein97/omaboot) (the Limine boot
menu), [OmaVT](https://github.com/AlxWolfenstein97/omavt) (the text console),
[OmaOBS](https://github.com/AlxWolfenstein97/omaobs) (OBS Studio),
[OmaOffice](https://github.com/AlxWolfenstein97/omaoffice) (LibreOffice),
[OmaHud](https://github.com/AlxWolfenstein97/omahud) (MangoHud),
[OmaCursor](https://github.com/AlxWolfenstein97/omacursor) (the mouse
pointer), [OmaWeb](https://github.com/AlxWolfenstein97/omaweb) (websites) and
[OmaSteam](https://github.com/AlxWolfenstein97/omasteam) (Steam).
[OmaMenu](https://github.com/AlxWolfenstein97/omamenu) makes long names in the
Omarchy menu scroll. None of them needs another. [Chroma's
README](https://github.com/AlxWolfenstein97/chroma#why-these-plugins-exist-no-reason-left-for-gray)
tells the longer story.

<details>
<summary><strong>How it works</strong> (for the curious)</summary>

**Not in Omarchy's plugin marketplace,** so it hasn't passed a review there. The
marketplace's own public security scanner, run on OmaChat 1.1.9 on 2026-12-31,
had no findings; as for any plugin with an installer, it asks for a person to
read the code too. What there is to read is below.

**What it writes**

- `omachat.theme.css` in the `themes` folder of each client it finds under
  `~/.config` (`vesktop`, `Vencord`, `equibop`, `BetterDiscord`). For the
  first three it also adds the theme to `enabledThemes` in the client's
  `settings/settings.json`, next to any themes you have on; for BetterDiscord
  it sets "OmaChat" on in `data/*/themes.json`;
  `omachat off` takes only it back out.
- `~/.local/share/omaweb/ports/discord.css`, when OmaWeb is set up: OmaWeb
  paints Discord's app pages with it instead of its reader. Discord's login
  and home pages stay with OmaWeb's reader.
- `~/.config/omarchy/hooks/theme-set.d/omachat`, if you said yes: rebuilds on
  every theme switch, in the background. A file of that name that isn't
  OmaChat's is moved aside, not overwritten.
- `~/.local/state/omarchy/omachat/`: a pin from `omachat theme use`, whether
  it's off, the version last built, and the hook's last output.
- `~/.cache/omachat/`: Catppuccin for Discord at the commit OmaChat was
  checked against (fetched with git, which checks the commit), and
  Catppuccin's highlight.js colors for code blocks (from npm, checked by
  hash).
- `~/.local/bin/omachat`: a link to the command, so the ones below work as
  written.

`uninstall.sh` takes all of this back out, except for one empty file,
`~/.local/state/omarchy/omachat/uninstalled`. It tells the quiet start-up not to
set anything up again; the next install deletes it.

**Colors.** Catppuccin for Discord reads every color from Catppuccin's
palette. OmaChat builds it against a stand-in palette holding your theme's
roles, with the light or dark tweaks to match your theme. The roles come from
the family's color recipe, `lib/roles.py`: an exact copy of OmaWeb's, which
the checks compare, so OmaChat works alone and still matches OmaWeb. Colors
your theme file names map straight across; a Catppuccin theme fills the rest
with Catppuccin's own shades, any other theme with blends of its colors. The theme's accent takes Catppuccin's mauve role and is Discord's
brand color, as across the family. One small overlay
(`theme/_omarchy-fixes.scss`) keeps Catppuccin's dark text on accent badges
where Discord changed its class names.

**Commands**

```
omachat status          which clients are themed
omachat sync            rebuild for the current theme
omachat theme show      the theme Discord uses
omachat theme list      installed themes
omachat theme use <t>   pin Discord to a theme
omachat theme auto      follow the desktop again
omachat on|off          theme every client and switch it on, or take it all back
```

**Checks.** `check.sh` builds in throwaway folders: OmaChat's entry with
Catppuccin's own Mocha must compile to exactly what upstream's Mocha does
(apart from the brand color), a custom theme must leave no Catppuccin color
behind, light themes must use the light tweaks, `lib/roles.py` must match
OmaWeb's byte for byte, pinning and following the desktop must work, clients
must be themed without OmaWeb, and `off` must take back only what OmaChat
wrote. It runs on every push and weekly on GitHub. The weekly run also tries
Catppuccin for Discord's newest commit when it's past the pin, so a change
there shows up before the pin moves.

**Credits.** [Catppuccin for Discord](https://github.com/catppuccin/discord)
and [Catppuccin's highlight.js colors](https://github.com/catppuccin/highlightjs)
(MIT).

</details>

## License

MIT
