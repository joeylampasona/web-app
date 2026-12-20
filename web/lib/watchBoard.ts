import "server-only";
import { getGroup, getMeta, getRotation, getSearchIndex, getStock } from "./data";
import { getSector, listSectors } from "./sectors";
import { FREE_LAYERS } from "./sectorView";
import type { CongressTrade, HolderCounts, InsiderSummary, ShortInterest, StockFile } from "./types";

/**
 * One reader's watchlist, read for them: the board the watchlist page draws.
 *
 * Built on the server from the published files, for the rows the database
 * returned to that reader's own token (app/api/watch/route.ts), so nobody's
 * list leaves the request it was read for. The free half is what each stock's
 * public page already shows; the paid half (`paid` below) comes from the
 * subscriber's watch document, which the database only returns to a
 * subscriber. Nothing in here decides who may see what.
 */

export interface StarRow { symbol: string; created_at: string | null; note?: string | null }

export interface PaidReading {
  setups?: { screen: string; name: string; stage: string; direction: string;
             pivot: number | null; gap_pct: number | null }[];
  earnings?: string;
  signals?: { kind: string; label: string; tone: string; filed?: string; url?: string }[];
  lockup?: { ends: string; days_left: number };
  window?: { state: string; until?: string; since?: string };
  buyback?: { spent_ttm: number | null; pct_cap: number | null; authorized: number | null;
              last: { filed: string | null; kind: string | null; amount: number | null;
                      pct_cap: number | null } | null };
  funds?: { opened?: string[]; added?: string[]; sold?: string[]; period?: string | null };
  analyst?: { day: string; firm: string; action: string; to_grade: string | null; target: number | null };
}

export interface WatchDoc {
  as_of: string;
  stocks: Record<string, PaidReading>;
  changes?: Record<string, { kind: string; line: string; date: string; url: string }[]>;
  changes_days?: number;
}

export interface Flows {
  insiders: { days: number; buys: number; sells: number; buyValue: number; sellValue: number;
              last: { date: string; who: string; role: string; direction: string;
                      value: number | null } | null } | null;
  congress: { recent: number; days: number;
              last: { member: string; type: string; date: string | null; amount: string | null } | null } | null;
  funds: HolderCounts | null;
  short: ShortInterest | null;
}

export interface Group { slug: string; name: string; state: string | null; href: string }

export interface BoardRow {
  symbol: string; name: string;
  close: number | null; d1: number | null; w1: number | null; m1: number | null;
  rs: number | null; vs50: number | null; vs200: number | null; uptrend: boolean | null;
  offHigh: number | null;
  /** When it was starred, the close it is measured from, and the move since.
   *  `from` is "star" when the star's own session is on the chart, or
   *  "chart" when the star is older than the published bars and the move is
   *  from their first session instead. */
  since: { starred: string; date: string; close: number; pct: number; from: "star" | "chart" } | null;
  report: { date: string; days: number; firm: boolean } | null;
  note: string | null;
  industry: Group | null;
  themes: Group[];
  series: { slug: string; title: string }[];
  flows: Flows;
  paid: PaidReading | null;
  gold: number | null;
}

export interface Health {
  count: number;
  uptrend: number; measured: number;
  avgRs: number | null; leaders: number;
  avgWeek: number | null; avgSince: number | null;
  up: number; down: number;
  reportingThisWeek: string[];
  concentration: { label: string; kind: "industry" | "theme"; share: number; symbols: string[] }[];
  weakGroups: { name: string; state: string; symbols: string[] }[];
  best: { symbol: string; pct: number } | null;
  worst: { symbol: string; pct: number } | null;
}

export interface Suggestion {
  symbol: string; name: string; rs: number; why: string; shared: number; gold: number | null;
}

export interface Board {
  as_of: string | null;
  paid: boolean;
  rows: BoardRow[];
  health: Health;
  suggestions: Suggestion[];
  calendar: { date: string; symbols: string[] }[];
  changes: WatchDoc["changes"] | null;
  changes_days: number | null;
}

