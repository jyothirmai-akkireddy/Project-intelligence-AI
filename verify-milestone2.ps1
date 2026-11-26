param(
  [switch]$SkipBuild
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
  foreach ($task in @('typecheck','lint')) {
    npm.cmd run $task
    if ($LASTEXITCODE -ne 0) { throw "Frontend $task failed" }
  }
  if (-not $SkipBuild) {
    npm.cmd run build
    if ($LASTEXITCODE -ne 0) { throw 'Frontend build failed' }
  }
} finally { Pop-Location }

Write-Host 'Milestone 2 verification passed, including PDF, DOCX, CSV, and TXT grounded-agent validation.'
