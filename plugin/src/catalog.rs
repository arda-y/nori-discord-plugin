//! Public album-cover lookup by artist and album, so Discord can fetch the art from a public catalog
//! without the plugin ever contacting your own server. Only the artist and album name are sent.
//!
//! Which catalogs to try, and in what order, is up to the user (the `cover_services` flags row): iTunes,
//! then Deezer, then MusicBrainz / Cover Art Archive. A hit is cached per album, so an album that
//! resolves is looked up only once.

use nori_plugin_sdk::types::{Header, Song};
use nori_plugin_sdk::{http, log, store};
use serde_json::Value;

/// which catalog a bit in the `cover_services` flags value stands for: its place in the row's options.
pub const ITUNES: u64 = 1 << 0;
pub const DEEZER: u64 = 1 << 1;
pub const MUSICBRAINZ: u64 = 1 << 2;
/// every catalog on: the row's default.
pub const ALL: u64 = ITUNES | DEEZER | MUSICBRAINZ;

/// per-request timeout.
const TIMEOUT_MS: u32 = 4000;
/// MusicBrainz refuses requests without a descriptive User-Agent naming the application.
const USER_AGENT: &str = "nori-discord-rpc ( https://github.com/arda-y/nori-discord-plugin )";
/// store-key prefix for a cached cover; the trailing digit lets a later format drop old entries.
const CACHE: &str = "pubcover1|";

/// a public cover URL for `song`'s album, from the catalogs `services` turns on (tried in a fixed order),
/// or None when none has it. A hit is cached per album.
pub fn cover(song: &Song, services: u64) -> Option<String> {
    let artist = song.artists.first().map(|a| a.name.as_str()).filter(|n| !n.is_empty()).unwrap_or(&song.artist).trim();
    let album = song.album.trim();
    if services == 0 || artist.is_empty() || album.is_empty() {
        return None;
    }
    let key = format!("{CACHE}{}", song.album_id.clone().unwrap_or_else(|| format!("{artist}|{album}")));
    if let Some(url) = store::get(&key).and_then(|v| String::from_utf8(v).ok()) {
        return Some(url);
    }

    let mut found = None;
    if services & ITUNES != 0 {
        found = itunes(artist, album);
    }
    if found.is_none() && services & DEEZER != 0 {
        found = deezer(artist, album);
    }
    if found.is_none() && services & MUSICBRAINZ != 0 {
        found = musicbrainz(artist, album);
    }

    match &found {
        // a full store just means looking the album up again next time.
        Some(url) => {
            let _ = store::set(&key, url.as_bytes());
            log::write(log::Level::Info, &format!("public cover: {artist} – {album} -> {url}"));
        }
        None => log::write(log::Level::Info, &format!("public cover: none for {artist} – {album}")),
    }
    found
}

/// GET `url`, the body only on HTTP 200.
fn get(url: &str, headers: Vec<Header>) -> Option<Vec<u8>> {
    let request = http::Request { method: http::Method::Get, url: url.to_string(), headers, body: None, timeout_ms: Some(TIMEOUT_MS) };
    match http::fetch(&request) {
        Ok(r) if r.status == 200 => Some(r.body),
        Ok(r) => {
            log::write(log::Level::Warn, &format!("public cover: {url} answered {}", r.status));
            None
        }
        Err(e) => {
            log::write(log::Level::Warn, &format!("public cover: {url} failed: {}", e.detail));
            None
        }
    }
}

/// iTunes Search API — no key; the 100 px artwork URL is upsized to 512.
fn itunes(artist: &str, album: &str) -> Option<String> {
    let url = format!("https://itunes.apple.com/search?media=music&entity=album&limit=1&term={}", encode(&format!("{artist} {album}")));
    let json: Value = serde_json::from_slice(&get(&url, Vec::new())?).ok()?;
    let art = json["results"][0]["artworkUrl100"].as_str()?;
    Some(art.replace("100x100bb", "512x512bb"))
}

/// Deezer public API — no key; `cover_xl` is 1000 px, `cover_big` 500 px.
fn deezer(artist: &str, album: &str) -> Option<String> {
    let url = format!("https://api.deezer.com/search/album?limit=1&q={}", encode(&format!("{artist} {album}")));
    let json: Value = serde_json::from_slice(&get(&url, Vec::new())?).ok()?;
    let album = &json["data"][0];
    let url = album["cover_xl"].as_str().or_else(|| album["cover_big"].as_str())?;
    url.starts_with("http").then(|| url.to_string())
}

/// MusicBrainz release search → Cover Art Archive. The CAA lookup 404s when a release has no art, so
/// this returns a URL only when the image really exists (the front cover's 500 px thumbnail, a direct
/// archive.org URL).
fn musicbrainz(artist: &str, album: &str) -> Option<String> {
    let query = format!("artist:\"{}\" AND release:\"{}\"", artist.replace('"', ""), album.replace('"', ""));
    let url = format!("https://musicbrainz.org/ws/2/release/?fmt=json&limit=1&query={}", encode(&query));
    let ua = vec![Header { name: "User-Agent".into(), value: USER_AGENT.into() }];
    let json: Value = serde_json::from_slice(&get(&url, ua)?).ok()?;
    let mbid = json["releases"][0]["id"].as_str()?;
    let caa: Value = serde_json::from_slice(&get(&format!("https://coverartarchive.org/release/{mbid}"), Vec::new())?).ok()?;
    let images = caa["images"].as_array()?;
    let front = images.iter().find(|i| i["front"] == Value::Bool(true)).or_else(|| images.first())?;
    let url = front["thumbnails"]["500"].as_str().or_else(|| front["image"].as_str())?;
    url.starts_with("http").then(|| url.to_string())
}

/// percent-encodes `s` as a URL query value.
fn encode(s: &str) -> String {
    let mut out = String::with_capacity(s.len() * 3);
    for b in s.bytes() {
        match b {
            b'A'..=b'Z' | b'a'..=b'z' | b'0'..=b'9' | b'-' | b'_' | b'.' | b'~' => out.push(b as char),
            _ => out.push_str(&format!("%{b:02X}")),
        }
    }
    out
}
