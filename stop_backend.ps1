$ErrorActionPreference="Stop"
$dir=Join-Path $PSScriptRoot ".local\backend"
$file=Join-Path $dir running.json
if(!(Test-Path -LiteralPath $file)){Write-Host "No managed server";return}
$info=Get-Content -LiteralPath $file -Raw | ConvertFrom-Json
if($info.instance -notmatch '^[a-f0-9]{32}$'){throw "Invalid instance"}
New-Item -ItemType File -Path (Join-Path $dir "$($info.instance).stop") -Force | Out-Null
for($i=0;$i -lt 120;$i++){
    if(!(Test-Path -LiteralPath $file)){Write-Host "GanthGobhi stopped";return}
    Start-Sleep -Milliseconds 250
}
throw "Shutdown pending. No processes were killed."

