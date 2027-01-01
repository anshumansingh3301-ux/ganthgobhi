$ErrorActionPreference="Stop"
$dir=Join-Path $PSScriptRoot '.local\backend'
$file=Join-Path $dir frontend.json
if(Test-Path $file){
    $info=Get-Content $file -Raw|ConvertFrom-Json
    if($info.id -notmatch '^[a-f0-9-]{36}$'){throw 'Invalid frontend instance'}
    New-Item -ItemType File -Path (Join-Path $dir "$($info.id).stop") -Force | Out-Null
    for($i=0;$i -lt 80;$i++){
        if(!(Test-Path $file)){break}
        Start-Sleep -Milliseconds 250
    }
    if(Test-Path $file){throw 'Stop pending. No processes were killed.'}
    Write-Host 'GanthGobhi frontend stopped'
}
& "$PSScriptRoot\stop_backend.ps1"

