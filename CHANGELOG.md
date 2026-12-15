# Changelog

## 2.0.1
- Needs nori 1.3.5 or later: SDK pinned to nori v1.3.5 (plugin API 10).
- The plugin's page drops the note about nori's window being closed.

## 2.0.0
- Needs nori 1.3.4 or later. The manifest asks for `server` in `net` (the open profile's own servers),
  in place of the list of common domain endings, so covers work on any server address.
- New plugin id, `net.arda0.discord-rich-presence`. It installs next to 1.0.0 and does not replace it:
  remove the old plugin first, or both send to Discord.
- On Android the status line says the plugin is desktop only.
- A song, artist or album of one character gets a dot ("A."), since Discord needs two characters and
  trims spaces.
- Documents that with nori's window closed (nori 1.3.4), the seek and repeat check and the retry pause;
  song changes, play and pause still update Discord.
- SDK pinned to nori v1.3.4.
- Listed as a nori plugin repo: add `arda-y/nori-discord-plugin` in nori's plugin settings.

## 1.0.0
- First public release.
- Speaks to Discord's desktop app through its pipe, which nori opens once you allow it on the plugin's
  page (plugin API 8, nori >= 1.3.1).
- Covers from your own server, through the song's share page (Navidrome: EnableSharing).
- Settings: what the status line shows, an application ID (Nori's own by default), auto share (the
  song's link on a click on the cover), a Listen in browser button, and a custom button with its own
  label and link.
