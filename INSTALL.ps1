param([switch]$GPU)
$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
if(Test-Path .venv){throw 'Use a new extracted directory. Existing virtual environment left untouched.'}
foreach($tool in @('py.exe','node.exe','npm.cmd','ffmpeg.exe','ffprobe.exe')){
 if(!(Get-Command $tool -ErrorAction SilentlyContinue)){throw "Missing $tool. Read INSTALL.md"}
}
py.exe -3.11 -m venv .venv
if($LASTEXITCODE){throw 'Python 3.11 required'}
$p='.\.venv\Scripts\python.exe'
$req='requirements.txt'
if(Test-Path LITE){$req='requirements-lite.txt'}
else{
 $channel=if($GPU){'cu128'}else{'cpu'}
 & $p -m pip install --no-deps --index-url "https://download.pytorch.org/whl/$channel" torch==2.10.0
 if($LASTEXITCODE){throw 'PyTorch wheel unavailable'}
}
& $p -m pip install --only-binary=:all: -r $req
if($LASTEXITCODE){throw 'Dependency installation failed'}
& $p -m pip check
if($LASTEXITCODE){throw 'Dependency verification failed'}
if(!(Test-Path LITE)){
 & $p -m src.recommendation.model_files
 if($LASTEXITCODE){throw 'Model download failed. See INSTALL.md for retry.'}
}
Push-Location frontend
try{npm.cmd ci --no-fund --no-audit
 if($LASTEXITCODE){throw 'npm ci failed'}
 npm.cmd run build
 if($LASTEXITCODE){throw 'Build failed'}
}finally{Pop-Location}
Write-Host 'Ready. Open START_GANTHGOBHI.bat'
