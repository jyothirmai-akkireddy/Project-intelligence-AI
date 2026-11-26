# Database design

`supabase/migrations/001_initial.sql` creates `projects`, `documents` and `document_chunks` with UUID keys, timestamps, validation/uniqueness constraints, cascade relationships and a composite foreign key preventing cross-project chunk associations. Embeddings use `vector(384)` with an HNSW cosine index.

RLS is enabled with no anon/authenticated policies; the backend service credential is the only Phase 2 data path. The private `project-documents` bucket is limited to 20 MiB and PDF, DOCX, CSV and TXT MIME types. Authentication, ownership and scoped policies are required before deployment. The health API checks table access, bucket existence and privacy without exposing secrets.

Phase 3 migration `002_document_ingestion.sql` additively introduces `extracted_text` and object-valued `extraction_metadata`. Documents are unique by `(project_id, content_hash)`. Phase 4 uses the existing `document_chunks` constraints. Phase 5 fills the existing `extensions.vector(384)` column and uses the existing partial HNSW cosine index, so no new migration is needed. A document becomes `indexed` only after all validated chunk vectors persist; processing failures use `failed`.
