$ErrorActionPreference = 'Stop'
$api = if ($env:PHASE6_API_URL) { $env:PHASE6_API_URL.TrimEnd('/') } else { 'http://127.0.0.1:8000/api/v1' }
$marker = "Phase 6 verification $(Get-Date -Format 'yyyyMMdd-HHmmss')"
$sample = Join-Path $PSScriptRoot 'sample_documents\phase3-verification.txt'

$sourceProject = Invoke-RestMethod -Method Post -Uri "$api/projects" -ContentType 'application/json' -Body (@{ name = "$marker source"; description = 'Contains the retrieval source document.' } | ConvertTo-Json)
$sourceProjectId = $sourceProject.data.id
$upload = & curl.exe --silent --show-error --fail-with-body -X POST "$api/projects/$sourceProjectId/documents" -F "file=@$sample;type=text/plain"
if ($LASTEXITCODE -ne 0) { throw 'Document upload failed' }
$document = $upload | ConvertFrom-Json
if ($document.data.status -ne 'indexed') { throw "Expected indexed status, received $($document.data.status)" }

$queryBody = @{ query = 'What risk could delay document processing?'; top_k = 5; min_similarity = 0 } | ConvertTo-Json
$results = Invoke-RestMethod -Method Post -Uri "$api/projects/$sourceProjectId/retrieval/search" -ContentType 'application/json' -Body $queryBody -TimeoutSec 60
if (-not $results.data -or $results.data.Count -lt 1) { throw 'Semantic retrieval returned no results' }
if ($results.data[0].project_id -ne $sourceProjectId) { throw 'Retrieval returned a result from another project' }
if ($results.data[0].document_id -ne $document.data.id) { throw 'Retrieval did not cite the indexed document' }

$emptyProject = Invoke-RestMethod -Method Post -Uri "$api/projects" -ContentType 'application/json' -Body (@{ name = "$marker isolation"; description = 'Must not see source-project chunks.' } | ConvertTo-Json)
$isolated = Invoke-RestMethod -Method Post -Uri "$api/projects/$($emptyProject.data.id)/retrieval/search" -ContentType 'application/json' -Body $queryBody -TimeoutSec 60
if ($isolated.data.Count -ne 0) { throw 'Project isolation verification failed' }
Write-Host "Phase 6 live verification passed with top similarity $([math]::Round($results.data[0].similarity, 4))."
Write-Host "Source project $sourceProjectId and isolation project $($emptyProject.data.id) are retained because no delete endpoint exists."
