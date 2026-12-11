"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { Locked } from "@/components/Locked";
import { TickerPicks, TickerSearch, useFlowTicker } from "@/components/TickerSearch";
import { longDate } from "@/lib/format";
import { useGated } from "@/lib/useGated";
import type { FilingEvent, FilingRecord, FilingRow, FilingsFile, StockFile } from "@/lib/types";

/**
 * Filings worth knowing: what companies, their insiders and their holders
 * have just told the SEC, and where those things line up.
 *
 * A row here says that something was filed, in the filer's own category for
 * it, with the day it was filed and a link to the filing. It does not say
 * what to make of it. Where a filing was read for a name or a figure, the
 * sentence it came from is quoted, so nothing on the page rests on the
 * reading alone.
 *
 * "Lined up" is the cross-reference: companies with two or more different
 * kinds of thing in the same thirty days, each named with its date. It is a
 * coincidence in time set out plainly, not a call.
 */
const ORDER = ["lined_up", "setups", "flags", "executives", "offerings", "stakes", "deals", "planned",
               "dividends", "contracts", "ipos", "lockups", "index", "restructuring"] as const;
type ListKey = (typeof ORDER)[number];

/** A short name for the kind, for the badge beside the sentence. */
const KIND: Record<string, string> = {
  restatement: "Restatement", auditor: "Auditor change", delisting: "Listing notice",
  bankruptcy: "Bankruptcy", default: "Debt called in", impairment: "Write-down",
  late_filing: "Late report",
  restructuring: "Restructuring", departure: "Leaving", appointment: "Named",
  offering: "Offering", private_sale: "Private sale", stake: "Stake",
  acquisition: "Deal closed", control: "Control", issuer_tender: "Own tender", tender: "Tender offer",
  tender_response: "Tender offer", merger_vote: "Merger vote", proxy_fight: "Proxy fight",
  to_be_acquired: "To be bought",
  planned_sale: "Notice of sale", lockup: "Lock-up", index_add: "Index", index_remove: "Index",
  lined_up: "Lined up", setup: "On a screen",
  dividend_cut: "Dividend cut", dividend_raise: "Dividend raised", dividend_start: "First dividend",
  ipo_upcoming: "Expected", ipo_priced: "Priced", ipo_filed: "Filed", contract: "Contract",
};
const TONE: Record<string, [string, string]> = {
  tailwind: ["Tailwind", "badge badge--gain"], warning: ["Warning", "badge badge--warn"],
  mixed: ["Mixed", "badge"],
};

/** "$120M", for the size of a sale. */
function dollars(amount: number): string {
  if (amount >= 1e9) return `$${(amount / 1e9).toFixed(1)}B`;
  return amount >= 1e7 ? `$${Math.round(amount / 1e6)}M` : `$${(amount / 1e6).toFixed(1)}M`;
}
/** The ones a holder would want to hear the night they are filed. */
const SERIOUS = new Set(["restatement", "delisting", "bankruptcy", "default", "late_filing", "dividend_cut"]);
const CAUTION = new Set(["auditor", "impairment", "departure", "offering", "planned_sale", "lockup",
                         "index_remove", "proxy_fight"]);

export function FilingBadge({ kind }: { kind: string }) {
  const tone = SERIOUS.has(kind) ? "badge badge--loss"
    : CAUTION.has(kind) ? "badge badge--warn"
    : kind === "lined_up" ? "badge badge--brand" : "badge";
  return <span className={tone}>{KIND[kind] ?? kind}</span>;
}

/** The date line under a row. A lock-up and a cross-reference are not
 *  filings, so they do not say "filed". */
