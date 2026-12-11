"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { Locked } from "@/components/Locked";
import { TickerPicks, TickerSearch, useFlowTicker } from "@/components/TickerSearch";
import { buybackDollars } from "@/lib/buybackFormat";
import { longDate } from "@/lib/format";
import { useGated } from "@/lib/useGated";
import type {
  BuybackAnnouncedRow, BuybackAnnouncement, BuybackBlock, BuybackRow, BuybackShares, BuybacksFile,
  BuybackWindow, StockFile,
} from "@/lib/types";

/**
 * Buybacks: what was announced, what was spent, and when a company can buy.
 *
 * Every figure here has a date beside it, because that is most of what a
 * reader needs to know about it. A programme is announced on a day; a spend
 * is for a quarter that ended on a day and is a quarter old by the time it
 * is filed; a window is an estimate with a day it is expected to change.
 * None of them is "now", and the page does not let any of them pass for it.
 */
const ORDER = ["announced", "spenders", "by_size", "shrinking", "diluting", "opening", "opened"] as const;
type ListKey = (typeof ORDER)[number];

const KIND: Record<string, string> = {
  new: "New programme", increase: "Added to its programme",
  accelerated: "Accelerated repurchase", tender: "Tender offer",
};

const dollars = buybackDollars;

/** "Sep 2026": the month a quarter ended. The year in full, because "Sep 26"
 *  reads as a day. */
function quarterLabel(end: string): string {
  const d = new Date(`${end}T12:00:00Z`);
  return d.toLocaleDateString("en-US", { month: "short", year: "numeric", timeZone: "UTC" });
}

/** Under a bar there is no room for the year in full. */
function barLabel(end: string): string {
  const d = new Date(`${end}T12:00:00Z`);
  const month = d.toLocaleDateString("en-US", { month: "short", timeZone: "UTC" });
  return `${month} ’${String(d.getUTCFullYear()).slice(2)}`;
}

const BASIS: Record<string, string> = {
  reported: "from the day it reported",
  expected: "from the date its report is expected",
  typical: "from the usual timing around a quarter's end",
};

/** The window, in words. Always called an estimate, because it is one. */
export function WindowLine({ window }: { window: BuybackWindow | null }) {
  if (!window) return null;
  const open = window.state === "open";
  return (
    <span>
      <span className={open ? "badge badge--gain" : "badge"}>{open ? "Window likely open" : "Window likely closed"}</span>{" "}
      <span className="caption muted">
        {open ? "until about " : "reopens about "}{longDate(window.until)}
        <span className="dim">, estimated {BASIS[window.basis] ?? ""}</span>
      </span>
    </span>
  );
}

function Announcement({ item }: { item: BuybackAnnouncement }) {
  return (
    <div className="bb-news">
      <div>
        <strong>{KIND[item.kind] ?? item.kind}</strong>
        {item.amount != null && <> · <span className="num">{dollars(item.amount)}</span></>}
        {item.pct_cap != null && <span className="muted"> ({item.pct_cap.toFixed(1)}% of its market value)</span>}
        {item.amount == null && item.shares != null && (
          <> · <span className="num">{Math.round(item.shares).toLocaleString("en-US")}</span> shares</>
        )}
      </div>
      <div className="caption dim">
        {item.reported_by
          ? <>Reported {longDate(item.filed)} by {item.reported_by}; no SEC filing for it</>
          : <>Filed {longDate(item.filed)}</>}
        {item.total != null && <> · programme now {dollars(item.total)}</>}
        {item.expires ? <> · runs to {longDate(item.expires)}</> : null}
        {item.url && <> · <a href={item.url} target="_blank" rel="noopener noreferrer"
                               style={{ textDecoration: "underline" }}>{item.reported_by ? "the report" : "the filing"}</a></>}
      </div>
      {item.quote && <p className="bb-quote">&ldquo;{item.quote}&rdquo;</p>}
    </div>
  );
}

