"use client";

import Link from "next/link";
import { useState } from "react";
import { Locked } from "@/components/Locked";
import { useGated } from "@/lib/useGated";
import type { FundPosition, FundsFile, FundStockRow, TrackedFund } from "@/lib/types";

/**
 * Hedge funds: the tracked funds' quarter-end holdings, read two ways.
 *
 * Across stocks — which names the most funds hold, opened, added to or sold
 * out of — and fund by fund. The published file carries the first rows of
 * each list and every fund's counts; which fund holds what is the
 * subscriber's, the same line the stock pages draw.
 */
const ORDER = ["held", "new", "added", "sold"] as const;
const SHORT: Record<string, string> = { held: "Most held", new: "New positions", added: "Added to", sold: "Sold out of" };
const CHANGE: Record<string, string> = {
  new: "New", increased: "Added", decreased: "Trimmed", static: "Unchanged", sold: "Sold",
};

function money(v: number | null): string {
  if (v == null) return "—";
  if (v >= 1e9) return `$${(v / 1e9).toFixed(1)}B`;
  if (v >= 1e6) return `$${(v / 1e6).toFixed(0)}M`;
  return `$${(v / 1e3).toFixed(0)}K`;
}
function Sym({ row }: { row: { symbol: string; page: boolean } }) {
  return row.page
    ? <Link href={`/stocks/${row.symbol}`} className="mono" style={{ fontWeight: 700 }}>{row.symbol}</Link>
    : <span className="mono" style={{ fontWeight: 700 }}>{row.symbol}</span>;
}

function StockTable({ rows, lead }: { rows: FundStockRow[]; lead: string }) {
  const field = lead === "held" ? "n" : lead;
  return (
    <div className="scroll-x">
      <table className="data">
        <thead>
          <tr>
            <th className="text">Stock</th><th>Funds holding</th><th>New</th><th>Added</th>
            <th>Trimmed</th><th>Sold out</th><th>Held, in all</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.symbol}>
              <td className="text"><Sym row={r} /><div className="caption muted">{r.name}</div></td>
              {(["n", "new", "added", "trimmed", "sold"] as const).map((k) => (
                <td key={k} style={k === field ? { fontWeight: 700 } : undefined}>{r[k] || "·"}</td>
              ))}
              <td>{money(r.value)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Positions({ title, rows, weight }: { title: string; rows: FundPosition[]; weight?: boolean }) {
  return (
    <div className="stack" style={{ gap: 4, minWidth: 0 }}>
      <div className="label-caps caption muted">{title}</div>
      {rows.length === 0 ? <span className="caption dim">None</span> : rows.map((p) => (
        <div key={`${p.symbol}-${p.change}`} className="fund-pos">
          <Sym row={p} />
          <span className="caption muted fund-pos-name">{p.name}</span>
          {weight && <span className="mono caption">{p.pct ? `${p.pct.toFixed(1)}%` : "<0.1%"}</span>}
          {weight && p.change !== "static" && <span className="badge">{CHANGE[p.change] ?? p.change}</span>}
        </div>
      ))}
    </div>
  );
}

function FundRow({ fund, open, onToggle, locked }: {
  fund: TrackedFund; open: boolean; onToggle: () => void; locked: boolean;
}) {
  return (
    <>
      <tr className="fund-row" onClick={locked ? undefined : onToggle} style={{ cursor: locked ? "default" : "pointer" }}>
        <td className="text">
          {!locked && <span aria-hidden className="mono dim" style={{ marginRight: 6 }}>{open ? "−" : "+"}</span>}
          {locked ? fund.name : (
            <button type="button" className="fund-name" aria-expanded={open}
                    onClick={(event) => { event.stopPropagation(); onToggle(); }}>{fund.name}</button>
          )}
        </td>
        <td>{fund.positions}</td><td>{fund.new || "·"}</td><td>{fund.added || "·"}</td>
        <td>{fund.trimmed || "·"}</td><td>{fund.sold || "·"}</td>
      </tr>
      {open && !locked && (
        <tr>
          <td colSpan={6} className="text" style={{ whiteSpace: "normal" }}>
            <div className="fund-detail">
              <Positions title="Largest positions, share of its book" rows={fund.top ?? []} weight />
              <Positions title="Opened last quarter" rows={fund.opened ?? []} weight />
              <Positions title="Sold out of" rows={fund.exited ?? []} />
            </div>
          </td>
        </tr>
      )}
    </>
  );
}

export function FundFlows({ file: published }: { file: FundsFile }) {
  const whole = useGated<FundsFile>(published.gated ? "market/funds.json" : null);
  const file = whole.state === "ready" && whole.data ? whole.data : published;
  const locked = Boolean(published.gated) && whole.state !== "ready";
  const [list, setList] = useState<string>("held");
  const [open, setOpen] = useState<string | null>(null);
  const current = file.lists[list] ?? { total: 0, rows: [] };
  const checking = whole.state === "loading";

  return (
    <div className="stack" style={{ gap: "var(--pad-xl)" }}>
      <section className="ruled stack" style={{ gap: "var(--gap-md)", paddingTop: "var(--pad-md)" }}>
        <div className="ruled-head">
          <h2>Where the funds agree</h2>
          <span className="view-switch" role="group" aria-label="Which list">
            {ORDER.filter((k) => file.lists[k]).map((k) => (
              <a key={k} role="button" tabIndex={0} aria-current={list === k ? "page" : undefined}
                 onClick={() => setList(k)}
                 onKeyDown={(event) => { if (event.key === "Enter" || event.key === " ") setList(k); }}>
                {SHORT[k]}
              </a>
            ))}
          </span>
        </div>
        <p className="caption muted" style={{ margin: 0 }}>
          {file.labels[list]}: {locked ? `the first ${current.rows.length} of ` : ""}{current.total.toLocaleString("en-US")} stocks.
          Bold is the column the list is ranked by.
        </p>
        <StockTable rows={current.rows} lead={list} />
        {locked && (checking
          ? <p className="caption dim" style={{ margin: 0 }}>Checking your subscription…</p>
          : <Locked what="Each list in full" shown={current.rows.length} total={current.total} />)}
      </section>

      <section className="ruled stack" style={{ gap: "var(--gap-md)", paddingTop: "var(--pad-md)" }}>
        <div className="ruled-head">
          <h2>Fund by fund</h2>
          <span className="kicker">{file.funds.length} funds{locked ? "" : " · tap one to open it"}</span>
        </div>
        <div className="scroll-x">
          <table className="data">
            <thead>
              <tr><th className="text">Fund</th><th>Positions</th><th>New</th><th>Added</th><th>Trimmed</th><th>Sold out</th></tr>
            </thead>
            <tbody>
              {file.funds.map((fund) => (
                <FundRow key={fund.name} fund={fund} locked={locked} open={open === fund.name}
                         onToggle={() => setOpen(open === fund.name ? null : fund.name)} />
              ))}
            </tbody>
          </table>
        </div>
        {locked && !checking && (
          <Locked what="What each fund holds: its largest positions, what it opened and what it sold out of" />
        )}
      </section>
    </div>
  );
}
