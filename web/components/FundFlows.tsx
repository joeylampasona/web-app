"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { Locked } from "@/components/Locked";
import { TickerPicks, TickerSearch, useFlowTicker } from "@/components/TickerSearch";
import { useGated } from "@/lib/useGated";
import type { FundPosition, FundsFile, FundStockRow, HolderCounts, HolderDetail, TrackedFund } from "@/lib/types";

/**
 * Hedge funds: the tracked funds' quarter-end holdings, read two ways.
 *
 * Across stocks — which names the most funds hold, opened, added to or sold
 * out of — and fund by fund. The published file carries the first rows of
 * each list and every fund's counts; which fund holds what is the
 * subscriber's, the same line the stock pages draw.
 *
 * And a third way, from the ticker box: one stock, how many funds hold it,
 * what each group did with it last quarter, and, for a subscriber, the funds
 * by name with how much of each book it is. Any stock the site follows can be
 * asked for, not only the ones in the lists.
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

/** What the funds did with one stock, in the order a reader weighs it. */
const GROUPS: { change: string; title: string; tone: string }[] = [
  { change: "new", title: "Bought new", tone: "buy" },
  { change: "increased", title: "Added to it", tone: "buy" },
  { change: "static", title: "Held, unchanged", tone: "flat" },
  { change: "decreased", title: "Trimmed", tone: "sell" },
  { change: "sold", title: "Sold out", tone: "sell" },
];

type Lookup =
  | { state: "loading" }
  | { state: "error" }
  | { state: "ready"; known: boolean; name?: string; counts?: HolderCounts | null; gated?: boolean };

