"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { Locked } from "@/components/Locked";
import { TickerPicks, TickerSearch, useFlowTicker } from "@/components/TickerSearch";
import { longDate } from "@/lib/format";
import { useGated } from "@/lib/useGated";
import type { FilingEvent, FilingRow, FilingsFile, StockFile } from "@/lib/types";

/**
 * Filings worth knowing: red flags, senior changes and restructurings.
 *
 * A row here says that a company filed something, in the company's own
 * category for it, with the day it was filed and a link to the filing. It
 * does not say what to make of it. Where the filing was read for a name or a
 * date, the sentence it came from is quoted, so nothing on the page rests on
 * the reading alone.
 */
const ORDER = ["flags", "executives", "restructuring", "offerings", "stakes"] as const;
type ListKey = (typeof ORDER)[number];

/** A short name for the kind, for the badge beside the sentence. */
const KIND: Record<string, string> = {
  restatement: "Restatement", auditor: "Auditor change", delisting: "Listing notice",
  bankruptcy: "Bankruptcy", default: "Debt called in", impairment: "Write-down",
  restructuring: "Restructuring", departure: "Leaving", appointment: "Named",
  offering: "Offering", private_sale: "Private sale", stake: "Stake",
};

/** "$120M", for the size of a sale. */
function dollars(amount: number): string {
  if (amount >= 1e9) return `$${(amount / 1e9).toFixed(1)}B`;
  return amount >= 1e7 ? `$${Math.round(amount / 1e6)}M` : `$${(amount / 1e6).toFixed(1)}M`;
}
/** The ones a holder would want to hear the night they are filed. */
const SERIOUS = new Set(["restatement", "delisting", "bankruptcy", "default"]);

export function FilingBadge({ kind }: { kind: string }) {
  const tone = SERIOUS.has(kind) ? "badge badge--loss"
    : kind === "auditor" || kind === "impairment" || kind === "departure" || kind === "offering"
      ? "badge badge--warn" : "badge";
  return <span className={tone}>{KIND[kind] ?? kind}</span>;
}

/** One event, as the lines under its stock: what, when, the quote, the link. */
function EventLines({ event }: { event: FilingEvent }) {
  return (
    <div className="bb-news">
      <div>
        <FilingBadge kind={event.kind} /> <strong>{event.what}</strong>
      </div>
      <div className="caption dim">
        Filed {longDate(event.filed)}
        {event.pct_cap != null ? <> · {event.pct_cap.toFixed(1)}% of its market value</> : null}
        {event.effective
          ? <> · {event.kind === "stake" ? "stake as of" : "effective"} {longDate(event.effective)}</> : null}
        {event.url && <> · <a href={event.url} target="_blank" rel="noopener noreferrer"
                                style={{ textDecoration: "underline" }}>the filing</a></>}
      </div>
      {event.quote && <p className="bb-quote">&ldquo;{event.quote}&rdquo;</p>}
    </div>
  );
}

function Events({ rows }: { rows: FilingEvent[] }) {
  return (
    <div className="stack" style={{ gap: 0 }}>
      {rows.map((event, i) => <EventLines key={`${event.filed}-${event.kind}-${event.role ?? ""}-${i}`} event={event} />)}
    </div>
  );
}

type Lookup =
  | { state: "loading" }
  | { state: "error" }
  | { state: "ready"; known: boolean; name?: string; rows?: FilingEvent[] | null; gated?: boolean };

