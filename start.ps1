$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$taskPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $taskPython)) {
    python -m venv .venv
    & $taskPython -m pip install -r requirements-web.txt
}
Write-Host 'Qingwen: http://127.0.0.1:8765'
& $taskPython -m uvicorn server:app --host 127.0.0.1 --port 8765
