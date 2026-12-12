import "server-only";
import {
  getAnalysts, getBoard, getBuybacks, getDealerGamma, getBreadth, getEarnings, getEdition, getEditions, getFilings,
  getIndexes, getMarketContext, getMeta, getRadar, getScreen, getSearchIndex, getStock,
} from "@/lib/data";
import { SITE_NAME } from "@/lib/copy";
import { getSector, listSectors, readLayer, rotationBoard } from "@/lib/sectors";
import { readReporters } from "./note";
import { failed, type Tool, type ToolResult } from "./toolkit";

/**
 * What the Ask box can look up.
 *
 * Every lookup reads the published tree through the same loaders the pages
 * use. Where a page keeps part of itself for subscribers, the lookup asks for
 * the subscriber's copy through the asker's own token, the way the page does,
 * and falls back to the public sample when the database says no. So nothing
 * here decides who is entitled to what, and nothing here could widen it.
 *
 * The answers are written for a model to read, which means small. A stock's
 * page is two megabytes of bars and averages; its answer here is a
 * screenful. Each answer says what day it is for, what its numbers are
 * measured in, and the caveats the page itself carries.
 */

/** Pages are named by their path on this site: the answer is read on the
 *  site, and a link in it should stay there. */
const SITE = "";

/** The most text one answer may carry. A model's context is the reader. */
const MAX_CHARS = 14_000;

const SYMBOL = "^[A-Za-z][A-Za-z.\\-]{0,7}$";
const DAY = "^\\d{4}-\\d{2}-\\d{2}$";

type Loose = Record<string, unknown>;

function obj(value: unknown): Loose {
  return typeof value === "object" && value !== null && !Array.isArray(value) ? (value as Loose) : {};
}

function arr(value: unknown): Loose[] {
  return Array.isArray(value) ? (value as Loose[]) : [];
}

/** A number to a sensible few places; anything else untouched. */
function n(value: unknown, places = 2): unknown {
  if (typeof value !== "number" || !Number.isFinite(value)) return value ?? null;
  const scale = 10 ** places;
  return Math.round(value * scale) / scale;
}

function pick(source: unknown, keys: string[], places = 2): Loose {
  const from = obj(source);
  const out: Loose = {};
  for (const key of keys) {
    if (from[key] !== undefined && from[key] !== null) out[key] = n(from[key], places);
  }
  return out;
}

function clip(text: unknown, limit: number): string {
  const line = String(text ?? "");
  return line.length > limit ? `${line.slice(0, limit - 1).trimEnd()}…` : line;
}

/** One top-level key a line, each value compact. Valid JSON, a third the
 *  size of an indented dump, and a person can still find their place in it. */
function render(payload: Loose): string {
  const lines = Object.entries(payload)
    .filter(([, value]) => value !== undefined)
    .map(([key, value]) => `${JSON.stringify(key)}: ${JSON.stringify(value)}`);
  return `{\n${lines.join(",\n")}\n}`;
}

/** An answer. One too long to send is not cut off part-way, which would hand
 *  the model broken JSON to guess at: it is replaced by a short answer saying
 *  how to ask for less. */
function say(payload: Loose, askForLess = "Ask a narrower question."): ToolResult {
  const text = render(payload);
  if (text.length <= MAX_CHARS) return { content: [{ type: "text", text }] };
  return {
    content: [{ type: "text", text: render({
      as_of: payload.as_of, notes: payload.notes,
      too_long: `This answer came to ${text.length.toLocaleString()} characters, over the `
                + `${MAX_CHARS.toLocaleString()} one lookup returns. ${askForLess}`,
      page: payload.page,
    }) }],
  };
}

/** The caveats every answer carries, in the site's own words. */
function standing(): Loose {
  const meta = getMeta();
  const notes = [
    "End-of-day data from the last completed session, not live prices.",
    "A stock on a screen matches a shape. That is a description, not a prediction, and nothing here is investment advice.",
  ];
  if (meta?.data_source === "synthetic_demo") {
    notes.unshift("DEMO DATA: this build is a fixture. Tickers, names and prices are invented.");
  }
  return { as_of: meta?.as_of ?? null, notes };
}

function noTree(): ToolResult {
  return failed("The Tape has no published edition to read at the moment.");
}

// ---------------------------------------------------------------- edition

const getEditionTool: Tool = {
  name: "get_edition",
  title: "The day's edition",
  description:
    "The Tape's nightly edition for one session: the one-word read of the market and the "
    + "sentence behind it, the checks it rests on, breadth, which groups lead, how many names "
    + "are on each screen, and the source report (which data sources answered that night and "
    + "which are stale). Call this first to learn what day the data is for. Without a date it "
    + "returns the newest edition.",
  inputSchema: {
    type: "object",
    properties: {
      date: { type: "string", pattern: DAY, maxLength: 10,
              description: "A session date as YYYY-MM-DD. Omit for the newest edition." },
    },
    additionalProperties: false,
  },
  run(args) {
    const meta = getMeta();
    if (!meta) return noTree();
    const wanted = typeof args.date === "string" ? args.date : meta.as_of;
    const edition = getEdition(wanted);
    if (!edition) {
      const dates = (getEditions()?.editions ?? []).slice(0, 12).map((e) => e.date);
      return failed(`No edition for ${wanted}. Recent editions: ${dates.join(", ") || "none"}.`);
    }
    const newest = wanted === meta.as_of;
    return say({
      ...standing(),
      edition: edition.date,
      read: edition.headline,
      why: edition.blurb,
      checks: edition.checks,
      indexes: arr(edition.indexes).map((r) => pick(r, ["symbol", "close", "vs_200_pct", "above_200"])),
      breadth: edition.breadth.map((b) => ({ label: b.label, value: n(b.value, 1), unit: b.unit })),
      leadership: edition.radar
        ? { label: edition.radar.label, detail: edition.radar.sub,
            leading: edition.radar.leaders, weakest: edition.radar.weakest }
        : null,
      screens: arr(edition.screens).map((s) => ({ key: s.key, name: s.name, names_on_it: s.total })),
      universe: edition.universe ?? meta.universe_count,
      older_edition: edition.older,
      // Only the newest edition has a source report: it describes the run
      // that built the tree being read.
      sources: newest
        ? arr(meta.sources).map((s) => ({ source: s.label, from: s.from, status: s.status,
                                          detail: s.detail, covers: s.as_of }))
        : undefined,
      generated_at: newest ? meta.generated_at : undefined,
      page: `${SITE}/`,
    });
  },
};

