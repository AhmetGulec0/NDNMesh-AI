$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$null = New-Item -ItemType Directory -Force -Path (Join-Path $root 'results/phase3')
$url = 'http://127.0.0.1:8765'
$running = $false
try { $r = Invoke-RestMethod "$url/api/state" -TimeoutSec 2; $running = ($null -ne $r.nodes) } catch {}
if (-not $running) {
    Start-Process -FilePath 'wsl.exe' -ArgumentList @('-d','Ubuntu-24.04','--','bash','-lc','"cd /mnt/c/ProjeX/NDNMesh-AI && python3 phase3/dashboard/server.py >> results/phase3/dashboard_server.log 2>&1"') -WindowStyle Hidden
    for ($attempt = 0; $attempt -lt 20; $attempt++) {
        Start-Sleep -Milliseconds 500
        try { $r = Invoke-RestMethod "$url/api/state" -TimeoutSec 1; if ($null -ne $r.nodes) {$running = $true; break} } catch {}
    }
}
if (-not $running) { throw 'Panel başlatılamadı. results/phase3/dashboard_server.log dosyasını kontrol edin.' }
Start-Process $url
