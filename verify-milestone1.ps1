param(
  [switch]$Live,
  [string]$LiveApiUrl = 'http://127.0.0.1:8000/api/v1'
)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot

Push-Location (Join-Path $root 'backend')
try {
  & .\.venv\Scripts\python.exe -m pytest tests -v
  if ($LASTEXITCODE -ne 0) { throw 'Backend tests failed' }
  & .\.venv\Scripts\python.exe -m compileall -q app tests
  if ($LASTEXITCODE -ne 0) { throw 'Python compilation failed' }
} finally { Pop-Location }

Push-Location (Join-Path $root 'frontend')
try {
  foreach ($task in @('typecheck','lint','build')) {
    npm.cmd run $task
    if ($LASTEXITCODE -ne 0) { throw "Frontend $task failed" }
  }
} finally { Pop-Location }

if ($Live) {
  $liveApi = $LiveApiUrl.TrimEnd('/')
  $env:PHASE2_API_URL = $liveApi
  $env:PHASE3_API_URL = $liveApi
  $env:PHASE5_API_URL = $liveApi
  $env:PHASE6_API_URL = $liveApi
  Write-Host "Running live checks against $liveApi"
  foreach ($script in @('verify-phase2.ps1','verify-phase3.ps1','verify-phase5.ps1','verify-phase6.ps1')) {
    & (Join-Path $root $script)
  }
}
Write-Host "Milestone 1 verification passed$(if ($Live) { ' including live checks' } else { '' })."
