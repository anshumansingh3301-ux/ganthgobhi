param([switch]$NoBrowser,[int]$Port=8000)
$ErrorActionPreference="Stop"
$py=Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$dir=Join-Path $PSScriptRoot ".local\backend"
$marker=Join-Path $dir running.json
if (!(Test-Path -LiteralPath $py)){throw "Project Python missing"}
New-Item -ItemType Directory -Path $dir -Force | Out-Null
if(Test-Path -LiteralPath $marker){
    $old=Get-Content -LiteralPath $marker -Raw | ConvertFrom-Json
    if(Get-Process -Id $old.pid -ErrorAction SilentlyContinue){
        & "$PSScriptRoot\check_backend.ps1"
        if(!$NoBrowser){Start-Process "http://127.0.0.1:$($old.port)/docs"}
        return
    }
}
& $py -m pip check
if($LASTEXITCODE -ne 0){throw "Dependency check failed"}
$proc=Start-Process -FilePath $py -WorkingDirectory $PSScriptRoot -ArgumentList @("-m","backend.run","--port",$Port) -WindowStyle Hidden -PassThru -RedirectStandardError (Join-Path $dir server.err) -RedirectStandardOutput (Join-Path $dir server.out)
for($i=0;$i -lt 180;$i++){
    Start-Sleep -Milliseconds 500
    if($proc.HasExited){throw "Server exited. Inspect .local/backend/server.err locally."}
    if(Test-Path -LiteralPath $marker){
        $info=Get-Content -LiteralPath $marker -Raw | ConvertFrom-Json
        if(!(Get-Process -Id $info.pid -ErrorAction SilentlyContinue)){continue}
        $url="http://127.0.0.1:$($info.port)"
        $ready=Invoke-RestMethod "$url/api/v1/health/ready" -TimeoutSec 10
        if($ready.status -ne 'ready'){throw "Database not ready"}
        Write-Host "Backend $url  Database $($ready.database)"
        Write-Host "Swagger $url/docs   ReDoc $url/redoc"
        if(!$NoBrowser){Start-Process "$url/docs"}
        return
    }
}
throw "Startup timeout. Check server.err"

