param([switch]$NoBrowser,[switch]$Showcase,[int]$Port=5173,[int]$ApiPort=8000)
$ErrorActionPreference='Stop'
$frontend=Join-Path $PSScriptRoot frontend
$dir=Join-Path $PSScriptRoot '.local\backend'
$marker=Join-Path $dir frontend.json
$server=Join-Path $dir running.json
if(!(Test-Path "$PSScriptRoot\.venv\Scripts\python.exe")){throw 'Missing .venv. See README.md.'}
if(Test-Path "$PSScriptRoot\LITE"){ $Showcase=$true }
if($Showcase){$env:RECMIND_SHOWCASE='true';$env:RECMIND_LITE='1'}
else{$env:RECMIND_SHOWCASE='false';$env:RECMIND_LITE='0'}
foreach($exe in @('node.exe','npm.cmd','ffmpeg.exe','ffprobe.exe')){
 if(!(Get-Command $exe -ErrorAction SilentlyContinue)){throw "Missing $exe. See INSTALL.md."}
}
$python=Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
& $python -c "import sys,fastapi,lightgbm,sklearn,sqlalchemy; assert sys.version_info[:2]==(3,11)"
if($LASTEXITCODE){throw 'Python 3.11 or project dependencies missing. See INSTALL.md'}
if(!$Showcase){
 & $python -c "import importlib.util as u; assert all(u.find_spec(k) for k in ('torch','sentence_transformers'))"
 if($LASTEXITCODE){throw 'Full model stack missing. See INSTALL.md'}
}
& $python -m pip check
if($LASTEXITCODE){throw 'Check Python dependencies'}
$node=(Get-Command node.exe -ErrorAction Stop).Source
$npm=(Get-Command npm.cmd -ErrorAction Stop).Source
& "$PSScriptRoot\.venv\Scripts\python.exe" -c "import openpyxl, reportlab, cryptography, defusedxml, tzdata"
if($LASTEXITCODE){throw 'Install RC dependencies from requirements.txt in .venv'}
Write-Host 'Creator Studio available at /creator'
if(Test-Path $marker){
    $running=Get-Content $marker -Raw|ConvertFrom-Json
    if(Get-Process -Id $running.pid -ErrorAction SilentlyContinue){
        $mode=Invoke-RestMethod "http://127.0.0.1:$($running.port)/api/v1/mode"
        if([bool]$mode.showcase -ne [bool]$Showcase){throw 'Different mode running. Use STOP_GANTHGOBHI.bat first.'}
        & "$PSScriptRoot\check_recmind.ps1"
        if(!$NoBrowser){Start-Process "http://127.0.0.1:$([int]$running.port)"}
        return
    }
}
Push-Location $frontend
try {
    if(!(Test-Path node_modules\.bin\vite.cmd)){
        & $npm ci --no-audit --no-fund
        if($LASTEXITCODE){throw 'npm ci failed'}
    }
    & $npm ls --depth=0 --silent | Out-Null
    if($LASTEXITCODE){throw 'Incomplete frontend packages. Run npm ci inside frontend.'}
    if(!(Test-Path dist/index.html) -or (@((Get-ChildItem src,public -Recurse -File);(Get-Item vite.config.ts,index.html,package-lock.json)) | Where-Object {$_.LastWriteTime -gt (Get-Item dist/index.html).LastWriteTime})){
        & $npm run build
        if($LASTEXITCODE){throw 'Frontend build failed'}
    }
}finally{Pop-Location}
function Find-RecMindPort([int]$preferred){
    $listener=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,$preferred)
    try{$listener.Start()}catch{
        $listener=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,0)
        $listener.Start()
    }
    $result=$listener.LocalEndpoint.Port
    $listener.Stop()
    return $result
}
$Port=Find-RecMindPort $Port
if($Port -eq $ApiPort){$ApiPort=Find-RecMindPort 0}
$old=$env:RECMIND_ORIGINS
try{
    if($Port -ne 5173){$env:RECMIND_ORIGINS='["http://127.0.0.1:'+$Port+'","http://127.0.0.1:5173","http://localhost:5173"]'}
    & "$PSScriptRoot\start_backend.ps1" -NoBrowser -Port $ApiPort
}finally{$env:RECMIND_ORIGINS=$old}
$api=[int](Get-Content $server -Raw|ConvertFrom-Json).port
$contract=Invoke-RestMethod "http://127.0.0.1:$api/openapi.json" -TimeoutSec 20
if(!$contract.paths.'/api/v1/media/{mid}/metrics'){throw 'Old API running. Use stop_backend.ps1 and restart.'}
$mode=Invoke-RestMethod "http://127.0.0.1:$api/api/v1/mode"
if([bool]$mode.showcase -ne [bool]$Showcase){throw 'Different mode running. Stop GanthGobhi first.'}
$proc=Start-Process -FilePath $node -WorkingDirectory $frontend -ArgumentList @("server.mjs","preview",$Port,$api) -WindowStyle Hidden -PassThru -RedirectStandardError "$dir/frontend.err" -RedirectStandardOutput "$dir/frontend.out"
for($i=0;$i -lt 100;$i++){
    Start-Sleep -Milliseconds 300
    if($proc.HasExited){throw 'Frontend exited. Check .local/backend/frontend.err'}
    if(Test-Path $marker){
        $info=Get-Content $marker -Raw | ConvertFrom-Json
        if($info.pid -eq $proc.Id){
            $mode=Invoke-RestMethod "http://127.0.0.1:$($info.port)/api/v1/mode"
        if([bool]$mode.showcase -ne [bool]$Showcase){throw 'Different mode running. Use STOP_GANTHGOBHI.bat first.'}
        & "$PSScriptRoot\check_recmind.ps1"
            if(!$NoBrowser){Start-Process "http://127.0.0.1:$Port/"}
            return
        }
    }
}
throw 'Frontend readiness timeout'

