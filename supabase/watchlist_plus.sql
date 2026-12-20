-- The watchlist, made more of (2026-12): a note on each stock, and price alerts.
--
-- Run once in the Supabase SQL editor, after schema.sql and paywall.sql. It is
-- safe to run again: every statement checks before it creates.
--
-- Until it is run the site carries on without both: the watchlist page reads
-- the note column only if it is there, and the alert form says alerts are not
-- switched on yet.

-- ------------------------------------------------------------- notes
-- Why the reader starred it, in their own words. Private like the rest of the
-- row (the "watchlist is private" policy covers every column), and short: it
-- is a reminder, not a journal.
alter table public.watchlist
  add column if not exists note text
  check (note is null or length(note) <= 280);

-- ------------------------------------------------------------- price alerts
create table if not exists public.price_alerts (
  id          uuid primary key default gen_random_uuid(),
  user_id     uuid not null references auth.users (id) on delete cascade,
  symbol      text not null check (symbol = upper(symbol) and length(symbol) between 1 and 12),
  -- above:    the price trades at or over `level`.
  -- below:    the price trades at or under `level`.
  -- up_pct:   the price is `level` percent or more over `base`.
  -- down_pct: the price is `level` percent or more under `base`.
  kind        text not null check (kind in ('above', 'below', 'up_pct', 'down_pct')),
  level       numeric not null check (level > 0 and level < 1000000),
  -- The price the alert was set against: shown back to the reader, and what
  -- a percentage alert is measured from.
  base        numeric check (base is null or base > 0),
  created_at  timestamptz not null default now(),
  -- Set by the job, with the service-role key, when the email has gone. An
  -- alert fires once; the reader sets it again if they want it again.
  fired_at    timestamptz,
  fired_price numeric,
  check (kind in ('above', 'below') or base is not null),
  check (kind in ('above', 'below') or level <= 500)
);

create index if not exists price_alerts_user_idx on public.price_alerts (user_id);
create index if not exists price_alerts_live_idx on public.price_alerts (symbol)
  where fired_at is null;

alter table public.price_alerts enable row level security;

-- A reader sees, sets and deletes their own. No update policy: changing an
-- alert is deleting it and setting another, which keeps fired_at the job's
-- alone to write.
drop policy if exists "price alerts are private" on public.price_alerts;
drop policy if exists "read own price alerts" on public.price_alerts;
create policy "read own price alerts" on public.price_alerts
  for select using (auth.uid() = user_id);
drop policy if exists "set own price alerts" on public.price_alerts;
create policy "set own price alerts" on public.price_alerts
  for insert with check (auth.uid() = user_id and fired_at is null);
drop policy if exists "delete own price alerts" on public.price_alerts;
create policy "delete own price alerts" on public.price_alerts
  for delete using (auth.uid() = user_id);

-- Three alerts waiting at a time for a free account, fifty for a subscriber.
-- The web app says so before it gets here; this stops an edited client.
create or replace function public.price_alerts_cap() returns trigger
language plpgsql security definer set search_path = public as $$
declare
  waiting integer;
  allowed integer;
begin
  select count(*) into waiting from public.price_alerts
   where user_id = new.user_id and fired_at is null;
  allowed := case when public.is_subscriber() then 50 else 3 end;
  if waiting >= allowed then
    raise exception 'You have % price alerts waiting, the most this account holds. Remove one to add another.', waiting;
  end if;
  return new;
end;
$$;

drop trigger if exists price_alerts_cap_trigger on public.price_alerts;
create trigger price_alerts_cap_trigger
  before insert on public.price_alerts
  for each row execute function public.price_alerts_cap();
