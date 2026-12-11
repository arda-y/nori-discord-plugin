# nori Discord Rich Presence

A [nori](https://github.com/norifm/nori) plugin that shows what you're playing on your Discord profile:
"Listening to …" with the song, artist, album cover and a progress bar. Optionally, a link to the song
on your own server and a button of your own.

## Layout

| Path | What it is |
|---|---|
| `plugin/` | The nori plugin, a WebAssembly component (`wasm32-wasip2`), nori plugin API 8 |
| `build.ps1` | Builds the plugin into `package/` and its `.noriplugin` into `dist/` |
| `INSTALL.txt` | Install steps that ship with a release |
| `CHANGELOG.md` | What changed in each version |

## How it works

- **Discord:** nori opens Discord's pipe (`discord-ipc-N`) for the plugin once you allow it on the
  plugin's page (nori 1.3.1 and later). The plugin speaks Discord's IPC protocol itself
  (`plugin/src/ipc.rs`). The desktop app only: a phone has no Discord pipe.
- **Events:** song changes, play and pause (`hooks`), plus `session.now` for the position. The status
  clears while paused.
- **Covers:** your server's own cover, made public by the song's share: Navidrome's share page names it
  (`og:image`, `/share/img/<signed id>`, no login, no expiry, so it's kept per song). The plugin may
  only reach hosts its manifest names, so it names every common domain ending (`plugin/src/hosts.rs`).
- **Share link:** Subsonic `createShare` on your server, one song, expiring after 2 hours; reused for
  replays while it lasts. With auto share on, a click on the cover opens it, and optionally a button.
  Only public https links are posted (`plugin/src/share.rs`).
- **Status line:** the plugin's page says what was sent, including which buttons, since Discord hides
  your own buttons from you.

## Build

Needs Rust 1.97.1 (pinned in `plugin/rust-toolchain.toml`) with the `wasm32-wasip2` target.

```powershell
.\build.ps1
```

## Install

See `INSTALL.txt`.
