"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AuthGate } from "./AuthGate";
import { SignalBadges, StageBadge } from "./Badges";
import { Sparkline } from "./Sparkline";
import { TickerLink } from "./StockDrawer";
import { useWatchlist, MAX_TICKERS } from "@/lib/useWatchlist";
import { useGatedUrl } from "@/lib/useGated";
import { useAuth } from "@/lib/auth";
import { client } from "@/lib/supabase";
import { WatchStar } from "./WatchStar";
import { compactMoney, longDate, price } from "@/lib/format";
import type { BuybackWindow, FilingSignal } from "@/lib/types";
import { PriceChange } from "./PriceChange";

export interface WatchRow {
  symbol: string; name: string; rs_rating: number | string;
  stage: string | null; earnings_within_7d: boolean;
  days_until_earnings: number | null;
  /** Normalised price shape for the row's sparkline. Null when the published
   *  window was too short or dead flat. */
  spark?: number[] | null;
  spark_change_pct?: number | null;
}

/** What the subscriber's document says about one stock (publish/writer.py). */
interface WatchReading {
  setups?: { screen: string; name: string; stage: string; direction: string;
             pivot: number | null; gap_pct: number | null }[];
  earnings?: string;
  signals?: FilingSignal[];
  lockup?: { ends: string; days_left: number };
  window?: BuybackWindow;
}
interface WatchChange { kind: string; line: string; date: string; url: string }
interface WatchFile {
  as_of: string; stocks: Record<string, WatchReading>;
  /** What changed lately, a list a stock (digest/watch_changes.py). */
  changes?: Record<string, WatchChange[]>; changes_days?: number;
}

const CHANGE_LABEL: Record<string, string> = {
  filing: "Filed", buyback: "Buyback", insider: "Insiders", congress: "Congress", rating: "Analyst",
  earnings: "Earnings", level: "Level", rs_line: "RS line", screen: "Screen", funds: "Funds",
};

/** Everything new about the reader's stocks in the last few sessions,
 *  newest first, a line each. The same items the nightly email sends. */
function Lately({ changes, symbols, days }: { changes: Record<string, WatchChange[]>; symbols: string[]; days: number }) {
  const [all, setAll] = useState(false);
  const items = symbols.flatMap((symbol) => (changes[symbol] ?? []).map((c) => ({ ...c, symbol })))
    .sort((a, b) => b.date.localeCompare(a.date) || a.symbol.localeCompare(b.symbol));
  if (!items.length) {
    return <p className="caption muted" style={{ margin: 0 }}>Nothing new on your stocks in the last {days} sessions.</p>;
  }
  const shown = all ? items : items.slice(0, 12);
  return (
    <section className="card stack" style={{ gap: "var(--gap-sm)" }}>
      <div className="eyebrow">What changed lately</div>
      <ul className="stack" style={{ gap: 6, margin: 0, padding: 0, listStyle: "none" }}>
        {shown.map((item, i) => (
          <li key={`${item.symbol}-${i}`} className="row wrap" style={{ gap: 8, alignItems: "baseline" }}>
            <span className="caption dim num" style={{ minWidth: 48 }}>{longDate(item.date).replace(/, \d{4}$/, "")}</span>
            <TickerLink symbol={item.symbol}><span className="mono" style={{ color: "var(--link)" }}>{item.symbol}</span></TickerLink>
            <span className="badge">{CHANGE_LABEL[item.kind] ?? item.kind}</span>
            <span style={{ minWidth: 0, flex: "1 1 240px" }}>
              {item.line}
              {item.url && <> · <a href={item.url} target="_blank" rel="noopener noreferrer" style={{ textDecoration: "underline" }}>source</a></>}
            </span>
          </li>
        ))}
      </ul>
      {items.length > shown.length && (
        <button type="button" className="control" onClick={() => setAll(true)}>Show all {items.length}</button>
      )}
      <p className="caption dim" style={{ margin: 0 }}>
        With watchlist alerts on in <Link href="/settings" style={{ textDecoration: "underline" }}>settings</Link>,
        each of these is emailed to you once, the night it appears.
      </p>
    </section>
  );
}

/** Days from the edition's date to a day; null when either is missing. */
function daysTo(day: string | null | undefined, asOf: string | undefined): number | null {
  if (!day || !asOf) return null;
  return Math.round((Date.parse(`${day}T12:00:00Z`) - Date.parse(`${asOf}T12:00:00Z`)) / 86_400_000);
}

/** The setup a reader is still deciding about, before one that has played out. */
const STAGE_ORDER = ["fresh_breakout", "forming", "climbing", "played_out"];

/* ── the board the route builds (lib/watchBoard.ts) ───────────────────── */

