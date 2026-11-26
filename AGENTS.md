# Project continuity

## Objective and architecture
Build an AI Project Intelligence & Risk Advisor that ingests project artifacts into a project-scoped RAG knowledge base. Next.js calls FastAPI; backend-only services call Supabase PostgreSQL/pgvector and private Storage; future retrieval feeds specialized LangGraph agents.

## Approved stack
Next.js, React, TypeScript, Tailwind CSS, FastAPI, Python 3.11, Pydantic, Supabase, pgvector, Sentence Transformers (`all-MiniLM-L6-v2`, 384 dimensions), LangChain and future LangGraph. Ingestion uses PyMuPDF, python-docx and Pandas.

## Rules and conventions
Inspect before editing; preserve working behavior and user changes; implement one phase at a time; keep secrets server-side and out of Git; use repository/service separation and validated schemas; report only executed tests; update documentation; bind local services to `127.0.0.1`. Project filtering is not authorization.

## Milestone 1 phases and status
1. Initialization and architecture (verified except browser check; sandbox blocks Next.js worker spawning).
2. Database/private storage (implemented and live-verified).
3. Document ingestion (implemented and live-verified). 4. Chunking. 5. Embeddings/indexing. 6. Semantic retrieval. 7. Frontend integration. 8. Final testing/documentation.

Stop after Phase 3. Phase 4 requires explicit approval. Run backend tests from `backend` with `.venv\Scripts\python.exe -m pytest tests -v`; run frontend typecheck, lint and build. Keep the bucket private, RLS enabled, CORS restricted and service credentials backend-only. Mocked and live results must be distinguished.