function OneStock({ symbol, days }: { symbol: string; days: number }) {
  const [found, setFound] = useState<Lookup>({ state: "loading" });
  useEffect(() => {
    let alive = true;
    setFound({ state: "loading" });
    fetch(`/api/filings?symbol=${encodeURIComponent(symbol)}`)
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

  const rows = found.rows ?? (paid.state === "ready" ? paid.data?.filings ?? null : null);
  const head = (
    <div className="between" style={{ gap: "var(--gap-sm)", flexWrap: "wrap", alignItems: "baseline" }}>
      <h2 style={{ margin: 0 }}>
        <span className="mono">{symbol}</span>{" "}
        <span className="footnote muted tk-one-name">{found.name}</span>
      </h2>
      <Link href={`/stocks/${symbol}#news`} className="more-link footnote">{symbol}&rsquo;s page →</Link>
    </div>
  );
  if (rows?.length) {
    return <section className="card stack tk-one" style={{ gap: "var(--gap-sm)" }}>{head}<Events rows={rows} /></section>;
  }
  if (gated) {
    return (
      <section className="card stack tk-one" style={{ gap: "var(--gap-md)" }}>
        {head}
        {paid.state === "loading"
          ? <p className="caption dim" style={{ margin: 0 }}>Checking your subscription…</p>
          : <Locked what={`What ${symbol} has filed lately that a holder would want to know`} />}
      </section>
    );
  }
  return (
    <section className="card stack tk-one" style={{ gap: "var(--gap-sm)" }}>
      {head}
      <p className="muted footnote" style={{ margin: 0 }}>
        Nothing of this kind from {symbol} in the last {days} days: no red flag, senior change,
        restructuring, offering or new large holder.
      </p>
    </section>
  );
}

function Table({ rows, list, onPick }: { rows: FilingRow[]; list: ListKey; onPick: (s: string) => void }) {
  if (!rows.length) {
    return <div className="card muted footnote">Nothing of this kind has been filed in this window.</div>;
  }
  return (
    <div className="scroll-x">
      <table className="data">
        <thead>
          <tr>
            <th className="text">Stock</th><th className="text fl-filed">Filed</th>
            <th className="text">What</th>
            {list === "executives" && <th className="text fl-filed">Effective</th>}
            {list === "offerings" && <><th>Size</th><th className="fl-filed">Of its value</th></>}
            {list === "stakes" && <><th>Stake</th><th className="text fl-filed">As of</th></>}
            <th className="text">Filing</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={`${r.symbol}-${r.filed}-${r.kind}-${r.role ?? ""}-${i}`}>
              <td className="text">
                <button type="button" className="tk-sym mono" onClick={() => onPick(r.symbol)}>{r.symbol}</button>
                <div className="caption muted">{r.name}</div>
              </td>
              <td className="text fl-filed" style={{ whiteSpace: "nowrap" }}>{longDate(r.filed)}</td>
              <td className="text fl-what">
                <FilingBadge kind={r.kind} /> {r.what}
                {/* On a phone the Filed column gives way to this line. */}
                <div className="caption dim fl-filed-line">
                  Filed {longDate(r.filed)}
                  {r.pct_cap != null ? ` · ${r.pct_cap.toFixed(1)}% of its value` : ""}
                  {r.effective ? ` · ${list === "stakes" ? "as of" : "effective"} ${longDate(r.effective)}` : ""}
                </div>
                {r.quote && <div className="caption dim fl-quote">&ldquo;{r.quote}&rdquo;</div>}
              </td>
              {list === "executives" && (
                <td className="text fl-filed" style={{ whiteSpace: "nowrap" }}>
                  {r.effective ? longDate(r.effective) : <span className="dim">Not stated</span>}
                </td>
              )}
              {list === "offerings" && (
                <>
                  <td style={{ fontWeight: 700 }}>{r.amount ? dollars(r.amount) : "—"}</td>
                  <td className="fl-filed">{r.pct_cap != null ? `${r.pct_cap.toFixed(1)}%` : "—"}</td>
                </>
              )}
              {list === "stakes" && (
                <>
                  <td style={{ fontWeight: 700 }}>{r.percent ? `${r.percent.toFixed(1)}%` : "—"}</td>
                  <td className="text fl-filed" style={{ whiteSpace: "nowrap" }}>
                    {r.effective ? longDate(r.effective) : <span className="dim">Not stated</span>}
                  </td>
                </>
              )}
              <td className="text">
                {r.url ? <a href={r.url} target="_blank" rel="noopener noreferrer" style={{ textDecoration: "underline" }}>{r.form || "8-K"}</a> : "—"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const NOTE: Record<ListKey, string> = {
  flags: "Statements that can no longer be relied on, auditor changes, listing notices, bankruptcies, debts called in and write-downs, by the item number the company filed under.",
  executives: "A chief executive, chief financial officer, chief operating officer, president or chair leaving or arriving, read from the filing.",
  restructuring: "Closures and layoffs a company expects to cost it, by the item number it filed under.",
  offerings: "A company selling stock or convertibles, setting up a programme to sell into the market over time, or its holders registering theirs for sale. Read from the prospectus cover; a private sale is taken from its 8-K.",
  stakes: "Someone reporting more than 5% of a company: on Schedule 13D when they may push for change, 13G when passive. The stake is as of the date shown, not the day it was filed.",
};

export function Filings({ file: published }: { file: FilingsFile }) {
  const whole = useGated<FilingsFile>(published.gated ? "market/filings.json" : null);
  const file = whole.state === "ready" && whole.data ? whole.data : published;
  const locked = Boolean(published.gated) && whole.state !== "ready";
  const checking = whole.state === "loading";
  const [list, setList] = useState<ListKey>("flags");
  const [query, setQuery] = useFlowTicker();
  const current = file.lists[list] ?? { total: 0, rows: [] };
  // A file from before a list existed does not carry it.
  const shown = ORDER.filter((key) => file.lists[key]);

  const options = useMemo(() => {
    const seen = new Map<string, string>();
    for (const key of ORDER) for (const row of file.lists[key]?.rows ?? []) seen.set(row.symbol, row.name);
    return [...seen.entries()].map(([symbol, name]) => ({ symbol, name }));
  }, [file]);
  const latest = useMemo(() => {
    const rows = ORDER.flatMap((key) => file.lists[key]?.rows ?? [])
      .sort((a, b) => (a.filed < b.filed ? 1 : a.filed > b.filed ? -1 : 0));
    const seen = new Set<string>();
    return rows.filter((r) => !seen.has(r.symbol) && seen.add(r.symbol)).slice(0, 8);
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
        <div><b>{c.week}</b><span>filed this week<br /><i>across the lists</i></span></div>
        <div><b>{c.flags}</b><span>red flags<br /><i>in the last {file.days} days</i></span></div>
        <div><b>{c.executives}</b><span>executive changes</span></div>
        {c.offerings != null && <div><b>{c.offerings}</b><span>offerings</span></div>}
        {c.stakes != null && <div><b>{c.stakes}</b><span>large holders reporting</span></div>}
      </div>

      <div className="stack" style={{ gap: "var(--gap-md)" }}>
        <TickerSearch value={query} onChange={setQuery} options={options}
                      placeholder="A ticker, such as AAPL"
                      hint="One company: every red flag, senior change, offering and new large holder filed lately." />
        {!typed && (
          <TickerPicks title="Latest" onPick={setQuery}
                       rows={latest.map((r) => ({ symbol: r.symbol, note: <span>{KIND[r.kind] ?? r.kind}</span> }))} />
        )}
        {asked && asked === typed && <OneStock symbol={asked} days={file.days} />}
        {typed && !shaped && <div className="card muted footnote">Type the ticker itself here, such as AAPL.</div>}
      </div>

      <section className="ruled stack" style={{ gap: "var(--gap-md)", paddingTop: "var(--pad-md)" }}>
        <div className="ruled-head">
          <h2>{file.labels[list] ?? list}</h2>
          <span className="view-switch" role="group" aria-label="Which list">
            {shown.map((k) => (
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
        <Table rows={current.rows} list={list} onPick={setQuery} />
        {locked && current.total > current.rows.length && (checking
          ? <p className="caption dim" style={{ margin: 0 }}>Checking your subscription…</p>
          : <Locked what="Each list in full, and any company's own filings," shown={current.rows.length} total={current.total} />)}
      </section>
    </div>
  );
}

/** A stock's own page: what it has filed lately, or the offer when that is
 *  behind the paywall. Nothing at all for a company with nothing filed. */
export function StockFilings({ symbol, rows, locked, checking }: {
  symbol: string; rows: FilingEvent[] | null | undefined; locked: boolean; checking: boolean;
}) {
  if (!rows?.length && !locked) return null;
  return (
    <section>
      <div className="eyebrow">Filings worth knowing</div>
      {rows?.length ? (
        <div className="card"><Events rows={rows} /></div>
      ) : checking ? (
        <p className="caption dim" style={{ margin: 0 }}>Checking your subscription…</p>
      ) : (
        <Locked what={`A red flag, senior change, offering or new large holder filed for ${symbol} lately`} />
      )}
      {rows?.length ? (
        <p className="caption dim" style={{ margin: "var(--gap-sm) 0 0", maxWidth: "78ch" }}>
          From filings made by or about {symbol}. A flag says the filing exists, not what to make of it.
          More on <Link href="/stocks/flows/filings" style={{ textDecoration: "underline" }}>Filings</Link>.
        </p>
      ) : null}
    </section>
  );
}