type Group = { slug: string; name: string; state: string | null; href: string };
interface Flows {
  insiders: { days: number; buys: number; sells: number; buyValue: number; sellValue: number;
              last: { date: string; who: string; role: string; direction: string; value: number | null } | null } | null;
  congress: { recent: number; days: number;
              last: { member: string; type: string; date: string | null; amount: string | null } | null } | null;
  funds: { n: number; new: number; added: number; trimmed: number; sold: number; period: string | null } | null;
  short: { days_to_cover: number | null; chg_pct: number | null; settlement: string | null } | null;
}
interface PaidExtra extends WatchReading {
  buyback?: { spent_ttm: number | null; pct_cap: number | null; authorized: number | null;
              last: { filed: string | null; kind: string | null; amount: number | null; pct_cap: number | null } | null };
  funds?: { opened?: string[]; added?: string[]; sold?: string[]; period?: string | null };
  analyst?: { day: string; firm: string; action: string; to_grade: string | null; target: number | null };
}
interface BoardRow {
  symbol: string; name: string; close: number | null; d1: number | null; w1: number | null; m1: number | null;
  rs: number | null; vs50: number | null; vs200: number | null; uptrend: boolean | null; offHigh: number | null;
  since: { starred: string; date: string; close: number; pct: number; from: "star" | "chart" } | null;
  report: { date: string; days: number; firm: boolean } | null;
  note: string | null;
  industry: Group | null; themes: Group[]; series: { slug: string; title: string }[];
  flows: Flows; paid: PaidExtra | null; gold: number | null;
}
interface PriceAlert {
  id: string; symbol: string; kind: "above" | "below" | "up_pct" | "down_pct"; level: number;
  base: number | null; created_at: string; fired_at: string | null; fired_price: number | null;
}
export interface Board {
  as_of: string | null; paid: boolean; rows: BoardRow[];
  health: {
    count: number; uptrend: number; measured: number; avgRs: number | null; leaders: number;
    avgWeek: number | null; avgSince: number | null; up: number; down: number;
    reportingThisWeek: string[];
    concentration: { label: string; kind: string; share: number; symbols: string[] }[];
    weakGroups: { name: string; state: string; symbols: string[] }[];
    best: { symbol: string; pct: number } | null; worst: { symbol: string; pct: number } | null;
  };
  suggestions: { symbol: string; name: string; rs: number; why: string; shared: number; gold: number | null }[];
  calendar: { date: string; symbols: string[] }[];
  changes: Record<string, WatchChange[]> | null; changes_days: number | null;
  notes: boolean; alerts: PriceAlert[] | null; alert_limit: number;
}

const QUADRANT: Record<string, string> = {
  powering_up: "Powering up", turning_up: "Turning up", cooling_off: "Cooling off", falling_back: "Falling back",
};
const SORTS: [string, string][] = [
  ["attention", "Worth a look first"], ["move", "Biggest move this week"], ["since", "Since you starred it"],
  ["rs", "RS rating"], ["report", "Next report"], ["added", "Order starred"],
];
const GROUPS: [string, string][] = [["none", "No grouping"], ["industry", "By industry"], ["theme", "By theme"]];
const VIEW_KEY = "watchlist.view.v1";

function shortDate(iso: string | null | undefined): string {
  return iso ? longDate(iso).replace(/, \d{4}$/, "") : "";
}

function signed(v: number | null | undefined, digits = 1): string {
  return v === null || v === undefined ? "—" : `${v > 0 ? "+" : ""}${v.toFixed(digits)}%`;
}

function tone(v: number | null | undefined): string {
  return v === null || v === undefined || v === 0 ? "var(--text-secondary)" : v > 0 ? "var(--gain)" : "var(--loss)";
}

