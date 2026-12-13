"use client";

import Link from "next/link";
import { useState } from "react";
import { AskAbout } from "./AskAbout";
import { Locked } from "./Locked";
import { useGated } from "@/lib/useGated";
import { compactMoney, longDate, price } from "@/lib/format";

/**
 * One card per company reporting soon: everything the site has on it going
 * into the report, in one place. The public part is read from tonight's pages
 * on the server; a subscriber's card opens onto the analysts' targets, the
 * dated past reactions and the latest rating changes, read from their own
 * documents when the card is opened.
 */
export interface PreviewRow {
  symbol: string; name: string; date: string; days: number; confirmed: boolean;
  hour: string | null; market_cap: number | null;
  close: number | null; rs: number | string | null; setup: string | null;
  implied_pct: number | null; moves_count: number | null; avg_move_pct: number | null;
  eps: { beats: number; misses: number; inline: number; of: number } | null;
  ratings: { buy: number; hold: number; sell: number } | null;
  insiders: { buys: number; sells: number; buy_value: number; sell_value: number; window_days: number } | null;
  funds: { n: number; new: number; added: number; trimmed: number; sold: number } | null;
}

const HOUR: Record<string, string> = { bmo: "before the open", amc: "after the close", dmh: "during the session" };

function when(row: PreviewRow): string {
  const day = row.days === 0 ? "today" : row.days === 1 ? "tomorrow" : `in ${row.days} days`;
  return `${longDate(row.date)} · ${day}${row.hour && HOUR[row.hour] ? `, ${HOUR[row.hour]}` : ""}`
    + (row.confirmed ? "" : " · date not yet confirmed");
}

function Fact({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="stack" style={{ gap: 2, minWidth: 0 }}>
      <span className="label-caps caption muted">{label}</span>
      <span>{children}</span>
    </div>
  );
}

interface Forecast { targets?: { current?: number | null; low?: number | null; mean?: number | null; high?: number | null }; upside_pct?: number | null }
interface Moves { reports?: { date: string; move_pct: number }[]; up?: number; count?: number }
interface Paid { rating_changes?: { day?: string; firm?: string; action?: string; to_grade?: string; target?: number | null }[] }

function Subscriber({ symbol }: { symbol: string }) {
  const low = symbol.toLowerCase();
  const forecast = useGated<Forecast>(`stocks/forecast/${low}.json`);
  const moves = useGated<Moves>(`stocks/earnings/${low}.json`);
  const paid = useGated<Paid>(`stocks/paid/${low}.json`);
  if ([forecast, moves, paid].every((g) => g.state === "locked")) {
    return <Locked what="Analysts' price targets, each past reaction by date and the latest rating changes" />;
  }
  if ([forecast, moves, paid].some((g) => g.state === "loading")) {
    return <p className="caption dim" style={{ margin: 0 }}>Reading your documents…</p>;
  }
  const targets = forecast.data?.targets;
  const reports = moves.data?.reports ?? [];
  const changes = (paid.data?.rating_changes ?? []).slice(0, 4);
  return (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(170px, 1fr))", gap: "var(--gap-md)" }}>
      <Fact label="Analysts' targets">
        {targets?.mean
          ? <>mean {price(targets.mean)}{targets.low && targets.high ? ` (${price(targets.low)} to ${price(targets.high)})` : ""}
              {typeof forecast.data?.upside_pct === "number" && <span className="muted"> · {forecast.data.upside_pct > 0 ? "+" : ""}{forecast.data.upside_pct.toFixed(1)}% from the close</span>}</>
          : <span className="dim">None on file</span>}
      </Fact>
      <Fact label="After its last reports">
        {reports.length
          ? reports.slice(0, 6).map((r) => (
              <span key={r.date} className="num" style={{ marginRight: 10, color: r.move_pct >= 0 ? "var(--gain)" : "var(--loss)" }}>
                {r.move_pct > 0 ? "+" : ""}{r.move_pct.toFixed(1)}%
              </span>))
          : <span className="dim">No measured reports</span>}
      </Fact>
      <Fact label="Latest rating changes">
        {changes.length
          ? changes.map((c, i) => (
              <span key={i} style={{ display: "block" }}>
                {c.day ? `${longDate(c.day)}: ` : ""}{c.firm} {c.action === "up" ? "upgraded" : c.action === "down" ? "downgraded" : c.action === "init" ? "started at" : "kept at"} {c.to_grade}
                {c.target ? `, target ${price(c.target)}` : ""}
              </span>))
          : <span className="dim">None in the last weeks</span>}
      </Fact>
    </div>
  );
}

