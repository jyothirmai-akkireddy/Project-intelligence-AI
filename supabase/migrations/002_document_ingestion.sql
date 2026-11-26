-- Phase 3 additive migration for databases that already applied 001_initial.sql.
alter table public.documents add column if not exists extracted_text text;
alter table public.documents add column if not exists extraction_metadata jsonb not null default '{}'::jsonb;

do $$
begin
  if not exists (
    select 1 from pg_constraint
    where conname = 'documents_extraction_metadata_object'
      and conrelid = 'public.documents'::regclass
  ) then
    alter table public.documents add constraint documents_extraction_metadata_object
      check (jsonb_typeof(extraction_metadata) = 'object');
  end if;
end $$;
