import "server-only";
import {
  getAnalysts, getBoard, getBuybacks, getDealerGamma, getBreadth, getEarnings, getEdition, getEditions, getFilings,
  getIndexes, getMarketContext, getMeta, getRadar, getScreen, getSearchIndex, getStock,
  getCongress, getEarlyLeaders, getEtf, getEtfBoard, getFunds, getGammaBoard, getGapFade, getGroup,
  getHighIV, getInsiderCalendar, getLeadership, getLedger, getNews, getOptionsVolumeBoard, getPositioning,
  getRates, getReleases, getRotation, getScreener, getScreenRecord, getSeasonals, getSectors, getSqueeze, getUpcoming,
  getVolumeHeat, listGroups,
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
    + "and signals from the overnight market sweep; and, read from the subscriber's own "
    + "documents, its support, resistance, gaps and anchored VWAPs, analyst price targets and "
    + "estimates, recent rating changes, which tracked hedge funds hold it, its past earnings "
    + "moves, its base history, gamma and option volume, its buyback, its recent filings and "
    + "its coming share-supply dates. Daily bars are left out unless you ask for them.",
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
  async run(args, context) {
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

    // The subscriber's half of the page, each part its own document, read
    // with the asker's own token. A part they may not have comes back null.
    const low = symbol.toLowerCase();
    const [paid, forecast, moves, holders, gamma, optionVolume, xray] = await Promise.all(
      [`stocks/paid/${low}.json`, `stocks/forecast/${low}.json`, `stocks/earnings/${low}.json`,
       `stocks/holders/${low}.json`, `stocks/gamma/${low}.json`, `stocks/options_volume/${low}.json`,
       `stocks/xray/${low}.json`].map(async (path) => {
        try { return await context.gated(path); } catch { return null; }
      }));
    const held = obj(paid);
    const fc = obj(forecast);
    const em = obj(moves);
    const hd = obj(holders);
    const gm = obj(gamma);
    const ov = obj(optionVolume);
    const bases = Array.isArray(xray) ? (xray as Loose[]) : [];
    const lv = obj(held.levels);
    const subscriber: Loose = {
      levels: held.levels ? {
        ...pick(lv, ["atr", "atr_pct"]),
        support: pick(lv.support, ["price", "touches", "sessions_ago"]),
        resistance: pick(lv.resistance, ["price", "touches", "sessions_ago"]),
        prior_week: pick(lv.prior_week, ["week_of", "high", "low"]),
        at_a_level_tonight: arr(lv.tonight).map((x) => pick(x, ["kind", "price", "touches"])),
        open_gaps: arr(lv.gaps).slice(0, 4).map((g) => pick(g, ["date", "direction", "top", "bottom", "earnings"])),
        anchored_vwaps: arr(held.avwap).slice(0, 4).map((a) => pick(a, ["label", "from", "value", "vs_pct", "above"])),
        note: "Prices tested three or more times in 120 sessions, and gaps the price has not been back to. Where they sit, not a forecast.",
      } : undefined,
      analyst_forecast: fc.targets ? {
        ...pick(fc, ["upside_pct"], 1), targets: pick(fc.targets, ["current", "low", "mean", "median", "high"]),
        ratings: fc.ratings,
        eps_estimates: arr(fc.eps).slice(0, 3).map((e) => pick(e, ["period", "avg", "low", "high", "growth"], 3)),
        revenue_estimates: arr(fc.revenue).slice(0, 3).map((e) => pick(e, ["period", "avg", "growth"], 3)),
      } : undefined,
      rating_changes: arr(obj(held.rating_changes).rows ?? obj(held.rating_changes).actions ?? held.rating_changes)
        .slice(0, 6).map((r) => pick(r, ["day", "date", "firm", "action", "from_grade", "to_grade", "target", "prior_target"])),
      hedge_funds: hd.n !== undefined ? {
        ...pick(hd, ["period", "n", "new", "added", "trimmed", "sold"], 0),
        note: "change is the fund's move in the quarter; pct is the position's share of the fund's reported portfolio.",
        funds: arr(hd.funds).slice(0, 12).map((f) => pick(f, ["name", "change", "pct"], 2)),
      } : undefined,
      earnings_moves: em.count ? {
        ...pick(em, ["count", "avg_abs_pct", "up"], 1),
        largest: pick(em.largest, ["date", "move_pct"], 1),
        note: "move_pct is the close after the report against the close before it.",
        recent: arr(em.reports).slice(0, 6).map((m) => pick(m, ["date", "move_pct"], 1)),
      } : undefined,
      base_history: bases.length ? { bases: bases.length,
        recent: bases.slice(-3).map((b) => pick(b, ["start", "end", "pivot", "depth_pct", "weeks", "breakout_date"], 1)) } : undefined,
      gamma: Object.keys(gm).length ? pick(gm, ["spot", "flip", "total_net", "peak_strike", "call_wall", "put_wall", "open_interest"]) : undefined,
      option_volume: Object.keys(ov).length ? pick(ov, ["session", "volume", "call_volume", "put_volume", "put_call", "volume_oi", "unusual"]) : undefined,
      options_read_full: held.options_read ? pick(held.options_read, ["iv30", "iv_rank", "exp_move_pct", "exp_move_expiry", "pc_oi", "pc_vol", "call_wall", "put_wall", "max_pain"]) : undefined,
      buyback: held.buyback ? pick(held.buyback, ["spent_ttm", "pct_cap", "authorized", "remaining", "window", "shares"]) : undefined,
      recent_filings: arr(obj(held.filings).rows ?? held.filings).slice(0, 6).map((f) => ({ ...pick(f, ["filed", "kind", "form"]), what: clip(f.what, 140) })),
      supply_dates: arr(obj(held.supply_dates).events ?? held.supply_dates).slice(0, 5).map((d) => ({ ...pick(d, ["date", "type_label", "confirmed"]), title: clip(d.title, 90) })),
    };
    // Named only when the asker's documents did not come back.
    const withheld: string[] = [];
    if (loose.gamma_gated && !subscriber.gamma) withheld.push("gamma by strike");
    if (loose.forecast_gated && !subscriber.analyst_forecast) withheld.push("analyst forecasts");
    if (loose.holders_gated && !subscriber.hedge_funds) withheld.push("which tracked funds hold it");
    if (loose.earnings_moves_gated && !subscriber.earnings_moves) withheld.push("its dated earnings moves");
    if (loose.levels_gated && !subscriber.levels) withheld.push("support, resistance and anchored VWAPs");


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
      dividend: loose.dividend ? pick(loose.dividend, ["annual", "yield_pct", "ex_date", "pay_date", "frequency"]) : undefined,
      eps_record: loose.eps_record ? pick(loose.eps_record, ["beats", "misses", "inline", "of"]) : undefined,
      rs_line: loose.rs_line_read ? pick(loose.rs_line_read, ["new_high", "high_sessions_ago", "off_high_pct", "price_off_high_pct", "before_price", "change_3m_pct"], 1) : undefined,
      earnings_gap: loose.earnings_gap ? pick(loose.earnings_gap, ["date", "gap_pct", "held", "gap_filled", "sessions_since"], 1) : undefined,
      peers: arr(obj(loose.peers).industry).slice(0, 6).map((p) => pick(p, ["symbol", "name", "rs_rating"])),
      ...Object.fromEntries(Object.entries(subscriber).filter(([, v]) => v !== undefined
        && !(Array.isArray(v) && v.length === 0))),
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

// ------------------------------------------------- everything else the site carries
//
// Each lookup below reads one part of the site that Ask could not see. A
// subscriber asks; a part held for subscribers is read from their own
// documents (context.gated), and a part the public tree carries in full is
// read from it.

/** The paid half of a file when there is one, else the public half. */
async function whole(file: Loose | null, path: string, context: Parameters<Tool["run"]>[1]): Promise<Loose> {
  const open = obj(file);
  if (!open.gated) return open;
  const paid = obj(await context.gated(path));
  return Object.keys(paid).length ? { ...open, ...paid } : open;
}

function listRows(list: unknown): Loose[] {
  const node = obj(list);
  return Array.isArray(list) ? arr(list) : arr(node.rows);
}

const getHedgeFundsTool: Tool = {
  name: "get_hedge_funds",
  title: "Hedge funds: what the tracked funds hold and changed (13F)",
  description:
    "The tracked hedge funds' quarterly 13F filings: the most widely held stocks, the most new "
    + "positions, the most added to and the most sold out of, and each fund's own count of "
    + "positions. Give a ticker for how many tracked funds hold it and who; give a fund name "
    + "for that fund's changes. 13Fs are filed 45 days after the quarter, so this is the "
    + "quarter's positions, not today's.",
  inputSchema: {
    type: "object",
    properties: {
      symbol: { type: "string", pattern: SYMBOL, maxLength: 8, description: "A ticker, for the funds holding it." },
      fund: { type: "string", maxLength: 60, description: "Part of a fund's name." },
    },
    additionalProperties: false,
  },
  async run(args, context) {
    if (!getMeta()) return noTree();
    if (typeof args.symbol === "string") {
      const symbol = args.symbol.toUpperCase();
      const holders = obj(await context.gated(`stocks/holders/${symbol.toLowerCase()}.json`));
      const open = obj((getStock(symbol) as unknown as Loose | null)?.holders);
      const funds = arr(holders.funds);
      return say({
        ...standing(), symbol,
        period: holders.period ?? open.period ?? null,
        summary: pick(Object.keys(holders).length ? holders : open, ["n", "new", "added", "trimmed", "sold", "value"], 0),
        note: "change is the fund's move this quarter (new, increased, decreased, sold, unchanged); pct is the position's share of the fund's reported portfolio.",
        funds: funds.slice(0, 30).map((f) => pick(f, ["name", "change", "pct"], 2)),
        page: `/stocks/${symbol}`,
      });
    }
    const file = await whole(getFunds() as unknown as Loose, "market/funds.json", context);
    const lists = obj(file.lists);
    const wanted = typeof args.fund === "string" ? args.fund.trim().toLowerCase() : "";
    const funds = arr(file.funds);
    return say({
      ...standing(),
      period: file.period, funds_counted: file.counted, funds_tracked: file.tracked,
      note: "Counts are of the tracked funds. 13F holdings are as of the quarter's end and filed up to 45 days later.",
      funds: wanted
        ? funds.filter((f) => String(f.name ?? "").toLowerCase().includes(wanted)).slice(0, 3)
            .map((f) => ({ ...pick(f, ["name", "positions", "new", "added", "trimmed", "sold"], 0),
              largest: arr(f.top).slice(0, 15).map((p) => pick(p, ["symbol", "name", "change", "pct"], 2)),
              opened: arr(f.opened).slice(0, 10).map((p) => pick(p, ["symbol", "pct"], 2)),
              exited: arr(f.exited).slice(0, 10).map((p) => p.symbol) }))
        : undefined,
      lists: wanted ? undefined : Object.fromEntries(["held", "new", "added", "sold"].map((key) => [
        key, listRows(lists[key]).slice(0, 12).map((r) => pick(r, ["symbol", "name", "n", "new", "added", "trimmed", "sold", "value"], 0)),
      ])),
      page: "/stocks/flows/funds",
    });
  },
};

const getCongressTool: Tool = {
  name: "get_congress",
  title: "Trades by members of the House",
  description:
    "Stock trades reported by members of the House of Representatives over the last 60 days, "
    + "from the Clerk's own filings: who, which stock, buy or sell, the size band, when traded "
    + "and when filed. Filter by member, ticker or buy/sell. Members have up to 45 days to "
    + "report, so a trade can be weeks old when it appears.",
  inputSchema: {
    type: "object",
    properties: {
      symbol: { type: "string", pattern: SYMBOL, maxLength: 8, description: "Only this ticker." },
      member: { type: "string", maxLength: 60, description: "Part of a member's name." },
      side: { type: "string", enum: ["buy", "sell"], description: "Only purchases or only sales." },
      limit: { type: "integer", minimum: 1, maximum: 40, description: "How many trades. Default 25." },
    },
    additionalProperties: false,
  },
  run(args) {
    if (!getMeta()) return noTree();
    const file = obj(getCongress() as unknown);
    let rows = arr(file.rows);
    if (typeof args.symbol === "string") rows = rows.filter((r) => r.symbol === args.symbol!.toString().toUpperCase());
    if (typeof args.member === "string") {
      const who = args.member.toLowerCase();
      rows = rows.filter((r) => String(r.member ?? "").toLowerCase().includes(who));
    }
    if (args.side === "buy") rows = rows.filter((r) => String(r.type ?? "").startsWith("purchase") || r.type === "buy");
    if (args.side === "sell") rows = rows.filter((r) => String(r.type ?? "").startsWith("sale") || r.type === "sell");
    const limit = typeof args.limit === "number" ? args.limit : 25;
    const byMember = new Map<string, number>();
    for (const r of rows) byMember.set(String(r.member), (byMember.get(String(r.member)) ?? 0) + 1);
    return say({
      ...standing(),
      window_days: file.days, newest_filed: file.newest_filed, trades: rows.length,
      most_active_members: [...byMember.entries()].sort((a, b) => b[1] - a[1]).slice(0, 8)
        .map(([member, count]) => ({ member, trades: count })),
      rows: rows.slice(0, limit).map((r) => pick(r, ["symbol", "member", "district", "type", "owner", "traded", "filed", "amount"], 0)),
      note: "Amounts are the bands members report, not exact figures.",
      page: "/stocks/flows/congress",
    });
  },
};

const getInsidersTool: Tool = {
  name: "get_insiders",
  title: "Insider buying and selling (Form 4)",
  description:
    "Open-market purchases and sales by officers, directors and 10% owners over the last few "
    + "sessions, from Form 4: who, their role, shares, value, and each day's totals. Give a "
    + "ticker to see only that company. A purchase is somebody spending their own money; a "
    + "sale is often routine.",
  inputSchema: {
    type: "object",
    properties: {
      symbol: { type: "string", pattern: SYMBOL, maxLength: 8, description: "Only this ticker." },
      side: { type: "string", enum: ["buy", "sell"], description: "Only purchases or only sales." },
    },
    additionalProperties: false,
  },
  run(args) {
    if (!getMeta()) return noTree();
    const file = obj(getInsiderCalendar() as unknown);
    const symbol = typeof args.symbol === "string" ? args.symbol.toUpperCase() : null;
    const code = args.side === "buy" ? "P" : args.side === "sell" ? "S" : null;
    const days = arr(file.days).map((d) => {
      const rows = arr(d.rows).filter((r) => (!symbol || r.symbol === symbol) && (!code || r.code === code));
      return {
        date: d.date, buys: d.buys, sells: d.sells, buy_value: n(d.buy_value, 0), sell_value: n(d.sell_value, 0),
        rows: rows.slice(0, 15).map((r) => pick(r, ["symbol", "owner", "role", "code", "shares", "price", "value", "traded_at"], 0)),
      };
    });
    return say({
      ...standing(),
      note: "code P is an open-market purchase, S an open-market sale.",
      days, page: symbol ? `/stocks/${symbol}` : "/stocks/flows",
    });
  },
};

const getOptionsActivityTool: Tool = {
  name: "get_options_activity",
  title: "Options: unusual volume, gamma, high IV, squeezes, gaps",
  description:
    "The options side of the market from the nightly read: where the day's option volume was "
    + "large against open interest (unusual), where open interest concentrates gamma by stock, "
    + "the highest implied volatility tied to a dated event, the Market Desk's squeeze list, "
    + "and the biggest opening gaps with how often they faded. Pick one with view.",
  inputSchema: {
    type: "object",
    properties: {
      view: { type: "string", enum: ["unusual_volume", "gamma", "high_iv", "squeeze", "gaps"],
              description: "Which board to read." },
      symbol: { type: "string", pattern: SYMBOL, maxLength: 8, description: "Only this ticker, where the board allows." },
    },
    required: ["view"],
    additionalProperties: false,
  },
  async run(args, context) {
    if (!getMeta()) return noTree();
    const symbol = typeof args.symbol === "string" ? args.symbol.toUpperCase() : null;
    const view = String(args.view);
    if (view === "unusual_volume") {
      if (symbol) {
        const one = obj(await context.gated(`stocks/options_volume/${symbol.toLowerCase()}.json`));
        return say({ ...standing(), symbol, read: Object.keys(one).length ? one : null, page: `/stocks/${symbol}` });
      }
      const file = await whole(getOptionsVolumeBoard() as unknown as Loose, "market/options_volume.json", context);
      return say({
        ...standing(), names_read: file.read, unusual_names: file.count,
        note: "volume_oi is the day's contracts as a share of open interest; unusual counts contracts trading at least twice their open interest.",
        rows: arr(file.rows).slice(0, 25).map((r) => pick(r, ["symbol", "volume", "call_volume", "put_volume", "put_call", "volume_oi", "unusual", "spot"])),
        page: "/stocks/options/volume",
      });
    }
    if (view === "gamma") {
      if (symbol) {
        const one = obj(await context.gated(`stocks/gamma/${symbol.toLowerCase()}.json`));
        return say({ ...standing(), symbol, gamma: Object.keys(one).length ? pick(one, ["spot", "flip", "total_net", "peak_strike", "call_wall", "put_wall", "open_interest", "expiries"]) : null,
                     note: "Assumes dealers are long calls and short puts, the usual convention; it is not in the data.", page: `/stocks/${symbol}` });
      }
      const file = await whole(getGammaBoard() as unknown as Loose, "market/gamma.json", context);
      return say({
        ...standing(), names: file.count,
        rows: arr(file.rows).slice(0, 25).map((r) => pick(r, ["symbol", "name", "spot", "open_interest", "total_net", "flip", "peak_strike"])),
        page: "/stocks/options/gamma",
      });
    }
    if (view === "high_iv") {
      const file = obj(getHighIV() as unknown);
      const rows = arr(file.rows).filter((r) => !symbol || r.ticker === symbol);
      return say({
        ...standing(),
        note: "catalyst_iv is the implied volatility of the expiry just after the event, as a fraction (0.85 = 85%).",
        rows: rows.slice(0, 25).map((r) => pick(r, ["ticker", "name", "event_label", "event_date", "days_until", "catalyst_iv", "iv_band"], 3)),
        page: "/stocks/options",
      });
    }
    if (view === "squeeze") {
      const file = obj(getSqueeze() as unknown);
      return say({
        ...standing(), source: file.source,
        rows: arr(file.rows).map((r) => pick(r, ["symbol", "name", "spot", "call_wall", "call_wall_pct", "iv30", "short_ratio", "net_gex"])),
        page: "/stocks/options",
      });
    }
    const file = obj(getGapFade() as unknown);
    return say({
      ...standing(), read_on: file.read_on, gapped_up: file.n_up, gapped_down: file.n_down,
      up: arr(file.up).map((r) => pick(r, ["ticker", "name", "gap"])),
      down: arr(file.down).map((r) => pick(r, ["ticker", "name", "gap"])),
      how_often_gaps_faded: file.record, source: file.source,
      page: "/stocks/flows/gap-fade",
    });
  },
};

const getCalendarTool: Tool = {
  name: "get_calendar",
  title: "The calendar: earnings, dividends, splits, index changes, macro releases, share supply",
  description:
    "Dated events ahead: company earnings, ex-dividend dates, splits and index changes, the "
    + "economic releases (CPI, jobs, FOMC and the rest), and the share-supply dates "
    + "subscribers see (lock-ups ending, buyback windows, buyback programmes running out). "
    + "Filter by ticker, by kind, or by how many days ahead.",
  inputSchema: {
    type: "object",
    properties: {
      symbol: { type: "string", pattern: SYMBOL, maxLength: 8, description: "Only this ticker." },
      kind: { type: "string", enum: ["earnings", "dividend", "split", "index", "macro", "supply", "all"],
              description: "Which kind of event. Default all." },
      days: { type: "integer", minimum: 1, maximum: 120, description: "How far ahead, in days. Default 14." },
    },
    additionalProperties: false,
  },
  async run(args, context) {
    if (!getMeta()) return noTree();
    const symbol = typeof args.symbol === "string" ? args.symbol.toUpperCase() : null;
    const kind = typeof args.kind === "string" ? args.kind : "all";
    const days = typeof args.days === "number" ? args.days : 14;
    const types: Record<string, string> = { earnings: "earnings", dividend: "dividend_ex_date", split: "split", index: "index_change" };
    const upcoming = obj(getUpcoming() as unknown);
    const within = (e: Loose) => typeof e.days_until === "number" && e.days_until >= 0 && e.days_until <= days;
    const events = ["all", ...Object.keys(types)].includes(kind)
      ? arr(upcoming.events).filter((e) => within(e) && (!symbol || e.ticker === symbol)
          && (kind === "all" || e.type === types[kind]) && !e.readthrough)
      : [];
    let supply: Loose[] = [];
    if (kind === "all" || kind === "supply") {
      const open = obj(upcoming.supply);
      const file = open.gated ? obj(await context.gated("catalysts/supply.json")) : open;
      supply = arr(file.events ?? open.events).filter((e) => within(e) && (!symbol || e.ticker === symbol));
    }
    const macro = (kind === "all" || kind === "macro") && !symbol
      ? arr(obj(getReleases() as unknown).releases).filter((r) => within(r) && r.notable) : [];
    const fomc = arr(obj(obj(getReleases() as unknown).fomc).meetings);
    return say({
      ...standing(), days_ahead: days,
      events: events.slice(0, 40).map((e) => ({ ...pick(e, ["ticker", "date", "type_label", "confirmed", "days_until", "priced_move_pct"]),
                                                title: clip(e.title, 80) })),
      events_total: events.length,
      supply: supply.slice(0, 25).map((e) => ({ ...pick(e, ["ticker", "date", "type_label", "confirmed", "days_until"]), title: clip(e.title, 80) })),
      macro: macro.slice(0, 20).map((r) => pick(r, ["date", "name", "days_until"])),
      next_fomc: fomc[0] ?? undefined,
      page: "/markets/calendar",
    }, "Ask for fewer days or one kind of event.");
  },
};

const getMacroTool: Tool = {
  name: "get_macro",
  title: "Rates, futures positioning and seasonality",
  description:
    "The macro pages: the Treasury yield curve with its moves over a week, a month and three "
    + "months and the 2s10s and 3m10y spreads; futures positioning from the CFTC's weekly "
    + "report (how leveraged funds and asset managers sit in S&P, Nasdaq and other futures, "
    + "against the last one and three years); and the month-by-month seasonality grid.",
  inputSchema: {
    type: "object",
    properties: {
      view: { type: "string", enum: ["rates", "positioning", "seasonality"], description: "Which page." },
    },
    required: ["view"],
    additionalProperties: false,
  },
  async run(args, context) {
    if (!getMeta()) return noTree();
    if (args.view === "rates") {
      const file = obj(getRates() as unknown);
      return say({
        ...standing(), session: file.session, inverted: file.inverted, source: file.source,
        note: "yield in percent; w1, m1 and m3 are the change in basis points.",
        curve: arr(file.curve).map((r) => pick(r, ["tenor", "yield", "w1", "m1", "m3"])),
        spreads: file.spreads, page: "/markets/macro",
      });
    }
    if (args.view === "positioning") {
      const file = await whole(getPositioning() as unknown as Loose, "market/positioning.json", context);
      return say({
        ...standing(), report_date: file.as_of,
        note: "net is contracts long minus short; pct52 and pct156 place it in the last one and three years (100 = most long). From the CFTC's Commitments of Traders.",
        markets: arr(file.markets).map((m) => pick(m, ["label", "group", "date", "net", "chg", "net_oi", "pct52", "pct156", "extreme"])),
        page: "/markets/macro/positioning",
      });
    }
    const file = await whole(getSeasonals() as unknown as Loose, "market/seasonals.json", context);
    return say({
      ...standing(),
      note: "Each month's return in percent, compounded within the year. A record of what happened, not a forecast.",
      symbols: arr(file.symbols).map((s) => ({
        symbol: s.symbol, name: s.name,
        years: arr(s.years).slice(-10).map((y) => ({ year: y.year,
          months: arr(y.months).map((m) => [m.month, n(m.return_pct, 1)]) })),
      })),
      page: "/markets/macro/seasonals",
    }, "Ask about rates or positioning, or one fund's seasonality.");
  },
};

const getGroupsTool: Tool = {
  name: "get_groups",
  title: "Industries and themes: strength, rotation, leadership layers, early leaders",
  description:
    "How groups of stocks stand: the strongest and weakest industries and themes on the 1-99 "
    + "scale, those heating up and cooling off, the rotation quadrants, the leadership layers "
    + "(front line, stock-specific strength, turning, caution...) with their top names, and "
    + "the early-leaders screen (stocks whose strength is just waking up). Give a group to "
    + "read one industry or theme with its members.",
  inputSchema: {
    type: "object",
    properties: {
      view: { type: "string", enum: ["strength", "rotation", "layers", "early_leaders", "one_group"],
              description: "Which reading." },
      group: { type: "string", maxLength: 60, description: "For one_group: part of an industry or theme name." },
    },
    required: ["view"],
    additionalProperties: false,
  },
  async run(args, context) {
    if (!getMeta()) return noTree();
    const sectors = obj(getSectors() as unknown);
    const row = (r: Loose) => pick(r, ["name", "slug", "members", "rs_rating", "avg_member_rs", "leaders", "fresh_breakouts", "delta"], 1);
    if (args.view === "strength") {
      const hc = obj(sectors.heating_cooling), thc = obj(sectors.themes_heating_cooling);
      return say({
        ...standing(),
        industries_strongest: arr(sectors.strongest).map(row), industries_weakest: arr(sectors.weakest).map(row),
        themes_strongest: arr(sectors.themes_strongest).map(row), themes_weakest: arr(sectors.themes_weakest).map(row),
        industries_heating: arr(hc.heating).slice(0, 8).map(row), industries_cooling: arr(hc.cooling).slice(0, 8).map(row),
        themes_heating: arr(thc.heating).slice(0, 6).map(row), themes_cooling: arr(thc.cooling).slice(0, 6).map(row),
        note: "For niche themes (uranium, quantum, drones...) use get_series.",
        page: "/markets/sectors",
      });
    }
    if (args.view === "rotation") {
      const file = obj(getRotation() as unknown);
      const points = (key: string) => arr(obj(file[key]).points).map((p) => pick(p, ["name", "x", "y", "quadrant", "leaders"], 1));
      return say({
        ...standing(), compared: file.lookback_label,
        note: "x is relative strength now (1-99); y is its change against a month ago. Quadrants: powering up, turning up, cooling off, falling back.",
        industries: points("industries"), themes: points("themes"),
        page: "/markets/sectors/rotation",
      });
    }
    if (args.view === "layers") {
      const file = obj(getLeadership() as unknown);
      const top = obj(file.top);
      return say({
        ...standing(), labels: file.labels, counts: file.counts, a_week_ago: file.week_ago,
        top: Object.fromEntries(Object.entries(top).map(([k, v]) => [k, arr(v).slice(0, 8).map((r) => pick(r, ["symbol", "name", "vs", "rs21", "rs63", "rs126"], 1))])),
        page: "/markets/sectors/layers",
      });
    }
    if (args.view === "early_leaders") {
      const file = await whole(getEarlyLeaders() as unknown as Loose, "market/early-leaders.json", context);
      return say({
        ...standing(), labels: file.labels, rules: file.rules, counts: file.counts,
        leaders: arr(file.leaders).slice(0, 25).map((r) => ({ ...pick(r, ["symbol", "name", "industry", "close", "rs", "rs_before", "vs200", "m3"], 1),
          signs: Object.entries(obj(r.signs)).filter(([, v]) => v).map(([k]) => k) })),
        themes: arr(file.themes).map((t) => pick(t, ["name", "rs_now", "rs_before", "rs_rise", "emerging"])),
        page: "/stocks/early",
      });
    }
    const wanted = String(args.group ?? "").toLowerCase().trim();
    if (!wanted) return failed("Give part of an industry or theme name.");
    // Every industry and theme with a page, by its name: themes first, as
    // the narrower of the two.
    let kind: "industries" | "themes" = "themes";
    let group: Loose | null = null;
    for (const k of ["themes", "industries"] as const) {
      for (const slug of listGroups(k)) {
        const found = obj(getGroup(k, slug) as unknown);
        if (String(found.name ?? slug).toLowerCase().includes(wanted) || slug.includes(wanted.replace(/\s+/g, "-"))) {
          kind = k; group = found; break;
        }
      }
      if (group) break;
    }
    const hit = group ? { slug: String(group.slug) } : null;
    if (!group || !Object.keys(group).length) {
      return failed(`No industry or theme is called "${args.group}". Use top_stocks to search industries by a word, or get_series for a niche theme.`);
    }
    return say({
      ...standing(), group: row(group),
      rs_change: pick(group, ["rs_change_w1", "rs_change_m1", "rs_change_m3"], 1),
      members: arr(group.members_detail).sort((a, b) => Number(b.rs_rating ?? -1) - Number(a.rs_rating ?? -1))
        .slice(0, 30).map((m) => ({ ...pick(m, ["symbol", "name", "rs_rating", "rs_change_m1", "stage"], 1),
          on_screens: arr(m.screens).length ? m.screens : undefined })),
      page: `/${kind}/${hit!.slug}`,
    });
  },
};

const getEtfsTool: Tool = {
  name: "get_etfs",
  title: "ETFs and the index levels",
  description:
    "The site's ~100 hand-picked ETFs by group (broad market, sectors, industries, countries, "
    + "bonds, commodities) with their moves over a day, week, month, three months, a year and "
    + "year to date and where they sit against their 50- and 200-day averages; the real index "
    + "levels; and the ETF screens. Give a symbol for one fund's own page.",
  inputSchema: {
    type: "object",
    properties: {
      symbol: { type: "string", pattern: SYMBOL, maxLength: 8, description: "One fund, for example SMH." },
      group: { type: "string", maxLength: 40, description: "Part of a group name, for example sector or bond." },
    },
    additionalProperties: false,
  },
  async run(args, context) {
    if (!getMeta()) return noTree();
    const row = (r: Loose) => pick(r, ["symbol", "name", "close", "d1", "w1", "m1", "m3", "y1", "ytd", "vs50", "vs200", "rs_rating"], 1);
    // Every group at once is a hundred funds; then only the moves that answer most questions.
    const brief = (r: Loose) => pick(r, ["symbol", "name", "d1", "m1", "ytd", "vs200"], 1);
    if (typeof args.symbol === "string") {
      const symbol = args.symbol.toUpperCase();
      const fund = obj(getEtf(symbol) as unknown);
      if (!Object.keys(fund).length) return failed(`${symbol} is not one of the site's funds.`);
      const paid = fund.levels_gated ? obj(await context.gated(`etfs/paid/${symbol.toLowerCase()}.json`)) : {};
      const merged = { ...fund, ...paid };
      return say({
        ...standing(), ...pick(merged, ["symbol", "name", "group_name", "close", "d1", "w1", "m1", "m3", "y1", "ytd", "vs50", "vs200", "rs", "from_high", "high_52w", "low_52w"], 1),
        setup: obj(merged.primary_setup).screen ? setupRow(obj(merged.primary_setup)) : undefined,
        peers: arr(merged.peers).slice(0, 6).map((h) => pick(h, ["symbol", "name", "m1", "ytd"], 1)),
        levels: merged.levels ? { support: pick(obj(merged.levels).support, ["price", "touches"]),
                                  resistance: pick(obj(merged.levels).resistance, ["price", "touches"]) } : undefined,
        page: `/etfs/${symbol}`,
      });
    }
    const board = await whole(getEtfBoard() as unknown as Loose, "market/etf-screens.json", context);
    const wanted = typeof args.group === "string" ? args.group.toLowerCase() : "";
    const groups = arr(board.groups).filter((g) => !wanted || String(g.name ?? g.slug).toLowerCase().includes(wanted));
    return say({
      ...standing(),
      note: "Moves in percent; vs50 and vs200 are percent from those averages.",
      indexes: arr(obj(board.indexes).rows).map((r) => pick(r, ["name", "close", "d1", "w1", "m1", "from_high"], 1)),
      groups: groups.map((g) => ({ group: g.name, funds: arr(g.rows).map(wanted ? row : brief) })),
      screens: wanted ? undefined : arr(board.screens).slice(0, 15).map((s) => pick(s, ["symbol", "name", "screen_name", "stage_label", "pivot", "close"])),
      page: "/markets/etfs",
    }, "Ask about one group of funds, or one fund.");
  },
};

const SCREENER_FIELDS = ["symbol", "name", "industry", "close", "r21", "hi52", "rs", "rs3", "mcap", "pe", "ps",
                         "growth", "opm", "fcfy", "div", "earn", "insb", "bb", "shr", "fnd", "dtc", "nde", "burn", "stars", "passes"];
const SCREENER_ROWS = 25;

/** get_screener's own narrowing: argument -> (column, floor or ceiling). */
const SCREENER_NUMBERS: Record<string, [string, "min" | "max", number?]> = {
  max_ps: ["ps", "max"], max_pe: ["pe", "max"], min_fcf_yield: ["fcfy", "min"], min_sales_growth: ["growth", "min"],
  min_op_margin: ["opm", "min"], min_dividend: ["div", "min"], min_rs: ["rs", "min"], min_rs_change_3m: ["rs3", "min"],
  min_market_cap_billions: ["mcap", "min", 1e9], max_market_cap_billions: ["mcap", "max", 1e9],
  max_net_debt_to_equity: ["nde", "max"], min_insider_buys: ["insb", "min"], min_buyback_pct: ["bb", "min"],
  min_funds_adding: ["fnd", "min"], min_days_to_cover: ["dtc", "min"], min_return_3m: ["r63", "min"],
};
const SCREENER_SORTS = ["rs", "rs3", "r21", "r63", "growth", "opm", "fcfy", "div", "ps", "pe", "mcap", "hi52",
                        "insb", "bb", "fnd", "dtc", "nde", "stars"];

const getScreenerTool: Tool = {
  name: "get_screener",
  title: "The screener: its presets, gold stars, and any screen you describe",
  description:
    "The stock screener over the whole universe (about 3,000 US stocks) and its presets: value, growth, "
    + "quality, div (dividend), sales (under 2.5x sales), fallen (The next Intel: under 2.5x sales and 40%+ "
    + "below the high), turning (turning from the bottom), garp (growth at a reasonable price), rule40, cash "
    + "(cash machines), runup (earnings run-up), insiders (insiders buying the dip), buyback (buying back while "
    + "beaten down), funds (hedge funds piling in), squeeze (squeeze setup), small (small caps "
    + "under 2x sales with a sound balance sheet that insiders are buying), fvup, down, up, lead, early; and "
    + "gold (gold stars: passing presets built on three or more different ideas). With no arguments: every "
    + "preset, how many it finds tonight, and the gold stars. Give a preset for its names; add any of the "
    + "filters to narrow it, or use the filters alone for a screen of your own; sort_by to rank. For \"best\" "
    + "or \"strongest\", rank by rs (relative strength) unless the question says otherwise, and say what you "
    + "ranked by. Give a symbol to see which presets one stock passes.",
  inputSchema: {
    type: "object",
    properties: {
      preset: { type: "string", maxLength: 20, description: "A preset key from the list above." },
      symbol: { type: "string", pattern: SYMBOL, maxLength: 8, description: "One stock, to see which presets it passes." },
      max_ps: { type: "number", description: "Price to sales at most this, e.g. 2.5." },
      max_pe: { type: "number", description: "P/E at most this (on positive earnings)." },
      min_fcf_yield: { type: "number", description: "Free cash flow yield, percent." },
      min_sales_growth: { type: "number", description: "Sales growth on the year, percent." },
      min_op_margin: { type: "number", description: "Operating margin, percent." },
      min_dividend: { type: "number", description: "Dividend yield, percent." },
      min_rs: { type: "number", description: "RS rating 1-99." },
      min_rs_change_3m: { type: "number", description: "RS rating points gained in three months." },
      min_return_3m: { type: "number", description: "Three-month return, percent." },
      min_market_cap_billions: { type: "number", description: "Market value at least this, in $ billions." },
      max_market_cap_billions: { type: "number", description: "Market value at most this, in $ billions, e.g. 2 for small caps." },
      max_net_debt_to_equity: { type: "number", description: "Net debt as percent of equity at most this, e.g. 50; 0 for no net debt." },
      min_below_high: { type: "number", description: "At least this many percent below the 52-week high, e.g. 40." },
      max_below_high: { type: "number", description: "At most this many percent below the 52-week high, e.g. 5 for near highs." },
      above_50d: { type: "boolean", description: "Above its 50-day average." },
      above_200d: { type: "boolean", description: "Above its 200-day average." },
      sp500: { type: "boolean", description: "In the S&P 500." },
      min_insider_buys: { type: "number", description: "Insiders' open-market buys over six months, dollars." },
      min_buyback_pct: { type: "number", description: "A year's buybacks as percent of market value." },
      min_funds_adding: { type: "number", description: "Tracked hedge funds that opened or added last quarter." },
      min_days_to_cover: { type: "number", description: "Short interest in days to cover." },
      gold_only: { type: "boolean", description: "Only gold-star stocks." },
      industry: { type: "string", maxLength: 40, description: "Part of an industry name, e.g. semiconductor." },
      sort_by: { type: "string", enum: SCREENER_SORTS, description: "Rank by this column; highest first unless ascending." },
      ascending: { type: "boolean", description: "Lowest first, e.g. cheapest on sales." },
      limit: { type: "integer", minimum: 1, maximum: 25, description: "How many names, at most 25." },
    },
    additionalProperties: false,
  },
  async run(args, context) {
    const file = getScreener() as unknown as Loose | null;
    if (!file) return noTree();
    const paid = file.gated ? obj(await context.gated("screener/all.json")) : file;
    const full = Array.isArray(paid.rows);
    const cols = arr(full ? paid.cols : file.cols) as unknown as string[];
    const at = (name: string) => cols.indexOf(name);
    const asRow = (r: unknown[]) => pick(Object.fromEntries(cols.map((c, i) => [c, r[i]])) as Loose, SCREENER_FIELDS, 1);
    const rows = (full ? paid.rows : []) as unknown[][];
    const bySymbol = new Map<string, unknown[]>(rows.map((r) => [String(r[at("symbol")]), r]));
    const presets = obj(file.presets) as Record<string, unknown>;
    const counts = obj(file.counts) as Record<string, unknown>;
    const members = obj(paid.members) as Record<string, unknown>;
    const since = obj(paid.gold_since) as Record<string, unknown>;
    const goldMin = Number(paid.gold_min ?? file.gold_min ?? 3);
    const locked = { locked: true, note: "The whole screener, which stocks pass the long-term presets and the gold "
      + "stars are for subscribers. Say how many each preset finds and point to the screener." };
    const page = "/stocks/screener";
    const narrowing = Object.keys(args).filter((k) => !["preset", "symbol", "sort_by", "ascending", "limit"].includes(k));

    if (typeof args.symbol === "string") {
      const symbol = args.symbol.toUpperCase();
      if (!full) return say({ ...standing(), symbol, ...locked, page });
      const row = bySymbol.get(symbol);
      if (!row) return failed(`${symbol} is not in the screener's universe.`);
      const passes = Object.entries(members).filter(([, names]) => arr(names as unknown).includes(symbol as never)).map(([k]) => k);
      return say({ ...standing(), ...asRow(row), presets_passed: passes.map((k) => ({ key: k, about: presets[k] })),
                   gold_since: since[symbol], page });
    }
    const key = typeof args.preset === "string" ? args.preset : "";
    if (key && !(key in presets)) return failed(`No preset "${key}". The presets are: ${Object.keys(presets).join(", ")}.`);

    if (!key && !narrowing.length) {
      return say({
        ...standing(),
        presets: Object.entries(presets).map(([k, about]) => ({ key: k, about, found: counts[k] ?? arr(members[k] as unknown).length })),
        gold: full ? arr(members.gold as unknown).slice(0, SCREENER_ROWS).map((s) => {
          const r = obj(asRow(bySymbol.get(String(s)) ?? []) as unknown);
          return { symbol: s, stars: r.stars, passes: r.passes, gold_since: since[String(s)] };
        }) : locked,
        page,
      });
    }

    if (!full) {
      const sample = key ? arr(obj(file.samples)[key] as unknown) as unknown as unknown[][] : [];
      return say({ ...standing(), preset: key || undefined, about: key ? presets[key] : undefined,
                   found: key ? counts[key] : undefined,
                   ...(sample.length && !narrowing.length ? { first: sample.map(asRow), note: "The first few; subscribers see every name." } : locked),
                   page });
    }

    // The preset's names in its own order, or the whole universe; then the
    // reader's own narrowing, then their ranking.
    let kept: unknown[][];
    if (key && key === "gold" && !members.gold) kept = rows.filter((r) => Number(r[at("stars")] ?? 0) >= goldMin);
    else if (key) {
      if (!Array.isArray(members[key])) {
        return failed(`The "${key}" list arrives with the next nightly run. Describe the screen with the filters instead `
          + `(for example max_ps and min_market_cap_billions for under 2.5x sales).`);
      }
      kept = arr(members[key] as unknown).map((s) => bySymbol.get(String(s))).filter((r): r is unknown[] => Boolean(r));
    } else kept = rows;
    const num = (r: unknown[], c: string) => { const v = r[at(c)]; return typeof v === "number" ? v : null; };
    for (const [arg, [col, side, scale]] of Object.entries(SCREENER_NUMBERS)) {
      const want = args[arg];
      if (typeof want !== "number" || at(col) < 0) continue;
      const bound = want * (scale ?? 1);
      kept = kept.filter((r) => { const v = num(r, col); return v != null && (side === "min" ? v >= bound : v <= bound); });
    }
    if (typeof args.min_below_high === "number") kept = kept.filter((r) => { const v = num(r, "hi52"); return v != null && v <= -Number(args.min_below_high); });
    if (typeof args.max_below_high === "number") kept = kept.filter((r) => { const v = num(r, "hi52"); return v != null && v >= -Number(args.max_below_high); });
    if (args.above_50d === true) kept = kept.filter((r) => ((num(r, "ma") ?? 0) & 2) === 2);
    if (args.above_200d === true) kept = kept.filter((r) => ((num(r, "ma") ?? 0) & 4) === 4);
    if (args.sp500 === true) kept = kept.filter((r) => Boolean(num(r, "sp500")));
    if (args.gold_only === true) kept = kept.filter((r) => (num(r, "stars") ?? 0) >= goldMin);
    if (typeof args.industry === "string" && args.industry.trim()) {
      const want = args.industry.trim().toLowerCase();
      kept = kept.filter((r) => String(r[at("industry")] ?? "").toLowerCase().includes(want));
    }
    const sortBy = typeof args.sort_by === "string" && at(args.sort_by) >= 0 ? args.sort_by : null;
    if (sortBy) {
      const up = args.ascending === true;
      kept = [...kept].sort((a, b) => {
        const x = num(a, sortBy), y = num(b, sortBy);
        if (x == null) return y == null ? 0 : 1;
        if (y == null) return -1;
        return up ? x - y : y - x;
      });
    } else if (!key) {
      kept = [...kept].sort((a, b) => (num(b, "mcap") ?? 0) - (num(a, "mcap") ?? 0));
    }
    const limit = typeof args.limit === "number" ? Math.min(Math.max(1, args.limit), SCREENER_ROWS) : SCREENER_ROWS;
    return say({
      ...standing(),
      preset: key || undefined, about: key ? presets[key] : undefined,
      narrowed_by: narrowing.length ? Object.fromEntries(narrowing.map((k) => [k, args[k]])) : undefined,
      ranked_by: sortBy ? `${sortBy}${args.ascending === true ? ", lowest first" : ", highest first"}` : key ? "the preset's own order" : "market value",
      found: kept.length,
      names: kept.slice(0, limit).map((r) => {
        const s = String(r[at("symbol")]);
        return { ...asRow(r), ...(since[s] ? { gold_since: since[s] } : {}) };
      }),
      note: "Figures: close in dollars; r21 one-month return and hi52 distance from the 52-week high in percent; "
        + "ps price to sales; pe; growth sales growth and opm operating margin and fcfy free cash flow yield in "
        + "percent; rs the 1-99 RS rating and rs3 its three-month change; mcap in dollars; earn days to the next "
        + "report; insb insiders' buys in dollars, bb buybacks as percent of value, shr share count change, fnd "
        + "funds adding, dtc days to cover, nde net debt as percent of equity (negative is net cash), burn 1 when "
        + "its cash lasts under two years at the current pace; passes the long-term presets it passes and stars how many different "
        + "ideas among them (gold at three).",
      page,
    }, "Ask for fewer names, or narrow the screen.");
  },
};

const getTrackRecordTool: Tool = {
  name: "get_track_record",
  title: "How the screens and events have done",
  description:
    "The public record of each screen: how its breakouts have done 5, 10 and 20 sessions on "
    + "against SPY, and whether it is holding, on watch or has too few to judge; and the "
    + "research ledger of rules that were tested, kept or dropped. Use it when someone asks "
    + "whether a screen works.",
  inputSchema: { type: "object", properties: {}, additionalProperties: false },
  run() {
    if (!getMeta()) return noTree();
    const file = obj(getScreenRecord() as unknown);
    const ledger = getLedger() as unknown;
    return say({
      ...standing(), window_days: file.window_days, benchmark: file.benchmark, rule: obj(file.rule).text,
      counts: file.counts,
      screens: arr(file.screens).map((s) => ({ ...pick(s, ["screen", "name", "label", "total", "settled"], 1), reason: clip(s.reason, 200) })),
      ledger: arr(obj(ledger).entries ?? ledger).slice(0, 12).map((e) => pick(e, ["date", "title", "verdict", "status", "summary"])),
      page: "/research/record",
    });
  },
};

const getMarketNewsTool: Tool = {
  name: "get_news",
  title: "Headlines and the day's volume",
  description:
    "The latest market-wide headlines the site carries (publisher, time, tickers), and the "
    + "stocks that traded the most volume against their usual day. Give a ticker for its own "
    + "headlines. Headlines are other people's reporting, listed not ranked.",
  inputSchema: {
    type: "object",
    properties: {
      symbol: { type: "string", pattern: SYMBOL, maxLength: 8, description: "Only this ticker's headlines." },
      view: { type: "string", enum: ["headlines", "volume"], description: "Default headlines." },
    },
    additionalProperties: false,
  },
  run(args) {
    if (!getMeta()) return noTree();
    if (args.view === "volume") {
      const file = obj(getVolumeHeat() as unknown);
      return say({
        ...standing(), note: "rvol is the session's volume against its usual day.",
        rows: arr(file.rows).slice(0, 30).map((r) => pick(r, ["symbol", "name", "industry", "rvol", "close", "change_pct"], 1)),
        page: "/stocks/flows/volume",
      });
    }
    const symbol = typeof args.symbol === "string" ? args.symbol.toUpperCase() : null;
    const articles = symbol
      ? arr((getStock(symbol) as unknown as Loose | null)?.news)
      : arr(obj(getNews() as unknown).articles);
    return say({
      ...standing(),
      headlines: articles.slice(0, 25).map((a) => ({ when: String(a.published_at ?? "").slice(0, 16).replace("T", " "),
        title: clip(a.title, 150), publisher: a.publisher, tickers: a.tickers ?? undefined })),
      page: symbol ? `/stocks/${symbol}` : "/news",
    });
  },
};

const getMyWatchlistTool: Tool = {
  name: "get_my_watchlist",
  title: "The asker's own watchlist",
  description:
    "The stocks this subscriber has starred, each with where it stands tonight: last close and "
    + "the session's move, relative-strength rating, the screen and stage it is on with its "
    + "distance from the pivot, its next report, and what the site has on it lately (filings, "
    + "insider buying or selling, a buyback, a lock-up or buyback window coming). Use it for "
    + "questions about \"my stocks\", \"my list\" or \"my watchlist\"; then get_stock on "
    + "the names that need more.",
  inputSchema: { type: "object", properties: {}, additionalProperties: false },
  async run(_args, context) {
    if (!getMeta()) return noTree();
    const symbols = context.watchlist ? await context.watchlist() : [];
    if (!symbols.length) {
      return say({ ...standing(), symbols: [],
                   note: "The reader has no stocks starred. A star on any stock's page adds it.",
                   page: "/watchlist" });
    }
    const watchDoc = obj(await context.gated("market/watch.json"));
    const reading = obj(watchDoc.stocks);
    const changes = obj(watchDoc.changes);
    const rows = symbols.slice(0, 40).map((symbol) => {
      const stock = getStock(symbol) as unknown as Loose | null;
      const here = obj(reading[symbol]);
      if (!stock) return { symbol, note: "not in tonight's universe" };
      const bars = arr(stock.bars);
      const last = obj(bars[bars.length - 1]);
      const prev = obj(bars[bars.length - 2]);
      const setup = obj(stock.primary_setup);
      const next = arr(stock.catalyst_roadmap).find((e) => e.type === "earnings" && !e.readthrough
                                                       && typeof e.days_until === "number" && (e.days_until as number) >= 0);
      return {
        symbol, name: stock.name, rs_rating: stock.rs_rating,
        close: n(last.close), change_pct: last.close && prev.close ? n(100 * (Number(last.close) / Number(prev.close) - 1)) : null,
        setup: setup.screen ? pick(setup, ["screen", "stage", "pivot", "gap_pct"]) : undefined,
        on_screens: arr(here.setups).length ? arr(here.setups).map((s) => pick(s, ["name", "stage", "pivot", "gap_pct"])) : undefined,
        next_report: next ? { date: next.date, days: next.days_until, confirmed: next.confirmed } : undefined,
        lately: arr(here.signals).length ? arr(here.signals).map((s) => pick(s, ["label", "date", "tone"])) : undefined,
        lockup: here.lockup ?? undefined,
        buyback_window: here.window ? pick(here.window, ["state", "since", "until"]) : undefined,
        against_its_industry: obj(stock.leadership).label ?? undefined,
        changed_lately: arr(changes[symbol]).length
          ? arr(changes[symbol]).slice(0, 6).map((c) => ({ date: c.date, what: c.kind, line: clip(c.line, 140) }))
          : undefined,
        page: `/stocks/${symbol}`,
      };
    });
    return say({
      ...standing(), starred: symbols.length, shown: rows.length,
      note: "lately lists what the site has on each stock from the last thirty days; tone is how it leans for a holder. changed_lately is what is new in the last few sessions: filings, insiders, Congress, analysts, earnings ahead, levels and screens.",
      rows, page: "/watchlist",
    }, "Ask about a few of the stocks by name with get_stock.");
  },
};

export const TOOLS: Tool[] = [getEditionTool, listScreensTool, getScreenTool, getStockTool,
                              getEarningsTool, getMarketContextTool, searchStocksTool, topStocksTool,
                              getFilingsTool, getBuybacksTool, getLevelsTool, getSeriesTool,
                              getHedgeFundsTool, getCongressTool, getInsidersTool, getOptionsActivityTool,
                              getCalendarTool, getMacroTool, getGroupsTool, getEtfsTool, getTrackRecordTool,
                              getMarketNewsTool, getMyWatchlistTool, getScreenerTool];