// ---------------------------------------------------------------- screens

function setupRow(row: Loose): Loose {
  const out = pick(row, ["symbol", "name", "stage", "pivot", "close", "now_vs_pivot_pct", "rs_rating",
                         "base_weeks", "base_depth_pct", "breakout_date", "sessions_since_breakout",
                         "rvol", "industry", "sp500", "nights"]);
  const flags = Array.isArray(row.flags) ? row.flags : [];
  if (flags.length) out.flags = flags;
  const next = obj(row.catalysts).next_earnings_date;
  if (next) out.next_earnings = next;
  const criteria = obj(row.criteria);
  if (criteria.total) out.criteria_met = `${criteria.met} of ${criteria.total}`;
  return out;
}

const listScreensTool: Tool = {
  name: "list_screens",
  title: "The screens",
  description:
    "Every screen The Tape runs, with its key, what shape it looks for, which way it reads "
    + "(long or short), and how many names are on it at each stage tonight. Use the key with "
    + "get_screen, which returns the names.",
  inputSchema: { type: "object", properties: {}, additionalProperties: false },
  run() {
    const meta = getMeta();
    if (!meta) return noTree();
    return say({
      ...standing(),
      screens: meta.screens.map((s) => {
        const file = getScreen(s.key);
        return {
          key: s.key, name: s.name, direction: file?.direction ?? "long",
          looks_for: clip(file?.description, 260),
          names_on_it: s.total, by_stage: s.stages,
          page: `${SITE}/stocks/setups/${s.key}`,
        };
      }),
    });
  },
};

/** The most names one stage of a screen returns. The page has the rest. */
const STAGE_ROWS = 40;

const getScreenTool: Tool = {
  name: "get_screen",
  title: "One screen",
  description:
"One screen: the names on it, each with its stage, pivot (the price it would have to "
    + "clear), last close, distance from the pivot in percent, relative-strength rating "
    + "(1-99), base length and depth, and breakout date where it has broken out. Also the "
    + "true count at every stage. A screen can hold hundreds of names, so ask for one stage "
    + "at a time. Get the key from list_screens.",
  inputSchema: {
    type: "object",
    properties: {
      screen: { type: "string", pattern: "^[a-z][a-z0-9_]{1,39}$", maxLength: 40,
                description: "A screen key from list_screens, for example vcp or blue_sky." },
      stage: { type: "string", pattern: "^[a-z][a-z0-9_]{1,39}$", maxLength: 40,
               description: "Only this stage, for example forming or fresh_breakout. Omit for all." },
    },
    required: ["screen"],
    additionalProperties: false,
  },
  async run(args, context) {
    const meta = getMeta();
    if (!meta) return noTree();
    const keys = meta.screens.map((s) => s.key);
    const key = String(args.screen);
    // Checked against the list, not just the pattern: the key becomes part
    // of a file name.
    if (!keys.includes(key)) return failed(`No screen "${key}". The screens are: ${keys.join(", ")}.`);
    const published = getScreen(key);
    if (!published) return failed(`The screen "${key}" has no published file tonight.`);
    // The published file is the sample. The whole screen is the subscriber's.
    const whole = published.gated ? obj(await context.gated(`screens/${key}.json`)) : {};
    const full = Boolean(whole.setups);
    const file = full ? { ...published, setups: whole.setups as typeof published.setups } : published;
    const stages = Object.keys(file.stage_counts);
    const only = typeof args.stage === "string" ? args.stage : null;
    if (only && !stages.includes(only)) {
      return failed(`"${key}" has no stage "${only}". Its stages are: ${stages.join(", ")}.`);
    }
    const locked = new Set(full ? [] : file.locked_stages ?? []);
    let shown = 0;
    const byStage = stages.filter((s) => !only || s === only).map((stage) => {
      const rows = arr(file.setups[stage]).slice(0, STAGE_ROWS).map(setupRow);
      shown += rows.length;
      return {
        stage, label: file.stage_labels[stage], meaning: file.stage_help[stage],
        names_at_this_stage: file.stage_counts[stage],
        shown_here: rows.length,
        not_shown: locked.has(stage)
          ? "This stage could not be read just now."
          : (file.stage_counts[stage] > rows.length
            ? `The first ${rows.length} of ${file.stage_counts[stage]}. The page has them all.` : undefined),
        rows,
      };
    });
    return say({
      ...standing(),
      screen: file.screen, name: file.name, direction: file.direction ?? "long",
      looks_for: file.description,
      names_on_it: file.total, shown_here: shown,
      units: "pivot and close in dollars; now_vs_pivot_pct, base_depth_pct in percent; base_weeks in weeks; rvol is volume against its own average; rs_rating is a 1-99 rank.",
      stages: byStage,
      page: `${SITE}/stocks/setups/${file.screen}`,
    }, `Ask for one stage at a time with the "stage" argument: ${stages.join(", ")}.`);
  },
};

// ------------------------------------------------------------------ stock

