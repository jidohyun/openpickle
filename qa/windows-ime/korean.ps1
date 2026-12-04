$ErrorActionPreference = 'Stop'
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted' -or $env:RUNNER_OS -ne 'Windows') { throw 'Disposable hosted Windows runner required.' }
# Same TIP and language-list approach as cuzic/herdr-app run 45537876582, Korean job.
$clsid = '{A028AE76-01B1-46C2-99C4-ACD9858AE02F}'
$profile = '{B5FE1F02-D5F2-4445-9C03-C568F23C99A1}'
$tip = "0412:$clsid$profile"
$key = "HKLM:\SOFTWARE\Microsoft\CTF\TIP\$clsid"
$list = New-WinUserLanguageList ko-KR
$list[0].InputMethodTips.Clear()
$list[0].InputMethodTips.Add($tip)
Set-WinUserLanguageList -LanguageList $list -Force
function Wait-Tip {
    foreach ($attempt in 1..24) {
        if (Test-Path $key) { return $true }
        Start-Sleep -Seconds 5
    }
    return $false
}
if (-not (Wait-Tip)) {
    Get-WindowsCapability -Online -Name 'Language.Basic~~~ko-KR~*' | Add-WindowsCapability -Online | Out-Host
    Set-WinUserLanguageList -LanguageList $list -Force
    if (-not (Wait-Tip)) { throw 'Microsoft Korean TIP not registered.' }
}
Set-WinDefaultInputMethodOverride -InputTip $tip
$actual = @((Get-WinUserLanguageList).InputMethodTips)
if ($actual.Count -ne 1 -or $actual[0] -ne $tip) { throw "Unexpected active language list: $actual" }
Get-Process ctfmon -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Process ctfmon.exe
Write-Host "MS Korean TIP $tip; image $env:ImageOS $env:ImageVersion; OS $([System.Environment]::OSVersion.VersionString)"
