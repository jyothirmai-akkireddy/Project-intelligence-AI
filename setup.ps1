$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (-not (Test-Path .git)) { git init; if ($LASTEXITCODE -ne 0) { throw 'Git init failed' } }
Push-Location backend
try {
  if (-not (Test-Path .venv\Scripts\python.exe)) { py -3.11 -m venv .venv; if ($LASTEXITCODE -ne 0) { throw 'Python 3.11 setup failed' } }
  & .\.venv\Scripts\python.exe -m pip install -r requirements.txt
  if ($LASTEXITCODE -ne 0) { throw 'Backend dependency installation failed' }
  if (-not (Test-Path .env)) { Copy-Item .env.example .env }
  & .\.venv\Scripts\python.exe -m pytest tests -v
  if ($LASTEXITCODE -ne 0) { throw 'Backend tests failed' }
} finally { Pop-Location }
Push-Location frontend
try {
  if (-not (Test-Path .env.local)) { Copy-Item .env.example .env.local }
  npm.cmd install
  if ($LASTEXITCODE -ne 0) { throw 'Frontend installation failed' }
  foreach ($task in @('typecheck','lint','build')) { npm.cmd run $task; if ($LASTEXITCODE -ne 0) { throw "Frontend $task failed" } }
} finally { Pop-Location }
Write-Host 'Setup and automated checks completed. Start both servers using the README.'