/** How a list of starred stocks stands, in one card. */
function HealthCard({ board }: { board: Board }) {
  const h = board.health;
  if (!h.count) return null;
  const tiles: [string, React.ReactNode, string][] = [
    ["In an uptrend", `${h.uptrend} of ${h.measured}`, "over the 50- and 200-day"],
    ["Average RS", h.avgRs ?? "—", `${h.leaders} leader${h.leaders === 1 ? "" : "s"} at 80+`],
    ["This week", <span key="w" style={{ color: tone(h.avgWeek) }}>{signed(h.avgWeek)}</span>, `${h.up} up, ${h.down} down`],
    ["Since you starred", <span key="s" style={{ color: tone(h.avgSince) }}>{signed(h.avgSince)}</span>, "on average"],
  ];
  const lines: React.ReactNode[] = [];
  if (h.best && h.worst && h.best.symbol !== h.worst.symbol) {
    lines.push(<>Best since you starred it: <b>{h.best.symbol}</b> {signed(h.best.pct)}. Worst: <b>{h.worst.symbol}</b> {signed(h.worst.pct)}.</>);
  }
  if (h.reportingThisWeek.length) {
    lines.push(<>Reporting within a week: <b>{h.reportingThisWeek.join(", ")}</b>.</>);
  }
  for (const c of h.concentration.slice(0, 2)) {
    lines.push(<>{c.share}% of your list is {c.label} ({c.symbols.join(", ")}).</>);
  }
  for (const g of h.weakGroups) {
    lines.push(<span style={{ color: "var(--warn)" }}>{g.symbols.join(", ")} {g.symbols.length === 1 ? "sits" : "sit"} in {g.name}, which is falling back: weak and getting weaker.</span>);
  }
  return (
    <section className="card stack" style={{ gap: "var(--gap-sm)" }}>
      <div className="eyebrow">Your list at a glance</div>
      <div className="watch-tiles">
        {tiles.map(([label, value, sub]) => (
          <div key={label}>
            <div className="caption muted">{label}</div>
            <div className="num" style={{ fontSize: "var(--size-h3)" }}>{value}</div>
            <div className="caption dim">{sub}</div>
          </div>
        ))}
      </div>
      {lines.length > 0 && (
        <ul className="caption" style={{ margin: 0, paddingLeft: 18 }}>
          {lines.map((l, i) => <li key={i} style={{ marginTop: 2 }}>{l}</li>)}
        </ul>
      )}
    </section>
  );
}