/** "14.7B": a share count. */
function count(shares: number): string {
  if (shares >= 1e9) return `${(shares / 1e9).toFixed(2)}B`;
  return shares >= 1e6 ? `${(shares / 1e6).toFixed(0)}M` : shares.toLocaleString("en-US");
}

/** The change in a share count over a year. Falling is the point of a
 *  buyback, so falling is the green one. */
export function SharesChange({ shares }: { shares: BuybackShares | null | undefined }) {
  if (!shares) return <span className="dim">—</span>;
  const c = shares.change_pct;
  return (
    <span className={c <= -1 ? "gain" : c >= 3 ? "loss" : undefined}
          title={`${count(shares.shares)} diluted shares for the ${shares.period} to ${shares.as_of}, against ${count(shares.year_ago)} a year before.`}>
      {c > 0 ? "+" : c < 0 ? "−" : ""}{Math.abs(c).toFixed(1)}%
    </span>
  );
}

/** One company. The same card on the Buybacks view and on the stock's page. */
export function BuybackCard({ block, symbol }: { block: BuybackBlock; symbol?: string }) {
  const peak = Math.max(...block.quarters.map((q) => q.spent), 1);
  const s = block.shares;
  // Spent on buybacks, and the count did not fall: say so in a sentence.
  const offset = s && (block.spent_ttm ?? 0) > 0 && s.change_pct > -1;
  const change = block.spent_ttm != null && block.spent_prior_ttm
    ? 100 * (block.spent_ttm / block.spent_prior_ttm - 1) : null;
  return (
    <div className="stack" style={{ gap: "var(--gap-md)" }}>
      <div className="macro-stats">
        {block.spent_ttm != null ? (
          <div>
            <b>{dollars(block.spent_ttm)}</b>
            <span>spent on its own stock<br /><i>last four quarters filed</i></span>
          </div>
        ) : !block.quarters.length ? (
          <div><b>None</b><span>bought back<br /><i>in the quarters it has filed</i></span></div>
        ) : null}
        {s && (
          <div>
            <b><SharesChange shares={s} /></b>
            <span>share count in a year<br /><i>{count(s.shares)} diluted, {s.period} to {longDate(s.as_of)}</i></span>
          </div>
        )}
        {block.pct_cap != null && (
          <div><b>{block.pct_cap.toFixed(1)}%</b><span>of its market value</span></div>
        )}
        {change != null && (
          <div>
            <b className={change >= 0 ? "gain" : "loss"}>{change >= 0 ? "+" : "−"}{Math.abs(change).toFixed(0)}%</b>
            <span>against the four quarters before</span>
          </div>
        )}
        {block.remaining && (
          <div>
            <b>{dollars(block.remaining.amount)}</b>
            <span>left on its programme<br /><i>as of {longDate(block.remaining.as_of)}</i></span>
          </div>
        )}
        {block.authorized && (
          <div>
            <b>{dollars(block.authorized.amount)}</b>
            <span>programme size<br /><i>last stated {longDate(block.authorized.as_of)}</i></span>
          </div>
        )}
      </div>

      {offset && s && (
        <p className="footnote muted" style={{ margin: 0, maxWidth: "70ch" }}>
          It spent {dollars(block.spent_ttm)} buying stock and its share count
          {s.change_pct >= 1 ? ` still rose ${s.change_pct.toFixed(1)}%` : " was about flat"} over the year:
          the buying went on offsetting shares issued, to staff or for deals, more than on shrinking the company.
        </p>
      )}

      {block.window && <div><WindowLine window={block.window} /></div>}

      {block.quarters.length > 0 && (
        <figure className="bb-bars" aria-label={`Spent on buybacks by quarter${symbol ? `, ${symbol}` : ""}`}>
          <div className="bb-bars-row">
            {block.quarters.map((q) => (
              <div key={q.end} className="bb-bar" title={`Quarter to ${longDate(q.end)}: ${dollars(q.spent)}`}>
                <span className="caption num">{q.spent > 0 ? dollars(q.spent) : "0"}</span>
                <span className="bb-bar-fill" style={{ height: `${Math.max((q.spent / peak) * 100, q.spent > 0 ? 3 : 0)}%` }} />
                <span className="caption dim">{barLabel(q.end)}</span>
              </div>
            ))}
          </div>
          <figcaption className="caption dim">Cash paid to repurchase stock, by the quarter ending in each month shown.</figcaption>
        </figure>
      )}

      {block.announced.length > 0 && (
        <div className="stack" style={{ gap: 0 }}>
          <div className="label-caps caption muted" style={{ paddingBottom: 4 }}>Announced</div>
          {block.announced.map((item) => <Announcement key={`${item.filed}-${item.kind}`} item={item} />)}
        </div>
      )}
    </div>
  );
}