const CONGRESS_DAYS = 90;
const CALENDAR_DAYS = 45;
const SUGGESTIONS = 8;
const PER_GROUP = 3;
const LEADER_RS = 80;
const QUADRANT: Record<string, string> = {
  powering_up: "Powering up", turning_up: "Turning up",
  cooling_off: "Cooling off", falling_back: "Falling back",
};

function days(from: string, to: string): number {
  return Math.round((Date.parse(`${to}T12:00:00Z`) - Date.parse(`${from}T12:00:00Z`)) / 86_400_000);
}

function pct(a: number | null | undefined, b: number | null | undefined): number | null {
  return a && b ? Math.round(((a / b) - 1) * 1000) / 10 : null;
}

/** The day a star was set, in New York: a star at 9pm ET is that evening's. */
function starDay(iso: string | null): string | null {
  if (!iso) return null;
  const t = Date.parse(iso);
  if (!Number.isFinite(t)) return null;
  return new Date(t).toLocaleDateString("en-CA", { timeZone: "America/New_York" });
}

function rating(v: unknown): number | null {
  return typeof v === "number" ? v : null;
}

let seriesIndex: { at: number; free: Map<string, { slug: string; title: string }[]>;
                   all: Map<string, { slug: string; title: string }[]> } | null = null;

/** Which research series list each stock: every layer, and the free first
 *  layer only. The second is all a free reader may be told. */
function seriesBySymbol() {
  if (seriesIndex && Date.now() - seriesIndex.at < 10 * 60_000) return seriesIndex;
  const free = new Map<string, { slug: string; title: string }[]>();
  const all = new Map<string, { slug: string; title: string }[]>();
  for (const row of listSectors()) {
    const sector = getSector(row.slug);
    if (!sector) continue;
    const seen = new Set<string>();
    sector.layers.forEach((layer, index) => {
      for (const n of [...layer.solid, ...layer.speculative]) {
        if (!/^[A-Z.]{1,6}$/.test(n.symbol) || seen.has(n.symbol)) continue;
        seen.add(n.symbol);
        const entry = { slug: row.slug, title: row.title };
        all.set(n.symbol, [...(all.get(n.symbol) ?? []), entry]);
        if (index < FREE_LAYERS) free.set(n.symbol, [...(free.get(n.symbol) ?? []), entry]);
      }
    });
  }
  seriesIndex = { at: Date.now(), free, all };
  return seriesIndex;
}

function flows(stock: StockFile, asOf: string | null): Flows {
  const ins = stock.insiders as InsiderSummary | null;
  const lastDecision = ins?.recent?.find((t) => t.decision) ?? null;
  const trades = (stock.congress ?? []) as CongressTrade[];
  const dated = [...trades].sort((a, b) => String(b.traded ?? "").localeCompare(String(a.traded ?? "")));
  const recent = asOf ? dated.filter((t) => t.traded && days(t.traded, asOf) <= CONGRESS_DAYS) : dated;
  return {
    insiders: ins && (ins.buys || ins.sells) ? {
      days: ins.window_days, buys: ins.buys, sells: ins.sells,
      buyValue: ins.buy_value, sellValue: ins.sell_value,
      last: lastDecision ? { date: lastDecision.traded_at, who: lastDecision.owner, role: lastDecision.role,
                             direction: lastDecision.direction, value: lastDecision.value } : null,
    } : null,
    congress: dated.length ? {
      recent: recent.length, days: CONGRESS_DAYS,
      last: { member: dated[0].member, type: dated[0].type, date: dated[0].traded,
              amount: (dated[0] as CongressTrade & { amount?: string }).amount ?? null },
    } : null,
    funds: stock.holders && stock.holders.n ? stock.holders : null,
    short: stock.short_interest ?? null,
  };
}