const getStockTool: Tool = {
  name: "get_stock",
  title: "One company",
  description:
    "The Tape's public page for one US-listed company, trimmed: what it is, its "
    + "relative-strength rating, the setup it is in (stage, pivot, base) or why it is on no "
    + "screen, support and resistance, its coming dated events, the move options price into "
    + "its next report with the night that was read, the read of its last filed quarter, "
    + "short interest and short volume, the options read, trades by members of the House, "
    + "and signals from the overnight market sweep. Sections this lookup leaves out are named "
    + "under more_on_its_page: send the reader to the stock's page for those. Daily bars are "
    + "left out unless you ask for them.",
  inputSchema: {
    type: "object",
    properties: {
      symbol: { type: "string", pattern: SYMBOL, maxLength: 8,
                description: "A ticker, for example NVDA or BRK.B. Use search_stocks to find one." },
      bars: { type: "integer", minimum: 0, maximum: 60,
              description: "How many of the latest daily bars to include, 0 to 60. Default 0." },
    },
    required: ["symbol"],
    additionalProperties: false,
  },
  run(args) {
    if (!getMeta()) return noTree();
    const symbol = String(args.symbol).toUpperCase();
    const stock = getStock(symbol);
    if (!stock) {
      return failed(`${symbol} is not in The Tape's universe (liquid US-listed companies). `
                    + "Use search_stocks to look for it by name.");
    }
    const loose = stock as unknown as Loose;
    const last = stock.bars[stock.bars.length - 1];
    const prev = stock.bars[stock.bars.length - 2];

    const setup = obj(loose.primary_setup);
    const others = arr(loose.setups).map((s) => s.screen).filter((s) => s !== setup.screen);

    const priced = obj(loose.earnings_priced);
    const fundamentals = obj(loose.fundamentals);
    const quarter = obj(fundamentals.quarterly);
    const options = obj(loose.options_read);

    const withheld: string[] = [];
    if (loose.gamma_gated) withheld.push("gamma by strike");
    if (loose.forecast_gated) withheld.push("analyst forecasts");
    if (loose.holders_gated) withheld.push("which tracked funds hold it");
    if (loose.earnings_moves_gated) withheld.push("its dated earnings moves");
    if (loose.xray_gated) withheld.push("its full base history");
    if (loose.levels_gated) withheld.push("support, resistance and anchored VWAPs");
    if (loose.options_gated) withheld.push("the options read");

    const wantBars = typeof args.bars === "number" ? args.bars : 0;

    return say({
      ...standing(),
      symbol: stock.symbol, name: stock.name, industry: stock.industry, themes: stock.themes,
      market_cap: n(loose.market_cap, 0), in_sp500: loose.sp500 ?? undefined,
      rs_rating: stock.rs_rating, rs_change_1m: n(loose.rs_change_m1, 0),
      last_session: last
        ? { date: last.time, close: n(last.close), volume: last.volume,
            change_pct: prev ? n(100 * (last.close / prev.close - 1)) : null }
        : null,
      range_52w: pick(loose.range_52w, ["low", "high"]),
      setup: setup.screen
        ? { ...setupRow(setup), screen: setup.screen,
            also_on: others.length ? others : undefined }
        : null,
      why_on_no_screen: setup.screen
        ? undefined
        : arr(loose.structure_check).map((c) => ({ check: c.label, met: c.met, detail: c.detail })),
      // Absent, not empty, on a page whose levels are the subscriber's: an
      // object of nulls would read as "this stock has no support".
      levels: loose.levels_gated ? undefined : {
        ...pick(loose.levels, ["atr"]),
        support: pick(obj(loose.levels).support, ["price", "touches"]),
        resistance: pick(obj(loose.levels).resistance, ["price", "touches"]),
        note: "Prices tested three or more times in the last 120 sessions. Where they sit, not a forecast. atr is the average daily range in dollars.",
      },
      against_its_industry: pick(loose.leadership, ["label", "vs", "rs21", "rs63", "rs126"]),
      coming: arr(loose.catalyst_roadmap).slice(0, 5).map((e) => ({
        ...pick(e, ["date", "type_label", "confirmed", "days_until", "priced_move_pct", "priced_read_on"]),
        title: clip(e.title, 90),
        priced_move_is_stale: e.priced_stale ? true : undefined,
      })),
      options_price_into_next_report: priced.implied_pct
        ? { ...pick(priced, ["report_date", "hour", "expiry", "implied_pct"]),
            read_on: priced.d ?? null, stale: Boolean(priced.stale),
            note: "The at-the-money straddle as a percent of price, either way. From the Market Desk; an options reading, not a call on the stock." }
        : null,
      last_priced_move: pick(loose.earnings_priced_last, ["report_date", "implied_pct", "realised_pct", "inside"]),
      last_filed_quarter: quarter.takeaway
        ? { takeaway: quarter.takeaway, verdict: quarter.verdict,
            report_date: quarter.report_date ?? null,
            covers_reported_quarter: quarter.covers ?? null,
            quarter_ended: obj(quarter.glance).end ?? null,
            points: arr(quarter.flags).slice(0, 5).map((f) => f.text),
            note: "Built by fixed rules from the company's 10-Q figures." }
        : null,
      fundamentals_ttm: pick(fundamentals, ["period_end", "revenue_ttm", "revenue_growth", "gross_margin",
                                            "op_margin", "net_margin", "fcf_ttm", "price_to_sales",
                                            "price_to_earnings"], 3),
      short_interest: loose.short_interest
        ? { ...pick(loose.short_interest, ["settlement", "shares", "chg_pct", "days_to_cover"]),
            note: "FINRA, published twice a month. Present only for names the Market Desk flagged." }
        : null,
      short_volume: loose.short_volume
        ? { ...pick(loose.short_volume, ["ratio", "ratio_20d", "sessions", "d"], 3),
            note: "Share of the session's volume marked short (0.44 = 44%), against its 20-session mean. Market makers hedging count, so about half is ordinary." }
        : null,
      options_read: options.d
        ? { ...pick(options, ["iv30", "iv_rank", "exp_move_pct", "exp_move_expiry", "pc_oi", "pc_vol",
                              "call_wall", "put_wall", "max_pain"]),
            read_on: options.d, stale: Boolean(options.stale),
            note: "From the Market Desk. iv30 and exp_move_pct in percent; iv_rank is null until 20 reads exist." }
        : null,
      tracked_funds_holding: pick(loose.holders, ["n", "new", "added", "trimmed", "sold", "period"]),
      house_members_trades: Array.isArray(loose.congress)
        ? arr(loose.congress).slice(0, 6).map((t) => pick(t, ["member", "district", "type", "owner", "traded",
                                                              "filed", "amount_low", "amount_high"], 0))
        : undefined,
      insiders: loose.insiders
        ? pick(loose.insiders, ["window_days", "buys", "sells", "buy_value", "sell_value"], 0)
        : null,
      overnight_brief_line: obj(loose.desk_story).text
        ? { text: clip(obj(loose.desk_story).text, 280), read_on: obj(loose.desk_story).d ?? null,
            stale: Boolean(obj(loose.desk_story).stale),
            note: "The one sentence the Market Desk's brief led this name with. Absent when its brief did not rank the name." }
        : null,
      overnight_sweep_signals: arr(loose.desk_signals).slice(0, 6).map((s) => ({
        ...pick(s, ["as_of", "source", "reason"]),
        detail: clip(s.detail, 120),
        track_record: obj(s.track).read || undefined,
      })),
      headlines: arr(loose.news).slice(0, 4).map((h) => ({
        when: String(h.published_at ?? "").slice(0, 10), title: clip(h.title, 140), publisher: h.publisher,
      })),
      more_on_its_page: withheld.length ? withheld : undefined,
      bars: wantBars > 0
        ? { format: ["date", "open", "high", "low", "close", "volume"],
            rows: stock.bars.slice(-wantBars).map((b) => [b.time, b.open, b.high, b.low, b.close, b.volume]) }
        : undefined,
      page: `${SITE}/stocks/${stock.symbol}`,
    }, "Ask again with fewer bars.");
  },
};

