# Risk Advisor prototype

On this Windows laptop, double-click **Start-Prototype.cmd**. The launcher uses the existing Python 3.11 environment, starts the updated API on port 8010 and the production dashboard on port 3010, and opens the browser once the API responds through the frontend. Build the frontend again after changing source files.

The three-dot menu opens Dashboard, Documents, Analysis and Search. Selecting a project keeps it active across pages. The dashboard action runs analysis for indexed projects or opens Documents to upload a file. Search returns cited passages from the selected project.

The prototype report sends a single plain-language chat request using relevant passages from the active project. The browser formats the answer and shows the retrieved passages separately. Reopening a report in the same tab uses its saved copy for the same indexed document set. Generate again explicitly requests a fresh answer. The original specialist-agent endpoints remain available for the milestone workflow.

## Original setup and milestone notes

# AI Project Intelligence & Risk Advisor — Milestone 1
Prerequisites: Windows 11, Python 3.11, Node.js 22 and Git. Supabase is configured locally in the ignored backend `.env`. Keep the unauthenticated API local.

## Setup (PowerShell from this directory)
```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

## Terminal 1
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
## Terminal 2 (from project root)
```powershell
cd frontend
npm.cmd run dev
```
Open http://localhost:3000 and http://127.0.0.1:8000/docs. Keep FastAPI bound to `127.0.0.1`.

## Supabase and verification

Copy missing keys from `backend/.env.example` to the ignored `backend/.env`, set `SUPABASE_URL` and the backend-only service/secret key, then apply the SQL files in `supabase/migrations` in numeric order. Start FastAPI and run the corresponding verification scripts.

## Specialist agents, assistant, and exports

The frontend exposes the three specialist agents independently at `/agents/scope`, `/agents/risk`, and `/agents/blocker`. Each page runs only its matching backend agent and shows grounded findings with source citations. Risk and blocker analysis require a completed scope result.

`/assistant` provides project-scoped question answering. On submission, relevant indexed passages from the active project are retrieved and sent to the configured backend-only LLM provider; answers include the evidence passages used. Each completed specialist result can also be downloaded as a locally rendered PDF from its agent page. No Supabase or LLM credentials are exposed to the browser.

Phase 2 provides `GET /api/v1/database/health` and create/list/get/update endpoints under `/api/v1/projects`. The migration creates the three core tables, 384-dimensional HNSW cosine index and private 20 MiB `project-documents` bucket. RLS has no browser-role policies until authentication and ownership are designed.

Phase 3 adds `POST /api/v1/projects/{project_id}/documents`, plus list and individual retrieval endpoints. Uploads support PDF, DOCX, CSV and UTF-8 TXT up to 20 MiB. Originals use private `{project_id}/{document_id}/{filename}` paths. Duplicate content within a project returns HTTP 409.

Phase 4 splits extracted text into bounded, ordered chunks (800 characters with 150-character overlap), preserves exact source offsets and extraction metadata, and writes project-scoped rows to `document_chunks`. Embeddings intentionally remain null for Phase 5.

Phase 5 generates normalized 384-dimensional embeddings with `sentence-transformers/all-MiniLM-L6-v2`, stores each vector with its chunk, and marks the document `indexed` only after persistence succeeds. The model loads lazily on the first real upload and may be downloaded on first use.

Phase 6 adds `POST /api/v1/projects/{project_id}/retrieval/search` with a validated query, `top_k` from 1–20, and optional 0–1 minimum similarity. Results contain similarity scores, chunk content and metadata, and document citations. Migration `003_semantic_retrieval.sql` must be applied before using the endpoint.

Phase 7 connects the Next.js workspace to FastAPI. The browser can create and select projects, upload supported artifacts, inspect indexing/error states, and search indexed knowledge with source filename, chunk number, content, and similarity. Only `NEXT_PUBLIC_API_URL` is exposed to the browser; Supabase credentials remain in `backend/.env`.

## Scope and status
Milestone 1 phases 1–8 are complete and live-verified. The system is intended for local use until authentication, ownership authorization, and production deployment controls are implemented. Agent orchestration remains deferred. Original Excel templates remain unchanged.

Milestone 2 Phase 1 adds the backend-only agent foundation: validated run/evidence schemas, an OpenAI-compatible structured-output client, untrusted-evidence boundaries, and migration `004_agent_foundation.sql`. Groq Free tier with `openai/gpt-oss-20b` is configured in the ignored backend `.env` and live-verified for strict structured output. Migration 004 agent-run persistence is also live-verified.

Milestone 2 Phase 2 adds evidence-grounded scope extraction. Run it with `POST /api/v1/projects/{project_id}/analysis/scope` after the project has at least one indexed document. Retrieve the latest completed result with `GET /api/v1/projects/{project_id}/analysis/scope`. Results include goals, deliverables, milestones, responsibilities, assumptions, unknowns, and source citations validated against retrieved chunks.

Milestone 2 Phase 3 adds evidence-grounded risk detection and delivery forecasting. After completing scope analysis, run `POST /api/v1/projects/{project_id}/analysis/risks`; retrieve the latest completed result with `GET /api/v1/projects/{project_id}/analysis/risks`. Results include risks, probability, impact, backend-calculated severity, mitigations, dependency gaps, an overall risk level, a delivery forecast, and validated source citations.

Milestone 2 Phase 4 adds evidence-grounded blocker, pending-decision and action-item extraction. After completing scope analysis, run `POST /api/v1/projects/{project_id}/analysis/blockers`; retrieve the latest completed result with `GET /api/v1/projects/{project_id}/analysis/blockers`. Actions are labelled `explicit` when directly assigned in evidence or `recommended` when inferred as remediation. Every finding includes a source citation validated against retrieved project evidence.

Milestone 2 Phase 5 coordinates the three specialist agents with LangGraph in the required `scope → risk → blocker` order. Run the complete workflow with `POST /api/v1/projects/{project_id}/analysis` or retrieve the latest complete set with `GET /api/v1/projects/{project_id}/analysis`. The frontend provides one full-analysis action and separate scope, risk, blocker, decision, and action panels.

Milestone 2 Phase 6 validates grounded agent outputs across PDF, DOCX, CSV, and TXT inputs. Run `powershell -ExecutionPolicy Bypass -File .\verify-milestone2.ps1` from the project root for the complete backend, cross-format, frontend, and production-build suite. Use `-SkipBuild` only when intentionally omitting the optimized frontend build.

## Verification in build environment
Run `verify-milestone1.ps1` for the local release suite. For local plus live checks, start a freshly configured FastAPI process and run `verify-milestone1.ps1 -Live -LiveApiUrl http://127.0.0.1:8001/api/v1`. Final results are recorded in `docs/MILESTONE1_COMPLETION_REPORT.md`; earlier phase reports retain their mocked/live distinctions.
