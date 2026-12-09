"use client";

import Link from "next/link";
import { useMemo } from "react";
import { CongressRecent, CongressRows, FOOTNOTE, Verb } from "@/components/CongressTrades";
import { SplitBar, TickerPicks, TickerSearch, resolve, useFlowTicker } from "@/components/TickerSearch";
import { longDate } from "@/lib/format";
import type { CongressFile } from "@/lib/types";

/**
 * Congress trades, whole or for one stock.
 *
 * With nothing in the box it is the table of every report, newest first, and
 * the names reported most to tap. With a ticker it is that stock alone: how
 * many purchases against how many sales, each member who traded it with what
 * they did, and the rows themselves. Amounts are the bands the form offers,
 * so a total is said as the range the bands add up to and never as a figure.
 */
type Row = CongressFile["rows"][number];

interface Tally { symbol: string; name: string; buys: number; sells: number; rows: Row[] }

function isSale(type: string) { return type === "sell" || type === "partial sale"; }

function dollars(v: number): string {
  if (v >= 1e6) return `$${(v / 1e6).toFixed(v >= 1e7 ? 0 : 1)}M`;
  if (v >= 1e3) return `$${Math.round(v / 1e3)}K`;
  return `$${v}`;
}

/** What a set of bands adds up to: at least this, at most that. */
function range(rows: Row[]): string {
  let low = 0, high = 0, open = false;
  for (const r of rows) {
    low += r.amount_low ?? 0;
    if (r.amount_high == null) open = true; else high += r.amount_high;
  }
  if (!low && !high) return "amounts not stated";
  return open || !high ? `${dollars(low)} or more` : `${dollars(low)} to ${dollars(high)}`;
}

export function CongressSearch({ file }: { file: CongressFile }) {
  const [query, setQuery] = useFlowTicker();
  const stocks = useMemo(() => {
    const held = new Map<string, Tally>();
    for (const row of file.rows ?? []) {
      const t = held.get(row.symbol) ?? { symbol: row.symbol, name: row.name, buys: 0, sells: 0, rows: [] };
      if (row.type === "buy") t.buys += 1; else if (isSale(row.type)) t.sells += 1;
      t.rows.push(row);
      held.set(row.symbol, t);
    }
    return [...held.values()].sort((a, b) => b.rows.length - a.rows.length);
  }, [file]);
  const { exact, near } = resolve(query, stocks);

  return (
    <div className="stack" style={{ gap: "var(--gap-md)" }}>
      <TickerSearch value={query} onChange={setQuery} options={stocks}
                    hint={`Every member who reported a trade in one stock in the last ${file.days} days.`} />

      {!query && (
        <TickerPicks title="Named most" onPick={setQuery}
                     rows={stocks.slice(0, 12).map((s) => ({
                       symbol: s.symbol,
                       note: <>
                         {s.buys > 0 && <span className="gain">▲ {s.buys}</span>}
                         {s.sells > 0 && <span className="loss">▼ {s.sells}</span>}
                       </>,
                     }))} />
      )}

      {query && !exact && (near.length > 0 ? (
        <TickerPicks title="Could be" onPick={setQuery}
                     rows={near.map((s) => ({ symbol: s.symbol, note: <span className="dim">{s.name}</span> }))} />
      ) : (
        <div className="card muted footnote">
          No member of the House reported a trade in {query.trim()} in the last {file.days} days.
          Senators are not covered.
        </div>
      ))}

      {exact ? <OneStock stock={exact} days={file.days} /> : <CongressRecent file={file} />}
    </div>
  );
}

function OneStock({ stock, days }: { stock: Tally; days: number }) {
  const members = useMemo(() => {
    const held = new Map<string, { member: string; district: string; rows: Row[] }>();
    for (const row of stock.rows) {
      const m = held.get(row.member) ?? { member: row.member, district: row.district, rows: [] };
      m.rows.push(row);
      held.set(row.member, m);
    }
    return [...held.values()].sort((a, b) => b.rows.length - a.rows.length);
  }, [stock]);
  const bought = stock.rows.filter((r) => r.type === "buy");
  const sold = stock.rows.filter((r) => isSale(r.type));

  return (
    <section className="stack" style={{ gap: "var(--gap-md)" }}>
      <div className="card stack tk-one" style={{ gap: "var(--gap-md)" }}>
        <div className="between" style={{ gap: "var(--gap-sm)", flexWrap: "wrap", alignItems: "baseline" }}>
          <h2 style={{ margin: 0 }}>
            <span className="mono">{stock.symbol}</span>{" "}
            <span className="footnote muted tk-one-name">{stock.name}</span>
          </h2>
          <Link href={`/stocks/${stock.symbol}`} className="more-link footnote">{stock.symbol}&rsquo;s page →</Link>
        </div>

        <SplitBar left={bought.length} right={sold.length}
                  leftLabel={<><b className="num gain">{bought.length}</b> purchase{bought.length === 1 ? "" : "s"}
                    {bought.length > 0 && <span className="caption dim"> · {range(bought)}</span>}</>}
                  rightLabel={<><b className="num loss">{sold.length}</b> sale{sold.length === 1 ? "" : "s"}
                    {sold.length > 0 && <span className="caption dim"> · {range(sold)}</span>}</>} />

        <div className="stack" style={{ gap: 0 }}>
          <div className="label-caps caption muted" style={{ paddingBottom: 4 }}>
            Who · {members.length} member{members.length === 1 ? "" : "s"} in {days} days
          </div>
          {members.map((m) => (
            <div key={m.member} className="tk-who tk-who--trades">
              <span className="tk-who-name">
                {m.member}{m.district && <span className="caption dim"> · {m.district}</span>}
              </span>
              <span className="tk-trades">
                {m.rows.map((r, i) => (
                  <span key={`${r.url}-${r.traded}-${i}`} className="tk-trade">
                    <Verb type={r.type} /> <span className="num">{r.amount || "amount not stated"}</span>
                    <span className="caption dim"> · {longDate(r.traded)}</span>
                  </span>
                ))}
              </span>
            </div>
          ))}
        </div>
      </div>

      <CongressRows trades={stock.rows} withSymbol={false} />
      <p className="caption dim" style={{ margin: 0, maxWidth: "78ch" }}>{FOOTNOTE}</p>
    </section>
  );
}
