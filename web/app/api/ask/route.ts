import { createClient } from "@supabase/supabase-js";
import { NextResponse } from "next/server";
import { answer, configured, MAX_HISTORY, MAX_QUESTION, type Exchange } from "@/lib/ask/answer";
import type { AskContext } from "@/lib/ask/toolkit";

/**
 * Ask The Tape: a subscriber's question, answered from the site's own pages.
 *
 * Three things have to be true before a question reaches the model, and each
 * is decided somewhere this file cannot overrule:
 *
 *   1. The asker is a subscriber. The database says so, to the asker's own
 *      token, inside `ask_spend`.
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
const MAX_BODY = 16 * 1024;

const PRIVATE = { "Cache-Control": "private, no-store" };

function say(body: Record<string, unknown>, status = 200) {
  return NextResponse.json({ limit: DAILY, ...body }, { status, headers: PRIVATE });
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

  const spent = await supabase.rpc("ask_spend", { day_limit: DAILY });
  if (spent.error || typeof spent.data !== "number") return say({ error: "off" }, 503);
  if (spent.data === -2) return say({ error: "subscribers" }, 403);
  if (spent.data === -1) return say({ error: "limit", used: DAILY }, 429);
  const used = spent.data;

  const context: AskContext = {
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
    return say({ error: result.reason, used }, result.reason === "refused" ? 200 : 502);
  }
  return say({ answer: result.answer, used });
}
