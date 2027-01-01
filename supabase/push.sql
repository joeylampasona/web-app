-- Phone notifications (2027-01): which phones asked, and what each was told.
--
-- Run once in the Supabase SQL editor, after schema.sql, paywall.sql and
-- watchlist_plus.sql. Safe to run again. Nothing else has to be set up: the
-- quotes job makes the signing key itself on its next run and keeps it here.
--
-- Until this is run the site says notifications are being switched on, and
-- the job sends none.

-- ------------------------------------------------------------- phones
-- One row per browser or home-screen app that said yes. The endpoint is the
-- address Apple, Google or Mozilla gave that browser; whoever holds it and the
-- signing key can send to it, so it is readable by its owner alone.
create table if not exists public.push_devices (
  endpoint   text primary key check (length(endpoint) <= 1000),
  user_id    uuid not null references auth.users (id) on delete cascade,
  p256dh     text not null check (length(p256dh) between 80 and 100),
  auth       text not null check (length(auth) between 16 and 40),
  created_at timestamptz not null default now(),
  seen_at    timestamptz not null default now()
);

create index if not exists push_devices_user_idx on public.push_devices (user_id);
alter table public.push_devices enable row level security;

-- See and remove your own. Adding goes through push_save() below.
drop policy if exists "read own phones" on public.push_devices;
create policy "read own phones" on public.push_devices
  for select using (auth.uid() = user_id);
drop policy if exists "remove own phones" on public.push_devices;
create policy "remove own phones" on public.push_devices
  for delete using (auth.uid() = user_id);

-- Saves this browser for whoever is signed in on it. A function and not an
-- insert policy, because a phone that changes hands between two accounts has
-- to move to the new one, and a policy would hide the old row from it.
create or replace function public.push_save(p_endpoint text, p_p256dh text, p_auth text)
returns void
language plpgsql security definer set search_path = public, pg_temp as $$
declare
  me uuid := auth.uid();
begin
  if me is null then
    raise exception 'Sign in first.';
  end if;
  -- The job posts to this address, so it has to be a push service's. The job
  -- checks again before it sends (digest/push.py, HOSTS).
  if p_endpoint !~ '^https://([a-z0-9-]+\.)*(push\.apple\.com|googleapis\.com|google\.com|push\.services\.mozilla\.com|notify\.windows\.com)/' then
    raise exception 'That is not a notification address this site knows.';
  end if;
  insert into public.push_devices (endpoint, user_id, p256dh, auth)
  values (p_endpoint, me, p_p256dh, p_auth)
  on conflict (endpoint) do update
    set user_id = me, p256dh = excluded.p256dh, auth = excluded.auth, seen_at = now();
  -- Ten an account, newest kept: a browser that is reinstalled leaves its old
  -- address behind.
  delete from public.push_devices d
   where d.user_id = me
     and d.endpoint not in (select k.endpoint from public.push_devices k
                             where k.user_id = me
                             order by k.seen_at desc, k.endpoint limit 10);
end;
$$;

revoke all on function public.push_save(text, text, text) from public, anon;
grant execute on function public.push_save(text, text, text) to authenticated;

-- ------------------------------------------------------------- the key
-- The pair that proves a notification came from this site. Made once by the
-- job. RLS with no policies: a browser cannot read the table at all, and asks
-- for the public half through the function.
create table if not exists public.push_keys (
  id          integer primary key default 1 check (id = 1),
  public_key  text not null,
  private_key text not null,
  created_at  timestamptz not null default now()
);
alter table public.push_keys enable row level security;
revoke all on public.push_keys from anon, authenticated;

create or replace function public.push_public_key()
returns text
language sql stable security definer set search_path = public, pg_temp as $$
  select public_key from public.push_keys where id = 1;
$$;

revoke all on function public.push_public_key() from public, anon;
grant execute on function public.push_public_key() to authenticated;

-- ------------------------------------------------------------- what was sent
-- The same once-a-session rule as watchlist_alert_log, kept apart from it: a
-- reader may have the email, the phone or both, and one must not use up the
-- other's turn. Written by the job alone.
create table if not exists public.push_log (
  user_id  uuid not null references auth.users (id) on delete cascade,
  symbol   text not null,
  kind     text not null check (kind in ('crossed', 'near', 'broke')),
  session  date not null,
  sent_at  timestamptz not null default now(),
  primary key (user_id, symbol, kind, session)
);
create index if not exists push_log_session_idx on public.push_log (session);
alter table public.push_log enable row level security;
revoke all on public.push_log from anon, authenticated;
