$ErrorActionPreference="Stop"
$info=Get-Content "$PSScriptRoot\.local\backend\frontend.json" -Raw|ConvertFrom-Json
$url="http://127.0.0.1:$([int]$info.port)"
$api="http://127.0.0.1:$([int]$info.api)"
$ui=Invoke-WebRequest -UseBasicParsing $url -TimeoutSec 12
$ready=Invoke-RestMethod "$url/api/v1/health/ready" -TimeoutSec 12
if($ui.StatusCode -ne 200 -or $ui.Content -notmatch 'GanthGobhi' -or $ready.status -ne 'ready'){throw 'App unavailable'}
Write-Host "Frontend $url"
Write-Host "Backend $api ($($ready.database) ready)"
Write-Host "Swagger $api/docs"