// --------------------------------------------------------------- earnings

const getEarningsTool: Tool = {
  name: "get_earnings",
  title: "Earnings",
  description:
    "Who has just reported and how the price took it (read twice a day, about 9:20am and "
    + "6:00pm New York, so newer than the rest of the data), how earlier reactions held up "
    + "over a full session, the move options price into the coming reports with the night "
    + "each was read, how often priced moves have held, and the newest reads of filed "
    + "quarters. Moves are percent; reaction prices are delayed quotes read once.",
  inputSchema: { type: "object", properties: {}, additionalProperties: false },
  async run() {
    if (!getMeta()) return noTree();
    const file = getEarnings();
    const note = await readReporters();
    const priced = obj(file?.priced);
    return say({
      ...standing(),
      reported: {
        day: note.date,
        is_today_in_new_york: note.date !== null && note.date === note.today,
        note: "Delayed quotes read once at read_at (New York time): before and after the bell they are quotes in thin trading, not the session's move. Figures against estimates are as first published. The companies named are the largest and most followed of the day's reporters, not all of them.",
        rows: note.rows.map((r) => pick(r, ["symbol", "name", "move", "when", "implied", "eps", "estimate",
                                            "surprise_pct", "revenue", "revenue_estimate",
                                            "revenue_surprise_pct", "read_at"])),
      },
      settled: {
        note: "A report before the bell settles in that day's session, one after it in the next day's, close to close. inside means the session move was no larger than options had priced.",
        rows: note.settled.slice(0, 15).map((r) => pick(r, ["symbol", "name", "reported", "when", "first_move",
                                                            "session_move", "settled_on", "implied", "inside"])),
      },
      priced_into_coming_reports: {
        note: "implied_pct is the at-the-money straddle at the first expiry after the report, as a percent of price. d is the night it was read; stale means that read is older than it should be. From the Market Desk.",
        rows: arr(priced.upcoming).slice(0, 25).map((r) => pick(r, ["ticker", "report_date", "hour", "implied_pct",
                                                                    "hist_avg_pct", "ratio", "d", "stale"])),
        record: pick(priced.tally, ["n", "inside_pct", "mean_ratio"]),
      },
      reads_of_filed_quarters: arr(file?.reads).slice(0, 6).map((r) => ({
        symbol: r.symbol, name: r.name, report_date: r.report_date,
        takeaway: r.takeaway, verdict: r.verdict,
      })),
      page: `${SITE}/stocks/earnings`,
    });
  },
};

// ---------------------------------------------------------------- context

/** context.json keys this file names itself; anything else the pipeline adds
 *  later is passed through as it stands, so a new reading shows up here the
 *  night it is published. */
const CONTEXT_KNOWN = new Set(["as_of", "put_call", "regime", "earnings_priced", "events_crossing", "source"]);

const getMarketContextTool: Tool = {
  name: "get_market_context",
  title: "The market's state",
  description:
    "The state of the US market behind the screens: the indexes against their 200-day "
    + "averages, breadth (how much of the universe is above its averages, at highs, breaking "
    + "out) against a day and a week ago, which groups lead, put/call ratios, the Market "
    + "Desk's regime label, scheduled macro releases in the next five sessions, and dealer "
    + "gamma for the index and sector funds with the night it was read.",
  inputSchema: { type: "object", properties: {}, additionalProperties: false },
  run() {
    if (!getMeta()) return noTree();
    const indexes = getIndexes();
    const context = obj(getMarketContext());
    const radar = obj(getRadar());
    const gamma = getDealerGamma();
    const extra: Loose = {};
    for (const [key, value] of Object.entries(context)) {
      if (!CONTEXT_KNOWN.has(key) && value !== null) extra[key] = value;
    }
    return say({
      ...standing(),
      indexes: {
        note: indexes?.regime?.note ?? null,
        rows: arr(indexes?.rows).map((r) => pick(r, ["symbol", "name", "close", "change_pct", "vs_50_pct",
                                                     "vs_200_pct", "above_200", "from_high_pct"])),
      },
      breadth: arr(getBreadth()?.cards).map((c) => ({
        ...pick(c, ["label", "value", "unit", "prior_day", "week_ago"], 1),
        note: clip(c.note, 140) || undefined,
      })),
      leadership: radar.label ? { label: radar.label, detail: radar.sub } : null,
      put_call: context.put_call ?? null,
      regime: context.regime ?? null,
      macro_releases_next_five_sessions: arr(context.events_crossing),
      ...extra,
      dealer_gamma: gamma
        ? { read_on: gamma.read_on, stale: gamma.stale,
            note: "The Market Desk's reading on the usual convention that dealers are long calls and short puts, which is an assumption and is not in the data. net is dollars per 1% move.",
            index: gamma.index.map((r) => pick(r, ["symbol", "label", "spot", "net", "regime", "flip",
                                                   "flip_pct", "call_wall", "put_wall"])),
            sectors: gamma.sectors.map((r) => pick(r, ["symbol", "label", "net", "regime"])) }
        : null,
      pages: [`${SITE}/markets/breadth`, `${SITE}/stocks/options/gamma`],
    });
  },
};

