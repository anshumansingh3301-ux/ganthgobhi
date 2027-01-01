$ErrorActionPreference='Stop'
$info=Get-Content -LiteralPath "$PSScriptRoot\.local\backend\running.json" -Raw | ConvertFrom-Json
$url="http://127.0.0.1:$([int]$info.port)"
Write-Host "GanthGobhi $url/docs"
Invoke-RestMethod "$url/api/v1/health/ready" -TimeoutSec 10

