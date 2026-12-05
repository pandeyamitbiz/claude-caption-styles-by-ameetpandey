# Links skills/ameetcaps into Claude Code's skills folder as "ameetcaps" (re-run safe, Windows).
$src = Join-Path $PSScriptRoot "skills\ameetcaps"
$dst = Join-Path $env:USERPROFILE ".claude\skills\ameetcaps"
if (Test-Path $dst) { Write-Host "already installed: $dst"; exit 0 }
New-Item -ItemType Junction -Path $dst -Target $src | Out-Null
Write-Host "installed: $dst -> $src"
