import { createClient } from "@supabase/supabase-js";
import { NextResponse } from "next/server";
import { answer, configured, MAX_HISTORY, MAX_QUESTION, type Exchange } from "@/lib/ask/answer";
import type { AskContext } from "@/lib/ask/toolkit";

/**
 * Ask The Tape: a reader's question, answered from the site's own pages.
 *
 * Three things have to be true before a question reaches the model, and each
 * is decided somewhere this file cannot overrule:
 *
 *   1. The asker is signed in: a subscriber, or a free account with its few
 *      questions a day (2026-12-13). The database says which, to the asker's
 *      own token, inside `ask_take` (or `ask_spend`, subscribers only, on a
 *      database that has not been given ask_take yet). A free account's
 *      lookups read with its own token too, so the paid documents stay shut
 *      to it however the question is put.
 *   2. They have questions left today. The same function counts the day's
 *      questions and records this one, in one step, so two tabs cannot both
 *      take the last one.
 *   3. The site has been given a key to ask with.
 *
 * If the count cannot be taken (the function is not installed, the database
 * does not answer) the question is not asked. A cap that fails open is not a
 * cap, and this is the one route on the site that spends money per request.
 */
export const dynamic = "force-dynamic";
export const maxDuration = 60;

const PROJECT_URL = process.env.NEXT_PUBLIC_SUPABASE_URL;
const ANON = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
/** Questions one subscriber may ask in a New York day. */
const DAILY = Math.max(1, Math.min(200, Number(process.env.ASK_DAILY_LIMIT) || 25));
/** Questions a free account may ask in a New York day; 0 switches them off. */
const FREE = Math.max(0, Math.min(10, Number(process.env.ASK_FREE_LIMIT ?? 3)));
const MAX_BODY = 16 * 1024;

const PRIVATE = { "Cache-Control": "private, no-store" };

function say(body: Record<string, unknown>, status = 200) {
  return NextResponse.json({ limit: DAILY, free_limit: FREE, ...body }, { status, headers: PRIVATE });
}

interface Taken { ok: boolean; reason?: string; used?: number; limit?: number; subscriber?: boolean }

/** The day's count, from ask_take, or from ask_spend where ask_take is not installed yet. */
type Client = { rpc: (name: string, args: Record<string, unknown>) => PromiseLike<{ data: unknown; error: unknown }> };

async function take(supabase: Client): Promise<Taken | null> {
  const taken = await supabase.rpc("ask_take", { day_limit: DAILY, free_limit: FREE });
  if (!taken.error && taken.data && typeof (taken.data as Taken).ok === "boolean") return taken.data as Taken;
  const spent = await supabase.rpc("ask_spend", { day_limit: DAILY });
  if (spent.error || typeof spent.data !== "number") return null;
  if (spent.data === -2) return { ok: false, reason: "subscribers" };
  if (spent.data === -1) return { ok: false, reason: "limit", used: DAILY, limit: DAILY, subscriber: true };
  return { ok: true, used: spent.data, limit: DAILY, subscriber: true };
}

export async function POST(request: Request) {
  if (!PROJECT_URL || !ANON || !configured()) return say({ error: "off" }, 503);

  const authorization = request.headers.get("authorization") ?? "";
  if (!authorization) return say({ error: "subscribers" }, 401);

  const raw = await request.text();
  if (raw.length > MAX_BODY) return say({ error: "long" }, 413);
  let body: { question?: unknown; history?: unknown };
  try { body = JSON.parse(raw); } catch { return say({ error: "bad" }, 400); }
  const question = typeof body.question === "string" ? body.question.trim() : "";
  if (!question) return say({ error: "bad" }, 400);
  if (question.length > MAX_QUESTION) return say({ error: "long" }, 413);
  const history: Exchange[] = (Array.isArray(body.history) ? body.history : [])
    .filter((turn): turn is Exchange => typeof turn?.question === "string" && typeof turn?.answer === "string")
    .slice(-MAX_HISTORY);

  // The asker's own token, never the service-role key: the database decides
  // who they are and what they may read.
  const supabase = createClient(PROJECT_URL, ANON, {
    global: { headers: { Authorization: authorization } },
    auth: { persistSession: false, autoRefreshToken: false },
  });

  const taken = await take(supabase as unknown as Client);
  if (!taken) return say({ error: "off" }, 503);
  const mine = { limit: taken.limit ?? DAILY, subscriber: taken.subscriber ?? false };
  if (!taken.ok) {
    if (taken.reason === "limit") return say({ error: "limit", used: taken.used ?? mine.limit, ...mine }, 429);
    return say({ error: "subscribers" }, taken.reason === "signin" ? 401 : 403);
  }
  const used = taken.used ?? 1;

  const context: AskContext = {
    subscriber: mine.subscriber,
    async gated(path) {
      const { data, error } = await supabase.from("gated_content")
        .select("payload").eq("path", path).maybeSingle();
      return error || !data ? null : data.payload;
    },
    async watchlist() {
      // Their own rows only: the database's row-level rule decides, as it
      // does for the watchlist page.
      const { data, error } = await supabase.from("watchlist").select("symbol")
        .order("created_at", { ascending: true });
      return error || !data ? [] : data.map((row: { symbol: string }) => String(row.symbol).toUpperCase());
    },
  };

  const result = await answer(question, history, context);
  if (!result.ok) {
    // Which step failed, for the function log. Never the question.
    if (result.reason === "failed") console.error("ask: could not answer:", result.detail ?? "unknown");
    return say({ error: result.reason, used, ...mine }, result.reason === "refused" ? 200 : 502);
  }
  return say({ answer: result.answer, used, ...mine });
}
