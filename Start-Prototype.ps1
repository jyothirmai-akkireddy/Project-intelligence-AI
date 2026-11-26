$ErrorActionPreference = 'Stop'
$backend = Join-Path $PSScriptRoot 'backend'
$frontend = Join-Path $PSScriptRoot 'frontend'
$python = Join-Path $backend '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    $python = 'C:\Users\kdear\Downloads\Phase_1_Project (2)\Phase_1_Project\ai-project-risk-advisor\backend\.venv\Scripts\python.exe'
}
$apiUrl = 'http://127.0.0.1:8010/api/v1/health'
$dashboard = 'http://localhost:3010'
function Test-Endpoint([string]$url) {
    try { return (Invoke-WebRequest -UseBasicParsing -Uri $url -TimeoutSec 2).StatusCode -eq 200 }
    catch { return $false }
}
function Assert-FreePort([int]$port) {
    if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) {
        throw "Port $port is occupied and did not return a healthy response."
    }
}
$logDir = Join-Path $PSScriptRoot ".tmp\startup"
New-Item -ItemType Directory -Force $logDir | Out-Null
Write-Host "Checking API and dashboard. Startup logs: $logDir"
# Restart only this prototype's API when its source changed after startup.
$apiLog = Join-Path $logDir 'api.err.log'
if ((Test-Path $apiLog) -and (Test-Endpoint $apiUrl)) {
    $startup = Select-String -Path $apiLog -Pattern 'Started server process \[(\d+)\]' | Select-Object -Last 1
    if ($startup) {
        $serverId = [int]$startup.Matches[0].Groups[1].Value
        $process = Get-Process -Id $serverId -ErrorAction SilentlyContinue
        $listener = Get-NetTCPConnection -State Listen -LocalAddress 127.0.0.1 -LocalPort 8010 -ErrorAction SilentlyContinue
        $source = Get-ChildItem (Join-Path $backend 'app') -Filter '*.py' -Recurse -File | Sort-Object LastWriteTimeUtc -Descending | Select-Object -First 1
        if ($process -and $process.ProcessName -eq 'python' -and $listener.OwningProcess -contains $serverId -and $source.LastWriteTimeUtc -gt $process.StartTime.ToUniversalTime()) {
            # Windows can quote each individual argument when the venv starts its child.
            # Verify the application itself, alongside the recorded PID and loopback listener.
            $identity = Invoke-RestMethod -Uri 'http://127.0.0.1:8010/' -TimeoutSec 5
            if ($identity.message -cne 'Project Intelligence API is running' -or $identity.documentation -cne '/docs') {
                throw 'The listener on 8010 did not identify itself as the Risk Advisor API.'
            }
            Write-Host 'Restarting the prototype API to load updated project code.'
            Stop-Process -InputObject $process -ErrorAction Stop
            $process.WaitForExit(10000) | Out-Null
        }
    }
}
if (-not (Test-Endpoint $apiUrl)) {
    Assert-FreePort 8010
    $apiProcess = Start-Process -FilePath $python -WorkingDirectory $backend -ArgumentList '-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8010' -PassThru -RedirectStandardError (Join-Path $logDir 'api.err.log') -RedirectStandardOutput (Join-Path $logDir 'api.out.log') -WindowStyle Hidden
}
# Load the new frontend bundle if the previous prototype is still listening.
$webListener = Get-NetTCPConnection -State Listen -LocalAddress 127.0.0.1 -LocalPort 3010 -ErrorAction SilentlyContinue
if ($webListener) {
    $webServer = Get-Process -Id $webListener.OwningProcess -ErrorAction SilentlyContinue
    $build = Get-Item -LiteralPath (Join-Path $frontend '.next/BUILD_ID')
    if ($webServer -and $build.LastWriteTimeUtc -gt $webServer.StartTime.ToUniversalTime()) {
        $cmdLine = (Get-CimInstance Win32_Process -Filter "ProcessId=$($webServer.Id)").CommandLine
        $argsText = ([string]$cmdLine).Replace('"', '').Replace('\', '/')
        if ($webServer.ProcessName -ne 'node' -or $argsText -notmatch 'node_modules/next/dist/bin/next\s+start\s+--hostname\s+127\.0\.0\.1\s+--port\s+3010(?:\s|$)') {
            throw 'Another process is using dashboard port 3010.'
        }
        $page = Invoke-WebRequest -UseBasicParsing -Uri $dashboard -TimeoutSec 5
        if ($page.Content -notmatch 'Risk Advisor') { throw 'Cannot verify the dashboard on port 3010.' }
        Write-Host 'Loading the updated dashboard build.'
        Stop-Process -InputObject $webServer
        $webServer.WaitForExit(10000) | Out-Null
    }
}
if (-not (Test-Endpoint $dashboard)) {
    Assert-FreePort 3010
    $env:NEXT_PUBLIC_API_URL = 'http://127.0.0.1:8010/api/v1'
    $webProcess = Start-Process -FilePath (Get-Command node.exe).Source -WorkingDirectory $frontend -ArgumentList 'node_modules/next/dist/bin/next','start','--hostname','127.0.0.1','--port','3010' -PassThru -RedirectStandardError (Join-Path $logDir 'web.err.log') -RedirectStandardOutput (Join-Path $logDir 'web.out.log') -WindowStyle Hidden
}
foreach ($attempt in 1..60) {
    if ($apiProcess -and $apiProcess.HasExited) { throw ("API exited. " + (Get-Content (Join-Path $logDir "api.err.log") -Tail 5 | Out-String)) }
    if ($webProcess -and $webProcess.HasExited) { throw ("Dashboard exited. " + (Get-Content (Join-Path $logDir "web.err.log") -Tail 5 | Out-String)) }
    if ((Test-Endpoint $dashboard) -and (Test-Endpoint "$dashboard/api/v1/health")) {
        Start-Process $dashboard
        exit 0
    }
    Start-Sleep -Seconds 1
}
throw 'Startup timed out while waiting for the frontend and API.'