function when(event: FilingEvent): string {
  if (event.kind === "lockup" && event.after === "offering") return `Offering filed ${longDate(event.filed)}`;
  if (event.kind === "lockup") return `${event.priced ? "IPO priced" : "Began trading"} ${longDate(event.filed)}`;
  if (event.kind === "lined_up" || event.kind === "setup") return `Latest ${longDate(event.filed)}`;
  if (event.kind === "index_add" || event.kind === "index_remove") return `Seen in the list ${longDate(event.filed)}`;
  if (event.kind.startsWith("dividend_")) return `Seen ${longDate(event.filed)}`;
  if (event.kind === "contract") return `Signed ${longDate(event.filed)}`;
  if (event.kind === "ipo_upcoming") return `Expected ${longDate(event.filed)}`;
  if (event.kind === "ipo_priced") return `Priced ${longDate(event.filed)}`;
  return `Filed ${longDate(event.filed)}`;
}

function effectiveLabel(kind: string): string {
  if (kind === "stake") return "stake as of";
  if (kind === "planned_sale") return "sale from about";
  if (kind === "lockup") return "ends about";
  if (kind.startsWith("dividend_")) return "declared";
  return "effective";
}

/** What lined up, each with its date. */
function Signals({ event }: { event: FilingEvent }) {
  if (!event.signals?.length) return null;
  return (
    <div className="fl-signals">
      {event.signals.map((s) => (
        <span key={s.family} className={event.kind !== "setup" ? "badge"
          : s.tone === "tailwind" ? "badge badge--gain" : "badge badge--warn"}>
          {s.label} <span className="dim">{longDate(s.date).replace(/, \d{4}$/, "")}</span>
        </span>
      ))}
    </div>
  );
}

/** One event, as the lines under its stock: what, when, the quote, the link. */
function EventLines({ event }: { event: FilingEvent }) {
  return (
    <div className="bb-news">
      <div>
        <FilingBadge kind={event.kind} /> <strong>{event.what}</strong>
      </div>
      <Signals event={event} />
      <div className="caption dim">
        {when(event)}
        {event.kind === "planned_sale" && event.planned ? <> · under a plan set in advance</> : null}
        {event.pct_cap != null ? <> · {event.pct_cap.toFixed(1)}% of its market value</> : null}
        {event.lockup_days && event.lockup_ends
          ? <> · sellers locked up {event.lockup_days} days, to about {longDate(event.lockup_ends)}</> : null}
        {event.effective ? <> · {effectiveLabel(event.kind)} {longDate(event.effective)}</> : null}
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
          : <Locked what={`What has been filed about ${symbol} lately that a holder would want to know`} />}
      </section>
    );
  }
  return (
    <section className="card stack tk-one" style={{ gap: "var(--gap-sm)" }}>
      {head}
      <p className="muted footnote" style={{ margin: 0 }}>
        Nothing of this kind from {symbol} in the last {days} days: no red flag, senior change,
        offering, deal, large notice of sale or new large holder.
      </p>
    </section>
  );
}

/** The extra columns a list has, between What and the link. */
function extraHead(list: ListKey) {
  if (list === "executives") return <th className="text fl-filed">Effective</th>;
  if (list === "offerings") return <><th>Size</th><th className="fl-filed">Of its value</th></>;
  if (list === "stakes") return <><th>Stake</th><th className="text fl-filed">As of</th></>;
  if (list === "planned") return <><th>Worth</th><th className="text fl-filed">Sale from about</th></>;
  if (list === "lockups") return <><th className="text">Ends about</th><th className="fl-filed">Days</th></>;
  if (list === "setups") return <th className="text fl-filed">Screens</th>;
  if (list === "dividends") return <th className="text fl-filed">Declared</th>;
  if (list === "ipos") return <th>Size</th>;
  if (list === "contracts") return <th>Obligated</th>;
  return null;
}

function day(value: string | null | undefined) {
  return value ? longDate(value) : <span className="dim">Not stated</span>;
}

