import { createClient } from "@supabase/supabase-js";
import { NextResponse } from "next/server";
import { buildBoard, goldFrom, type StarRow, type WatchDoc } from "@/lib/watchBoard";

/**
 * One reader's watchlist, read for them (lib/watchBoard.ts).
 *
 * Everything is asked of the database as the reader, with their own token,
 * never the service-role key: their stars, their price alerts, whether they
 * subscribe, and the subscriber documents, which row-level security returns
 * only to a subscriber. So this route cannot show one person's list to
 * another or a paid figure to a free account, whatever a bug in it does;
 * the worst is to leave out something the reader was entitled to.
 *
 * The page's query string only changes when the list does, so a fresh fetch
 * follows a star, a note or an alert. It is not read.
 */
export const dynamic = "force-dynamic";

const PROJECT_URL = process.env.NEXT_PUBLIC_SUPABASE_URL;
const ANON = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
const PRIVATE = { "Cache-Control": "private, no-store" };
// Postgres' "undefined column" and "undefined table": supabase/watchlist_plus.sql
// has not been run yet, and the page carries on without notes or alerts.
const MISSING = new Set(["42703", "42P01", "PGRST204", "PGRST205"]);

export async function GET(request: Request) {
  if (!PROJECT_URL || !ANON) return NextResponse.json({ error: "not configured" }, { status: 503 });
  const authorization = request.headers.get("authorization") ?? "";
  if (!authorization) return NextResponse.json({ error: "not found" }, { status: 404 });

  const supabase = createClient(PROJECT_URL, ANON, {
    global: { headers: { Authorization: authorization } },
    auth: { persistSession: false, autoRefreshToken: false },
  });
  const { data: who } = await supabase.auth.getUser(authorization.replace(/^Bearer\s+/i, ""));
  if (!who?.user) return NextResponse.json({ error: "not found" }, { status: 404 });

  let notes = true;
  let stars = await supabase.from("watchlist").select("symbol, created_at, note")
    .order("created_at", { ascending: true });
  if (stars.error && MISSING.has(String(stars.error.code))) {
    notes = false;
    stars = await supabase.from("watchlist").select("symbol, created_at")
      .order("created_at", { ascending: true }) as typeof stars;
  }
  if (stars.error) return NextResponse.json({ error: "could not read the list" }, { status: 502, headers: PRIVATE });

  const [subscribed, alerts] = await Promise.all([
    supabase.rpc("is_subscriber"),
    supabase.from("price_alerts")
      .select("id, symbol, kind, level, base, created_at, fired_at, fired_price")
      .order("created_at", { ascending: false }),
  ]);
  const paid = subscribed.data === true;

  let watch: WatchDoc | null = null;
  let gold: Map<string, number> | null = null;
  if (paid) {
    const [w, s] = await Promise.all([
      supabase.from("gated_content").select("payload").eq("path", "market/watch.json").maybeSingle(),
      supabase.from("gated_content").select("payload").eq("path", "screener/all.json").maybeSingle(),
    ]);
    watch = (w.data?.payload as WatchDoc | undefined) ?? null;
    gold = goldFrom(s.data?.payload ?? null);
  }

  const board = buildBoard((stars.data ?? []) as StarRow[], { paid, watch, gold });
  const alertsOn = !(alerts.error && MISSING.has(String(alerts.error.code)));
  return NextResponse.json({
    payload: {
      ...board,
      notes,
      alerts: alertsOn ? alerts.data ?? [] : null,
      alert_limit: paid ? 50 : 3,
    },
  }, { headers: PRIVATE });
}
