# Builds the nori plugin (wasm) into .\package, and its bundle into .\dist.
# -Index: then adds the bundle to index.json (tools\index.py), for a release.
param([switch]$Index)
# Not "Stop": Windows PowerShell treats cargo's progress lines on stderr as errors. $LASTEXITCODE decides.
$ErrorActionPreference = "Continue"
$root = $PSScriptRoot
$pkg = "$root\package"

Push-Location "$root\plugin"
try {
    cargo build --release --target wasm32-wasip2
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} finally { Pop-Location }
New-Item -ItemType Directory -Force "$pkg\strings" | Out-Null
Copy-Item "$root\plugin\target\wasm32-wasip2\release\discord_presence.wasm" "$pkg\plugin.wasm" -Force
Copy-Item "$root\plugin\strings\*.toml" "$pkg\strings\" -Force
Copy-Item "$root\plugin\README.md" "$pkg\README.md" -Force

# The bundle in .\dist. Not Compress-Archive: Windows PowerShell writes "strings\en.toml" with a
# backslash, and nori (like any zip reader) then finds no strings and shows raw keys.
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem
function New-Zip($zipPath, $files) {
    # $files: entry name (forward slashes) => file on disk.
    if (Test-Path $zipPath) { Remove-Item $zipPath -Force }
    $zip = [IO.Compression.ZipFile]::Open($zipPath, "Create")
    try {
        foreach ($name in $files.Keys) {
            [void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $files[$name], $name, "Optimal")
        }
    } finally { $zip.Dispose() }
}
$version = (Select-String -Path "$root\plugin\Cargo.toml" -Pattern '^version = "(.+)"').Matches[0].Groups[1].Value
$dist = "$root\dist"
New-Item -ItemType Directory -Force $dist | Out-Null
$entries = [ordered]@{ "plugin.wasm" = "$pkg\plugin.wasm"; "README.md" = "$pkg\README.md" }
foreach ($t in Get-ChildItem "$pkg\strings\*.toml") { $entries["strings/$($t.Name)"] = $t.FullName }
New-Zip "$dist\discord-presence-$version.noriplugin" $entries

Write-Host "Plugin package: $pkg"
Write-Host "Bundle:         $dist\discord-presence-$version.noriplugin"

if ($Index) {
    python "$root\tools\index.py" $version
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
