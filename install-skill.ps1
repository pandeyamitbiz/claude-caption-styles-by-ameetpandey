# Links this folder into Claude Code's skills as "ameetcaps" (re-run safe).
$dst = Join-Path $env:USERPROFILE ".claude\skills\ameetcaps"
if (Test-Path $dst) { Write-Host "already installed: $dst"; exit 0 }
New-Item -ItemType Junction -Path $dst -Target $PSScriptRoot | Out-Null
Write-Host "installed: $dst -> $PSScriptRoot"
