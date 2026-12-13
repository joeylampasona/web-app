"use client";

import Link from "next/link";
import { useState } from "react";
import { AuthGate } from "./AuthGate";
import { SignalBadges, StageBadge } from "./Badges";
import { Sparkline } from "./Sparkline";
import { TickerLink } from "./StockDrawer";
import { useWatchlist, MAX_TICKERS } from "@/lib/useWatchlist";
import { useGated } from "@/lib/useGated";
import { longDate, price, rsText } from "@/lib/format";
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

/**
 * The watchlist, read for you.
 *
 * A star used to get a stock a row with its price and its rating, and
 * everything else the site knows about it was a click away, one stock at a
 * time. A subscriber's row now says it: where the stock is on the screens and
 * how far from its pivot, when it next reports, what has been filed about it
 * lately, and a lock-up or a buyback window coming up. The rows with
 * something dated inside a week, or a warning beside them, come first.
 */
export function WatchlistPanel({ rows }: { rows: WatchRow[] }) {
  const { signedIn, ready, symbols, loading, error } = useWatchlist();
  const watch = useGated<WatchFile>(signedIn ? "market/watch.json" : null);

  if (!ready) return null;

  if (!signedIn) {
    return (
      <AuthGate
        reason="Keep a watchlist"
        blurb={`Up to ${MAX_TICKERS} tickers, with the average RS of the list, how many
                of them are leaders, and anything with a dated event inside a week
                pinned to the top.`}
      />
    );
  }

  if (loading) {
    return <p className="muted footnote">Fetching your list.</p>;
  }

  const reading = watch.state === "ready" && watch.data ? watch.data : null;
  const asOf = reading?.as_of;
  const held = rows.filter((row) => symbols.includes(row.symbol));
  const ranked = held.filter((row) => typeof row.rs_rating === "number") as
    (WatchRow & { rs_rating: number })[];
  const average = ranked.length
    ? ranked.reduce((sum, row) => sum + row.rs_rating, 0) / ranked.length
    : null;
  const leaders = ranked.filter((row) => row.rs_rating >= 80).length;

  /** Whether a row has something a reader should look at this week. */
  const pressing = (row: WatchRow): boolean => {
    const r = reading?.stocks[row.symbol];
    if (!r) return row.earnings_within_7d;
    const earn = daysTo(r.earnings, asOf);
    const opens = r.window?.state === "closed" ? daysTo(r.window.until, asOf) : null;
    return (earn !== null && earn >= 0 && earn <= 7)
      || Boolean(r.signals?.some((s) => s.tone === "warning"))
      || (r.lockup !== undefined && r.lockup.days_left >= 0 && r.lockup.days_left <= 10)
      || (opens !== null && opens >= 0 && opens <= 7);
  };
  const soon = held.filter(pressing);
  const rest = held.filter((row) => !pressing(row));
  const flagged = reading
    ? held.filter((row) => reading.stocks[row.symbol]?.signals?.length).length : null;

  return (
    <div className="stack">
      {error && (
        <p className="footnote" style={{ color: "var(--warn)" }}>
          Your list could not be read just now: {error}
        </p>
      )}
      <div className="grid-2">
        <div className="card">
          <div className="footnote muted">Average RS</div>
          <div className="num" style={{ fontSize: "var(--size-h2)" }}>
            {average === null ? "—" : average.toFixed(0)}
          </div>
        </div>
        <div className="card">
          <div className="footnote muted">Leaders</div>
          <div className="num" style={{ fontSize: "var(--size-h2)" }}>{leaders}</div>
        </div>
      </div>
      {watch.state === "locked" && held.length > 0 && (
        <p className="caption dim" style={{ margin: 0 }}>
          With a subscription each row also says where the stock is on the screens and how far from
          its pivot, what has been filed about it lately, and a lock-up or buyback window coming
          up. <Link href="/settings" style={{ textDecoration: "underline" }}>Subscribe in settings</Link>.
        </p>
      )}
      {reading && flagged !== null && held.length > 0 && (
        <p className="caption muted" style={{ margin: 0 }}>
          {flagged === 0 ? "Nothing has been filed about your stocks in the last thirty days."
            : `${flagged} of your ${held.length} have something filed about them in the last thirty days.`}
        </p>
      )}
      {reading?.changes && held.length > 0 && (
        <Lately changes={reading.changes} symbols={held.map((row) => row.symbol)} days={reading.changes_days ?? 5} />
      )}
      {soon.length > 0 && (
        <section>
          <div className="eyebrow">{reading ? "Worth a look this week" : "Dated event inside a week"}</div>
          {soon.map((row) => <Row key={row.symbol} row={row} reading={reading?.stocks[row.symbol]} asOf={asOf} />)}
        </section>
      )}
      <section>
        <div className="eyebrow">Holdings</div>
        {rest.map((row) => <Row key={row.symbol} row={row} reading={reading?.stocks[row.symbol]} asOf={asOf} />)}
        {held.length === 0 && (
          <p className="muted footnote">Nothing saved yet. Tap the star on any card.</p>
        )}
      </section>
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

function Row({ row, reading, asOf }: { row: WatchRow; reading?: WatchReading; asOf?: string }) {
  return (
    <div className="card watch-row">
      <TickerLink symbol={row.symbol} className="between"
                  style={{ width: "100%", gap: "var(--gap-sm)" }}>
        <span className="grow" style={{ minWidth: 0 }}>
          <span className="mono" style={{ color: "var(--link)" }}>{row.symbol}</span>{" "}
          <span style={{ overflow: "hidden", textOverflow: "ellipsis" }}>{row.name}</span>
        </span>
        <span className="row" style={{ gap: "var(--gap-sm)", flexShrink: 0 }}>
          <Sparkline points={row.spark} changePct={row.spark_change_pct} />
          <PriceChange value={row.spark_change_pct} className="footnote" />
          {!reading && row.stage && <StageBadge stage={row.stage} />}
          <span className="num dim">{rsText(row.rs_rating)}</span>
        </span>
      </TickerLink>
      {reading && <Reading row={row} reading={reading} asOf={asOf} />}
    </div>
  );
}