// ----------------------------------------------------------------- search

const searchStocksTool: Tool = {
  name: "search_stocks",
  title: "Find a company",
  description:
    "Find companies in The Tape's universe by ticker, name or industry. Returns the best "
    + "matches with ticker, name, industry, relative-strength rating (1-99), last close and "
    + "that session's change in percent. Use the ticker with get_stock.",
  inputSchema: {
    type: "object",
    properties: {
      query: { type: "string", maxLength: 40,
               description: "A ticker, part of a company name, or an industry." },
      limit: { type: "integer", minimum: 1, maximum: 25, description: "How many to return. Default 10." },
    },
    required: ["query"],
    additionalProperties: false,
  },
  run(args) {
    if (!getMeta()) return noTree();
    const needle = String(args.query).trim().toLowerCase();
    if (!needle) return failed("Give a ticker, part of a name, or an industry to search for.");
    const limit = typeof args.limit === "number" ? args.limit : 10;
    // Ranked the way the site's own search is: the exact ticker, tickers
    // that start with it, names that start with it, names that contain it,
    // then industries.
    const scored: { score: number; row: ReturnType<typeof getSearchIndex>[number] }[] = [];
    for (const row of getSearchIndex()) {
      const symbol = row.symbol.toLowerCase();
      const name = row.name.toLowerCase();
      const score = symbol === needle ? 0
        : symbol.startsWith(needle) ? 1
        : name.startsWith(needle) ? 2
        : name.includes(needle) ? 3
        : row.industry.toLowerCase().includes(needle) ? 4 : -1;
      if (score >= 0) scored.push({ score, row });
    }
    const rs = (v: number | string) => (typeof v === "number" ? v : -1);
    scored.sort((a, b) => a.score - b.score || rs(b.row.rs_rating) - rs(a.row.rs_rating));
    return say({
      ...standing(),
      query: needle, matches: scored.length,
      rows: scored.slice(0, limit).map(({ row }) => ({
        symbol: row.symbol, name: row.name, industry: row.industry, rs_rating: row.rs_rating,
        close: n(row.close), change_pct: n(row.change_pct),
      })),
    });
  },
};

// ------------------------------------------------------------------ groups

const topStocksTool: Tool = {
  name: "top_stocks",
  title: "The strongest names in a group",
  description:
    "The stocks in one industry or theme, strongest first by relative-strength rating "
    + "(1-99, the stock's performance ranked against every other stock). Use it for "
    + "questions like \"top semiconductor stocks\" or \"which software names are leading\". "
    + "Give a word from the industry or theme name, for example semiconductor, software, "
    + "bank, gold. Returns each name with its rating, last close, the session's change, "
    + "the screens it is on and where it sits against its own industry, plus the "
    + "industries that matched so you can narrow it.",
  inputSchema: {
    type: "object",
    properties: {
      group: { type: "string", maxLength: 40,
               description: "A word or two from an industry or theme name." },
      min_rs: { type: "integer", minimum: 1, maximum: 99,
                description: "Only names rated at least this. Omit for all." },
      limit: { type: "integer", minimum: 1, maximum: 30, description: "How many to return. Default 15." },
    },
    required: ["group"],
    additionalProperties: false,
  },
  run(args) {
    if (!getMeta()) return noTree();
    const words = String(args.group).toLowerCase().split(/\s+/).filter(Boolean);
    if (!words.length) return failed("Give a word from an industry or theme name.");
    const floor = typeof args.min_rs === "number" ? args.min_rs : 0;
    const limit = typeof args.limit === "number" ? args.limit : 15;
    const rs = (v: number | string) => (typeof v === "number" ? v : -1);
    // A plural asks for the same group: "semiconductors" finds "Semiconductor".
    const stems = words.map((w) => (w.length > 4 && w.endsWith("s") ? w.slice(0, -1) : w));
    const rows = getSearchIndex().filter((row) => {
      const hay = `${row.industry} ${(row.themes ?? []).join(" ")}`.toLowerCase();
      return stems.every((w) => hay.includes(w)) && rs(row.rs_rating) >= floor;
    });
    if (!rows.length) {
      return failed(`No industry or theme matches "${args.group}". For a niche such as uranium, quantum or drones, `
        + "use get_series. Otherwise try one word, such as semiconductor or bank, "
        + "or use search_stocks to find a company and read its industry.");
    }
    const industries = new Map<string, number>();
    for (const row of rows) industries.set(row.industry, (industries.get(row.industry) ?? 0) + 1);
    rows.sort((a, b) => rs(b.rs_rating) - rs(a.rs_rating));
    return say({
      ...standing(),
      group: args.group, names_in_it: rows.length,
      industries_matched: [...industries.entries()].sort((a, b) => b[1] - a[1]).slice(0, 12)
        .map(([industry, count]) => ({ industry, names: count })),
      units: "rs_rating is a 1-99 rank; close in dollars; change_pct is the last session's change in percent.",
      rows: rows.slice(0, limit).map((row) => ({
        symbol: row.symbol, name: row.name, industry: row.industry, rs_rating: row.rs_rating,
        close: n(row.close), change_pct: n(row.change_pct),
        on_screens: (row.on_screen ?? []).length ? row.on_screen : undefined,
        against_its_industry: row.layer ?? undefined,
        page: `/stocks/${row.symbol}`,
      })),
      pages: { screener: "/stocks/screener", sectors: "/markets/sectors", layers: "/markets/sectors/layers" },
    });
  },
};

// ---------------------------------------------------- filings and buybacks

const FILING_LISTS = ["lined_up", "setups", "flags", "executives", "offerings", "stakes", "deals", "planned",
                      "dividends", "contracts", "ipos", "lockups", "index", "restructuring"];
const FILING_ROWS = 30;

