-- CampusGuide AI Agent — Step 2 database schema
-- Paste this whole file into Supabase > SQL Editor and click Run.
-- Safe to run again: tables and policies are created only if needed.

create extension if not exists pgcrypto;

-- One profile row per signed-up student.
create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  full_name text,
  email text not null,
  timezone text not null default 'Asia/Karachi',
  created_at timestamptz not null default now()
);

-- Assignments, quizzes, projects, presentations, exams and classes.
create table if not exists public.tasks (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null,
  task_type text not null check (task_type in
    ('assignment','quiz','project','presentation','exam','class','other')),
  subject text,
  description text,
  deadline timestamptz not null,
  priority text not null default 'medium'
    check (priority in ('low','medium','high')),
  status text not null default 'pending'
    check (status in ('pending','completed')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- One row per reminder, e.g. 1440 (1 day), 180 (3 hours), 30 minutes before.
create table if not exists public.reminders (
  id uuid primary key default gen_random_uuid(),
  task_id uuid not null references public.tasks(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  remind_before_minutes integer not null check (remind_before_minutes > 0),
  scheduled_for timestamptz not null,
  sent_at timestamptz,
  status text not null default 'pending'
    check (status in ('pending','sent','failed','cancelled')),
  created_at timestamptz not null default now(),
  unique (task_id, remind_before_minutes)
);

create index if not exists tasks_user_deadline_idx
  on public.tasks (user_id, deadline);
create index if not exists reminders_due_idx
  on public.reminders (status, scheduled_for);

-- Keep tasks.updated_at current whenever a task is edited.
create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

drop trigger if exists tasks_set_updated_at on public.tasks;
create trigger tasks_set_updated_at
  before update on public.tasks
  for each row execute function public.set_updated_at();

-- Privacy: Row Level Security means each student can only ever
-- see and change their own profile, tasks and reminders.
alter table public.profiles enable row level security;
alter table public.tasks enable row level security;
alter table public.reminders enable row level security;

drop policy if exists "own profile" on public.profiles;
create policy "own profile" on public.profiles
  for all using (auth.uid() = id) with check (auth.uid() = id);

drop policy if exists "own tasks" on public.tasks;
create policy "own tasks" on public.tasks
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

drop policy if exists "own reminders" on public.reminders;
create policy "own reminders" on public.reminders
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- Verification: this should list profiles, reminders and tasks.
select table_name
from information_schema.tables
where table_schema = 'public'
  and table_name in ('profiles', 'tasks', 'reminders')
order by table_name;
