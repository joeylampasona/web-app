import "server-only";
import fs from "node:fs";
import path from "node:path";
import { getMeta, getStock } from "./data";
import {
  PERIOD_BARS, standingOf, type NameRead, type Period, type Returns, type Standing,
} from "./sectorShared";

export * from "./sectorShared";

/**
 * Sector research: hand-written breakdowns of a theme into layers, with the
 * established and speculative names in each.
 *
 * The words are editorial and live in content/sectors as JSON, written when
 * the research was done. The numbers are not: every price, 50-day average and
 * dated event on these pages is read from the same nightly files as the rest
 * of the site, so a status here is never older than tonight's edition. A name
 * the pipeline does not follow (an OTC listing, an ETF, a micro cap below the
 * universe's floor) says so instead of showing a figure from somewhere else.
 */

export interface SectorName { symbol: string; role: string; binary: boolean }

export interface SectorLayer {
  slug: string; name: string; tagline: string; style: string; tone: string;
  highlight: boolean; summary: string; what: string; how: string[];
  solid: SectorName[]; speculative: SectorName[]; none_note: string | null;
  catalysts: string[]; risks: string[]; read: string; next: string | null;
}

export interface SectorEtf { symbol: string; issuer: string; holds: string; best_for: string }

export interface CalendarEntry {
  /** ISO date when one has been set; null when only a window is known. */
  date: string | null;
  /** The window in words, for entries with no firm date ("Late Jan"). */
  when: string | null;
  symbol: string; binary: boolean; title: string; detail: string;
  /** "event" is a dated non-earnings item: a deadline, a lockup expiry. An
   *  empty symbol marks a sector-wide entry. */
  kind: "fda" | "data" | "earnings" | "event";
  /** Announced by the company, as opposed to estimated from past timing. */
  date_firm: boolean;
}

export interface SectorFile {
  slug: string; title: string; part: string | null; written: string;
  dek: string; note: string; highlight_label: string;
  /** "editorial": the highlight is the writer's call and fixed.
   *  "events": a layer is highlighted when one of its names has a dated
   *  event inside the window, worked out tonight. */
  highlight_mode: "editorial" | "events";
  layers: SectorLayer[]; etfs: SectorEtf[]; shelf: string;
  calendar: CalendarEntry[]; calendar_note?: string;
}

export interface SectorIndexRow { slug: string; title: string; part: string | null; layers: number; dek: string }

const DIR = path.join(process.cwd(), "content", "sectors");
const EVENT_WINDOW_DAYS = 60;

export function listSectors(): SectorIndexRow[] {
  try {
    return JSON.parse(fs.readFileSync(path.join(DIR, "index.json"), "utf-8")) as SectorIndexRow[];
  } catch {
    return [];
  }
}

export function getSector(slug: string): SectorFile | null {
  if (!/^[a-z0-9-]+$/.test(slug)) return null;
  try {
    return JSON.parse(fs.readFileSync(path.join(DIR, `${slug}.json`), "utf-8")) as SectorFile;
  } catch {
    return null;
  }
}

const NO_RETURNS: Returns = { d1: null, w1: null, m1: null, m3: null };
const SPARK_BARS = 63;
const INDEX_BARS = 126;

function daysBetween(fromIso: string, toIso: string): number {
  const a = Date.parse(`${fromIso}T00:00:00Z`);
  const b = Date.parse(`${toIso}T00:00:00Z`);
  return Math.round((b - a) / 86_400_000);
}

const cache = new Map<string, ReturnType<typeof readStock>>();