/** One row of a filings list, cut to what a model needs. */
function filingRow(row: Loose): Loose {
  return {
    symbol: row.symbol, name: row.name, date: row.filed, what: row.what,
    ...pick(row, ["form", "effective", "pct_cap", "percent", "days_left"]),
    amount_usd: n(row.amount, 0) ?? undefined,
    lined_up: arr(row.signals).length ? arr(row.signals).map((s) => `${s.label} (${s.date})`) : undefined,
    also_at_this_company: arr(row.also).length ? row.also : undefined,
    quote: row.quote ? clip(row.quote, 220) : undefined,
    page: row.symbol ? `/stocks/${row.symbol}` : undefined,
  };
}

const getFilingsTool: Tool = {
  name: "get_filings",
  title: "Filings worth knowing",
  description:
    "What companies, their insiders and their large holders have recently filed with the SEC, "
    + "and where those things line up. Lists: lined_up (companies with two or more different "
    + "kinds of thing in 30 days, such as a buyback while insiders sell), flags (restatements, "
    + "late reports, auditor changes, listing notices, bankruptcies, write-downs), executives "
    + "(a CEO, CFO, COO, president or chair leaving or arriving), offerings (the company selling "
    + "stock, at-the-market programmes, holders reselling), stakes (13D and 13G holders over "
    + "5%), deals (tender offers, merger votes, proxy fights), planned (Form 144 notices of "
    + "insider sales of $5M or more), lockups (estimated lock-up expiries for recent listings), "
    + "index (S&P 500 additions and removals), dividends (raised, cut or first declared), ipos "
    + "(expected, just priced and newly filed IPOs), contracts (new federal contract awards; "
    + "Defense Department awards appear about 90 days late), setups (stocks forming or breaking out on a "
    + "screen that have a tailwind or a warning beside them), restructuring. Give a list for its rows, or a "
    + "symbol for everything about one company. With neither, returns the counts and what "
    + "lines up. A row says a filing exists, not what to make of it.",
  inputSchema: {
    type: "object",
    properties: {
      list: { type: "string", enum: FILING_LISTS, description: "Which list. Omit for the overview." },
      symbol: { type: "string", pattern: SYMBOL, maxLength: 8,
                description: "One company's own filings instead of a list." },
    },
    additionalProperties: false,
  },
  async run(args, context) {
    if (!getMeta()) return noTree();
    const published = getFilings();
    if (!published) return failed("The filings lists have not been built yet; they arrive with the next nightly run.");
    const notes = ["Taken from SEC filings the evening they are made, not the minute.",
                   "A row says a filing exists. It is not a verdict and not investment advice."];
    if (typeof args.symbol === "string") {
      const symbol = args.symbol.toUpperCase();
      const stock = getStock(symbol);
      if (!stock) return failed(`${symbol} is not a stock this site follows.`);
      const paid = stock.filings_gated ? obj(await context.gated(`stocks/paid/${symbol.toLowerCase()}.json`)) : {};
      const rows = arr(stock.filings ?? paid.filings);
      if (!rows.length && stock.filings_gated) {
        return say({ as_of: published.as_of, symbol, withheld: "This company has filings on these lists; the rows are for subscribers.",
                     page: `/stocks/${symbol}#news` });
      }
      return say({
        as_of: published.as_of, notes, symbol, name: stock.name, window_days: published.days,
        nothing_filed: rows.length ? undefined : "Nothing on these lists for this company in the window.",
        rows: rows.slice(0, FILING_ROWS).map((row) => ({ list: row.group, ...filingRow({ ...row, symbol: undefined }) })),
        pages: { stock: `/stocks/${symbol}#news`, filings: "/stocks/flows/filings" },
      });
    }
    const whole = published.gated ? obj(await context.gated("market/filings.json")) : {};
    const full = Boolean(whole.lists);
    const lists = obj(full ? whole.lists : published.lists);
    const labels = obj(published.labels);
    if (typeof args.list === "string") {
      const entry = obj(lists[args.list]);
      const rows = arr(entry.rows);
      return say({
        as_of: published.as_of, notes, list: labels[args.list] ?? args.list,
        total: entry.total ?? rows.length, shown: Math.min(rows.length, FILING_ROWS),
        sample_only: full ? undefined : "These are the first few rows; the whole list is for subscribers.",
        rows: rows.slice(0, FILING_ROWS).map(filingRow),
        page: "/stocks/flows/filings",
      }, "Ask about one company with symbol instead.");
    }
    return say({
      as_of: published.as_of, notes, window_days: published.days,
      counts: Object.fromEntries(Object.entries(obj(published.counts)).map(([key, value]) => [labels[key] ?? key, value])),
      lined_up: arr(obj(lists.lined_up).rows).slice(0, 12).map(filingRow),
      newest_red_flags: arr(obj(lists.flags).rows).slice(0, 6).map(filingRow),
      page: "/stocks/flows/filings",
    });
  },
};

const BUYBACK_LISTS = ["announced", "spenders", "by_size", "shrinking", "diluting", "opening", "opened"];

