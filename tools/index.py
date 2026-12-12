#!/usr/bin/env python3
"""Adds the built package to index.json, the repo index nori reads.

    python tools/index.py            the version in plugin/Cargo.toml
    python tools/index.py 2.0.0      that version

Reads dist/discord-presence-<version>.noriplugin: the manifest the SDK wrote into its plugin.wasm (the
`nori:plugin` custom section, read as nori 1.3.4's crates/plugin-index/src/section.rs reads it) and the
package's sha256. Older versions in index.json stay listed, newest first.

Upload exactly this file as the release asset: a rebuild packs new bytes and a new sha256, and nori
refuses a package whose sha256 differs from the index's.
"""

import datetime
import hashlib
import json
import pathlib
import re
import sys
import tomllib
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
REPO = "https://github.com/arda-y/nori-discord-plugin"
RAW = "https://raw.githubusercontent.com/arda-y/nori-discord-plugin/main"
# nori 1.3.4's crates/plugin-index/src/section.rs: POINTS in bit order, CATEGORIES in the SDK's order.
POINTS = ["lifecycle", "hooks", "provider", "sound-stage", "preparation", "automix", "deciders", "slots",
          "device-control", "lyrics", "scrobbler", "notification"]
CATEGORIES = ["service", "device", "playback", "other"]


def leb128(b, at):
    """An unsigned LEB128 at `at`: its value and the offset after it."""
    value = shift = 0
    while True:
        byte = b[at]
        at += 1
        value |= (byte & 0x7F) << shift
        shift += 7
        if byte < 0x80:
            return value, at


def custom_section(wasm, name):
    """The first custom section `name` in a module or component, searching nested ones too."""
    component = wasm[4:8] == b"\x0d\x00\x01\x00"
    at = 8
    while at < len(wasm):
        kind = wasm[at]
        size, start = leb128(wasm, at + 1)
        body = wasm[start:start + size]
        if kind == 0:
            n, s = leb128(body, 0)
            if body[s:s + n] == name.encode():
                return body[s + n:]
        elif component and kind in (1, 4):  # a nested core module or component
            found = custom_section(body, name)
            if found is not None:
                return found
        at = start + size
    return None


class Reader:
    def __init__(self, b):
        self.b, self.at = b, 0

    def left(self):
        return self.at < len(self.b)

    def take(self, n):
        if self.at + n > len(self.b):
            sys.exit("the nori:plugin section ends early")
        self.at += n
        return self.b[self.at - n:self.at]

    def byte(self):
        return self.take(1)[0]

    def u16(self):
        return int.from_bytes(self.take(2), "little")

    def u32(self):
        return int.from_bytes(self.take(4), "little")

    def str(self):
        return self.take(self.u16()).decode()

    def strs(self):
        return [self.str() for _ in range(self.u16())]

    def bytes(self):
        return self.take(self.u16())


def manifest(wasm):
    """id, version, api, extension points, net and category, in section.rs's field order."""
    b = custom_section(wasm, "nori:plugin")
    if b is None:
        sys.exit("plugin.wasm has no nori:plugin section")
    r = Reader(b)
    if r.byte() != 2:
        sys.exit("unknown nori:plugin section format")
    plugin_id, version, api, bits = r.str(), r.str(), r.u32(), r.u32()
    r.byte()  # stage
    net, _signin, _overrides = r.strs(), r.strs(), r.strs()
    rows = r.u16()
    for _ in range(rows):  # id, kind, options, min/max/step/default (f64), hint, unit, decimals, url
        r.str(), r.byte(), r.strs(), r.take(32), r.str(), r.str(), r.byte(), r.str()
    for _ in range(r.u16()):  # menu: id, glyph, kinds
        r.str(), r.byte(), r.bytes()
    r.bytes()  # places
    category = CATEGORIES[-1]  # a plugin that names none
    if r.left():
        for _ in range(r.u16()):  # devices: name, service, vendor
            r.str(), r.str(), r.u32()
    if r.left():
        r.bytes(), r.bytes(), r.bytes(), r.strs(), r.u32()  # permissions, hooks, wake, commands, cache_mb
        for _ in range(r.u16()):  # assets: name, url, size (u64), sha256
            r.str(), r.str(), r.take(8), r.str()
    if r.left():
        if r.u16() != rows:
            sys.exit("row pages don't match the rows")
        for _ in range(rows):  # each row's page and glyph
            r.str(), r.byte()
    if r.left():
        category = CATEGORIES[min(r.byte(), len(CATEGORIES) - 1)]
    points = [p for k, p in enumerate(POINTS) if bits & (1 << k)]
    return plugin_id, version, api, points, net, category


def imports(wasm):
    """The nori host interfaces the component imports (import sections, id 10)."""
    found, at = set(), 8
    while at < len(wasm):
        kind = wasm[at]
        size, start = leb128(wasm, at + 1)
        if kind == 10:
            found.update(n.decode() for n in re.findall(rb"nori:plugin/([a-z-]+)@", wasm[start:start + size]))
        at = start + size
    return sorted(found)


def main():
    if len(sys.argv) > 1:
        version = sys.argv[1]
    else:
        cargo = tomllib.loads((ROOT / "plugin/Cargo.toml").read_text(encoding="utf-8"))
        version = cargo["package"]["version"]
    package = ROOT / "dist" / f"discord-presence-{version}.noriplugin"
    if not package.exists():
        sys.exit(f"{package.relative_to(ROOT)} not found: run .\\build.ps1 first")
    sha256 = hashlib.sha256(package.read_bytes()).hexdigest()
    wasm = zipfile.ZipFile(package).read("plugin.wasm")
    plugin_id, wasm_version, api, points, net, category = manifest(wasm)
    if wasm_version != version:
        sys.exit(f"the package says {wasm_version}, not {version}")
    words = tomllib.loads((ROOT / "plugin/strings/en.toml").read_text(encoding="utf-8"))

    index_file = ROOT / "index.json"
    index = json.loads(index_file.read_text(encoding="utf-8")) if index_file.exists() else {}
    index["name"] = "arda-y"
    plugins = index.setdefault("plugins", [])
    entry = next((p for p in plugins if p["id"] == plugin_id), None)
    if entry is None:
        entry = {"id": plugin_id, "versions": []}
        plugins.append(entry)
    # The newest version describes the plugin; every version stays listed.
    entry.update({
        "name": words.get("name", plugin_id),
        "about": words.get("about"),
        "source": REPO,
        "readme": f"{RAW}/plugin/README.md",
        "points": points,
        "imports": imports(wasm),
        "net": net,
        "category": category,
    })
    versions = [v for v in entry.get("versions", []) if v["version"] != version]
    versions.append({
        "version": version,
        "api": api,
        "released": datetime.date.today().isoformat(),
        "url": f"{REPO}/releases/download/v{version}/{package.name}",
        "sha256": sha256,
    })
    versions.sort(key=lambda v: [int(n) for n in re.findall(r"\d+", v["version"])], reverse=True)
    entry["versions"] = versions
    plugins.sort(key=lambda p: p["id"])
    # Field order as nori-plugins writes it: name first, then plugins.
    index = {"name": index["name"], "plugins": plugins}
    index_file.write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"{index_file.relative_to(ROOT)}: {plugin_id} {version} (api {api}), sha256 {sha256}")


if __name__ == "__main__":
    main()
