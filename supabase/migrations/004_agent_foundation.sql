-- Milestone 2 Phase 1: shared agent-run persistence.
create table if not exists public.agent_runs (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  agent_type text not null check (agent_type in ('scope', 'risk', 'blocker')),
  status text not null default 'pending' check (status in ('pending', 'running', 'completed', 'failed')),
  model text not null check (char_length(trim(model)) between 1 and 200),
  input_document_ids uuid[] not null default '{}',
  output jsonb check (output is null or jsonb_typeof(output) = 'object'),
  error_message text check (error_message is null or char_length(error_message) <= 1000),
  started_at timestamptz,
  finished_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  check (status <> 'completed' or output is not null),
  check (status <> 'failed' or error_message is not null)
);

create index if not exists agent_runs_project_id_created_at_idx
  on public.agent_runs(project_id, created_at desc);
create index if not exists agent_runs_project_status_idx
  on public.agent_runs(project_id, status);

drop trigger if exists agent_runs_set_updated_at on public.agent_runs;
create trigger agent_runs_set_updated_at before update on public.agent_runs
for each row execute function public.set_updated_at();

alter table public.agent_runs enable row level security;
-- No browser-role policy is created. Agent runs remain backend-only until ownership
-- authorization is implemented; project filtering alone is not authorization.