const getBuybacksTool: Tool = {
  name: "get_buybacks",
  title: "Buybacks",
  description:
    "Share buybacks from company filings. Lists: announced (programmes newly authorised or "
    + "enlarged, read from 8-Ks), spenders (most cash spent on its own stock over the last "
    + "four quarters filed), by_size (the same against market value), opening and opened "
    + "(companies whose estimated buyback window is about to open or just has), shrinking and "
    + "diluting (whose diluted share count fell or rose most over a year, which says whether "
    + "buying actually shrank the company or only offset stock issued). Give a list, "
    + "or a symbol for one company: what it spent by quarter, its programme, what is left and "
    + "its window. Spending is up to a quarter old; the window is an estimate from reporting "
    + "dates, not something a company files.",
  inputSchema: {
    type: "object",
    properties: {
      list: { type: "string", enum: BUYBACK_LISTS, description: "Which list. Omit for announced." },
      symbol: { type: "string", pattern: SYMBOL, maxLength: 8, description: "One company instead of a list." },
    },
    additionalProperties: false,
  },
  async run(args, context) {
    if (!getMeta()) return noTree();
    const published = getBuybacks();
    if (!published) return failed("The buyback figures have not been built yet; they arrive with the next nightly run.");
    const notes = ["Dollar figures are from each company's own filings and up to a quarter old.",
                   "A buyback window is an estimate from reporting dates. A programme is permission, not a purchase."];
    if (typeof args.symbol === "string") {
      const symbol = args.symbol.toUpperCase();
      const stock = getStock(symbol);
      if (!stock) return failed(`${symbol} is not a stock this site follows.`);
      const paid = stock.buyback_gated ? obj(await context.gated(`stocks/paid/${symbol.toLowerCase()}.json`)) : {};
      const block = obj(stock.buyback ?? paid.buyback);
      if (!Object.keys(block).length) {
        return say({ as_of: published.as_of, symbol,
                     note: stock.buyback_gated ? "This company's buyback figures are for subscribers."
                       : "Its filings show no stock bought back in the last two years and no programme announced.",
                     page: `/stocks/${symbol}#ownership` });
      }
      return say({
        as_of: published.as_of, notes, symbol, name: stock.name,
        spent_last_four_quarters_usd: n(block.spent_ttm, 0), pct_of_market_value: n(block.pct_cap, 1),
        spent_four_quarters_before_usd: n(block.spent_prior_ttm, 0),
        by_quarter: arr(block.quarters).map((q) => ({ quarter_end: q.end, spent_usd: n(q.spent, 0) })),
        share_count_a_year_on: block.shares ?? undefined,
        programme: block.authorized ?? undefined, left_on_programme: block.remaining ?? undefined,
        window_estimate: block.window ?? undefined,
        announced: arr(block.announced).map((a) => pick(a, ["filed", "kind", "amount", "pct_cap", "total", "expires"])),
        pages: { stock: `/stocks/${symbol}#ownership`, buybacks: "/stocks/flows/buybacks" },
      });
    }
    const whole = published.gated ? obj(await context.gated("market/buybacks.json")) : {};
    const full = Boolean(whole.lists);
    const key = typeof args.list === "string" ? args.list : "announced";
    const entry = obj(obj(full ? whole.lists : published.lists)[key]);
    const rows = arr(entry.rows);
    return say({
      as_of: published.as_of, notes, list: obj(published.labels)[key] ?? key,
      counts: published.counts, total: entry.total ?? rows.length,
      sample_only: full ? undefined : "These are the first few rows; the whole list is for subscribers.",
      units: "amounts in dollars; pct_cap is per cent of the company's market value.",
      rows: rows.slice(0, FILING_ROWS).map((row) => ({
        symbol: row.symbol, name: row.name,
        ...pick(row, ["filed", "kind", "amount", "pct_cap", "expires", "spent_ttm"], 1),
        window: row.window ?? undefined,
        share_count_change_pct_1y: n(obj(row.shares).change_pct, 1) ?? undefined,
        page: `/stocks/${row.symbol}#ownership`,
      })),
      page: "/stocks/flows/buybacks",
    }, "Ask about one company with symbol instead.");
  },
};

/** Every lookup the Ask box has. */
// ------------------------------------------------- levels and analyst changes

const LEVEL_LISTS = ["support", "resistance", "gaps", "rs_lead", "earnings"];
const ANALYST_LISTS = ["upgrades", "downgrades", "initiations", "targets"];

const getLevelsTool: Tool = {
  name: "get_levels_and_ratings",
  title: "At a level, and analyst changes",
  description:
    "Two families of lists. From each stock's own chart on the last close: support (closed on "
    + "a price tested three or more times in 120 sessions), resistance (closed just under "
    + "one), gaps (traded into a gap that had been open), rs_lead (the relative strength line, "
    + "price over the S&P 500, is at a year's high while the price is not), earnings (gapped "
    + "up on its last report and has not closed under the low of that day). From analysts over "
    + "the last fortnight: upgrades, downgrades, initiations (new coverage), targets (price "
    + "target moved a tenth or more). Give a list. None of the chart lists is a setup or a "
    + "screen; an analyst row is that firm's opinion on that day, not this site's.",
  inputSchema: {
    type: "object",
    properties: {
      list: { type: "string", enum: [...LEVEL_LISTS, ...ANALYST_LISTS], description: "Which list." },
    },
    required: ["list"],
    additionalProperties: false,
  },
  async run(args, context) {
    if (!getMeta()) return noTree();
    const key = String(args.list);
    const chart = LEVEL_LISTS.includes(key);
    const published = chart ? getBoard() : getAnalysts();
    const page = chart ? "/stocks/levels" : "/stocks/flows/analysts";
    if (!published) return failed("These lists have not been built yet; they arrive with the next nightly run.");
    const whole = published.gated
      ? obj(await context.gated(chart ? "market/levels.json" : "market/analysts.json")) : {};
    const full = Boolean(whole.lists);
    const entry = obj(obj(full ? whole.lists : published.lists)[key]);
    const rows = arr(entry.rows);
    return say({
      as_of: published.as_of, list: entry.title ?? key, what_it_is: entry.note,
      notes: chart
        ? ["Where the price is against prices that have mattered. Not a setup, a forecast or advice."]
        : ["Each row is one firm's action on one day, in its own words for its grades.",
           "The largest companies are asked nightly and the rest weekly, so a small company's row can be days old."],
      total: entry.total ?? rows.length, shown: Math.min(rows.length, FILING_ROWS),
      sample_only: full ? undefined : "These are the first few rows; the whole list is for subscribers.",
      rows: rows.slice(0, FILING_ROWS).map((row) => ({ ...row, page: `/stocks/${row.symbol}` })),
      page,
    });
  },
};

// ----------------------------------------------------------- research series

/** The words of a series and each of its layers, to match a question on. */
function seriesWords(slug: string): { title: string; layers: { slug: string; hay: string }[]; hay: string } | null {
  const sector = getSector(slug);
  if (!sector) return null;
  const layers = sector.layers.map((layer) => ({
    slug: layer.slug,
    hay: `${layer.name} ${layer.tagline ?? ""} ${layer.summary ?? ""}`.toLowerCase(),
  }));
  // The series by its own name only. Its description mentions half the
  // layers of every neighbouring theme ("uranium" is in the AI-power dek),
  // so a word found only there would return all fifteen layers.
  return { title: sector.title, layers, hay: `${sector.slug.replace(/-/g, " ")} ${sector.title}`.toLowerCase() };
}

