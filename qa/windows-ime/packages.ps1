$ErrorActionPreference = 'Stop'
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted' -or $env:RUNNER_OS -ne 'Windows') { throw 'Disposable hosted Windows runner required.' }
$root = New-Item -ItemType Directory (Join-Path $env:RUNNER_TEMP 'ime-comparison')
Set-Location $root.FullName
$name = 'OpenPickle-1.1.0-windows-x86_64.zip'
curl.exe --fail --silent --show-error --location -H "Authorization: Bearer $env:ARTIFACT_READ_TOKEN" -o artifact.zip 'https://api.github.com/repos/junhoyeo/openpickle/actions/artifacts/15830356881/zip'
if ($LASTEXITCODE) { throw 'Tag artifact unavailable or expired; do not substitute a moving build.' }
function Assert-Digest($file, $expected) {
    if ((Get-FileHash $file -Algorithm SHA256).Hash -ne $expected) { throw "SHA-256 mismatch for $file" }
    Write-Host "$file verified: $expected"
}
Assert-Digest 'artifact.zip' '9febd3971c81c7b24ca12bb11a77e371c3dd272e127ff3d98b648905cc282027'
Expand-Archive artifact.zip artifact
$zip = Join-Path artifact $name
Write-Host "Release ZIP SHA256: $((Get-FileHash $zip -Algorithm SHA256).Hash)"
Expand-Archive $zip candidate
# Use the actual Windows known folder, not just an overridden APPDATA variable.
$store = Join-Path ([Environment]::GetFolderPath('ApplicationData')) 'openpickle'
if (Test-Path $store) { throw 'Not a clean runner; will not open a preexisting data store.' }
$exe = (Get-Item 'candidate/OpenPickle.exe').FullName
New-NetFirewallRule -DisplayName 'Offline release IME QA' -Program $exe -Direction Outbound -Action Block -Profile Any | Out-Null
if (Get-NetFirewallProfile -PolicyStore ActiveStore | Where-Object { $_.Enabled -ne $true }) { throw 'Windows Firewall is not enabled on every profile.' }