function since(stock: StockFile, created: string | null) {
  const day = starDay(created);
  const bars = stock.bars ?? [];
  if (!day || !bars.length) return null;
  const last = bars[bars.length - 1];
  let at = bars.find((b) => b.time >= day);
  let from: "star" | "chart" = "star";
  if (!at) at = last;                          // starred after the last close
  else if (bars[0].time > day) from = "chart"; // starred before the chart begins
  const move = pct(last.close, at.close);
  return move === null ? null : { starred: day, date: at.time, close: at.close, pct: move, from };
}

export function buildBoard(stars: StarRow[], opts: {
  paid: boolean; watch: WatchDoc | null; gold: Map<string, number> | null;
}): Board {
  const meta = getMeta();
  const asOf = meta?.as_of ?? null;
  const rotation = getRotation();
  const states = new Map<string, string>();
  for (const p of rotation?.industries?.points ?? []) { if (p.quadrant) states.set(`industry:${p.id}`, p.quadrant); }
  for (const p of rotation?.themes?.points ?? []) { if (p.quadrant) states.set(`theme:${p.id}`, p.quadrant); }
  const themeNames = new Map<string, string>();
  const themeName = (slug: string) => {
    if (!themeNames.has(slug)) themeNames.set(slug, getGroup("themes", slug)?.name ?? slug);
    return themeNames.get(slug)!;
  };
  const series = seriesBySymbol();
  const starred = new Set(stars.map((s) => s.symbol.toUpperCase()));

  const rows: BoardRow[] = [];
  for (const star of stars) {
    const symbol = star.symbol.toUpperCase();
    const stock = getStock(symbol);
    if (!stock) continue;
    const bars = stock.bars ?? [];
    const closes = bars.map((b) => b.close);
    const close = closes.length ? closes[closes.length - 1] : null;
    const back = (n: number) => (closes.length > n ? closes[closes.length - 1 - n] : null);
    const sma50 = closes.length >= 50 ? closes.slice(-50).reduce((s, c) => s + c, 0) / 50 : null;
    const sma200 = [...(stock.sma200 ?? [])].reverse().find((v) => typeof v === "number") ?? null;
    const vs50 = pct(close, sma50), vs200 = pct(close, sma200);
    const high = stock.range_52w?.high ?? null;
    const next = (stock.catalyst_roadmap ?? [])
      .filter((c) => c.type === "earnings" && !c.readthrough && c.date && asOf && days(asOf, c.date) >= 0)
      .sort((a, b) => a.date.localeCompare(b.date))[0];
    const paidReading = opts.watch?.stocks?.[symbol] ?? null;
    const industrySlug = stock.industry_slug ?? null;
    rows.push({
      symbol, name: stock.name ?? symbol, close,
      d1: pct(close, back(1)), w1: pct(close, back(5)), m1: pct(close, back(21)),
      rs: rating(stock.rs_rating),
      vs50, vs200,
      uptrend: vs50 === null || vs200 === null ? null : vs50 > 0 && vs200 > 0,
      offHigh: close && high ? Math.max(0, Math.round((1 - close / high) * 1000) / 10) : null,
      since: since(stock, star.created_at),
      report: next && asOf ? { date: next.date, days: days(asOf, next.date), firm: next.confirmed === "confirmed" }
        : paidReading?.earnings && asOf && days(asOf, paidReading.earnings) >= 0
          ? { date: paidReading.earnings, days: days(asOf, paidReading.earnings), firm: false } : null,
      note: star.note ?? null,
      industry: industrySlug ? { slug: industrySlug, name: stock.industry,
                                 state: states.get(`industry:${industrySlug}`) ?? null,
                                 href: `/industries/${industrySlug}` } : null,
      themes: (stock.themes ?? []).map((slug) => ({ slug, name: themeName(slug),
                                                     state: states.get(`theme:${slug}`) ?? null,
                                                     href: `/themes/${slug}` })),
      series: (opts.paid ? series.all : series.free).get(symbol) ?? [],
      flows: flows(stock, asOf),
      paid: opts.paid ? paidReading : null,
      gold: opts.gold?.get(symbol) ?? null,
    });
  }

  return {
    as_of: asOf, paid: opts.paid, rows,
    health: health(rows, asOf),
    suggestions: suggest(rows, starred, opts.paid, opts.gold, series),
    calendar: calendar(rows),
    // Only the reader's own stocks: the document holds every stock's.
    changes: opts.paid && opts.watch?.changes
      ? Object.fromEntries(Object.entries(opts.watch.changes).filter(([s]) => starred.has(s))) : null,
    changes_days: opts.paid ? opts.watch?.changes_days ?? null : null,
  };
}