function readStock(symbol: string) {
  const stock = getStock(symbol);
  if (!stock || !stock.bars?.length) return null;
  const closes = stock.bars.map((b) => b.close).filter((c) => Number.isFinite(c));
  const last = stock.bars[stock.bars.length - 1];
  const prev = stock.bars.length > 1 ? stock.bars[stock.bars.length - 2] : null;
  const sma50 = closes.length >= 50
    ? closes.slice(-50).reduce((s, c) => s + c, 0) / 50
    : null;
  const roadmap = ((stock as unknown as { catalyst_roadmap?: { type: string; date: string; confirmed?: string; type_label?: string; title?: string; readthrough?: unknown }[] })
    .catalyst_roadmap ?? []);
  const ret = { ...NO_RETURNS };
  for (const [k, n] of Object.entries(PERIOD_BARS) as [Period, number][]) {
    const base = closes.length > n ? closes[closes.length - 1 - n] : null;
    ret[k] = base ? Math.round(((last.close / base) - 1) * 10000) / 100 : null;
  }
  const tail = closes.slice(-SPARK_BARS);
  const lo = Math.min(...tail), hi = Math.max(...tail);
  const spark = tail.length >= 2 && hi > lo ? tail.map((c) => Math.round(((c - lo) / (hi - lo)) * 100)) : null;
  const series = stock.bars.slice(-INDEX_BARS).map((b) => [b.time, b.close] as [string, number]);
  return {
    close: last.close,
    change_pct: prev && prev.close ? ((last.close / prev.close) - 1) * 100 : null,
    sma50,
    roadmap,
    ret,
    spark,
    series,
    rs: typeof stock.rs_rating === "number" ? stock.rs_rating : null,
    name: stock.name ?? null,
  };
}

function stockFacts(symbol: string) {
  if (!cache.has(symbol)) cache.set(symbol, readStock(symbol));
  return cache.get(symbol) ?? null;
}

export function asOf(): string | null {
  return getMeta()?.as_of ?? null;
}

function nearestEvent(symbol: string, sector: SectorFile, today: string | null) {
  if (!today) return null;
  const found: { date: string; days: number; label: string; firm: boolean }[] = [];
  for (const entry of sector.calendar) {
    if (entry.symbol !== symbol || !entry.date) continue;
    const days = daysBetween(today, entry.date);
    if (days >= 0 && days <= EVENT_WINDOW_DAYS) {
      const kind = entry.kind === "fda" ? "FDA decision" : entry.kind === "data" ? "Trial data" : entry.kind === "event" ? null : "Report";
      found.push({ date: entry.date, days, label: kind ? `${kind}: ${entry.title}` : entry.title, firm: entry.date_firm });
    }
  }
  for (const item of stockFacts(symbol)?.roadmap ?? []) {
    // Earnings only: an ex-dividend date is not the kind of event this flags.
    // And the company's own: a readthrough is a peer reporting (MU's date on
    // STX), which read as STX's earnings when it was let through.
    if (!item.date || item.type !== "earnings" || item.readthrough) continue;
    const days = daysBetween(today, item.date);
    if (days >= 0 && days <= EVENT_WINDOW_DAYS) {
      found.push({ date: item.date, days, label: item.type_label ?? item.title ?? "Scheduled event",
                   firm: item.confirmed === "confirmed" });
    }
  }
  found.sort((a, b) => a.days - b.days);
  return found[0] ?? null;
}

export function readLayer(sector: SectorFile, layer: SectorLayer): NameRead[] {
  const today = asOf();
  const rows: NameRead[] = [];
  const tiers: ["solid" | "speculative", SectorName[]][] = [["solid", layer.solid], ["speculative", layer.speculative]];
  for (const [tier, names] of tiers) {
    for (const n of names) {
      // Placeholders such as "Fusion" or "Platforms" name a group, not a listing.
      const isTicker = /^[A-Z.]{1,6}$/.test(n.symbol);
      const facts = isTicker ? stockFacts(n.symbol) : null;
      const vs50 = facts?.sma50 ? ((facts.close / facts.sma50) - 1) * 100 : null;
      rows.push({
        symbol: n.symbol, role: n.role, binary: n.binary, tier,
        layer: layer.name, layerSlug: layer.slug,
        standing: standingOf(vs50),
        close: facts?.close ?? null, change_pct: facts?.change_pct ?? null,
        sma50: facts?.sma50 ?? null, vs50,
        event: isTicker ? nearestEvent(n.symbol, sector, today) : null,
        ret: facts?.ret ?? NO_RETURNS,
        spark: facts?.spark ?? null,
        rs: facts?.rs ?? null,
        name: facts?.name ?? null,
      });
    }
  }
  return rows;
}

/** Every name in the sector once, in layer order; a name listed in two layers
 *  keeps its first. */
