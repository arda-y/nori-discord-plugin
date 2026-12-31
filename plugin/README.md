# Customizable Discord Rich Presence Plugin

Needs nori 1.3.5 or later, on the desktop. Android is not supported: this plugin is desktop only.

This plugin requires EnableSharing option to be enabled in Navidrome for cover art functionality to work.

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