type Lookup =
  | { state: "loading" }
  | { state: "error" }
  | { state: "ready"; known: boolean; name?: string; block?: BuybackBlock | null; gated?: boolean };

function OneStock({ symbol }: { symbol: string }) {
  const [found, setFound] = useState<Lookup>({ state: "loading" });
  useEffect(() => {
    let alive = true;
    setFound({ state: "loading" });
    fetch(`/api/buybacks?symbol=${encodeURIComponent(symbol)}`)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
      .then((body) => { if (alive) setFound({ state: "ready", ...body }); })
      .catch(() => { if (alive) setFound({ state: "error" }); });
    return () => { alive = false; };
  }, [symbol]);

  const gated = found.state === "ready" && Boolean(found.gated);
  const paid = useGated<Partial<StockFile>>(gated ? `stocks/paid/${symbol.toLowerCase()}.json` : null);

  if (found.state === "loading") return <div className="card caption dim">Looking up {symbol}…</div>;
  if (found.state === "error") {
    return <div className="card caption" style={{ color: "var(--loss)" }}>The lookup for {symbol} did not answer. Try it again in a moment.</div>;
  }
  if (!found.known) return <div className="card muted footnote">{symbol} is not a stock this site follows.</div>;

  const block = found.block ?? (paid.state === "ready" ? paid.data?.buyback ?? null : null);
  const head = (
    <div className="between" style={{ gap: "var(--gap-sm)", flexWrap: "wrap", alignItems: "baseline" }}>
      <h2 style={{ margin: 0 }}>
        <span className="mono">{symbol}</span>{" "}
        <span className="footnote muted tk-one-name">{found.name}</span>
      </h2>
      <Link href={`/stocks/${symbol}#ownership`} className="more-link footnote">{symbol}&rsquo;s page →</Link>
    </div>
  );
  if (block) {
    return <section className="card stack tk-one" style={{ gap: "var(--gap-md)" }}>{head}<BuybackCard block={block} symbol={symbol} /></section>;
  }
  if (gated) {
    return (
      <section className="card stack tk-one" style={{ gap: "var(--gap-md)" }}>
        {head}
        {paid.state === "loading"
          ? <p className="caption dim" style={{ margin: 0 }}>Checking your subscription…</p>
          : <Locked what={`What ${symbol} has spent on its own stock by quarter, its programme and its buyback window`} />}
      </section>
    );
  }
  return (
    <section className="card stack tk-one" style={{ gap: "var(--gap-sm)" }}>
      {head}
      <p className="muted footnote" style={{ margin: 0 }}>
        {symbol}&rsquo;s filings show no stock bought back in the last two years and no programme announced.
      </p>
    </section>
  );
}

function Sym({ symbol }: { symbol: string }) {
  return <Link href={`/stocks/${symbol}#ownership`} className="mono" style={{ fontWeight: 700 }}>{symbol}</Link>;
}