export function readSector(sector: SectorFile): NameRead[] {
  const seen = new Set<string>();
  const out: NameRead[] = [];
  for (const layer of sector.layers) {
    for (const row of readLayer(sector, layer)) {
      if (seen.has(row.symbol)) continue;
      seen.add(row.symbol);
      out.push(row);
    }
  }
  return out;
}

export function layerHighlighted(sector: SectorFile, rows: NameRead[]): boolean {
  return rows.some((r) => r.event !== null);
}

export interface SectorSummary {
  tracked: number; untracked: number;
  counts: Record<Exclude<Standing, "untracked">, number>;
  nextEvent: { symbol: string; date: string; days: number; label: string } | null;
}

export function summarise(rows: NameRead[]): SectorSummary {
  const counts = { near: 0, extended: 0, stretched: 0, below: 0 };
  let untracked = 0;
  let next: SectorSummary["nextEvent"] = null;
  for (const r of rows) {
    if (r.standing === "untracked") untracked += 1;
    else counts[r.standing] += 1;
    if (r.event && (!next || r.event.days < next.days)) {
      next = { symbol: r.symbol, date: r.event.date, days: r.event.days, label: r.event.label };
    }
  }
  return { tracked: rows.length - untracked, untracked, counts, nextEvent: next };
}

/** The calendar with each dated entry's distance from tonight, past ones dropped. */
export function upcomingCalendar(sector: SectorFile): (CalendarEntry & { days: number | null })[] {
  const today = asOf();
  return sector.calendar
    .map((e) => ({ ...e, days: e.date && today ? daysBetween(today, e.date) : null }))
    .filter((e) => e.days === null || e.days >= 0);
}

/** The middle of the names' returns for each window: one outlier should not
 *  set the tone of a whole layer. */
export function medianReturns(rows: NameRead[]): Returns {
  const out = { ...NO_RETURNS };
  for (const k of Object.keys(PERIOD_BARS) as Period[]) {
    const v = rows.map((r) => r.ret[k]).filter((x): x is number => x != null).sort((a, b) => a - b);
    if (!v.length) continue;
    const m = Math.floor(v.length / 2);
    out[k] = v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2;
  }
  return out;
}

export interface SectorLine {
  /** Equal-weight value, 100 at the first session shown. */
  values: number[];
  dates: string[];
  change: number | null;
}

/**
 * The sector as one line: every tracked name weighted equally, each indexed to
 * 100 on the first session shown and averaged across the names that have a
 * close that day. Equal weight on purpose: a cap-weighted line of the AI chip
 * stack is mostly Nvidia, and the page is about the whole map.
 */
export function sectorLine(rows: NameRead[]): SectorLine | null {
  const series = new Map<string, Map<string, number>>();
  for (const r of rows) {
    if (series.has(r.symbol)) continue;
    const f = /^[A-Z.]{1,6}$/.test(r.symbol) ? stockFacts(r.symbol) : null;
    if (f?.series?.length) series.set(r.symbol, new Map(f.series));
  }
  if (!series.size) return null;
  const dates = [...new Set([...series.values()].flatMap((m) => [...m.keys()]))].sort().slice(-INDEX_BARS);
  const values: number[] = [];
  const kept: string[] = [];
  for (const d of dates) {
    let sum = 0, n = 0;
    for (const m of series.values()) {
      const base = m.get(dates[0]);
      const c = m.get(d);
      if (base && c) { sum += c / base; n += 1; }
    }
    if (n) { values.push((sum / n) * 100); kept.push(d); }
  }
  if (values.length < 2) return null;
  return { values, dates: kept, change: values[values.length - 1] - 100 };
}

/** The equal-weight line's own return over each window. */
export function lineReturns(line: SectorLine | null): Returns {
  const out: Returns = { d1: null, w1: null, m1: null, m3: null };
  if (!line) return out;
  const v = line.values;
  for (const [k, n] of Object.entries(PERIOD_BARS) as [Period, number][]) {
    if (v.length > n) out[k] = (v[v.length - 1] / v[v.length - 1 - n] - 1) * 100;
  }
  return out;
}