function OneStock({ symbol }: { symbol: string }) {
  const [found, setFound] = useState<Lookup>({ state: "loading" });
  useEffect(() => {
    let alive = true;
    setFound({ state: "loading" });
    fetch(`/api/holders?symbol=${encodeURIComponent(symbol)}`)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
      .then((body) => { if (alive) setFound({ state: "ready", ...body }); })
      .catch(() => { if (alive) setFound({ state: "error" }); });
    return () => { alive = false; };
  }, [symbol]);

  const counts = found.state === "ready" ? found.counts ?? null : null;
  const gated = found.state === "ready" && Boolean(found.gated) && Boolean(counts);
  const detail = useGated<HolderDetail>(gated ? `stocks/holders/${symbol.toLowerCase()}.json` : null);

  if (found.state === "loading") {
    return <div className="card caption dim">Looking up {symbol}…</div>;
  }
  if (found.state === "error") {
    return <div className="card caption" style={{ color: "var(--loss)" }}>The lookup for {symbol} did not answer. Try it again in a moment.</div>;
  }
  if (!found.known) {
    return <div className="card muted footnote">{symbol} is not a stock this site follows.</div>;
  }
  if (!counts) {
    return (
      <div className="card muted footnote">
        None of the tracked funds held or sold {symbol} in their latest filings.{" "}
        <Link href={`/stocks/${symbol}`} className="more-link">{symbol}&rsquo;s page →</Link>
      </div>
    );
  }

  const unchanged = Math.max(counts.n - counts.new - counts.added - counts.trimmed, 0);
  const parts = [
    { key: "new", n: counts.new, tone: "buy" }, { key: "added", n: counts.added, tone: "buy" },
    { key: "static", n: unchanged, tone: "flat" },
    { key: "trimmed", n: counts.trimmed, tone: "sell" }, { key: "sold", n: counts.sold, tone: "sell" },
  ].filter((part) => part.n > 0);
  const funds = detail.state === "ready" && detail.data ? detail.data.funds : null;
  const widest = funds ? Math.max(...funds.map((f) => f.pct || 0), 0.1) : 1;

  return (
    <section className="card stack tk-one" style={{ gap: "var(--gap-md)" }}>
      <div className="between" style={{ gap: "var(--gap-sm)", flexWrap: "wrap", alignItems: "baseline" }}>
        <h2 style={{ margin: 0 }}>
          <span className="mono">{symbol}</span>{" "}
          <span className="footnote muted tk-one-name">{found.name}</span>
        </h2>
        <Link href={`/stocks/${symbol}`} className="more-link footnote">{symbol}&rsquo;s page →</Link>
      </div>

      <div className="macro-stats">
        <div><b>{counts.n}</b><span>hold it<br /><i>of {counts.counted ?? "the"} tracked funds</i></span></div>
        <div><b className="gain">{counts.new}</b><span>bought new</span></div>
        <div><b className="gain">{counts.added}</b><span>added to it</span></div>
        <div><b className="loss">{counts.trimmed}</b><span>trimmed</span></div>
        <div><b className="loss">{counts.sold}</b><span>sold out</span></div>
      </div>

      {parts.length > 0 && (
        <div className="tk-split-bar tk-split-bar--parts" role="img"
             aria-label={`${counts.new} new, ${counts.added} added, ${unchanged} unchanged, ${counts.trimmed} trimmed, ${counts.sold} sold out`}>
          {parts.map((part) => (
            <span key={part.key} className={`tk-part tk-part--${part.tone}`} data-part={part.key}
                  style={{ flexGrow: part.n }} />
          ))}
        </div>
      )}

      {funds ? (
        <div className="fund-detail tk-groups">
          {GROUPS.map((group) => {
            const rows = funds.filter((f) => f.change === group.change).sort((a, b) => b.pct - a.pct);
            if (!rows.length) return null;
            return (
              <div key={group.change} className="stack" style={{ gap: 0, minWidth: 0 }}>
                <div className="label-caps caption muted" style={{ paddingBottom: 4 }}>
                  {group.title} · {rows.length}
                </div>
                {rows.map((f) => (
                  <div key={f.name} className="tk-fund">
                    <span className="tk-fund-name">{f.name}</span>
                    <span className="tk-who-bars" aria-hidden>
                      {group.change !== "sold" && (
                        <span className={`tk-bar tk-bar--${group.tone}`}
                              style={{ width: `${Math.max((f.pct / widest) * 100, 2)}%` }} />
                      )}
                    </span>
                    <span className="mono caption">
                      {group.change === "sold" ? "—" : f.pct ? `${f.pct.toFixed(1)}%` : "<0.1%"}
                    </span>
                  </div>
                ))}
              </div>
            );
          })}
        </div>
      ) : detail.state === "loading" ? (
        <p className="caption dim" style={{ margin: 0 }}>Checking your subscription…</p>
      ) : (
        <Locked what={`Which funds hold ${symbol}, what each did last quarter and how much of its book it is,`} />
      )}
      {funds && <p className="caption dim" style={{ margin: 0 }}>The bar is the share of each fund&rsquo;s own book.</p>}
    </section>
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

  const [query, setQuery] = useFlowTicker();
  const options = useMemo(() => {
    const seen = new Map<string, string>();
    for (const key of ORDER) for (const row of file.lists[key]?.rows ?? []) seen.set(row.symbol, row.name);
    return [...seen.entries()].map(([symbol, name]) => ({ symbol, name }));
  }, [file]);
  // The lookup waits for the typing to stop: each one is a request.
  const typed = query.trim();
  const [asked, setAsked] = useState("");
  useEffect(() => {
    if (!/^[A-Z][A-Z0-9.-]{0,11}$/.test(typed)) { setAsked(""); return; }
    const wait = window.setTimeout(() => setAsked(typed), options.some((o) => o.symbol === typed) ? 0 : 450);
    return () => window.clearTimeout(wait);
  }, [typed, options]);

  return (
    <div className="stack" style={{ gap: "var(--pad-xl)" }}>
      <div className="stack" style={{ gap: "var(--gap-md)" }}>
        <TickerSearch value={query} onChange={setQuery} options={options}
                      placeholder="A ticker, such as NVDA"
                      hint="How many of the tracked funds hold one stock, and what they did with it last quarter." />
        {!typed && (
          <TickerPicks title="Most held" onPick={setQuery}
                       rows={(file.lists.held?.rows ?? []).slice(0, 8).map((r) => ({
                         symbol: r.symbol, note: <span className="num">{r.n}</span>,
                       }))} />
        )}
        {asked && asked === typed && <OneStock symbol={asked} />}
        {typed && !asked && !/^[A-Z][A-Z0-9.-]{0,11}$/.test(typed) && (
          <div className="card muted footnote">Type the ticker itself here, such as NVDA.</div>
        )}
      </div>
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
