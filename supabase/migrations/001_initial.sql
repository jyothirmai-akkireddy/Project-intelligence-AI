-- Phase 2 baseline. Apply through the Supabase SQL editor or CLI.
create extension if not exists vector with schema extensions;

create table if not exists public.projects (
  id uuid primary key default gen_random_uuid(),
  name text not null check (char_length(trim(name)) between 1 and 200),
  description text not null default '' check (char_length(description) <= 5000),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.documents (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  filename text not null check (char_length(trim(filename)) > 0),
  file_type text not null check (file_type in ('pdf', 'docx', 'csv', 'txt')),
  file_size bigint not null check (file_size > 0 and file_size <= 20971520),
  storage_path text not null unique,
  content_hash text not null check (char_length(content_hash) = 64),
  status text not null default 'pending' check (status in ('pending', 'processing', 'indexed', 'failed')),
  error_message text,
  extracted_text text,
  extraction_metadata jsonb not null default '{}'::jsonb check (jsonb_typeof(extraction_metadata) = 'object'),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (project_id, content_hash),
  unique (id, project_id)
);

create table if not exists public.document_chunks (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references public.documents(id) on delete cascade,
  project_id uuid not null,
  chunk_index integer not null check (chunk_index >= 0),
  content text not null check (char_length(trim(content)) > 0),
  embedding extensions.vector(384),
  metadata jsonb not null default '{}'::jsonb check (jsonb_typeof(metadata) = 'object'),
  created_at timestamptz not null default now(),
  unique (document_id, chunk_index),
  foreign key (document_id, project_id) references public.documents(id, project_id) on delete cascade
);

create index if not exists documents_project_id_idx on public.documents(project_id);
create index if not exists documents_status_idx on public.documents(status);
create index if not exists document_chunks_project_id_idx on public.document_chunks(project_id);
create index if not exists document_chunks_document_id_idx on public.document_chunks(document_id);
create index if not exists document_chunks_embedding_hnsw_idx
  on public.document_chunks using hnsw (embedding vector_cosine_ops) where embedding is not null;

create or replace function public.set_updated_at()
returns trigger language plpgsql set search_path = '' as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

drop trigger if exists projects_set_updated_at on public.projects;
create trigger projects_set_updated_at before update on public.projects
for each row execute function public.set_updated_at();
drop trigger if exists documents_set_updated_at on public.documents;
create trigger documents_set_updated_at before update on public.documents
for each row execute function public.set_updated_at();

alter table public.projects enable row level security;
alter table public.documents enable row level security;
alter table public.document_chunks enable row level security;
-- No anon/authenticated policies are intentionally created. The backend service role is
-- the only Phase 2 data path until user authentication and ownership are implemented.

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values (
  'project-documents', 'project-documents', false, 20971520,
  array['application/pdf','application/vnd.openxmlformats-officedocument.wordprocessingml.document','text/csv','text/plain']
)
on conflict (id) do update set
  public = false,
  file_size_limit = excluded.file_size_limit,
  allowed_mime_types = excluded.allowed_mime_types;

-- Storage objects also remain inaccessible to browser roles until authenticated,
-- project-scoped policies are introduced in a later security phase.