function health(rows: BoardRow[], asOf: string | null): Health {
  const measured = rows.filter((r) => r.uptrend !== null);
  const rated = rows.filter((r) => r.rs !== null);
  const weeks = rows.filter((r) => r.w1 !== null);
  const sinces = rows.filter((r) => r.since);
  const mean = (xs: number[]) => (xs.length ? (Math.round((xs.reduce((s, x) => s + x, 0) / xs.length) * 10) / 10) || 0 : null);

  const tally = new Map<string, { label: string; kind: "industry" | "theme"; symbols: string[] }>();
  for (const r of rows) {
    const groups: [string, string, "industry" | "theme"][] = [
      ...(r.industry ? [[`i:${r.industry.slug}`, r.industry.name, "industry"] as [string, string, "industry"]] : []),
      ...r.themes.map((t) => [`t:${t.slug}`, t.name, "theme"] as [string, string, "theme"]),
    ];
    for (const [key, label, kind] of groups) {
      const entry = tally.get(key) ?? { label, kind, symbols: [] };
      entry.symbols.push(r.symbol);
      tally.set(key, entry);
    }
  }
  const concentration = [...tally.values()]
    .filter((g) => g.symbols.length >= 2 && rows.length >= 3)
    .map((g) => ({ ...g, share: Math.round((g.symbols.length / rows.length) * 100) }))
    .sort((a, b) => b.share - a.share || a.label.localeCompare(b.label))
    .slice(0, 3);

  const weak = new Map<string, { name: string; state: string; symbols: string[] }>();
  for (const r of rows) {
    for (const g of [r.industry, ...r.themes]) {
      if (!g || g.state !== "falling_back") continue;
      const entry = weak.get(g.href) ?? { name: g.name, state: QUADRANT[g.state], symbols: [] };
      entry.symbols.push(r.symbol);
      weak.set(g.href, entry);
    }
  }

  const bySince = [...sinces].sort((a, b) => b.since!.pct - a.since!.pct);
  return {
    count: rows.length,
    uptrend: measured.filter((r) => r.uptrend).length, measured: measured.length,
    avgRs: rated.length ? Math.round(rated.reduce((s, r) => s + (r.rs ?? 0), 0) / rated.length) : null,
    leaders: rated.filter((r) => (r.rs ?? 0) >= LEADER_RS).length,
    avgWeek: mean(weeks.map((r) => r.w1!)),
    avgSince: mean(sinces.map((r) => r.since!.pct)),
    up: weeks.filter((r) => r.w1! > 0).length, down: weeks.filter((r) => r.w1! < 0).length,
    reportingThisWeek: rows.filter((r) => r.report && r.report.days <= 7).map((r) => r.symbol),
    concentration,
    weakGroups: [...weak.values()].sort((a, b) => b.symbols.length - a.symbols.length).slice(0, 3),
    best: bySince.length ? { symbol: bySince[0].symbol, pct: bySince[0].since!.pct } : null,
    worst: bySince.length > 1 ? { symbol: bySince[bySince.length - 1].symbol,
                                  pct: bySince[bySince.length - 1].since!.pct } : null,
  };
}

/**
 * Stocks like the reader's: the strongest names that share their stocks'
 * industries, themes and (where the reader may see them) research series,
 * and are not on the list. A name in more of those groups ranks higher.
 */
