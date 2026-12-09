"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { SplitBar, TickerPicks, TickerSearch, resolve, useFlowTicker } from "@/components/TickerSearch";
import { longDate } from "@/lib/format";
import type { InsiderDay, InsiderDecision } from "@/lib/types";

const PREVIEW = 8;
/** How many tickers a day's heading names beside each total. */
const NAMED = 4;

/**
 * Open-market insider decisions, day by day, or for one stock.
 *
 * Buys and sells are not given the same weight, and that is deliberate rather
 * than a bias. An officer has many reasons to sell — tax, a house, diversifying
 * a position that is most of their net worth — and only one obvious reason to
 * buy. The module that reads these filings already separates decisions from
 * vesting mechanics for the same reason; this is the next step of the same
 * distinction, and the copy says so rather than letting the colour imply it.
 *
 * The ticker box turns the page round: instead of a day and everything filed
 * on it, one stock and everybody who bought or sold it in the window, with
 * each person's total drawn to the same scale.
 */
export function InsiderCalendar({ days }: { days: InsiderDay[] }) {
  const [query, setQuery] = useFlowTicker();
  const [open, setOpen] = useState<string | null>(days[0]?.date ?? null);
  const [expanded, setExpanded] = useState(false);
  const visible = expanded ? days : days.slice(0, PREVIEW);
  const hidden = days.length - visible.length;
  const peak = Math.max(
    ...days.map((d) => Math.max(d.buy_value, d.sell_value)), 1);

  const stocks = useMemo(() => {
    const held = new Map<string, StockTally>();
    for (const day of days) {
      for (const row of day.rows) {
        const t = held.get(row.symbol)
          ?? { symbol: row.symbol, name: row.name, bought: 0, sold: 0, rows: [] };
        if (row.code === "P") t.bought += Math.abs(row.value ?? 0);
        else t.sold += Math.abs(row.value ?? 0);
        t.rows.push(row);
        held.set(row.symbol, t);
      }
    }
    return [...held.values()].sort((a, b) => (b.bought + b.sold) - (a.bought + a.sold));
  }, [days]);
  const { exact, near } = resolve(query, stocks);
  const first = days[days.length - 1]?.date;
  const last = days[0]?.date;

  return (
    <>
      <div className="stack" style={{ gap: "var(--gap-md)" }}>
      <TickerSearch value={query} onChange={setQuery} options={stocks}
                    hint={`Everybody who bought or sold one stock, ${first === last ? `on ${longDate(last)}` : `${longDate(first)} to ${longDate(last)}`}.`} />

      {!query && (
        <div className="stack" style={{ gap: 6 }}>
          <TickerPicks title="Sold most" onPick={setQuery}
                       rows={[...stocks].filter((s) => s.sold > 0).sort((a, b) => b.sold - a.sold).slice(0, 8)
                         .map((s) => ({ symbol: s.symbol, note: <span className="num">{money(s.sold)}</span> }))} />
          <TickerPicks title="Bought most" onPick={setQuery}
                       rows={[...stocks].filter((s) => s.bought > 0).sort((a, b) => b.bought - a.bought).slice(0, 8)
                         .map((s) => ({ symbol: s.symbol, note: <span className="num gain">{money(s.bought)}</span> }))} />
        </div>
      )}

      {query && !exact && (near.length > 0 ? (
        <TickerPicks title="Could be" onPick={setQuery}
                     rows={near.map((s) => ({ symbol: s.symbol, note: <span className="dim">{s.name}</span> }))} />
      ) : (
        <div className="card muted footnote">
          Nobody at {query.trim()} filed an open-market purchase or sale between {longDate(first)} and {longDate(last)}.
          Most Form 4s are grants and tax withholding, which this page leaves out.
        </div>
      ))}

      {exact && <OneStock stock={exact} />}
      </div>

      {!exact && (
      <div className="stack" style={{ gap: "var(--gap-xs)", marginTop: "var(--gap-md)" }}>
        {visible.map((day) => {
          const isOpen = open === day.date;
          return (
            <div key={day.date} className="card" style={{ padding: 0 }}>
              <button
                type="button"
                onClick={() => setOpen(isOpen ? null : day.date)}
                aria-expanded={isOpen}
                className="stack"
                style={{
                  width: "100%", background: "none", border: "none",
                  padding: "var(--pad-md) var(--pad-lg)", gap: "var(--gap-xs)",
                  textAlign: "left", cursor: "pointer",
                }}
              >
                <span className="between" style={{ gap: "var(--gap-sm)" }}>
                  <span className="footnote">{longDate(day.date)}</span>
                  <span className="caption dim num">
                    {day.buys + day.sells} filing{day.buys + day.sells === 1 ? "" : "s"}
                  </span>
                </span>
                <span className="row wrap" style={{ gap: "var(--gap-xs) var(--gap-md)", alignItems: "center" }}>
                  <Bar label="bought" value={day.buy_value} peak={peak}
                       count={day.buys} colour="var(--gain)" tickers={named(day.rows, true)} />
                  <Bar label="sold" value={day.sell_value} peak={peak}
                       count={day.sells} colour="var(--text-muted)" tickers={named(day.rows, false)} />
                </span>
              </button>

              {isOpen && (
                <div className="scroll-x" style={{ borderTop: "1px solid var(--border)" }}>
                  <table className="data tk-table tk-table--edge">
                    <thead>
                      <tr>
                        <th className="text">Ticker</th><th className="text">Side</th>
                        <th className="text">Who</th><th>Value</th>
                      </tr>
                    </thead>
                    <tbody>
                      {day.rows.map((row, index) => (
                        <tr key={`${row.symbol}-${row.owner}-${index}`}>
                          <td className="text">
                            <button type="button" className="tk-sym mono" title={`Everybody at ${row.name || row.symbol}`}
                                    onClick={() => setQuery(row.symbol)}>
                              {row.symbol}
                            </button>
                          </td>
                          <td className="text"><Side code={row.code} /></td>
                          <td className="text caption" style={{ whiteSpace: "normal" }}>
                            {row.owner}
                            <span className="dim"> · {row.role}</span>
                          </td>
                          <td className="num" style={{ whiteSpace: "nowrap" }}>
                            {money(row.value)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          );
        })}
      </div>
      )}

      {!exact && hidden > 0 && (
        <button type="button" className="control footnote"
                onClick={() => setExpanded(true)} style={{ marginTop: "var(--gap-sm)" }}>
          Show {hidden} more day{hidden === 1 ? "" : "s"}
        </button>
      )}
    </>
  );
}

interface StockTally {
  symbol: string; name: string; bought: number; sold: number; rows: InsiderDecision[];
}

function Side({ code }: { code: string }) {
  return (
    <span className={code === "P" ? "badge badge--gain" : "badge"}>
      {code === "P" ? "Bought" : "Sold"}
    </span>
  );
}

/** The day's largest tickers on one side, by value, and how many more. */
function named(rows: InsiderDecision[], bought: boolean): string[] {
  const held = new Map<string, number>();
  for (const row of rows) {
    if ((row.code === "P") !== bought) continue;
    held.set(row.symbol, (held.get(row.symbol) ?? 0) + Math.abs(row.value ?? 0));
  }
  const sorted = [...held.entries()].sort((a, b) => b[1] - a[1]).map(([symbol]) => symbol);
  return sorted.length > NAMED
    ? [...sorted.slice(0, NAMED), `+${sorted.length - NAMED}`]
    : sorted;
}

/** One stock: the two totals against each other, each person's own total to
 *  one scale, then every filing. */
function OneStock({ stock }: { stock: StockTally }) {
  const people = useMemo(() => {
    const held = new Map<string, { owner: string; role: string; bought: number; sold: number; n: number }>();
    for (const row of stock.rows) {
      const p = held.get(row.owner) ?? { owner: row.owner, role: row.role, bought: 0, sold: 0, n: 0 };
      if (row.code === "P") p.bought += Math.abs(row.value ?? 0); else p.sold += Math.abs(row.value ?? 0);
      p.n += 1;
      held.set(row.owner, p);
    }
    return [...held.values()].sort((a, b) => (b.bought + b.sold) - (a.bought + a.sold));
  }, [stock]);
  const top = Math.max(...people.map((p) => Math.max(p.bought, p.sold)), 1);
  const buys = stock.rows.filter((r) => r.code === "P").length;
  const sells = stock.rows.length - buys;
  const filings = [...stock.rows].sort((a, b) =>
    b.traded_at.localeCompare(a.traded_at) || Math.abs(b.value ?? 0) - Math.abs(a.value ?? 0));

  return (
    <section className="card stack tk-one" style={{ gap: "var(--gap-md)" }}>
      <div className="between" style={{ gap: "var(--gap-sm)", flexWrap: "wrap", alignItems: "baseline" }}>
        <h2 style={{ margin: 0 }}>
          <span className="mono">{stock.symbol}</span>{" "}
          <span className="footnote muted tk-one-name">{stock.name}</span>
        </h2>
        <Link href={`/stocks/${stock.symbol}`} className="more-link footnote">{stock.symbol}&rsquo;s page →</Link>
      </div>

      <SplitBar left={stock.bought} right={stock.sold}
                leftLabel={buys === 0 ? <span className="dim">Nobody bought</span>
                  : <><b className="num gain">{money(stock.bought)}</b> bought in {buys} filing{buys === 1 ? "" : "s"}</>}
                rightLabel={sells === 0 ? <span className="dim">Nobody sold</span>
                  : <><b className="num loss">{money(stock.sold)}</b> sold in {sells} filing{sells === 1 ? "" : "s"}</>} />

      <div className="stack" style={{ gap: 0 }}>
        <div className="label-caps caption muted" style={{ paddingBottom: 4 }}>Who</div>
        {people.map((p) => (
          <div key={p.owner} className="tk-who">
            <span className="tk-who-name">
              {p.owner}<span className="caption dim"> · {p.role}</span>
            </span>
            <span className="tk-who-bars" aria-hidden>
              {p.bought > 0 && <span className="tk-bar tk-bar--buy" style={{ width: `${Math.max((p.bought / top) * 100, 2)}%` }} />}
              {p.sold > 0 && <span className="tk-bar tk-bar--sell" style={{ width: `${Math.max((p.sold / top) * 100, 2)}%` }} />}
            </span>
            <span className="tk-who-sum num">
              {p.bought > 0 && <span className="gain">{money(p.bought)} bought</span>}
              {p.sold > 0 && <span className="loss">{money(p.sold)} sold</span>}
              <span className="caption dim">{p.n} filing{p.n === 1 ? "" : "s"}</span>
            </span>
          </div>
        ))}
      </div>

      <div className="scroll-x">
        <table className="data tk-table">
          <thead>
            <tr>
              <th className="text">Traded</th><th className="text">Side</th><th className="text">Who</th>
              <th className="tk-wide">Shares</th><th className="tk-wide">Price</th><th>Value</th>
            </tr>
          </thead>
          <tbody>
            {filings.map((row, index) => (
              <tr key={`${row.owner}-${row.traded_at}-${index}`}>
                <td className="text" style={{ whiteSpace: "nowrap" }}>{longDate(row.traded_at)}</td>
                <td className="text"><Side code={row.code} /></td>
                <td className="text caption" style={{ whiteSpace: "normal" }}>
                  {row.owner}<span className="dim tk-wide"> · {row.role}</span>
                </td>
                <td className="num tk-wide">{row.shares == null ? "—" : Math.round(row.shares).toLocaleString("en-US")}</td>
                <td className="num tk-wide">{row.price == null ? "—" : `$${row.price.toFixed(2)}`}</td>
                <td className="num" style={{ whiteSpace: "nowrap" }}>{money(row.value)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function Bar({ label, value, peak, count, colour, tickers }: {
  label: string; value: number; peak: number; count: number; colour: string; tickers: string[];
}) {
  if (!count) return null;
  return (
    <span className="row caption dim" style={{ gap: "var(--gap-xs)", alignItems: "center" }}>
      <span aria-hidden style={{
        width: 44, height: 4, borderRadius: "var(--radius-pill)",
        background: "var(--border-stronger)", overflow: "hidden", display: "block",
      }}>
        <span style={{
          display: "block", height: "100%", background: colour,
          width: `${Math.max((value / peak) * 100, 3)}%`,
        }} />
      </span>
      <span className="num">{money(value)}</span>
      <span>{label}</span>
      <span className="mono tk-day-names">{tickers.join(" ")}</span>
    </span>
  );
}

function money(value: number | null): string {
  if (value === null || value === undefined) return "—";
  const n = Math.abs(value);
  if (n >= 1e9) return `$${(n / 1e9).toFixed(1)}B`;
  if (n >= 1e6) return `$${(n / 1e6).toFixed(1)}M`;
  if (n >= 1e3) return `$${(n / 1e3).toFixed(0)}K`;
  return `$${n.toFixed(0)}`;
}