/** Each of the reader's own reports in the coming weeks, a date a line. */
function Calendar({ board }: { board: Board }) {
  if (!board.calendar.length) return null;
  return (
    <section className="card stack" style={{ gap: 6 }}>
      <div className="eyebrow">Your earnings calendar</div>
      {board.calendar.map((d) => (
        <div key={d.date} className="row wrap" style={{ gap: 8, alignItems: "baseline" }}>
          <span className="caption dim num" style={{ minWidth: 92 }}>
            {new Date(`${d.date}T12:00:00Z`).toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric", timeZone: "UTC" })}
          </span>
          {d.symbols.map((s) => (
            <TickerLink key={s} symbol={s}><span className="mono" style={{ color: "var(--link)" }}>{s}</span></TickerLink>
          ))}
        </div>
      ))}
      <p className="caption dim" style={{ margin: 0 }}>The next 45 days. A date the company has not confirmed is an estimate.</p>
    </section>
  );
}

const ACTION: Record<string, string> = {
  up: "upgraded it to", down: "downgraded it to", init: "started at", main: "kept it at",
  reit: "reiterated", target: "moved its target",
};

/** What insiders, Congress, the funds and the company itself have done. */
function FlowLine({ row, paid }: { row: BoardRow; paid: boolean }) {
  const f = row.flows;
  const p = row.paid;
  const parts: React.ReactNode[] = [];
  const tag = (label: string) => <span className="badge" style={{ marginRight: 4 }}>{label}</span>;
  if (f.insiders) {
    const i = f.insiders;
    parts.push(<span key="ins">{tag("Insiders")}
      {i.buys ? <span style={{ color: "var(--gain)" }}>{i.buys} buy{i.buys === 1 ? "" : "s"} {compactMoney(i.buyValue)}</span> : "no buys"}
      {", "}{i.sells} sale{i.sells === 1 ? "" : "s"}{i.sells ? ` ${compactMoney(i.sellValue)}` : ""} in {i.days} days
      {i.last && <span className="muted"> · last {i.last.direction === "buy" ? "bought" : "sold"} {compactMoney(i.last.value)}, {shortDate(i.last.date)}</span>}
    </span>);
  }
  if (f.congress) {
    const c = f.congress;
    parts.push(<span key="con">{tag("Congress")}
      {c.recent} trade{c.recent === 1 ? "" : "s"} in {c.days} days
      {c.last && <span className="muted"> · last {c.last.member}, {c.last.type}{c.last.date ? `, ${shortDate(c.last.date)}` : ""}</span>}
    </span>);
  }
  if (f.funds) {
    const h = f.funds;
    const names = p?.funds;
    parts.push(<span key="funds">{tag("Hedge funds")}
      {h.n} hold it · {h.new} new, {h.added} added, {h.sold} sold out
      {names?.opened?.length ? <span className="muted"> · opened: {names.opened.join(", ")}</span> : null}
      {names?.added?.length ? <span className="muted"> · added: {names.added.join(", ")}</span> : null}
      {names?.sold?.length ? <span className="muted"> · sold: {names.sold.join(", ")}</span> : null}
    </span>);
  }
  if (paid && p?.buyback) {
    const b = p.buyback;
    parts.push(<span key="bb">{tag("Buyback")}
      {b.spent_ttm ? <>{compactMoney(b.spent_ttm)} bought back in a year{b.pct_cap != null ? ` (${b.pct_cap.toFixed(1)}% of its value)` : ""}</> : "no buying in the last year"}
      {b.last?.filed && <span className="muted"> · announced {b.last.amount ? compactMoney(b.last.amount) : ""} {shortDate(b.last.filed)}</span>}
    </span>);
  }
  if (paid && p?.analyst) {
    const a = p.analyst;
    parts.push(<span key="an">{tag("Analyst")}
      {a.firm} {ACTION[a.action] ?? a.action}{a.to_grade && a.action !== "target" ? ` ${a.to_grade}` : ""}
      {a.target ? `, target ${price(a.target, 0)}` : ""} <span className="muted">· {shortDate(a.day)}</span>
    </span>);
  }
  if (f.short?.days_to_cover != null && f.short.days_to_cover >= 3) {
    parts.push(<span key="short">{tag("Short")}{f.short.days_to_cover.toFixed(1)} days to cover
      {f.short.chg_pct != null && <span className="muted"> · {signed(f.short.chg_pct)} since the last report</span>}</span>);
  }
  if (!parts.length) return null;
  return <div className="watch-flows caption">{parts}</div>;
}

/** Why the reader starred it, in their own words. Saved to their own row. */
function NoteEditor({ symbol, note, onSaved }: { symbol: string; note: string | null; onSaved: () => void }) {
  const [open, setOpen] = useState(false);
  const [draft, setDraft] = useState(note ?? "");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const save = async () => {
    const supabase = client();
    if (!supabase) return;
    setBusy(true); setErr(null);
    const { error } = await supabase.from("watchlist").update({ note: draft.trim() || null }).eq("symbol", symbol);
    setBusy(false);
    if (error) { setErr(error.message); return; }
    setOpen(false); onSaved();
  };
  if (!open) {
    return note
      ? <p className="caption watch-note" style={{ margin: "6px 0 0" }}>
          <span className="muted">Your note:</span> {note}{" "}
          <button type="button" className="linklike caption" onClick={() => { setDraft(note); setOpen(true); }}>edit</button>
        </p>
      : <button type="button" className="linklike caption" onClick={() => setOpen(true)}>Add a note</button>;
  }
  return (
    <div className="stack" style={{ gap: 6, marginTop: 6 }}>
      <textarea className="control" rows={2} maxLength={280} value={draft} placeholder="Why you are watching it"
                onChange={(e) => setDraft(e.target.value)} style={{ width: "100%", padding: 8, minHeight: 56 }} />
      <div className="row" style={{ gap: 8 }}>
        <button type="button" className="control" disabled={busy} onClick={() => void save()}>Save</button>
        <button type="button" className="control" onClick={() => setOpen(false)}>Cancel</button>
        <span className="caption dim">{draft.length}/280</span>
      </div>
      {err && <span className="caption" style={{ color: "var(--warn)" }}>{err}</span>}
    </div>
  );
}

const KIND_LABEL: Record<PriceAlert["kind"], string> = {
  above: "rises to", below: "falls to", up_pct: "is up", down_pct: "is down",
};

function alertText(a: PriceAlert): string {
  return a.kind === "above" || a.kind === "below"
    ? `${KIND_LABEL[a.kind]} ${price(a.level)}`
    : `${KIND_LABEL[a.kind]} ${a.level}% from ${price(a.base)}`;
}

/** The reader's own price alerts on one stock, and a form for another. */
function AlertEditor({ row, alerts, limit, waiting, onChanged }: {
  row: BoardRow; alerts: PriceAlert[]; limit: number; waiting: number; onChanged: () => void;
}) {
  const { user } = useAuth();
  const [open, setOpen] = useState(false);
  const [kind, setKind] = useState<PriceAlert["kind"]>("above");
  const [level, setLevel] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const mine = alerts.filter((a) => a.symbol === row.symbol);

  const add = async () => {
    const supabase = client();
    const value = Number(level);
    if (!supabase || !user || row.close == null) return;
    if (!Number.isFinite(value) || value <= 0) { setErr("Enter a price or a percentage above zero."); return; }
    if (kind === "above" && value <= row.close) { setErr(`It is already at ${price(row.close)}. Pick a price above that.`); return; }
    if (kind === "below" && value >= row.close) { setErr(`It is already at ${price(row.close)}. Pick a price below that.`); return; }
    if ((kind === "up_pct" || kind === "down_pct") && value > 500) { setErr("Up to 500%."); return; }
    setBusy(true); setErr(null);
    const { error } = await supabase.from("price_alerts")
      .insert({ user_id: user.id, symbol: row.symbol, kind, level: value, base: row.close });
    setBusy(false);
    if (error) { setErr(error.message); return; }
    setLevel(""); setOpen(false); onChanged();
  };
  const remove = async (id: string) => {
    const supabase = client();
    if (!supabase) return;
    const { error } = await supabase.from("price_alerts").delete().eq("id", id);
    if (error) { setErr(error.message); return; }
    onChanged();
  };

  return (
    <div className="stack" style={{ gap: 4 }}>
      {mine.map((a) => (
        <div key={a.id} className="row wrap caption" style={{ gap: 8 }}>
          <span className={a.fired_at ? "dim" : ""}>
            Alert when it {alertText(a)}
            {a.fired_at ? ` · sent ${shortDate(a.fired_at.slice(0, 10))} at ${price(a.fired_price)}` : " · waiting"}
          </span>
          <button type="button" className="linklike caption" onClick={() => void remove(a.id)}>remove</button>
        </div>
      ))}
      {!open && (
        <button type="button" className="linklike caption" style={{ alignSelf: "flex-start" }}
                onClick={() => setOpen(true)} disabled={waiting >= limit}
                title={waiting >= limit ? `You have ${waiting} alerts waiting, the most this account holds.` : undefined}>
          {waiting >= limit ? `Alerts full (${limit})` : "Set a price alert"}
        </button>
      )}
      {open && (
        <div className="row wrap" style={{ gap: 6, alignItems: "center" }}>
          <span className="caption">Email me when {row.symbol}</span>
          <select className="control" value={kind} aria-label="Kind of alert"
                  onChange={(e) => setKind(e.target.value as PriceAlert["kind"])}>
            <option value="above">rises to</option>
            <option value="below">falls to</option>
            <option value="up_pct">is up (%)</option>
            <option value="down_pct">is down (%)</option>
          </select>
          <input className="control" inputMode="decimal" value={level} aria-label="Level"
                 placeholder={kind.endsWith("pct") ? "10" : row.close != null ? row.close.toFixed(2) : ""}
                 onChange={(e) => setLevel(e.target.value.replace(/[^0-9.]/g, ""))} style={{ width: 96 }} />
          <button type="button" className="control" disabled={busy} onClick={() => void add()}>Set</button>
          <button type="button" className="control" onClick={() => { setOpen(false); setErr(null); }}>Cancel</button>
        </div>
      )}
      {err && <span className="caption" style={{ color: "var(--warn)" }}>{err}</span>}
    </div>
  );
}

/** Whether a row has something a reader should look at this week. */
function pressing(row: BoardRow, asOf: string | undefined): boolean {
  const r = row.paid;
  if (row.report && row.report.days <= 7) return true;
  if (!r) return false;
  const opens = r.window?.state === "closed" ? daysTo(r.window.until, asOf) : null;
  return Boolean(r.signals?.some((s) => s.tone === "warning"))
    || (r.lockup !== undefined && r.lockup.days_left >= 0 && r.lockup.days_left <= 10)
    || (opens !== null && opens >= 0 && opens <= 7);
}

function sortRows(rows: BoardRow[], sort: string, asOf: string | undefined, order: string[]): BoardRow[] {
  const by = (key: (r: BoardRow) => number | null, desc = true) => [...rows].sort((a, b) => {
    const x = key(a), y = key(b);
    if (x === null && y === null) return 0;
    if (x === null) return 1;
    if (y === null) return -1;
    return desc ? y - x : x - y;
  });
  switch (sort) {
    case "move": return by((r) => (r.w1 === null ? null : Math.abs(r.w1)));
    case "since": return by((r) => r.since?.pct ?? null);
    case "rs": return by((r) => r.rs);
    case "report": return by((r) => r.report?.days ?? null, false);
    case "added": return by((r) => order.indexOf(r.symbol), false);
    default: return [...by((r) => (r.w1 === null ? null : Math.abs(r.w1)))]
      .sort((a, b) => Number(pressing(b, asOf)) - Number(pressing(a, asOf)));
  }
}

function groupRows(rows: BoardRow[], group: string): [string, BoardRow[]][] {
  if (group === "none") return [["", rows]];
  const out = new Map<string, BoardRow[]>();
  for (const r of rows) {
    const key = group === "industry" ? (r.industry?.name ?? "Other") : (r.themes[0]?.name ?? "No theme");
    out.set(key, [...(out.get(key) ?? []), r]);
  }
  return [...out.entries()].sort((a, b) => b[1].length - a[1].length || a[0].localeCompare(b[0]));
}

/** One starred stock, read: price and moves, since the star, its flows, the
 *  subscriber's reading, the reader's note and their alerts. */
function BoardRowView({ row, spark, board, onChanged }: {
  row: BoardRow; spark?: WatchRow; board: Board; onChanged: () => void;
}) {
  const asOf = board.as_of ?? undefined;
  const bits: React.ReactNode[] = [];
  if (row.since) {
    bits.push(<span key="since">
      <b style={{ color: tone(row.since.pct) }}>{signed(row.since.pct)}</b>{" "}
      {row.since.from === "star" ? `since you starred it ${shortDate(row.since.starred)}` : `since ${shortDate(row.since.date)}, as far back as the chart goes`}
      <span className="muted"> (from {price(row.since.close)})</span>
    </span>);
  }
  if (row.uptrend !== null) {
    bits.push(<span key="trend" className="muted">{row.uptrend ? "in an uptrend" : row.vs50 !== null && row.vs50 > 0 ? "over its 50-day, under its 200-day" : row.vs200 !== null && row.vs200 > 0 ? "under its 50-day, over its 200-day" : "under both averages"}</span>);
  }
  if (row.offHigh !== null) bits.push(<span key="high" className="muted">{row.offHigh < 0.5 ? "at its 52-week high" : `${row.offHigh.toFixed(0)}% off its high`}</span>);
  if (!row.paid && row.report && row.report.days <= 45) {
    bits.push(<span key="rep" className={row.report.days <= 7 ? "badge badge--warn" : "muted"}>
      reports {row.report.days === 0 ? "today" : row.report.days === 1 ? "tomorrow" : `in ${row.report.days} days`}</span>);
  }
  // An industry and a theme can share a name (Semiconductors): shown once.
  const groups = [row.industry, ...row.themes].filter((g): g is Group => Boolean(g && g.state))
    .filter((g, i, all) => all.findIndex((x) => x.name === g.name) === i);
  const waiting = (board.alerts ?? []).filter((a) => !a.fired_at).length;
  return (
    <div className="card watch-row">
      <div className="between" style={{ gap: "var(--gap-sm)" }}>
        <TickerLink symbol={row.symbol} className="grow" style={{ minWidth: 0 }}>
          <span className="mono" style={{ color: "var(--link)" }}>{row.symbol}</span>{" "}
          <span style={{ overflow: "hidden", textOverflow: "ellipsis" }}>{row.name}</span>
          {row.gold ? <span className="badge badge--gold" title={`Passes ${row.gold} of the long-term ideas`} style={{ marginLeft: 6 }}>&#9733; {row.gold}</span> : null}
        </TickerLink>
        <span className="row" style={{ gap: "var(--gap-sm)", flexShrink: 0 }}>
          {spark && <Sparkline points={spark.spark} changePct={spark.spark_change_pct} />}
          <span className="num footnote" style={{ color: tone(row.w1) }} title="The last five sessions">{signed(row.w1)}</span>
          <span className="num dim">{row.rs ?? "—"}</span>
        </span>
      </div>
      {bits.length > 0 && <div className="watch-reading caption">{bits}</div>}
      {row.paid && <Reading row={{ symbol: row.symbol } as WatchRow} reading={row.paid} asOf={asOf} />}
      <FlowLine row={row} paid={board.paid} />
      {groups.length > 0 && (
        <div className="caption muted" style={{ marginTop: 6 }}>
          {groups.map((g, i) => (
            <span key={g.href}>{i ? " · " : ""}<Link href={g.href} style={{ textDecoration: "underline" }}>{g.name}</Link>
              {" "}<span style={{ color: g.state === "falling_back" ? "var(--loss)" : g.state === "powering_up" ? "var(--gain)" : undefined }}>{QUADRANT[g.state!]?.toLowerCase()}</span></span>
          ))}
          {row.series.length > 0 && <> · in {row.series.map((s, i) => (
            <span key={s.slug}>{i ? ", " : ""}<Link href={`/sectors/${s.slug}`} style={{ textDecoration: "underline" }}>{s.title}</Link></span>))}</>}
        </div>
      )}
      <div className="row wrap" style={{ gap: "4px 18px", marginTop: 8, alignItems: "flex-start" }}>
        {board.notes && <NoteEditor symbol={row.symbol} note={row.note} onSaved={onChanged} />}
        {board.alerts !== null && (
          <AlertEditor row={row} alerts={board.alerts} limit={board.alert_limit} waiting={waiting} onChanged={onChanged} />
        )}
      </div>
    </div>
  );
}

/** Strong names that share the reader's stocks' groups and are not on the list. */
function Suggestions({ board }: { board: Board }) {
  if (!board.suggestions.length) return null;
  return (
    <section className="card stack" style={{ gap: 6 }}>
      <div className="eyebrow">Stocks like yours</div>
      {board.suggestions.map((s) => (
        <div key={s.symbol} className="between" style={{ gap: 8 }}>
          <TickerLink symbol={s.symbol} className="grow" style={{ minWidth: 0 }}>
            <span className="mono" style={{ color: "var(--link)" }}>{s.symbol}</span>{" "}
            <span style={{ overflow: "hidden", textOverflow: "ellipsis" }}>{s.name}</span>
            {s.gold ? <span className="badge badge--gold" style={{ marginLeft: 6 }}>&#9733; {s.gold}</span> : null}
            <span className="caption muted" style={{ display: "block" }}>{s.why}</span>
          </TickerLink>
          <span className="num dim">{s.rs}</span>
          <WatchStar symbol={s.symbol} />
        </div>
      ))}
      <p className="caption dim" style={{ margin: 0 }}>
        The strongest names, RS 80 and over, in the same industries, themes{board.paid ? " and research series" : ""} as
        your stocks, and not on your list. Strength so far, not a forecast.
      </p>
    </section>
  );
}

/** A short fingerprint of the list, so the fetch repeats when it changes
 *  without the tickers themselves riding in a URL (and a server log). */
function listKey(symbols: string[]): string {
  let h = 2166136261;
  for (const ch of symbols.join(",")) h = Math.imul(h ^ ch.charCodeAt(0), 16777619) >>> 0;
  return `${symbols.length}-${h.toString(36)}`;
}

function readView(): { sort: string; group: string } {
  try {
    const v = JSON.parse(window.localStorage.getItem(VIEW_KEY) ?? "{}");
    return { sort: typeof v.sort === "string" ? v.sort : "attention", group: typeof v.group === "string" ? v.group : "none" };
  } catch {
    return { sort: "attention", group: "none" };
  }
}

/**
 * The watchlist, read for you.
 *
 * Built by /api/watch from the reader's own rows (lib/watchBoard.ts): the list
 * at a glance, an earnings calendar of their own reports, what changed lately,
 * and each stock with its move since they starred it, what insiders, members
 * of Congress, the funds and the company itself have done, the subscriber's
 * reading of its setups and filings, their note and their price alerts. Then
 * the strong names that sit beside theirs.
 */
export function WatchlistPanel({ rows }: { rows: WatchRow[] }) {
  const { signedIn, ready, symbols, loading, error } = useWatchlist();
  const [rev, setRev] = useState(0);
  const [view, setView] = useState<{ sort: string; group: string }>({ sort: "attention", group: "none" });
  useEffect(() => { setView(readView()); }, []);
  const setAndKeep = (next: { sort: string; group: string }) => {
    setView(next);
    try { window.localStorage.setItem(VIEW_KEY, JSON.stringify(next)); } catch { /* storage unavailable */ }
  };
  const fetched = useGatedUrl<Board>(signedIn && !loading
    ? `/api/watch?k=${listKey(symbols)}&r=${rev}` : null);
  // Keep the last board on screen while a fresh one is fetched, so saving a
  // note does not blank the page.
  const [board, setBoard] = useState<Board | null>(null);
  useEffect(() => { if (fetched.state === "ready") setBoard(fetched.data); }, [fetched]);

  if (!ready) return null;
  if (!signedIn) {
    return (
      <AuthGate
        reason="Keep a watchlist"
        blurb={`Up to ${MAX_TICKERS} tickers, each with its move since you starred it, what insiders,
                Congress and the funds have done, your own notes and price alerts, and the
                strong names beside yours.`}
      />
    );
  }
  if (loading) return <p className="muted footnote">Fetching your list.</p>;

  const held = symbols.length;
  if (!board) {
    return fetched.state === "error"
      ? <p className="footnote" style={{ color: "var(--warn)" }}>Your list could not be read just now. Try again in a minute.</p>
      : <p className="muted footnote">{held ? "Reading your list." : "Nothing saved yet. Tap the star on any stock."}</p>;
  }
  return (
    <>
      {error && <p className="footnote" style={{ color: "var(--warn)" }}>Your list could not be read just now: {error}</p>}
      <BoardView board={board} symbols={symbols} rows={rows} view={view} setView={setAndKeep}
                 onChanged={() => setRev((n) => n + 1)} />
    </>
  );
}

/** The board drawn: everything below the sign-in and the fetch. */
export function BoardView({ board, symbols, rows, view, setView, onChanged }: {
  board: Board; symbols: string[]; rows: WatchRow[];
  view: { sort: string; group: string }; setView: (v: { sort: string; group: string }) => void;
  onChanged: () => void;
}) {
  const sparks = new Map(rows.map((r) => [r.symbol, r]));
  const asOf = board.as_of ?? undefined;
  const shown = board.rows.filter((r) => symbols.includes(r.symbol));
  const sorted = sortRows(shown, view.sort, asOf, symbols);
  const grouped = groupRows(sorted, view.group);
  const setAndKeep = setView;

  return (
    <div className="stack">
      {shown.length === 0 && <p className="muted footnote">Nothing saved yet. Tap the star on any stock.</p>}
      <HealthCard board={{ ...board, rows: shown }} />
      {!board.paid && shown.length > 0 && (
        <p className="caption dim" style={{ margin: 0 }}>
          With a subscription each stock also shows where it is on the screens and how far from its pivot,
          what was filed, its buyback, which hedge funds opened or sold it, the latest analyst call and gold
          stars, and you can set up to 50 price alerts. <Link href="/settings" style={{ textDecoration: "underline" }}>Subscribe in settings</Link>.
        </p>
      )}
      {board.alerts === null && shown.length > 0 && (
        <p className="caption dim" style={{ margin: 0 }}>Notes and price alerts are being switched on.</p>
      )}
      <Calendar board={board} />
      {board.changes && shown.length > 0 && (
        <Lately changes={board.changes} symbols={shown.map((r) => r.symbol)} days={board.changes_days ?? 5} />
      )}
      {shown.length > 1 && (
        <div className="row wrap" style={{ gap: 8 }}>
          <select className="control" value={view.sort} aria-label="Sort by"
                  onChange={(e) => setAndKeep({ ...view, sort: e.target.value })}>
            {SORTS.map(([k, label]) => <option key={k} value={k}>{label}</option>)}
          </select>
          <select className="control" value={view.group} aria-label="Group by"
                  onChange={(e) => setAndKeep({ ...view, group: e.target.value })}>
            {GROUPS.map(([k, label]) => <option key={k} value={k}>{label}</option>)}
          </select>
        </div>
      )}
      {grouped.map(([label, list]) => (
        <section key={label || "all"}>
          {label && <div className="eyebrow">{label} · {list.length}</div>}
          {list.map((row) => (
            <BoardRowView key={row.symbol} row={row} spark={sparks.get(row.symbol)} board={board} onChanged={onChanged} />
          ))}
        </section>
      ))}
      <Suggestions board={board} />
      {board.alerts !== null && shown.length > 0 && (
        <p className="caption dim" style={{ margin: 0 }}>
          Price alerts are checked through the trading day on delayed prices and sent once, by email and to any{" "}
          <Link href="/alerts" style={{ textDecoration: "underline" }}>phone with notifications on</Link>. You can have
          {" "}{board.alert_limit} waiting at a time. Measured, not advice.
        </p>
      )}
    </div>
  );
}

/** The second line of a row: what the site knows about the stock, in words. */
function Reading({ row, reading, asOf }: { row: WatchRow; reading: WatchReading; asOf: string | undefined }) {
  const setup = [...(reading.setups ?? [])]
    .sort((a, b) => STAGE_ORDER.indexOf(a.stage) - STAGE_ORDER.indexOf(b.stage))[0];
  const earn = daysTo(reading.earnings, asOf);
  const opens = reading.window?.state === "closed" ? daysTo(reading.window.until, asOf) : null;
  const short = setup?.direction === "short";
  const parts: React.ReactNode[] = [];
  if (setup) {
    const gap = setup.gap_pct;
    parts.push(
      <span key="setup">
        <StageBadge stage={setup.stage} /> on {setup.name}
        {setup.pivot != null && (
          <span className="muted">
            {" "}· {short ? "level" : "pivot"} {price(setup.pivot)}
            {gap != null ? `, ${Math.abs(gap).toFixed(1)}% ${gap >= 0 ? "above" : "below"} it` : ""}
          </span>
        )}
      </span>);
  }
  if (earn !== null && earn >= 0 && earn <= 45) {
    parts.push(
      <span key="earn" className={earn <= 7 ? "badge badge--warn" : "muted"}>
        reports {earn === 0 ? "today" : earn === 1 ? "tomorrow" : `in ${earn} days`}
        {earn > 7 && reading.earnings ? `, ${longDate(reading.earnings).replace(/, \d{4}$/, "")}` : ""}
      </span>);
  }
  if (!short && reading.signals?.length) {
    parts.push(<span key="signals" className="row wrap" style={{ gap: 4 }}>
      <SignalBadges signals={reading.signals} symbol={row.symbol} /></span>);
  }
  if (reading.lockup && reading.lockup.days_left >= 0) {
    parts.push(<span key="lockup" className="muted">
      lock-up ends about {longDate(reading.lockup.ends).replace(/, \d{4}$/, "")}</span>);
  }
  if (opens !== null && opens >= 0 && opens <= 14 && reading.window) {
    parts.push(<span key="window" className="muted">
      buyback window likely opens about {longDate(reading.window.until).replace(/, \d{4}$/, "")}</span>);
  }
  if (!parts.length) return null;
  return <div className="watch-reading caption">{parts}</div>;
}