function AnnouncedTable({ rows, onPick }: { rows: BuybackAnnouncedRow[]; onPick: (s: string) => void }) {
  if (!rows.length) {
    return <div className="card muted footnote">No new programme has been read from a filing in this window yet.</div>;
  }
  return (
    <div className="scroll-x">
      <table className="data">
        <thead>
          <tr>
            <th className="text">Stock</th><th className="text">Filed</th><th className="text">What</th>
            <th>Size</th><th>Of its value</th><th className="text">Runs to</th><th className="text">Filing</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={`${r.symbol}-${r.filed}-${r.kind}`}>
              <td className="text">
                <button type="button" className="tk-sym mono" onClick={() => onPick(r.symbol)}>{r.symbol}</button>
                <div className="caption muted">{r.name}</div>
              </td>
              <td className="text" style={{ whiteSpace: "nowrap" }}>{longDate(r.filed)}</td>
              <td className="text">{KIND[r.kind] ?? r.kind}</td>
              <td style={{ fontWeight: 700 }}>
                {r.amount != null ? dollars(r.amount)
                  : r.shares != null ? `${(r.shares / 1e6).toFixed(1)}M sh` : "—"}
              </td>
              <td>{r.pct_cap != null ? `${r.pct_cap.toFixed(1)}%` : "—"}</td>
              <td className="text" style={{ whiteSpace: "nowrap" }}>{r.expires ? longDate(r.expires) : <span className="dim">No end date given</span>}</td>
              <td className="text">
                {r.url ? <a href={r.url} target="_blank" rel="noopener noreferrer" style={{ textDecoration: "underline" }}
                            title={r.reported_by ? `Reported by ${r.reported_by}; the company filed no 8-K for it` : undefined}>
                           {r.reported_by ? "Press report" : "8-K"}</a> : "—"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** Who is really shrinking and who is growing: the count, a year on. */
function CountTable({ rows, onPick }: { rows: BuybackRow[]; onPick: (s: string) => void }) {
  if (!rows.length) return <div className="card muted footnote">Nothing on this list tonight.</div>;
  return (
    <div className="scroll-x">
      <table className="data">
        <thead>
          <tr>
            <th className="text">Stock</th><th>Share count, a year on</th><th>Diluted shares</th>
            <th>A year before</th><th>Spent on buybacks, 4 quarters</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.symbol}>
              <td className="text">
                <button type="button" className="tk-sym mono" onClick={() => onPick(r.symbol)}>{r.symbol}</button>
                <div className="caption muted">{r.name}</div>
              </td>
              <td style={{ fontWeight: 700 }}><SharesChange shares={r.shares} /></td>
              <td>
                {r.shares ? count(r.shares.shares) : "—"}
                {r.shares && <div className="caption dim">{r.shares.period} to {quarterLabel(r.shares.as_of)}</div>}
              </td>
              <td>{r.shares ? count(r.shares.year_ago) : "—"}</td>
              <td>{r.spent_ttm ? dollars(r.spent_ttm) : <span className="dim">None</span>}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function SpendTable({ rows, lead, onPick }: { rows: BuybackRow[]; lead: ListKey; onPick: (s: string) => void }) {
  if (!rows.length) return <div className="card muted footnote">Nothing on this list tonight.</div>;
  const windows = lead === "opening" || lead === "opened";
  return (
    <div className="scroll-x">
      <table className="data">
        <thead>
          <tr>
            <th className="text">Stock</th>
            <th>Spent, 4 quarters</th><th>Of its value</th><th>Share count, 1 yr</th><th>Last quarter</th>
            <th>Left on programme</th>
            <th className="text">{windows ? (lead === "opening" ? "Window opens about" : "Window opened about") : "Window"}</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.symbol}>
              <td className="text">
                <button type="button" className="tk-sym mono" onClick={() => onPick(r.symbol)}>{r.symbol}</button>
                <div className="caption muted">{r.name}</div>
              </td>
              <td style={lead === "spenders" ? { fontWeight: 700 } : undefined}>{dollars(r.spent_ttm)}</td>
              <td style={lead === "by_size" ? { fontWeight: 700 } : undefined}>{r.pct_cap != null ? `${r.pct_cap.toFixed(1)}%` : "—"}</td>
              <td><SharesChange shares={r.shares} /></td>
              <td>
                {r.last_quarter ? dollars(r.last_quarter.spent) : "—"}
                {r.last_quarter && <div className="caption dim">to {quarterLabel(r.last_quarter.end)}</div>}
              </td>
              <td>
                {r.remaining ? dollars(r.remaining.amount) : "—"}
                {r.remaining && <div className="caption dim">as of {quarterLabel(r.remaining.as_of)}</div>}
              </td>
              <td className="text" style={{ whiteSpace: "nowrap", fontWeight: windows ? 700 : undefined }}>
                {!r.window ? <span className="dim">—</span>
                  : windows ? longDate(lead === "opening" ? r.window.until : r.window.since)
                  : r.window.state === "open"
                    ? <span className="gain">Likely open</span>
                    : <span className="muted">Reopens about {longDate(r.window.until)}</span>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const NOTE: Record<ListKey, string> = {
  announced: "Programmes newly authorised or enlarged, read from each company's 8-K the night it is filed. A company that announced one by press release and filed nothing is taken from the press report two days later, and marked so.",
  spenders: "Cash paid to repurchase stock over the last four quarters each company has filed.",
  by_size: "The same spend as a share of the company's market value.",
  opening: "Companies that buy, whose window is expected to open in the next ten days, soonest first. An estimate.",
  opened: "Companies that buy, whose window is estimated to have opened in the last five days.",
  shrinking: "Companies whose share count fell most over a year, whatever they spent: the buybacks that actually shrank the company. Diluted weighted-average shares, the latest quarter or year filed against the same one a year before.",
  diluting: "Companies whose share count grew most over a year, from stock issued to staff, sold or paid in deals. Some of them are also buying stock back.",
};

export function Buybacks({ file: published }: { file: BuybacksFile }) {
  const whole = useGated<BuybacksFile>(published.gated ? "market/buybacks.json" : null);
  const file = whole.state === "ready" && whole.data ? whole.data : published;
  const locked = Boolean(published.gated) && whole.state !== "ready";
  const checking = whole.state === "loading";
  const [list, setList] = useState<ListKey>("announced");
  const [query, setQuery] = useFlowTicker();
  const current = file.lists[list] ?? { total: 0, rows: [] };

  const options = useMemo(() => {
    const seen = new Map<string, string>();
    for (const key of ORDER) for (const row of file.lists[key]?.rows ?? []) seen.set(row.symbol, row.name);
    return [...seen.entries()].map(([symbol, name]) => ({ symbol, name }));
  }, [file]);
  // The lookup waits for the typing to stop: each one is a request.
  const typed = query.trim();
  const shaped = /^[A-Z][A-Z0-9.-]{0,11}$/.test(typed);
  const [asked, setAsked] = useState("");
  useEffect(() => {
    if (!shaped) { setAsked(""); return; }
    const wait = window.setTimeout(() => setAsked(typed), options.some((o) => o.symbol === typed) ? 0 : 450);
    return () => window.clearTimeout(wait);
  }, [typed, shaped, options]);

  const c = file.counts;
  return (
    <div className="stack" style={{ gap: "var(--pad-xl)" }}>
      <div className="macro-stats" style={{ marginTop: "var(--pad-md)" }}>
        <div><b>{c.announced}</b><span>programmes announced<br /><i>in the last {c.announced_days} days</i></span></div>
        <div><b>{c.buying.toLocaleString("en-US")}</b><span>companies buying<br /><i>of {c.companies.toLocaleString("en-US")} with figures</i></span></div>
        <div><b>{dollars(c.spent_ttm)}</b><span>spent between them<br /><i>last four quarters filed</i></span></div>
        {c.shrinking != null && (
          <div><b>{c.shrinking.toLocaleString("en-US")}</b><span>share counts falling<br /><i>{c.buying_not_shrinking ?? 0} buying without shrinking</i></span></div>
        )}
        <div><b>{c.opening}</b><span>windows opening<br /><i>in the next ten days, estimated</i></span></div>
      </div>

      <div className="stack" style={{ gap: "var(--gap-md)" }}>
        <TickerSearch value={query} onChange={setQuery} options={options}
                      placeholder="A ticker, such as AAPL"
                      hint="One company: what it spent by quarter, whether its share count is falling, its programme and its window." />
        {!typed && (
          <TickerPicks title="Buying most" onPick={setQuery}
                       rows={file.lists.spenders.rows.slice(0, 8).map((r) => ({
                         symbol: r.symbol, note: <span className="num">{dollars(r.spent_ttm)}</span>,
                       }))} />
        )}
        {asked && asked === typed && <OneStock symbol={asked} />}
        {typed && !shaped && <div className="card muted footnote">Type the ticker itself here, such as AAPL.</div>}
      </div>

      <section className="ruled stack" style={{ gap: "var(--gap-md)", paddingTop: "var(--pad-md)" }}>
        <div className="ruled-head">
          <h2>{file.labels[list] ?? list}</h2>
          <span className="view-switch" role="group" aria-label="Which list">
            {ORDER.filter((k) => file.lists[k]).map((k) => (
              <a key={k} role="button" tabIndex={0} aria-current={list === k ? "page" : undefined}
                 onClick={() => setList(k)}
                 onKeyDown={(event) => { if (event.key === "Enter" || event.key === " ") setList(k); }}>
                {file.labels[k] ?? k}
              </a>
            ))}
          </span>
        </div>
        <p className="caption muted" style={{ margin: 0 }}>
          {NOTE[list]}{" "}
          {locked && current.total > current.rows.length
            ? `The first ${current.rows.length} of ${current.total.toLocaleString("en-US")}.`
            : `${current.total.toLocaleString("en-US")} in all.`}
        </p>
        {list === "announced"
          ? <AnnouncedTable rows={file.lists.announced.rows} onPick={setQuery} />
          : list === "shrinking" || list === "diluting"
            ? <CountTable rows={current.rows as BuybackRow[]} onPick={setQuery} />
            : <SpendTable rows={current.rows as BuybackRow[]} lead={list} onPick={setQuery} />}
        {locked && current.total > current.rows.length && (checking
          ? <p className="caption dim" style={{ margin: 0 }}>Checking your subscription…</p>
          : <Locked what="Each list in full, and any company's own figures," shown={current.rows.length} total={current.total} />)}
      </section>
    </div>
  );
}

/** A stock's own page: its buybacks, or the offer when they are behind the paywall. */
export function StockBuybacks({ symbol, block, locked, checking }: {
  symbol: string; block: BuybackBlock | null | undefined; locked: boolean; checking: boolean;
}) {
  if (!block && !locked) return null;
  return (
    <section>
      <div className="eyebrow">Buybacks</div>
      {block ? (
        <div className="card"><BuybackCard block={block} symbol={symbol} /></div>
      ) : checking ? (
        <p className="caption dim" style={{ margin: 0 }}>Checking your subscription…</p>
      ) : (
        <Locked what={`What ${symbol} has spent on its own stock by quarter, its programme and its buyback window`} />
      )}
      {block && (
        <p className="caption dim" style={{ margin: "var(--gap-sm) 0 0", maxWidth: "78ch" }}>
          From {symbol}&rsquo;s own SEC filings, so the spend is up to a quarter behind. The window is an
          estimate from its reporting dates. More on <Link href="/stocks/flows/buybacks" style={{ textDecoration: "underline" }}>Buybacks</Link>.
        </p>
      )}
    </section>
  );
}
