"use client";

import { useState } from "react";
import { Locked } from "@/components/Locked";
import { PriceChange } from "@/components/PriceChange";
import { TickerLink } from "@/components/StockDrawer";
import { price, rsText, shortDate } from "@/lib/format";
import type { BoardFile, BoardRow } from "@/lib/types";
import { useGated } from "@/lib/useGated";

/**
 * A page of lists, each a table: At a level tonight, and what analysts
 * changed. One component because the two are the same shape -- a count and
 * rows per list, a first few of them free -- and differ only in the columns
 * each list shows.
 *
 * The public file carries the counts and a sample. A subscriber's page
 * fetches the lists whole from the same address behind the wall.
 */
type Column = {
  head: string;
  /** Right-aligned figures by default; text columns say so. */
  text?: boolean;
  cell: (row: BoardRow) => React.ReactNode;
};

const num = (v: unknown): number | null => (typeof v === "number" ? v : null);
const str = (v: unknown): string | null => (typeof v === "string" ? v : null);
const pct = (v: unknown, digits = 1) => {
  const n = num(v);
  return n === null ? "—" : `${n > 0 ? "+" : ""}${n.toFixed(digits)}%`;
};
const ago = (v: unknown) => {
  const n = num(v);
  return n === null ? "—" : n === 0 ? "today" : n === 1 ? "yesterday" : `${n} sessions ago`;
};

const SYMBOL: Column = {
  head: "Symbol", text: true,
  cell: (r) => <span className="mono"><TickerLink symbol={r.symbol}>{r.symbol}</TickerLink></span>,
};
const COMPANY: Column = { head: "Company", text: true, cell: (r) => r.name ?? "" };
const CLOSE: Column = { head: "Close", cell: (r) => price(r.close) };
const DAY: Column = { head: "Day", cell: (r) => <PriceChange value={r.change_pct ?? null} digits={1} /> };
const RS: Column = { head: "RS", cell: (r) => rsText(r.rs ?? null) };

const LEVEL: Column[] = [
  SYMBOL, COMPANY, CLOSE, DAY,
  { head: "Level", cell: (r) => price(num(r.level)) },
  { head: "Tested", cell: (r) => `${num(r.touches) ?? "—"}×` },
  { head: "Close from it", cell: (r) => pct(num(r.away_pct) === null ? null : -(num(r.away_pct) as number)) },
  { head: "A normal day", cell: (r) => (num(r.atr_pct) === null ? "—" : `${(num(r.atr_pct) as number).toFixed(1)}%`) },
  { head: "Last turned there", text: true, cell: (r) => ago(r.last_ago) },
  RS,
];

const grade = (r: BoardRow) => {
  const from = str(r.from_grade), to = str(r.to_grade);
  if (from && to && from !== to) return <>{from} <span className="dim">to</span> {to}</>;
  return to ?? from ?? "—";
};
const target = (r: BoardRow) => {
  const now = num(r.target), was = num(r.prior_target);
  if (now === null) return "—";
  return was !== null && was !== now
    ? <>{price(now, 0)} <span className="dim">from {price(was, 0)}</span></>
    : price(now, 0);
};
const RATING: Column[] = [
  { head: "Date", text: true, cell: (r) => shortDate(str(r.day)) },
  SYMBOL, COMPANY,
  { head: "Firm", text: true, cell: (r) => str(r.firm) ?? "" },
  { head: "Rating", text: true, cell: grade },
  { head: "Their target", cell: target },
  { head: "Target vs close", cell: (r) => pct(r.target_vs_close_pct, 0) },
  CLOSE,
];