function suggest(rows: BoardRow[], starred: Set<string>, paid: boolean,
                 gold: Map<string, number> | null, series: ReturnType<typeof seriesBySymbol>): Suggestion[] {
  if (!rows.length) return [];
  const index = new Map(getSearchIndex().map((r) => [r.symbol, r]));
  const groups = new Map<string, { label: string; mine: number; members: string[] }>();
  const add = (key: string, label: string, members: () => string[]) => {
    const entry = groups.get(key);
    if (entry) { entry.mine += 1; return; }
    groups.set(key, { label, mine: 1, members: members() });
  };
  for (const r of rows) {
    if (r.industry) add(`i:${r.industry.slug}`, r.industry.name,
      () => (getGroup("industries", r.industry!.slug)?.members_detail ?? []).map((m) => m.symbol));
    for (const t of r.themes) add(`t:${t.slug}`, t.name,
      () => (getGroup("themes", t.slug)?.members_detail ?? []).map((m) => m.symbol));
    for (const s of r.series) add(`s:${s.slug}`, s.title, () => {
      const names: string[] = [];
      for (const [symbol, list] of (paid ? series.all : series.free)) {
        if (list.some((x) => x.slug === s.slug)) names.push(symbol);
      }
      return names;
    });
  }
  const scored = new Map<string, { score: number; shared: number; best: { label: string; mine: number } }>();
  for (const g of groups.values()) {
    for (const symbol of g.members) {
      if (starred.has(symbol)) continue;
      const row = index.get(symbol);
      const rs = typeof row?.rs_rating === "number" ? row.rs_rating : null;
      if (rs === null || rs < LEADER_RS) continue;
      const entry = scored.get(symbol) ?? { score: rs, shared: 0, best: g };
      entry.shared += 1;
      entry.score += 4 * g.mine;
      if (g.mine > entry.best.mine) entry.best = g;
      scored.set(symbol, entry);
    }
  }
  // At most a few under any one group, so one broad theme the reader leans on
  // does not fill the list by itself.
  const perGroup = new Map<string, number>();
  const picked = [...scored.entries()]
    .sort((a, b) => b[1].score - a[1].score || a[0].localeCompare(b[0]))
    .filter(([, s]) => {
      const n = perGroup.get(s.best.label) ?? 0;
      if (n >= PER_GROUP) return false;
      perGroup.set(s.best.label, n + 1);
      return true;
    })
    .slice(0, SUGGESTIONS);
  return picked
    .map(([symbol, s]) => {
      const row = index.get(symbol)!;
      return {
        symbol, name: row.name, rs: row.rs_rating as number, shared: s.shared,
        why: `${s.best.label}${s.best.mine > 1 ? `, with ${s.best.mine} of yours` : ", like one of yours"}`,
        gold: gold?.get(symbol) ?? null,
      };
    });
}

function calendar(rows: BoardRow[]): { date: string; symbols: string[] }[] {
  const by = new Map<string, string[]>();
  for (const r of rows) {
    if (!r.report || r.report.days > CALENDAR_DAYS) continue;
    by.set(r.report.date, [...(by.get(r.report.date) ?? []), r.symbol]);
  }
  return [...by.entries()].sort((a, b) => a[0].localeCompare(b[0]))
    .map(([date, symbols]) => ({ date, symbols: symbols.sort() }));
}

/** Gold stars by symbol from the subscriber's whole screener table. */
export function goldFrom(table: unknown, min = 3): Map<string, number> | null {
  const t = table as { cols?: string[]; rows?: unknown[][] } | null;
  if (!t?.cols || !Array.isArray(t.rows)) return null;
  const sym = t.cols.indexOf("symbol"), stars = t.cols.indexOf("stars");
  if (sym < 0 || stars < 0) return null;
  const out = new Map<string, number>();
  for (const r of t.rows) {
    const n = r[stars];
    if (typeof n === "number" && n >= min) out.set(String(r[sym]), n);
  }
  return out;
}
