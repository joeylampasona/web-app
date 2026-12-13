-- The Tape — the Ask box's daily count.
--
-- Paste the whole file into the Supabase SQL editor and run it once. Safe to
-- run again. Run paywall.sql first: this uses its is_subscriber().
--
-- Ask is the one feature on the site that costs money each time it is used,
-- so two things are decided here, in the database, and not in the website:
-- whether the asker is a subscriber, and whether they have questions left
-- today. The website asks with the asker's own sign-in and cannot overrule
-- either answer.
--
-- What is kept is the time of each question and who asked. Not the question,
-- and not the answer.

create table if not exists public.ask_usage (
  id        bigint generated always as identity primary key,
  user_id   uuid not null references auth.users (id) on delete cascade,
  asked_at  timestamptz not null default now()
);

create index if not exists ask_usage_user_day on public.ask_usage (user_id, asked_at desc);

-- Row-level security on, and no policy: nobody reads or writes this table
-- directly, not even its own rows. The function below is the only way in.
alter table public.ask_usage enable row level security;

-- Counts the asker's questions since midnight in New York and, if there is
-- room, records one more.
--
--   a number >= 1   this question is allowed; it is the asker's Nth today
--   -1              the day's questions are used up
--   -2              not signed in, or not a subscriber
--
-- The limit is passed in so it can be changed on the website without running
-- SQL again. Calling this directly with a larger number gains nothing: it can
-- only add to the caller's own count, never take from it.
create or replace function public.ask_spend(day_limit int)
returns int
language plpgsql
security definer
set search_path = public
as $$
declare
  me        uuid := auth.uid();
  day_start timestamptz;
  used      int;
begin
  if me is null or not public.is_subscriber() then
    return -2;
  end if;
  day_start := date_trunc('day', now() at time zone 'America/New_York')
               at time zone 'America/New_York';
  select count(*) into used
    from public.ask_usage
   where user_id = me and asked_at >= day_start;
  if used >= greatest(day_limit, 0) then
    return -1;
  end if;
  insert into public.ask_usage (user_id) values (me);
  return used + 1;
end;
$$;

revoke all on function public.ask_spend(int) from public;
grant execute on function public.ask_spend(int) to authenticated;

comment on function public.ask_spend(int) is
  'The Ask box: is the caller a subscriber with questions left today? Records the question if so.';

-- How much Ask is being used, for you to run here when you want to know:
--
--   select (asked_at at time zone 'America/New_York')::date as day,
--          count(*) as questions, count(distinct user_id) as people
--     from public.ask_usage group by 1 order by 1 desc limit 30;

-- ---------------------------------------------------------------------------
-- Free accounts (2026-12-13): anyone signed in may ask a few questions a day;
-- a subscriber, the full day's worth. Added beside ask_spend rather than in
-- place of it, so the website keeps working on a database where this part
-- has not been run yet (it then asks ask_spend, subscribers only).
--
-- Returns one object:
--   {"ok": true,  "used": N, "limit": L, "subscriber": true|false}
--   {"ok": false, "reason": "limit", "used": N, "limit": L, "subscriber": ...}
--   {"ok": false, "reason": "signin"}       not signed in
--   {"ok": false, "reason": "subscribers"}  free questions switched off (0)
--
-- As with ask_spend, both limits are passed in by the website, and calling
-- this directly with larger numbers gains nothing: it only counts.

create or replace function public.ask_take(day_limit int, free_limit int)
returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
  me        uuid := auth.uid();
  paid      boolean;
  cap       int;
  day_start timestamptz;
  used      int;
begin
  if me is null then
    return jsonb_build_object('ok', false, 'reason', 'signin');
  end if;
  paid := public.is_subscriber();
  cap := greatest(case when paid then day_limit else free_limit end, 0);
  if cap = 0 then
    return jsonb_build_object('ok', false, 'reason', 'subscribers');
  end if;
  day_start := date_trunc('day', now() at time zone 'America/New_York')
               at time zone 'America/New_York';
  select count(*) into used
    from public.ask_usage
   where user_id = me and asked_at >= day_start;
  if used >= cap then
    return jsonb_build_object('ok', false, 'reason', 'limit', 'used', used, 'limit', cap, 'subscriber', paid);
  end if;
  insert into public.ask_usage (user_id) values (me);
  return jsonb_build_object('ok', true, 'used', used + 1, 'limit', cap, 'subscriber', paid);
end;
$$;

revoke all on function public.ask_take(int, int) from public;
grant execute on function public.ask_take(int, int) to authenticated;

comment on function public.ask_take(int, int) is
  'The Ask box: a subscriber''s or a free account''s questions left today. Records the question if there is room.';
