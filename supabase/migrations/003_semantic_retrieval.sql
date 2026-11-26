-- Phase 6 project-scoped semantic retrieval.
create or replace function public.match_document_chunks(
  query_embedding extensions.vector(384),
  match_project_id uuid,
  match_count integer default 5,
  min_similarity double precision default 0
)
returns table (
  chunk_id uuid,
  document_id uuid,
  project_id uuid,
  filename text,
  chunk_index integer,
  content text,
  metadata jsonb,
  similarity double precision
)
language sql
stable
security invoker
set search_path = ''
as $$
  select
    chunks.id,
    chunks.document_id,
    chunks.project_id,
    documents.filename,
    chunks.chunk_index,
    chunks.content,
    chunks.metadata,
    1 - (chunks.embedding OPERATOR(extensions.<=>) query_embedding) as similarity
  from public.document_chunks as chunks
  join public.documents as documents
    on documents.id = chunks.document_id
   and documents.project_id = chunks.project_id
  where chunks.project_id = match_project_id
    and chunks.embedding is not null
    and 1 - (chunks.embedding OPERATOR(extensions.<=>) query_embedding) >= greatest(0, least(1, min_similarity))
  order by chunks.embedding OPERATOR(extensions.<=>) query_embedding, chunks.chunk_index
  limit greatest(1, least(20, match_count));
$$;

revoke all on function public.match_document_chunks(extensions.vector, uuid, integer, double precision) from public;
grant execute on function public.match_document_chunks(extensions.vector, uuid, integer, double precision) to service_role;