const COLUMNS: Record<string, Column[]> = {
  support: LEVEL,
  resistance: LEVEL,
  gaps: [
    SYMBOL, COMPANY, CLOSE, DAY,
    { head: "Gap", text: true,
      cell: (r) => `${r.direction === "up" ? "Up" : "Down"}, ${shortDate(str(r.gap_date))}${r.on_earnings ? ", on earnings" : ""}` },
    { head: "Still open", cell: (r) => `${price(num(r.bottom))} to ${price(num(r.top))}` },
    { head: "Tonight", text: true, cell: (r) => (r.filled ? "Filled" : "Went into it") },
    RS,
  ],
  rs_lead: [
    SYMBOL, COMPANY, CLOSE, DAY, RS,
    { head: "Price from its high", cell: (r) => pct(r.price_off_high_pct) },
    { head: "Line, 3 months", cell: (r) => pct(r.line_3m_pct) },
    { head: "Line's high", text: true, cell: (r) => ago(r.high_ago) },
    { head: "Industry", text: true, cell: (r) => r.industry ?? "" },
  ],
  earnings: [
    SYMBOL, COMPANY, CLOSE,
    { head: "Reported", text: true, cell: (r) => shortDate(str(r.report)) },
    { head: "Gap at the open", cell: (r) => pct(r.gap_pct) },
    { head: "Volume", cell: (r) => (num(r.volume_x) === null ? "—" : `${(num(r.volume_x) as number).toFixed(1)}×`) },
    { head: "Low of that day", cell: (r) => price(num(r.day_low)) },
    { head: "Close above it", cell: (r) => pct(r.vs_low_pct) },
    { head: "Sessions since", cell: (r) => num(r.sessions_since) ?? "—" },
    RS,
  ],
  upgrades: RATING,
  downgrades: RATING,
  initiations: RATING,
  targets: [
    ...RATING.slice(0, 6),
    { head: "Moved", cell: (r) => pct(r.target_move_pct, 0) },
    CLOSE,
  ],
};

export function Board({ file: published, path, what, first }: {
  file: BoardFile;
  /** Where the whole file is, behind the wall. */
  path: string;
  /** What a reader without a subscription is not seeing. */
  what: string;
  /** The list to open on; the first with rows otherwise. */
  first?: string;
}) {
  const whole = useGated<BoardFile>(published.gated ? path : null);
  const file = whole.state === "ready" && whole.data ? whole.data : published;
  const locked = Boolean(published.gated) && whole.state !== "ready";
  const checking = whole.state === "loading";
  const keys = Object.keys(file.lists).filter((key) => COLUMNS[key]);
  const [picked, setPicked] = useState<string | null>(null);
  const opening = first && (file.lists[first]?.total ?? 0) > 0 ? first
    : keys.find((key) => (file.lists[key]?.total ?? 0) > 0) ?? keys[0];
  const list = picked && keys.includes(picked) ? picked : opening;
  const current = file.lists[list];
  if (!current) return null;
  const columns = COLUMNS[list];
  const short = locked && current.total > current.rows.length;

  return (
    <section className="ruled stack" style={{ gap: "var(--gap-md)", paddingTop: "var(--pad-md)" }}>
      <div className="ruled-head"><h2>{current.title}</h2></div>
      <span className="view-switch fl-lists" role="group" aria-label="Which list">
        {keys.map((key) => (
          <a key={key} role="button" tabIndex={0} aria-current={list === key ? "page" : undefined}
             onClick={() => setPicked(key)}
             onKeyDown={(event) => { if (event.key === "Enter" || event.key === " ") setPicked(key); }}>
            {file.lists[key].title}
            {file.lists[key].total > 0 && <span className="fl-count">{file.lists[key].total}</span>}
          </a>
        ))}
      </span>
      <p className="caption muted" style={{ margin: 0, maxWidth: "96ch" }}>
        {current.note}{" "}
        {short ? `The first ${current.rows.length} of ${current.total.toLocaleString("en-US")}.`
          : `${current.total.toLocaleString("en-US")} in all.`}
      </p>
      {current.rows.length === 0 ? (
        <div className="card muted footnote">None tonight.</div>
      ) : (
        <div className="scroll-x card" style={{ padding: 0 }}>
          <table className="data">
            <thead>
              <tr>{columns.map((column) => (
                <th key={column.head} className={column.text ? "text" : undefined}>{column.head}</th>
              ))}</tr>
            </thead>
            <tbody>
              {current.rows.map((row, index) => (
                <tr key={`${row.symbol}-${index}`}>
                  {columns.map((column) => (
                    <td key={column.head} className={column.text ? "text" : undefined}>
                      {column.cell(row)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {short && (checking
        ? <p className="caption dim" style={{ margin: 0 }}>Checking your subscription…</p>
        : <Locked what={what} shown={current.rows.length} total={current.total} />)}
    </section>
  );
}
