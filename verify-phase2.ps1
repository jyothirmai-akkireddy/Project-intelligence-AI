$ErrorActionPreference = 'Stop'
$api = if ($env:PHASE2_API_URL) { $env:PHASE2_API_URL.TrimEnd('/') } else { 'http://127.0.0.1:8000/api/v1' }
$marker = "Phase 2 verification $(Get-Date -Format 'yyyyMMdd-HHmmss')"
Write-Host "Checking backend at $api"
$health = Invoke-RestMethod -Method Get -Uri "$api/health" -TimeoutSec 10
if ($health.status -ne 'healthy') { throw 'Backend health check failed' }
$database = Invoke-RestMethod -Method Get -Uri "$api/database/health" -TimeoutSec 15
if ($database.data.status -ne 'healthy' -or $database.data.storage -ne 'private') { throw 'Database or private storage verification failed' }
$created = Invoke-RestMethod -Method Post -Uri "$api/projects" -ContentType 'application/json' -Body (@{ name = $marker; description = 'Created by verify-phase2.ps1; safe to remove manually.' } | ConvertTo-Json)
$id = $created.data.id
Write-Host "Created verification project: $id ($marker)"
$retrieved = Invoke-RestMethod -Method Get -Uri "$api/projects/$id" -TimeoutSec 10
if ($retrieved.data.id -ne $id) { throw 'Project retrieval verification failed' }
$updated = Invoke-RestMethod -Method Put -Uri "$api/projects/$id" -ContentType 'application/json' -Body (@{ description = 'Phase 2 create, retrieve and update verification passed.' } | ConvertTo-Json)
if ($updated.data.description -notlike '*verification passed*') { throw 'Project update verification failed' }
Write-Host 'Phase 2 verification passed.'
Write-Host "No delete endpoint exists in Phase 2. Test record $id was retained and clearly labelled."
