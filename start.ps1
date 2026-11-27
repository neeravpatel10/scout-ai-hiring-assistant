# Scout v2: the API (FastAPI) and the web app (Next.js) together. Ctrl+C stops both.
#   .\start.ps1                                  the models from .env (SCOUT_MODEL, SCOUT_LIVE_MODEL ...)
#   $env:SCOUT_MODEL = 'fake'; .\start.ps1       no model at all (a demo with the measured sample numbers)
# Port: $env:SCOUT_API_PORT (default 8077) for the API; the web app is always on 3000.
# Python: $env:SCOUT_PYTHON, else the nearest .venv above this folder, else `python`.
# First time: cd web; npm install
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$apiPort = if ($env:SCOUT_API_PORT) { [int]$env:SCOUT_API_PORT } else { 8077 }
$env:SCOUT_API_PORT = "$apiPort"            # next.config.ts forwards /api/* to this port (same origin: the login cookie works)
$env:NEXT_PUBLIC_API_URL = "/api"

$py = $env:SCOUT_PYTHON
$dir = $root
while (-not $py -and $dir) {
    if (Test-Path "$dir\.venv\Scripts\python.exe") { $py = "$dir\.venv\Scripts\python.exe" }
    $dir = Split-Path $dir -Parent
}
if (-not $py) { $py = 'python' }

if (-not (Test-Path "$root\web\node_modules")) { throw "web\node_modules is missing: run  cd web; npm install  first." }
foreach ($port in $apiPort, 3000) {
    if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) {
        throw "Port $port is already in use: stop whatever runs there first (Scout needs $apiPort and 3000; set SCOUT_API_PORT for another API port)."
    }
}

$api = Start-Process -FilePath $py -ArgumentList '-m', 'uvicorn', 'api.main:app', '--host', '127.0.0.1', '--port', "$apiPort" `
    -WorkingDirectory $root -NoNewWindow -PassThru
$web = Start-Process -FilePath 'npm.cmd' -ArgumentList 'run', 'dev' -WorkingDirectory "$root\web" -NoNewWindow -PassThru

Write-Host ""
Write-Host "Scout API  http://127.0.0.1:$apiPort/docs" -ForegroundColor Cyan
Write-Host "Scout web  http://localhost:3000" -ForegroundColor Cyan
Write-Host "Demo logins: ananya / demo-recruiter (recruiter), farhan / demo-manager (hiring manager)" -ForegroundColor Cyan
Write-Host "Ctrl+C stops both." -ForegroundColor Cyan
try {
    while (-not $api.HasExited -and -not $web.HasExited) { Start-Sleep -Seconds 1 }
    if ($api.HasExited) { Write-Host "The API stopped (exit code $($api.ExitCode))." -ForegroundColor Yellow }
    if ($web.HasExited) { Write-Host "The web app stopped (exit code $($web.ExitCode))." -ForegroundColor Yellow }
}
finally {
    # only the two processes started above, with their own children (npm -> node, uvicorn's worker)
    foreach ($p in $api, $web) {
        if (-not $p.HasExited) { & taskkill.exe /PID $p.Id /T /F | Out-Null }
    }
    Write-Host "Stopped the API and the web app."
}
