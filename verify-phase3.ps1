$ErrorActionPreference = 'Stop'
$api = if ($env:PHASE3_API_URL) { $env:PHASE3_API_URL.TrimEnd('/') } else { 'http://127.0.0.1:8000/api/v1' }
$marker = "Phase 3 verification $(Get-Date -Format 'yyyyMMdd-HHmmss')"
$sample = Join-Path $PSScriptRoot 'sample_documents\phase3-verification.txt'

$database = Invoke-RestMethod -Method Get -Uri "$api/database/health" -TimeoutSec 15
if ($database.data.status -ne 'healthy' -or $database.data.storage -ne 'private') { throw 'Database/private storage is unavailable' }
$project = Invoke-RestMethod -Method Post -Uri "$api/projects" -ContentType 'application/json' -Body (@{ name = $marker; description = 'Created by verify-phase3.ps1; safe to remove manually.' } | ConvertTo-Json)
$projectId = $project.data.id
Write-Host "Created labelled verification project: $projectId"

$upload = & curl.exe --silent --show-error --fail-with-body -X POST "$api/projects/$projectId/documents" -F "file=@$sample;type=text/plain"
$document = $upload | ConvertFrom-Json
if ($document.data.status -notin @('processing', 'indexed') -or $document.data.extracted_text_length -le 0) { throw 'Document ingestion verification failed' }
$documentId = $document.data.id
$retrieved = Invoke-RestMethod -Method Get -Uri "$api/projects/$projectId/documents/$documentId" -TimeoutSec 10
if ($retrieved.data.id -ne $documentId) { throw 'Document retrieval verification failed' }
Write-Host "Phase 3 live verification passed for document $documentId."
Write-Host 'No delete endpoint exists yet; the project and document are retained with verification labels.'
