# Milestone 1 completion report

Milestone 1 delivers a locally operated AI Project Intelligence & Risk Advisor from artifact ingestion through semantic retrieval and browser integration.

## Delivered system

- Next.js/React/TypeScript/Tailwind project workspace.
- FastAPI services with validated Pydantic request/response contracts.
- Supabase PostgreSQL, pgvector, RLS-enabled tables, private Storage, and constrained service-role access.
- PDF, DOCX, CSV, and UTF-8 TXT ingestion up to 20 MiB with SHA-256 duplicate protection.
- Deterministic 800-character chunks with 150-character overlap, source offsets, and inherited metadata.
- Normalized 384-dimensional `all-MiniLM-L6-v2` embeddings and HNSW cosine indexing.
- Project-scoped semantic retrieval with filename/chunk citations and similarity.
- Browser workflows for projects, uploads, document states, API health, and retrieval.

## Security baseline

- Supabase credentials exist only in ignored backend configuration.
- Storage remains private and browser roles have no table or function access policies.
- Retrieval RPC execution is restricted to the service role and filters by project before ranking.
- CORS allows one configured frontend origin; local services bind to `127.0.0.1`.
- File type, MIME, size, filename, project identifiers, query length, result count, and similarity threshold are validated.
- Project filtering is explicitly not treated as authorization; authentication/ownership is required before public deployment.

## Verification

- Backend: 74 tests passed and application/test compilation passed.
- Frontend: TypeScript passed, ESLint passed with zero warnings, and the optimized Next.js build completed with all four static pages.
- Security audit: no real-looking service secret or JWT appeared in source; the only match was the expected `.env.example` placeholder. Frontend source has no Supabase credential reference.
- Live database/storage: passed with retained project `9d2719c8-f6df-43df-b94a-c521efd96e51`.
- Live ingestion: passed with project `ac69c665-605b-4341-b1a5-d2f84f76cb4c` and document `63126b41-9c77-4841-9d52-de4a5ff11a71`.
- Live indexing: passed with project `b5491123-7612-4796-ae4b-51a40452c177`, document `e25a566e-bf54-4624-8fa5-218ed8fbb596`, and one 384-dimensional indexed chunk.
- Live retrieval/isolation: passed at top similarity 0.3423 with source project `c069c5a4-9c96-47c8-9a04-8146cb293e9c` and empty isolation project `d95895f2-378e-4440-b6ce-2b5ce4387ccc`.
- Phase 7 browser verification previously passed against live projects, document status, and cited retrieval.

Live records are clearly labelled and retained because delete endpoints are outside the approved milestone scope.

## Known limitations and next milestone

The API is intentionally local and unauthenticated. There are no delete endpoints, background job queue, OCR, reranking, retrieval quality benchmark, LLM-generated risk analysis, or LangGraph agents. These are future milestone concerns and are not silently represented as complete.