function Card({ row }: { row: PreviewRow }) {
  const [open, setOpen] = useState(false);
  const ratio = row.implied_pct && row.avg_move_pct ? row.implied_pct / row.avg_move_pct : null;
  return (
    <article className="card stack" style={{ gap: "var(--gap-sm)" }}>
      <div className="row wrap" style={{ justifyContent: "space-between", gap: "var(--gap-sm)", alignItems: "baseline" }}>
        <div className="stack" style={{ gap: 2, minWidth: 0 }}>
          <Link href={`/stocks/${row.symbol}`} className="mono" style={{ fontWeight: 700 }}>{row.symbol}</Link>
          <span className="caption muted">{row.name}{row.market_cap ? ` · ${compactMoney(row.market_cap)}` : ""}</span>
        </div>
        <span className="caption">{when(row)}</span>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(170px, 1fr))", gap: "var(--gap-md)" }}>
        <Fact label="Options price in">
          {row.implied_pct != null ? <span className="num">±{row.implied_pct.toFixed(1)}%</span> : <span className="dim">Not read</span>}
          {ratio != null && <span className="caption muted"> · {ratio >= 1.2 ? "richer than" : ratio <= 0.8 ? "cheaper than" : "about"} its usual move</span>}
        </Fact>
        <Fact label="Its usual move">
          {row.avg_move_pct != null ? <span className="num">±{row.avg_move_pct.toFixed(1)}%</span> : <span className="dim">—</span>}
          {row.moves_count ? <span className="caption muted"> over {row.moves_count} reports</span> : null}
        </Fact>
        <Fact label="Against estimates">
          {row.eps ? <>{row.eps.beats} beats, {row.eps.misses} misses <span className="caption muted">of the last {row.eps.of}</span></> : <span className="dim">—</span>}
        </Fact>
        <Fact label="Going in">
          RS {row.rs ?? "—"}{row.close != null ? ` · ${price(row.close)}` : ""}{row.setup ? ` · ${row.setup}` : ""}
        </Fact>
        <Fact label="Analysts">
          {row.ratings ? <>{row.ratings.buy} buy · {row.ratings.hold} hold · {row.ratings.sell} sell</> : <span className="dim">—</span>}
        </Fact>
        <Fact label="Insiders">
          {row.insiders ? <>{row.insiders.buys} buys, {row.insiders.sells} sells <span className="caption muted">in {row.insiders.window_days} days</span></> : <span className="dim">None filed</span>}
        </Fact>
        <Fact label="Hedge funds">
          {row.funds ? <>{row.funds.n} hold · {row.funds.new} new · {row.funds.added} added · {row.funds.sold} out</> : <span className="dim">None tracked</span>}
        </Fact>
      </div>

      <div className="row wrap" style={{ gap: "var(--gap-sm)" }}>
        <button type="button" className="control" onClick={() => setOpen((v) => !v)} aria-expanded={open}>
          {open ? "Less" : "Targets, past reactions, rating changes"}
        </button>
        <AskAbout label="Ask about this report"
                  question={`Preview ${row.symbol}'s report on ${row.date}: what options price in against its usual move, its record against estimates, analysts' targets and recent changes, and what insiders and funds have done.`} />
      </div>
      {open && <Subscriber symbol={row.symbol} />}
    </article>
  );
}

export function EarningsPreview({ rows }: { rows: PreviewRow[] }) {
  const [all, setAll] = useState(false);
  if (!rows.length) {
    return <p className="muted footnote" style={{ margin: 0 }}>No company the site follows reports in the next ten days.</p>;
  }
  const shown = all ? rows : rows.slice(0, 20);
  return (
    <div className="stack" style={{ gap: "var(--gap-md)" }}>
      {shown.map((row) => <Card key={`${row.symbol}-${row.date}`} row={row} />)}
      {rows.length > shown.length && (
        <button type="button" className="control" onClick={() => setAll(true)}>
          Show all {rows.length} reporting in the next ten days
        </button>
      )}
    </div>
  );
}