function extraCells(list: ListKey, r: FilingRow) {
  if (list === "executives") {
    return <td className="text fl-filed" style={{ whiteSpace: "nowrap" }}>{day(r.effective)}</td>;
  }
  if (list === "offerings") {
    return (
      <>
        <td style={{ fontWeight: 700 }}>{r.amount ? dollars(r.amount) : "—"}</td>
        <td className="fl-filed">{r.pct_cap != null ? `${r.pct_cap.toFixed(1)}%` : "—"}</td>
      </>
    );
  }
  if (list === "stakes") {
    return (
      <>
        <td style={{ fontWeight: 700 }}>{r.percent ? `${r.percent.toFixed(1)}%` : "—"}</td>
        <td className="text fl-filed" style={{ whiteSpace: "nowrap" }}>{day(r.effective)}</td>
      </>
    );
  }
  if (list === "planned") {
    return (
      <>
        <td style={{ fontWeight: 700 }}>{r.amount ? dollars(r.amount) : "—"}</td>
        <td className="text fl-filed" style={{ whiteSpace: "nowrap" }}>{day(r.effective)}</td>
      </>
    );
  }
  if (list === "lockups") {
    const left = r.days_left ?? 0;
    return (
      <>
        <td className="text" style={{ whiteSpace: "nowrap", fontWeight: 700 }}>{day(r.effective)}</td>
        <td className="fl-filed">{left > 0 ? `in ${left}` : left === 0 ? "today" : `${-left} ago`}</td>
      </>
    );
  }
  if (list === "dividends") {
    return <td className="text fl-filed" style={{ whiteSpace: "nowrap" }}>{day(r.effective)}</td>;
  }
  if (list === "ipos" || list === "contracts") {
    return <td style={{ fontWeight: 700 }}>{r.amount ? dollars(r.amount) : "—"}</td>;
  }
  if (list === "setups") {
    return (
      <td className="text fl-filed">
        {(r.screens ?? []).map((s) => (
          <div key={s.screen}><Link href={`/stocks/setups/${s.screen}`} style={{ textDecoration: "underline" }}>{s.name}</Link></div>
        ))}
      </td>
    );
  }
  return null;
}

/** "Filed" for most lists; the first day of trading for a lock-up. */
const DATE_HEAD: Partial<Record<ListKey, string>> = {
  lockups: "Listed", lined_up: "Latest", setups: "Latest", index: "Seen", dividends: "Seen",
  contracts: "Signed",
  ipos: "Date",
};

