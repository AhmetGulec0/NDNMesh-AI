@echo off
setlocal
cd /d "%~dp0"
if not exist "results\phase3" mkdir "results\phase3"
if not exist "results\gazebo" mkdir "results\gazebo"
if not exist "phase3\build\ndn_live" (
    echo Derlenmis phase3/build/ndn_live bulunamadi. README.md derleme adimlarini izleyin.
    exit /b 1
)
start "NDNMesh AI - Dashboard" /min powershell.exe -NoProfile -Command "$url = 'http://127.0.0.1:8765'; for ($i = 0; $i -lt 30; $i++) { try { $state = Invoke-RestMethod ($url + '/api/state') -TimeoutSec 1; if ($state.nodes.E) { Start-Process $url; exit } } catch {}; Start-Sleep -Milliseconds 500 }"
wsl.exe -d Ubuntu-24.04 --cd "%CD%" -- python3 gazebo/bridge.py
if errorlevel 1 pause
