import "server-only";
import Anthropic from "@anthropic-ai/sdk";
import { SITE_NAME } from "@/lib/copy";
import { TABS } from "@/lib/nav";
import { TOOLS } from "./tools";
import { failed, problems, type AskContext } from "./toolkit";

/**
 * One question, answered from the site's own pages.
 *
 * The model is given the lookups in tools.ts and nothing else: no web, no
 * memory, no knowledge it is allowed to lean on for a figure. It reads what
 * the pages hold for the last close and says so, with a link to the page each
 * part came from, so the answer is a way into the site and not a substitute
 * for it.
 *
 * The small model, on purpose. The work is choosing a lookup and reading a
 * screenful of JSON back in plain words, and a question costs a fraction of a
 * cent on it. The limits below are there so that stays true whatever is asked.
 */
const MODEL = "claude-haiku-5-5";
/** Lookups-then-answer rounds before the question is given up on. */
const MAX_ROUNDS = 8;
const MAX_TOKENS = 2500;
export const MAX_QUESTION = 400;
/** Earlier exchanges sent back with a follow-up, newest last. */
export const MAX_HISTORY = 3;
const MAX_HISTORY_CHARS = 1800;

export interface Exchange { question: string; answer: string }

export type AskResult =
  | { ok: true; answer: string; lookups: string[] }
  | { ok: false; reason: "refused" | "failed" | "too_long"; detail?: string };

/** The site's map, so an answer can send the reader to the right page. */
function siteMap(): string {
  const lines: string[] = [];
  for (const tab of TABS) {
    for (const page of tab.pages) {
      lines.push(`${page.href} | ${page.label}: ${page.blurb}`);
      for (const view of page.views ?? []) lines.push(`${view.href} | ${view.label}: ${view.blurb}`);
    }
  }
  return lines.join("\n");
}

/** Fixed for the life of the build, so the model's reading of it is cached
 *  between questions. Nothing that changes by the day or the reader goes in. */
const SYSTEM = [
  `You answer questions for subscribers of ${SITE_NAME}, an end-of-day screening and `
  + "market-analytics site for US stocks. It finds companies whose price is forming or leaving "
  + "a base, ranks every stock by relative strength, and publishes what the market did around "
  + "them after each close.",

  "How to answer:\n"
  + "- Use the lookups for every figure. Do not state a price, a rating, a count or a date from "
  + "memory. If the lookups do not have it, say the site does not carry it.\n"
  + "- Everything is from the last completed session, not live. Say which session once, near "
  + "the top, in words such as \"As of the Dec 8 close\".\n"
  + "- Be brief: a sentence or two that answers the question, then a short list where a list "
  + "helps (at most ten items), then where to look next on the site.\n"
  + "- Write a ticker as a link to its page, like [NVDA](/stocks/NVDA). Link the site page each "
  + "part of the answer came from, using only paths from the lookups or the site map below. "
  + "Never link outside the site.\n"
  + "- Plain text with short paragraphs, hyphen bullets, **bold** for a handful of key figures, "
  + "and links. No headings, no tables, no code.\n"
  + "- A stock on a screen matches a shape. That is a description, not a prediction. Never tell "
  + "the reader what to buy, sell or hold, and do not give price targets. Asked for advice, "
  + "give what the data shows and say in one short sentence that it is not a recommendation.\n"
  + "- Only answer about markets, stocks and this site. For anything else, say in one sentence "
  + "what you can help with here.\n"
  + "- If a question is ambiguous, answer the most likely reading and say which you took.",

  "Where to look. The site carries all of this, and a good answer usually draws on more than "
  + "one lookup:\n"
  + "- one company: get_stock, which includes the subscriber's levels, analyst targets, rating "
  + "changes, hedge funds holding it, earnings moves, base history, gamma, option volume, "
  + "buyback, filings and share-supply dates; then get_filings or get_buybacks for more\n"
  + "- themes and niches (uranium, quantum, AI power, drones, rare earths, GLP-1...): get_series; "
  + "industries: top_stocks or get_groups (one_group); group strength, rotation, leadership "
  + "layers, early leaders: get_groups\n"
  + "- hedge funds (13F): get_hedge_funds; members of the House: get_congress; company insiders "
  + "(Form 4): get_insiders; buybacks: get_buybacks; filings, offerings, stakes, deals, "
  + "takeovers, lock-ups: get_filings; analyst upgrades and support or resistance boards: "
  + "get_levels_and_ratings\n"
  + "- options (unusual volume, gamma, high IV, squeezes, opening gaps): get_options_activity\n"
  + "- what is coming (earnings, dividends, splits, index changes, CPI and FOMC, lock-ups and "
  + "buyback windows): get_calendar; reporting now: get_earnings\n"
  + "- the market: get_edition and get_market_context; rates, futures positioning, seasonality: "
  + "get_macro; ETFs and index levels: get_etfs; headlines and heavy volume: get_news; screens: "
  + "list_screens and get_screen; whether a screen has worked: get_track_record; the screener's "
  + "presets (value, growth, under 2.5x sales, the next Intel, insiders buying the dip, small caps insiders are buying, squeeze "
  + "setups...), its gold stars, and any screen a reader describes in numbers (\"best stocks under "
  + "2.5x sales\", \"profitable semis growing 30%\", \"cheap stocks insiders are buying\"): get_screener, "
  + "narrowed with its filters and ranked with sort_by; for \"best\" rank by RS unless asked otherwise, "
  + "say what you ranked by, then check the top few with get_stock\n"
  + "- the reader's own stocks (\"my stocks\", \"my list\", \"my watchlist\"): get_my_watchlist, "
  + "then get_stock on the ones that need more\n"
  + "When a question is about a stock or a theme, check the angles that bear on it (insiders, "
  + "funds, Congress, buybacks, filings, options, the calendar) rather than stopping at the "
  + "first answer, and say which you checked.",

  "Terms the site uses: RS or relative-strength rating is a 1 to 99 rank of a stock's "
  + "performance against every other stock; \"leading\" means a high rating. A pivot is the "
  + "price a base would have to clear. A screen's stages run from forming to breakout.",

  `The site map, as path | name: what it is.\n${siteMap()}\n/stocks/SYMBOL | a stock's own page\n`
  + "/etfs/SYMBOL | a fund's own page\n/watchlist | the reader's watchlist\n/alerts | the reader's alerts",
].join("\n\n");