function Table({ rows, list, onPick, withheld }: {
  rows: FilingRow[]; list: ListKey; onPick: (s: string) => void; withheld?: boolean;
}) {
  // A list with rows a reader may not see says so below, not "nothing here".
  if (!rows.length && withheld) return null;
  if (!rows.length) {
    return (
      <div className="card muted footnote">
        {list === "lined_up" ? "No company has two different kinds of thing in the last thirty days."
          : list === "ipos" ? "Nothing is expected to price, and nothing has priced or filed in the last thirty days."
          : list === "setups" ? "No stock forming or breaking out on a screen has a tailwind or a warning beside it tonight."
          : list === "lockups" ? "No recent listing is near the end of a standard lock-up."
          : "Nothing of this kind in this window."}
      </div>
    );
  }
  const linked = !["lined_up", "setups", "lockups", "index", "dividends", "ipos"].includes(list);
  return (
    <div className="scroll-x">
      <table className="data">
        <thead>
          <tr>
            <th className="text">Stock</th>
            <th className="text fl-filed">{DATE_HEAD[list] ?? "Filed"}</th>
            <th className="text">What</th>
            {extraHead(list)}
            {linked && <th className="text">Filing</th>}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={`${r.symbol}-${r.filed}-${r.kind}-${r.role ?? ""}-${i}`}>
              <td className="text">
                {/* A company coming to market has no page here yet. */}
                {list === "ipos" && !r.followed
                  ? <span className="mono" style={{ fontWeight: 700 }}>{r.symbol || "—"}</span>
                  : <button type="button" className="tk-sym mono" onClick={() => onPick(r.symbol)}>{r.symbol}</button>}
                <div className="caption muted">{r.name}</div>
              </td>
              <td className="text fl-filed" style={{ whiteSpace: "nowrap" }}>{longDate(r.filed)}</td>
              <td className="text fl-what">
                {list === "setups" && r.tone
                  ? <span className={TONE[r.tone]?.[1] ?? "badge"}>{TONE[r.tone]?.[0] ?? r.tone}</span>
                  : list !== "lined_up" && <FilingBadge kind={r.kind} />}{" "}
                {list === "lined_up" ? <strong>{r.what}</strong> : r.what}
                <Signals event={r} />
                {/* On a phone the date columns give way to this line. */}
                <div className="caption dim fl-filed-line">
                  {when(r)}
                  {r.pct_cap != null ? ` · ${r.pct_cap.toFixed(1)}% of its value` : ""}
                  {r.effective ? ` · ${effectiveLabel(r.kind)} ${longDate(r.effective)}` : ""}
                </div>
                {r.quote && <div className="caption dim fl-quote">&ldquo;{r.quote}&rdquo;</div>}
                {r.also && r.also.length > 0 && (
                  <div className="caption fl-also"><span className="dim">Also at {r.symbol}:</span> {r.also.join(" · ")}</div>
                )}
              </td>
              {extraCells(list, r)}
              {linked && (
                <td className="text">
                  {r.url ? <a href={r.url} target="_blank" rel="noopener noreferrer" style={{ textDecoration: "underline" }}>{r.form || "8-K"}</a> : "—"}
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const NOTE: Record<ListKey, string> = {
  setups: "Stocks forming or freshly broken out on one of the screens that also have something filed about them in the last thirty days. Green leans with the stock (insiders buying, a buyback announced, a holder who may push for change, joining the index); amber leans against it (a red flag, a senior departure, the company or its insiders selling, a lock-up ending). A filing beside a shape, each with its date. Not a rating of the setup.",
  lined_up: "Companies with two or more different kinds of thing in the same thirty days: a buyback while insiders sell, a red flag and a departure, a new 13D and a deal. Each is named with its date. A coincidence in time, set out plainly; not a call.",
  flags: "Statements that can no longer be relied on, reports that will be late, auditor changes, listing notices, bankruptcies, debts called in and write-downs, by the item or form the company filed under.",
  executives: "A chief executive, chief financial officer, chief operating officer, president or chair leaving or arriving, read from the filing.",
  restructuring: "Closures and layoffs a company expects to cost it, by the item number it filed under.",
  offerings: "A company selling stock or convertibles, setting up a programme to sell into the market over time, or its holders registering theirs for sale. Read from the prospectus cover; a private sale is taken from its 8-K.",
  stakes: "Someone reporting more than 5% of a company: on Schedule 13D when they may push for change, 13G when passive. The stake is as of the date shown, not the day it was filed.",
  deals: "Companies agreeing to be bought, read from the merger agreement on their own 8-K; tender offers, merger votes, proxy fights, a change of control and deals completed, by the form or item filed.",
  planned: "Insiders giving notice on Form 144 that they mean to sell $5M or more. A notice, not a sale: the shares may be sold over the next ninety days or not at all, and many are under plans set months ago.",
  dividends: "Regular dividends raised, cut or declared for the first time, each against the payment before it at the same frequency. Found within a fortnight of being declared, when the company's dividend is next looked up, and dated the night it was seen.",
  contracts: "New federal contract awards of $20M or more to followed companies and their subsidiaries, from USAspending, dated the day each was signed. A civilian agency's award is here within days. The Defense Department holds its data back about ninety days, so a Pentagon award appears here a season after it was announced. The figure is what has been obligated so far, not what the contract could come to.",
  ipos: "Companies expected to price an IPO, those that priced in the last thirty days, and those that have newly filed, from Nasdaq's calendar for every US exchange. Blank-check companies are left out. A date here is the exchange's expectation and can move. Most are not companies this site follows yet.",
  lockups: "Recent IPOs near the end of a standard 180-day lock-up, when insiders and early investors are usually first free to sell. The 180 days run from the day the IPO priced, or from the first day of trading where the pricing is not on file. An estimate: the company's own terms are not read.",
  index: "Companies added to or removed from the S&P 500, dated the night the change was seen in the list, which is on or after the day it took effect.",
};

/** A median move, signed, or how many more events it is waiting on. */
function Median({ value, n, min }: { value: number | undefined; n: number; min: number }) {
  if (value == null) return <span className="dim">{n} of {min} needed</span>;
  return <span className={value > 0 ? "gain" : value < 0 ? "loss" : undefined}>
    {value > 0 ? "+" : value < 0 ? "−" : ""}{Math.abs(value).toFixed(1)}%
  </span>;
}

/**
 * What happened next. The screens keep a record of what their breakouts went
 * on to do; this is the same for filings. It says nothing about a kind until
 * enough of them have settled, and for the first weeks that is most of them.
 */
export function FilingRecordTable({ record }: { record: FilingRecord }) {
  const any = record.rows.some((r) => r.events > 0);
  const against = record.benchmark ? `against ${record.benchmark} over the same days` : "not set against the market";
  return (
    <section className="ruled stack" style={{ gap: "var(--gap-md)", paddingTop: "var(--pad-md)" }}>
      <div className="ruled-head"><h2>What happened next</h2></div>
      <p className="caption muted" style={{ margin: 0, maxWidth: "96ch" }}>
        The median move of a stock after each kind of event, from the close before the filing to the
        close five and twenty sessions after it, {against}.{" "}
        {record.since ? `Counted since ${longDate(record.since)}. ` : ""}
        A kind shows no figure until {record.min_events} of its events are old enough, so early on most
        of this says how many it is waiting for. What did happen, not what will.
      </p>
      {!any ? (
        <div className="card muted footnote">No event is on file yet.</div>
      ) : (
        <div className="scroll-x">
          <table className="data">
            <thead>
              <tr>
                <th className="text">After</th><th>Events</th>
                <th>5 sessions, median</th><th className="fl-filed">Up</th>
                <th>20 sessions, median</th><th className="fl-filed">Up</th>
              </tr>
            </thead>
            <tbody>
              {record.rows.map((r) => (
                <tr key={r.key}>
                  <td className="text">{r.label}</td>
                  <td>{r.events}</td>
                  <td style={{ fontWeight: 700 }}><Median value={r.median5} n={r.n5 ?? 0} min={record.min_events} /></td>
                  <td className="fl-filed">{r.up5 != null ? `${r.up5}%` : "—"}</td>
                  <td style={{ fontWeight: 700 }}><Median value={r.median20} n={r.n20 ?? 0} min={record.min_events} /></td>
                  <td className="fl-filed">{r.up20 != null ? `${r.up20}%` : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

export function Filings({ file: published }: { file: FilingsFile }) {
  const whole = useGated<FilingsFile>(published.gated ? "market/filings.json" : null);
  const file = whole.state === "ready" && whole.data ? whole.data : published;
  const locked = Boolean(published.gated) && whole.state !== "ready";
  const checking = whole.state === "loading";
  // A file from before a list existed does not carry it.
  const shown = ORDER.filter((key) => file.lists[key]);
  const [picked, setList] = useState<ListKey | null>(null);
  // Open on what lines up when something does, else on the red flags.
  const list: ListKey = picked && shown.includes(picked) ? picked
    : (file.lists.lined_up?.total ?? 0) > 0 ? "lined_up" : "flags";
  const [query, setQuery] = useFlowTicker();
  const current = file.lists[list] ?? { total: 0, rows: [] };

  const options = useMemo(() => {
    const seen = new Map<string, string>();
    for (const key of ORDER) {
      for (const row of file.lists[key]?.rows ?? []) {
        if (row.symbol && row.followed !== false) seen.set(row.symbol, row.name);
      }
    }
    return [...seen.entries()].map(([symbol, name]) => ({ symbol, name }));
  }, [file]);
  const latest = useMemo(() => {
    const rows = ORDER.filter((key) => !["lined_up", "setups", "lockups", "ipos"].includes(key))
      .flatMap((key) => file.lists[key]?.rows ?? [])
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
        {c.lined_up != null && <div><b>{c.lined_up}</b><span>companies lined up<br /><i>two kinds of thing in 30 days</i></span></div>}
        <div><b>{c.flags}</b><span>red flags<br /><i>in the last {file.days} days</i></span></div>
        <div><b>{c.executives}</b><span>executive changes</span></div>
        {c.offerings != null && <div><b>{c.offerings}</b><span>offerings</span></div>}
        {c.stakes != null && <div><b>{c.stakes}</b><span>large holders reporting</span></div>}
      </div>

      <div className="stack" style={{ gap: "var(--gap-md)" }}>
        <TickerSearch value={query} onChange={setQuery} options={options}
                      placeholder="A ticker, such as AAPL"
                      hint="One company: everything on these lists about it, and what lines up." />
        {!typed && (
          <TickerPicks title="Latest" onPick={setQuery}
                       rows={latest.map((r) => ({ symbol: r.symbol, note: <span>{KIND[r.kind] ?? r.kind}</span> }))} />
        )}
        {asked && asked === typed && <OneStock symbol={asked} days={file.days} />}
        {typed && !shaped && <div className="card muted footnote">Type the ticker itself here, such as AAPL.</div>}
      </div>

      <section className="ruled stack" style={{ gap: "var(--gap-md)", paddingTop: "var(--pad-md)" }}>
        <div className="ruled-head"><h2>{file.labels[list] ?? list}</h2></div>
        <span className="view-switch fl-lists" role="group" aria-label="Which list">
          {shown.map((k) => (
            <a key={k} role="button" tabIndex={0} aria-current={list === k ? "page" : undefined}
               onClick={() => setList(k)}
               onKeyDown={(event) => { if (event.key === "Enter" || event.key === " ") setList(k); }}>
              {file.labels[k] ?? k}
              {(file.lists[k]?.total ?? 0) > 0 && <span className="fl-count">{file.lists[k]?.total}</span>}
            </a>
          ))}
        </span>
        <p className="caption muted" style={{ margin: 0, maxWidth: "96ch" }}>
          {NOTE[list]}{" "}
          {locked && current.total > current.rows.length
            ? current.rows.length === 0
              ? `${current.total.toLocaleString("en-US")} tonight.`
              : `The first ${current.rows.length} of ${current.total.toLocaleString("en-US")}.`
            : `${current.total.toLocaleString("en-US")} in all.`}
        </p>
        <Table rows={current.rows} list={list} onPick={setQuery}
               withheld={locked && current.total > current.rows.length} />
        {locked && current.total > current.rows.length && (checking
          ? <p className="caption dim" style={{ margin: 0 }}>Checking your subscription…</p>
          : current.rows.length === 0
            ? <Locked what="Which stocks on the screens have a tailwind or a warning beside them" />
            : <Locked what="Each list in full, and any company's own filings," shown={current.rows.length} total={current.total} />)}
      </section>

      {published.record && <FilingRecordTable record={published.record} />}
    </div>
  );
}

/** A stock's own page: what has been filed lately, or the offer when that is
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
        <Locked what={`A red flag, senior change, offering, deal or new large holder filed for ${symbol} lately`} />
      )}
      {rows?.length ? (
        <p className="caption dim" style={{ margin: "var(--gap-sm) 0 0", maxWidth: "78ch" }}>
          Everything on file from filings made by or about {symbol}, newest first; it is kept, not dropped
          after a few months. A flag says the filing exists, not what to make of it.
          More on <Link href="/stocks/flows/filings" style={{ textDecoration: "underline" }}>Filings</Link>.
        </p>
      ) : null}
    </section>
  );
}
