# nori Discord Rich Presence

A [nori](https://github.com/norifm/nori) plugin that shows what you're playing on your Discord profile:
"Listening to …" with the song, artist, album cover and a progress bar. Optionally, a link to the song
on your own server and a button of your own.

Needs nori 1.3.5 or later, on the desktop (Windows, macOS, Linux). Android is not supported: it has no
Discord pipe. Plugin id: `net.arda0.discord-rich-presence`.

## Layout

| Path | What it is |
|---|---|
| `plugin/` | The nori plugin, a WebAssembly component (`wasm32-wasip2`), nori plugin API 8 |
| `build.ps1` | Builds the plugin into `package/` and its `.noriplugin` into `dist/` |
| `INSTALL.txt` | Install steps that ship with a release |
| `CHANGELOG.md` | What changed in each version |

## How it works

- **Discord:** nori opens Discord's pipe (`discord-ipc-N`) for the plugin once you allow it on the
  plugin's page. The plugin speaks Discord's IPC protocol itself (`plugin/src/ipc.rs`). The desktop
  app only: on Android the status line says it isn't supported.
- **Events:** song changes, play and pause (`hooks`), plus `session.now` for the position. The status
  clears while paused. A timer catches seeks and repeats, and retries every 10 s when Discord can't be
  reached, but only while nori's window is in view.
- **Window closed:** since nori 1.3.4 the desktop keeps playing with its window closed. Then the seek and
  repeat check and the 10 s retry pause; song changes, play and pause still update Discord.
- **Covers:** your server's own cover, made public by the song's share: Navidrome's share page names it
  (`og:image`, `/share/img/<signed id>`, no login, no expiry, so it's kept per song). The manifest asks
  for `server` in `net`: nori lets the plugin reach the open profile's own servers, and no other host.
- **Share link:** Subsonic `createShare` on your server, one song, expiring after 2 hours; reused for
  replays while it lasts. With auto share on, a click on the cover opens it, and optionally a button.
  Only public https links are posted (`plugin/src/share.rs`).
- **Status line:** the plugin's page says what was sent, including which buttons, since Discord hides
  your own buttons from you.

## Flatpak install requirements

If you installed Nori using Flatpak you will need to permit Nori to access the IPC Socket of Discord
since Flatpak runs programs in an isolated sandbox.

Using CLI: flatpak override --user --filesystem=xdg-run/discord-ipc-0 com.norifm.nori
Using [Flatseal](https://flathub.org/en/apps/com.github.tchx84.Flatseal) GUI: nori -> Filesystem -> Other
Files and add xdg-run/discord-ipc-0

### Discord IPC numbering

discord-ipc-0 is what should work for most people, but if you run multiple Discord clients (e.g. stable,
canary or third party clients) you will likely have more IPCs and should add them as extra file overrides
too. e.g. discord-ipc-1

## Build

Needs Rust 1.97.1 (pinned in `plugin/rust-toolchain.toml`) with the `wasm32-wasip2` target.

```powershell
.\build.ps1
```

`.\build.ps1 -Index` also adds the built package to `index.json` (`tools/index.py`, Python 3.11+): its
version, plugin API, release URL and sha256. Upload exactly that `dist\` file as the asset of release
`v<version>`: a rebuild packs new bytes, and nori refuses a package whose sha256 differs from the index.

## Install

**From nori (recommended):** Settings > Plugins > add a repo, and type `arda-y/nori-discord-plugin`.
nori reads `index.json` on this repository's `main` branch, warns that it isn't nori's own repo, then
lists the plugin under Get plugins and offers its updates.

**From a file:** see `INSTALL.txt`.
