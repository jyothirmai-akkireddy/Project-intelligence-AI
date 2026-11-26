$ErrorActionPreference = 'Stop'
$api = if ($env:PHASE5_API_URL) { $env:PHASE5_API_URL.TrimEnd('/') } else { 'http://127.0.0.1:8000/api/v1' }
$marker = "Phase 5 verification $(Get-Date -Format 'yyyyMMdd-HHmmss')"
$sample = Join-Path $PSScriptRoot 'sample_documents\phase3-verification.txt'

$database = Invoke-RestMethod -Method Get -Uri "$api/database/health" -TimeoutSec 15
if ($database.data.status -ne 'healthy' -or $database.data.storage -ne 'private') { throw 'Database/private storage is unavailable' }
$project = Invoke-RestMethod -Method Post -Uri "$api/projects" -ContentType 'application/json' -Body (@{ name = $marker; description = 'Created by verify-phase5.ps1; safe to remove manually.' } | ConvertTo-Json)
$projectId = $project.data.id
$upload = & curl.exe --silent --show-error --fail-with-body -X POST "$api/projects/$projectId/documents" -F "file=@$sample;type=text/plain"
if ($LASTEXITCODE -ne 0) { throw 'Document upload failed' }
$document = $upload | ConvertFrom-Json
if ($document.data.status -ne 'indexed') { throw "Expected indexed status, received $($document.data.status)" }

$settings = @{}
Get-Content (Join-Path $PSScriptRoot 'backend\.env') | ForEach-Object {
  if ($_ -match '^\s*([^#=]+)=(.*)$') { $settings[$matches[1].Trim()] = $matches[2].Trim() }
}
$supabaseUrl = $settings['SUPABASE_URL'].TrimEnd('/')
$serviceKey = if ($settings['SUPABASE_SERVICE_ROLE_KEY']) { $settings['SUPABASE_SERVICE_ROLE_KEY'] } else { $settings['SUPABASE_SECRET_KEY'] }
if (-not $supabaseUrl -or -not $serviceKey) { throw 'Supabase settings are missing from backend/.env' }
$headers = @{ apikey = $serviceKey }
if (-not $serviceKey.StartsWith('sb_secret_')) { $headers.Authorization = "Bearer $serviceKey" }
$documentId = $document.data.id
$chunks = Invoke-RestMethod -Method Get -Uri "$supabaseUrl/rest/v1/document_chunks?select=chunk_index,embedding&document_id=eq.$documentId&order=chunk_index.asc" -Headers $headers -TimeoutSec 30
if (-not $chunks -or $chunks.Count -lt 1) { throw 'No chunks were persisted' }
foreach ($chunk in $chunks) {
  if (-not $chunk.embedding) { throw "Chunk $($chunk.chunk_index) has no embedding" }
  $dimensions = $chunk.embedding.Trim('[', ']').Split(',').Count
  if ($dimensions -ne 384) { throw "Chunk $($chunk.chunk_index) has $dimensions dimensions instead of 384" }
}
Write-Host "Phase 5 live verification passed for project $projectId, document $documentId, and $($chunks.Count) indexed chunk(s)."
Write-Host 'The labelled verification project is retained because no delete endpoint exists.'
