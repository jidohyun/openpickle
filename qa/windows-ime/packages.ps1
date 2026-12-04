$ErrorActionPreference = 'Stop'
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted' -or $env:RUNNER_OS -ne 'Windows') { throw 'Disposable hosted Windows runner required.' }
$root = New-Item -ItemType Directory (Join-Path $env:RUNNER_TEMP 'ime-comparison')
Set-Location $root.FullName
$name = 'OpenPickle-1.0.0-windows-x86_64.zip'
curl.exe --fail --silent --show-error --location -o release.zip "https://github.com/junhoyeo/openpickle/releases/download/v1.0.0/$name"
if ($LASTEXITCODE) { throw 'Release download failed.' }
curl.exe --fail --silent --show-error --location -H "Authorization: Bearer $env:ARTIFACT_READ_TOKEN" -o artifact.zip 'https://api.github.com/repos/junhoyeo/openpickle/actions/artifacts/15824335648/zip'
if ($LASTEXITCODE) { throw 'PR artifact unavailable or expired; do not substitute a moving build.' }
function Assert-Digest($file, $expected) {
    if ((Get-FileHash $file -Algorithm SHA256).Hash -ne $expected) { throw "SHA-256 mismatch for $file" }
    Write-Host "$file verified: $expected"
}
Assert-Digest 'release.zip' '31354117433f9007b1f9fc129f315f770b1929008aac6976fa72f197d578e138'
Assert-Digest 'artifact.zip' '857a681812f18757653001408d356c77837af9844754790eee8e05d222ea8ff1'
Expand-Archive release.zip release
Expand-Archive artifact.zip artifact
Expand-Archive (Join-Path artifact $name) candidate
# Use the actual Windows known folder, not just an overridden APPDATA variable.
$store = Join-Path ([Environment]::GetFolderPath('ApplicationData')) 'openpickle'
if (Test-Path $store) { throw 'Not a clean runner; will not open a preexisting data store.' }
foreach ($label in @('release', 'candidate')) {
    $exe = (Get-Item "$label/OpenPickle.exe").FullName
    New-NetFirewallRule -DisplayName "Offline IME QA $label" -Program $exe -Direction Outbound -Action Block -Profile Any | Out-Null
}
if (Get-NetFirewallProfile -PolicyStore ActiveStore | Where-Object { $_.Enabled -ne $true }) { throw 'Windows Firewall is not enabled on every profile.' }