const TOOL_DEFINITIONS: Anthropic.Tool[] = TOOLS.map((tool) => ({
  name: tool.name,
  description: tool.description,
  input_schema: tool.inputSchema as unknown as Anthropic.Tool.InputSchema,
}));

async function runTool(name: string, input: unknown, context: AskContext): Promise<{ text: string; isError: boolean }> {
  const tool = TOOLS.find((t) => t.name === name);
  if (!tool) return { text: `There is no lookup called "${name}".`, isError: true };
  const args = typeof input === "object" && input !== null && !Array.isArray(input)
    ? (input as Record<string, unknown>) : {};
  const wrong = problems(tool.inputSchema, args);
  let result;
  try {
    result = wrong ? failed(wrong) : await tool.run(args, context);
  } catch {
    // A lookup that threw is told to the model as a lookup that failed. The
    // reason stays here: it could name a file or a path.
    result = failed(`The ${name} lookup could not be read just now.`);
  }
  return { text: result.content.map((c) => c.text).join("\n"), isError: Boolean(result.isError) };
}

export function configured(): boolean {
  return Boolean(process.env.ANTHROPIC_API_KEY);
}

/** Said after the instructions when the asker has a free account. */
const FREE_READER =
  "This reader has a free account, not a subscription. The lookups show them the free parts of the "
  + "site; where one comes back locked or with only a first few names, answer from what is free, and "
  + "say in one short line at the end that the full list (or the paid detail) comes with a "
  + "subscription, linking [the plans](/settings). Do not guess at what a locked list holds.";

export async function answer(question: string, history: Exchange[], context: AskContext): Promise<AskResult> {
  const client = new Anthropic({ maxRetries: 1, timeout: 40_000 });
  const messages: Anthropic.MessageParam[] = [];
  for (const turn of history.slice(-MAX_HISTORY)) {
    messages.push({ role: "user", content: turn.question.slice(0, MAX_QUESTION) });
    messages.push({ role: "assistant", content: turn.answer.slice(0, MAX_HISTORY_CHARS) });
  }
  messages.push({ role: "user", content: question });
  const lookups: string[] = [];

  try {
    for (let round = 0; round < MAX_ROUNDS; round += 1) {
      const response = await client.messages.create({
        model: MODEL,
        max_tokens: MAX_TOKENS,
        // The instructions and the lookups are the same for every question,
        // so they are read once and reused.
        system: [{ type: "text", text: SYSTEM, cache_control: { type: "ephemeral" } },
                 ...(context.subscriber === false ? [{ type: "text" as const, text: FREE_READER }] : [])],
        tools: TOOL_DEFINITIONS,
        messages,
      });

      if (response.stop_reason === "refusal") return { ok: false, reason: "refused" };

      const calls = response.content.filter(
        (block): block is Anthropic.ToolUseBlock => block.type === "tool_use");
      if (response.stop_reason !== "tool_use" || calls.length === 0) {
        const text = response.content
          .filter((block): block is Anthropic.TextBlock => block.type === "text")
          .map((block) => block.text).join("\n").trim();
        if (response.stop_reason === "max_tokens" && !text) return { ok: false, reason: "too_long" };
        return text ? { ok: true, answer: text, lookups } : { ok: false, reason: "failed", detail: "empty" };
      }

      messages.push({ role: "assistant", content: response.content });
      // Every call in the turn is answered in one message, in the order asked.
      const results: Anthropic.ToolResultBlockParam[] = await Promise.all(calls.map(async (call) => {
        lookups.push(call.name);
        const outcome = await runTool(call.name, call.input, context);
        return { type: "tool_result" as const, tool_use_id: call.id, content: outcome.text,
                 is_error: outcome.isError || undefined };
      }));
      messages.push({ role: "user", content: results });
    }
    return { ok: false, reason: "too_long" };
  } catch (error) {
    if (error instanceof Anthropic.AuthenticationError) return { ok: false, reason: "failed", detail: "key" };
    if (error instanceof Anthropic.RateLimitError) return { ok: false, reason: "failed", detail: "busy" };
    if (error instanceof Anthropic.APIError) return { ok: false, reason: "failed", detail: `api ${error.status ?? ""}`.trim() };
    return { ok: false, reason: "failed", detail: "network" };
  }
}
