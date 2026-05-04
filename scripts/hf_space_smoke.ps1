$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$port = 7860
$report = Join-Path $root "reports\hf_space_local_smoke.md"

$existing = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue
if ($existing) {
    $started = $false
} else {
    $proc = Start-Process -FilePath (Join-Path $root ".venv\Scripts\streamlit.exe") -ArgumentList @("run", "app.py", "--server.headless=true", "--browser.gatherUsageStats=false", "--server.address=0.0.0.0", "--server.port=$port") -WorkingDirectory $root -WindowStyle Hidden -PassThru
    $started = $true
}

$sw = [Diagnostics.Stopwatch]::StartNew()
$status = "FAILED"
while ($sw.Elapsed.TotalSeconds -lt 60) {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:$port" -UseBasicParsing -TimeoutSec 5
        if ($response.StatusCode -eq 200) {
            $status = "PASSED"
            break
        }
    } catch {
        Start-Sleep -Seconds 1
    }
}
$sw.Stop()

$seconds = [math]::Round($sw.Elapsed.TotalSeconds, 2)
@"
# HF Space Local Smoke

- Command shape: `streamlit run app.py --server.address 0.0.0.0 --server.port 7860`
- Local endpoint: `http://localhost:7860`
- Status: $status
- Serve time seconds: $seconds
- Started by script: $started

This is local HF Space-compatible evidence. It is not a hosted Hugging Face Space deployment certificate.
"@ | Set-Content -Path $report -Encoding UTF8

Write-Output "status=$status seconds=$seconds report=$report"
if ($started -and $proc) {
    Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
}
if ($status -ne "PASSED") {
    exit 1
}