const SERIES_NAMES_PER_LAYER = 12;
const SERIES_NAMES_WHOLE = 4;

const getSeriesTool: Tool = {
  name: "get_series",
  title: "The research series: themes broken into layers of named stocks",
  description:
    "The site's research series: 32 hand-built themes (Nuclear + Energy, Quantum Computing, "
    + "AI Silicon, AI Data Center Buildout, Defense + Space, Critical Minerals, Crypto, Gold + "
    + "Silver Miners, Obesity + GLP-1 and more), each split into layers (for Nuclear: uranium "
    + "producers, reactor builders, fuel, the grid...) that name the companies in them. Use it "
    + "for any question about a theme or niche, such as uranium, nuclear, quantum, robotics, "
    + "drones, rare earths or AI power, which the industry groups in top_stocks do not cover. "
    + "With no topic it lists every series ranked by its one-month move. With a topic it "
    + "returns the matching series, or just the matching layers, with each name's role, its "
    + "relative-strength rating, last close, the session's change, its one-month move and "
    + "where it sits against its 50-day average.",
  inputSchema: {
    type: "object",
    properties: {
      topic: { type: "string", maxLength: 40,
               description: "A theme, a layer or a series name, such as uranium, quantum, ai silicon. Omit to list every series." },
      min_rs: { type: "integer", minimum: 1, maximum: 99, description: "Only names rated at least this. Omit for all." },
    },
    additionalProperties: false,
  },
  run(args) {
    if (!getMeta()) return noTree();
    const board = rotationBoard();
    const topic = typeof args.topic === "string" ? args.topic.trim().toLowerCase() : "";
    if (!topic) {
      return say({
        ...standing(),
        units: "m1_pct and w1_pct are the equal-weight basket's move in percent; above_50day_pct is the share of its names over their 50-day average.",
        series: board.map((row) => ({
          series: row.title, slug: row.slug, rank: row.rank, rank_a_week_ago: row.rankWeekAgo ?? undefined,
          names: row.names, m1_pct: n(row.ret.m1, 1), w1_pct: n(row.ret.w1, 1),
          above_50day_pct: row.above ?? undefined, page: `/sectors/${row.slug}`,
        })),
        pages: { rotation: "/sectors/rotation", earnings: "/sectors/earnings" },
      });
    }
    const floor = typeof args.min_rs === "number" ? args.min_rs : 0;
    // A plural asks for the same thing: "miners" finds "Miners", "drones" finds "Drone".
    const stems = topic.split(/[\s+&,]+/).filter(Boolean)
      .map((w) => (w.length > 4 && w.endsWith("s") ? w.slice(0, -1) : w));
    const found: Loose[] = [];
    for (const row of listSectors()) {
      const words = seriesWords(row.slug);
      const sector = getSector(row.slug);
      if (!words || !sector) continue;
      // The series that is named, whole: "quantum" wants the pure plays,
      // whose layer is called "Hardware". Elsewhere, only the layers that
      // name it ("uranium" is a layer of Nuclear + Energy).
      const wholeSeries = stems.every((w) => words.hay.includes(w));
      const layers = wholeSeries ? sector.layers
        : sector.layers.filter((_, i) => stems.every((w) => words.layers[i].hay.includes(w)));
      if (!layers.length) continue;
      const rank = board.find((b) => b.slug === row.slug);
      found.push({
        series: sector.title, page: `/sectors/${sector.slug}`, written: sector.written,
        rank_of_series: rank?.rank, series_m1_pct: n(rank?.ret.m1, 1),
        matched: wholeSeries ? "the whole series" : "some of its layers",
        layers: layers.map((layer) => {
          const names = readLayer(sector, layer)
            .filter((r) => /^[A-Z.]{1,6}$/.test(r.symbol))
            // A name outside the nightly universe has no rating; it stays
            // unless a floor was asked for.
            .filter((r) => !floor || (typeof r.rs === "number" && r.rs >= floor))
            .sort((a, b) => (Number(b.rs ?? -1)) - (Number(a.rs ?? -1)));
          return {
            layer: layer.name, about: clip(layer.summary ?? layer.tagline ?? "", wholeSeries ? 80 : 160),
            names_in_it: names.length,
            // A whole series is fifteen layers; its strongest few each.
            names: names.slice(0, wholeSeries ? SERIES_NAMES_WHOLE : SERIES_NAMES_PER_LAYER).map((r) => ({
              symbol: r.symbol, name: r.name ?? undefined, role: clip(r.role, wholeSeries ? 60 : 110),
              tier: r.tier === "speculative" ? "speculative" : "established",
              rs_rating: r.rs ?? "not in the nightly universe",
              close: n(r.close), change_pct: n(r.change_pct),
              m1_pct: n(r.ret?.m1, 1), vs_50day_pct: n(r.vs50, 1),
              next_event: r.event ? `${r.event.label}, ${r.event.date}` : undefined,
              page: `/stocks/${r.symbol}`,
            })),
          };
        }),
      });
    }
    if (!found.length) {
      return failed(`No research series or layer mentions "${args.topic}". Call get_series with no topic `
        + "for the list of series, or try top_stocks for an industry.");
    }
    return say({
      ...standing(),
      topic: args.topic,
      units: "rs_rating is a 1-99 rank; close in dollars; change_pct is the last session's change; m1_pct the last month's; "
        + "vs_50day_pct how far the close is from its 50-day average. A speculative name is an early or binary bet in the theme.",
      found: found.slice(0, 4),
      more_series_matched: found.length > 4 ? found.slice(4).map((f) => f.series) : undefined,
    }, "Ask about one layer or one series.");
  },
};

export const TOOLS: Tool[] = [getEditionTool, listScreensTool, getScreenTool, getStockTool,
                              getEarningsTool, getMarketContextTool, searchStocksTool, topStocksTool,
                              getFilingsTool, getBuybacksTool, getLevelsTool, getSeriesTool];
