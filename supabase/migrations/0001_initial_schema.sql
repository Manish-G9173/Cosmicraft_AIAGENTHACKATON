-- ClaimSaathi Initial PostgreSQL Schema Draft (Milestone 1 Preparation)
-- Target: Supabase PostgreSQL 15+
-- Not yet applied to any live database; review and run in Milestone 2.

create extension if not exists "pgcrypto";

-- Helper trigger function for updated_at maintenance
create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

-- 1. profiles: authenticated farmer profile (mirrors auth.users.id)
create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  full_name text not null,
  preferred_language text not null default 'en' check (preferred_language in ('en', 'hi')),
  phone_number text,
  state text,
  district text,
  village text,
  onboarding_completed boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- 2. farms: registered land parcels owned by a farmer
create table if not exists public.farms (
  id uuid primary key default gen_random_uuid(),
  farmer_id uuid not null references public.profiles(id) on delete cascade,
  farm_name text not null,
  survey_or_khasra_number text,
  state text not null,
  district text not null,
  tehsil_or_block text,
  village text,
  area_hectares numeric(10, 4) not null check (area_hectares > 0),
  irrigation_type text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- 3. policies: insurance policies uploaded or linked by a farmer
create table if not exists public.policies (
  id uuid primary key default gen_random_uuid(),
  farmer_id uuid not null references public.profiles(id) on delete cascade,
  policy_number text,
  scheme_name text not null,
  insurer_name text,
  season text,
  crop_name text,
  state text,
  district text,
  coverage_start_date date,
  coverage_end_date date,
  sum_insured_inr numeric(12, 2) check (sum_insured_inr is null or sum_insured_inr >= 0),
  extracted_conditions jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- 4. claims: insurance claims with strict backend-enforced lifecycle
create table if not exists public.claims (
  id uuid primary key default gen_random_uuid(),
  farmer_id uuid not null references public.profiles(id) on delete cascade,
  farm_id uuid references public.farms(id) on delete set null,
  policy_id uuid references public.policies(id) on delete set null,
  claim_reference text unique,
  crop_name text not null,
  damage_cause text not null,
  damage_date date,
  reported_date date not null default current_date,
  description text,
  affected_area_hectares numeric(10, 4) check (affected_area_hectares is null or affected_area_hectares > 0),
  status text not null default 'CREATED' check (
    status in (
      'CREATED',
      'COLLECTING_EVIDENCE',
      'VERIFYING',
      'ACTION_REQUIRED',
      'READY_FOR_REVIEW',
      'APPROVED_BY_FARMER',
      'SUBMITTED',
      'UNDER_REVIEW',
      'ACCEPTED',
      'REJECTED'
    )
  ),
  eligibility_status text check (
    eligibility_status is null or eligibility_status in (
      'ELIGIBLE_BASED_ON_AVAILABLE_INFORMATION',
      'POTENTIALLY_ELIGIBLE',
      'INSUFFICIENT_INFORMATION',
      'CONDITION_NOT_SATISFIED'
    )
  ),
  readiness_score numeric(5, 2) check (readiness_score is null or (readiness_score >= 0 and readiness_score <= 100)),
  is_demo_data boolean not null default false,
  farmer_approved_at timestamptz,
  submitted_confirmation_ref text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- 5. documents: metadata for original files stored privately in object storage
create table if not exists public.documents (
  id uuid primary key default gen_random_uuid(),
  farmer_id uuid not null references public.profiles(id) on delete cascade,
  claim_id uuid references public.claims(id) on delete cascade,
  policy_id uuid references public.policies(id) on delete set null,
  storage_bucket text not null default 'claim-documents',
  storage_path text not null unique,
  original_filename text not null,
  mime_type text not null check (mime_type in ('application/pdf', 'image/jpeg', 'image/png')),
  file_size_bytes bigint not null check (file_size_bytes > 0),
  sha256_checksum text,
  document_type text not null default 'UNCLASSIFIED',
  extraction_status text not null default 'PENDING' check (
    extraction_status in ('PENDING', 'COMPLETED', 'FAILED')
  ),
  extraction_method text,
  extraction_confidence numeric(4, 3) check (extraction_confidence is null or (extraction_confidence >= 0 and extraction_confidence <= 1)),
  extracted_text text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- 6. evidence_items: atomic extracted facts with provenance and verification status
create table if not exists public.evidence_items (
  id uuid primary key default gen_random_uuid(),
  claim_id uuid not null references public.claims(id) on delete cascade,
  document_id uuid references public.documents(id) on delete set null,
  fact_key text not null,
  fact_value text not null,
  source_page integer check (source_page is null or source_page >= 1),
  extraction_method text,
  confidence numeric(4, 3) check (confidence is null or (confidence >= 0 and confidence <= 1)),
  verification_status text not null default 'UNVERIFIED' check (
    verification_status in ('VERIFIED', 'CORROBORATED', 'UNVERIFIED', 'CONTRADICTED', 'MISSING')
  ),
  notes text,
  extracted_at timestamptz not null default now()
);

-- 7. verification_results: deterministic gap/contradiction/eligibility outputs
create table if not exists public.verification_results (
  id uuid primary key default gen_random_uuid(),
  claim_id uuid not null references public.claims(id) on delete cascade,
  check_type text not null check (
    check_type in ('EVIDENCE_GAP', 'CONTRADICTION', 'WEATHER_CORROBORATION', 'ELIGIBILITY', 'DEADLINE')
  ),
  status text not null,
  summary text not null,
  details jsonb not null default '{}'::jsonb,
  source_references jsonb not null default '[]'::jsonb,
  created_at timestamptz not null default now()
);

-- 8. workflow_states: persistent orchestrator state for safe resumption
create table if not exists public.workflow_states (
  id uuid primary key default gen_random_uuid(),
  claim_id uuid not null references public.claims(id) on delete cascade,
  objective text not null,
  current_phase text not null default 'OBSERVE',
  status text not null default 'ACTIVE' check (
    status in ('ACTIVE', 'WAITING_FOR_USER', 'WAITING_FOR_APPROVAL', 'COMPLETED', 'FAILED', 'CANCELLED')
  ),
  step_count integer not null default 0 check (step_count >= 0),
  max_steps integer not null default 12 check (max_steps >= 1),
  shared_context jsonb not null default '{}'::jsonb,
  plan jsonb not null default '[]'::jsonb,
  last_error text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- 9. agent_tasks: planned tasks delegated by Orchestrator to specialized agents
create table if not exists public.agent_tasks (
  id uuid primary key default gen_random_uuid(),
  workflow_state_id uuid not null references public.workflow_states(id) on delete cascade,
  claim_id uuid not null references public.claims(id) on delete cascade,
  agent_name text not null,
  title text not null,
  description text,
  depends_on_task_id uuid references public.agent_tasks(id) on delete set null,
  status text not null default 'PENDING' check (
    status in ('PENDING', 'RUNNING', 'COMPLETED', 'FAILED', 'SKIPPED', 'WAITING_FOR_USER')
  ),
  retry_count integer not null default 0 check (retry_count >= 0),
  max_retries integer not null default 2 check (max_retries >= 0),
  output_payload jsonb not null default '{}'::jsonb,
  error_message text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- 10. agent_runs: immutable audit log of every agent step and tool execution
create table if not exists public.agent_runs (
  id uuid primary key default gen_random_uuid(),
  claim_id uuid not null references public.claims(id) on delete cascade,
  workflow_state_id uuid references public.workflow_states(id) on delete set null,
  agent_task_id uuid references public.agent_tasks(id) on delete set null,
  agent_name text not null,
  input_summary text not null,
  selected_tool text,
  tool_arguments jsonb not null default '{}'::jsonb,
  tool_result jsonb,
  execution_status text not null check (
    execution_status in ('STARTED', 'SUCCEEDED', 'FAILED', 'BLOCKED', 'RETRYING')
  ),
  error_information text,
  created_at timestamptz not null default now()
);

-- 11. claim_tasks: actionable tasks presented to the farmer (e.g., upload missing doc)
create table if not exists public.claim_tasks (
  id uuid primary key default gen_random_uuid(),
  claim_id uuid not null references public.claims(id) on delete cascade,
  title text not null,
  description text,
  priority text not null default 'MEDIUM' check (priority in ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
  status text not null default 'OPEN' check (status in ('OPEN', 'IN_PROGRESS', 'DONE', 'DISMISSED')),
  due_date date,
  created_by_agent text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- 12. reminders: deadline and follow-up reminders tied to claim policies
create table if not exists public.reminders (
  id uuid primary key default gen_random_uuid(),
  claim_id uuid not null references public.claims(id) on delete cascade,
  title text not null,
  message text,
  remind_at timestamptz not null,
  source_clause text,
  is_acknowledged boolean not null default false,
  created_at timestamptz not null default now()
);

-- 13. rejection_analyses: rejection letter parsing and grievance/appeal drafts
create table if not exists public.rejection_analyses (
  id uuid primary key default gen_random_uuid(),
  claim_id uuid not null references public.claims(id) on delete cascade,
  rejection_document_id uuid references public.documents(id) on delete set null,
  extracted_reasons jsonb not null default '[]'::jsonb,
  referenced_clauses jsonb not null default '[]'::jsonb,
  factual_inconsistencies jsonb not null default '[]'::jsonb,
  missing_evidence jsonb not null default '[]'::jsonb,
  grievance_draft text,
  appeal_draft text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- Indexes for common farmer/claim access patterns
create index if not exists idx_farms_farmer_id on public.farms(farmer_id);
create index if not exists idx_policies_farmer_id on public.policies(farmer_id);
create index if not exists idx_claims_farmer_id on public.claims(farmer_id);
create index if not exists idx_claims_status on public.claims(status);
create index if not exists idx_documents_claim_id on public.documents(claim_id);
create index if not exists idx_documents_farmer_id on public.documents(farmer_id);
create index if not exists idx_evidence_items_claim_id on public.evidence_items(claim_id);
create index if not exists idx_verification_results_claim_id on public.verification_results(claim_id);
create index if not exists idx_workflow_states_claim_id on public.workflow_states(claim_id);
create index if not exists idx_agent_tasks_workflow_state_id on public.agent_tasks(workflow_state_id);
create index if not exists idx_agent_runs_claim_id on public.agent_runs(claim_id);
create index if not exists idx_claim_tasks_claim_id on public.claim_tasks(claim_id);
create index if not exists idx_reminders_claim_id on public.reminders(claim_id);
create index if not exists idx_reminders_remind_at on public.reminders(remind_at);
create index if not exists idx_rejection_analyses_claim_id on public.rejection_analyses(claim_id);

-- updated_at triggers
drop trigger if exists trg_profiles_updated_at on public.profiles;
create trigger trg_profiles_updated_at before update on public.profiles for each row execute function public.set_updated_at();

drop trigger if exists trg_farms_updated_at on public.farms;
create trigger trg_farms_updated_at before update on public.farms for each row execute function public.set_updated_at();

drop trigger if exists trg_policies_updated_at on public.policies;
create trigger trg_policies_updated_at before update on public.policies for each row execute function public.set_updated_at();

drop trigger if exists trg_claims_updated_at on public.claims;
create trigger trg_claims_updated_at before update on public.claims for each row execute function public.set_updated_at();

drop trigger if exists trg_documents_updated_at on public.documents;
create trigger trg_documents_updated_at before update on public.documents for each row execute function public.set_updated_at();

drop trigger if exists trg_workflow_states_updated_at on public.workflow_states;
create trigger trg_workflow_states_updated_at before update on public.workflow_states for each row execute function public.set_updated_at();

drop trigger if exists trg_agent_tasks_updated_at on public.agent_tasks;
create trigger trg_agent_tasks_updated_at before update on public.agent_tasks for each row execute function public.set_updated_at();

drop trigger if exists trg_claim_tasks_updated_at on public.claim_tasks;
create trigger trg_claim_tasks_updated_at before update on public.claim_tasks for each row execute function public.set_updated_at();

drop trigger if exists trg_rejection_analyses_updated_at on public.rejection_analyses;
create trigger trg_rejection_analyses_updated_at before update on public.rejection_analyses for each row execute function public.set_updated_at();

-- Enable Row Level Security (RLS) on every table
alter table public.profiles enable row level security;
alter table public.farms enable row level security;
alter table public.policies enable row level security;
alter table public.claims enable row level security;
alter table public.documents enable row level security;
alter table public.evidence_items enable row level security;
alter table public.verification_results enable row level security;
alter table public.workflow_states enable row level security;
alter table public.agent_tasks enable row level security;
alter table public.agent_runs enable row level security;
alter table public.claim_tasks enable row level security;
alter table public.reminders enable row level security;
alter table public.rejection_analyses enable row level security;

-- Owner-scoped RLS policies
create policy "profiles_owner_all" on public.profiles
  for all using (auth.uid() = id) with check (auth.uid() = id);

create policy "farms_owner_all" on public.farms
  for all using (auth.uid() = farmer_id) with check (auth.uid() = farmer_id);

create policy "policies_owner_all" on public.policies
  for all using (auth.uid() = farmer_id) with check (auth.uid() = farmer_id);

create policy "claims_owner_all" on public.claims
  for all using (auth.uid() = farmer_id) with check (auth.uid() = farmer_id);

create policy "documents_owner_all" on public.documents
  for all using (auth.uid() = farmer_id) with check (auth.uid() = farmer_id);

-- Claim-scoped child table RLS policies (prevent cross-farmer access)
create policy "evidence_items_owner_all" on public.evidence_items
  for all using (
    exists (select 1 from public.claims c where c.id = claim_id and c.farmer_id = auth.uid())
  )
  with check (
    exists (select 1 from public.claims c where c.id = claim_id and c.farmer_id = auth.uid())
  );

create policy "verification_results_owner_all" on public.verification_results
  for all using (
    exists (select 1 from public.claims c where c.id = claim_id and c.farmer_id = auth.uid())
  )
  with check (
    exists (select 1 from public.claims c where c.id = claim_id and c.farmer_id = auth.uid())
  );

create policy "workflow_states_owner_all" on public.workflow_states
  for all using (
    exists (select 1 from public.claims c where c.id = claim_id and c.farmer_id = auth.uid())
  )
  with check (
    exists (select 1 from public.claims c where c.id = claim_id and c.farmer_id = auth.uid())
  );

create policy "agent_tasks_owner_all" on public.agent_tasks
  for all using (
    exists (select 1 from public.claims c where c.id = claim_id and c.farmer_id = auth.uid())
  )
  with check (
    exists (select 1 from public.claims c where c.id = claim_id and c.farmer_id = auth.uid())
  );

create policy "agent_runs_owner_read" on public.agent_runs
  for select using (
    exists (select 1 from public.claims c where c.id = claim_id and c.farmer_id = auth.uid())
  );

create policy "claim_tasks_owner_all" on public.claim_tasks
  for all using (
    exists (select 1 from public.claims c where c.id = claim_id and c.farmer_id = auth.uid())
  )
  with check (
    exists (select 1 from public.claims c where c.id = claim_id and c.farmer_id = auth.uid())
  );

create policy "reminders_owner_all" on public.reminders
  for all using (
    exists (select 1 from public.claims c where c.id = claim_id and c.farmer_id = auth.uid())
  )
  with check (
    exists (select 1 from public.claims c where c.id = claim_id and c.farmer_id = auth.uid())
  );

create policy "rejection_analyses_owner_all" on public.rejection_analyses
  for all using (
    exists (select 1 from public.claims c where c.id = claim_id and c.farmer_id = auth.uid())
  )
  with check (
    exists (select 1 from public.claims c where c.id = claim_id and c.farmer_id = auth.uid())
  );

-- Private storage bucket setup (enable in Milestone 2/3 via Supabase dashboard or migration)
-- insert into storage.buckets (id, name, public)
-- values ('claim-documents', 'claim-documents', false)
-- on conflict (id) do nothing;
