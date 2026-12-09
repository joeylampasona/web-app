"use client";

import { useEffect, useMemo, useState } from "react";
import { price } from "@/lib/format";

/**
 * How many shares a chosen risk buys, between an entry and a stop.
 *
 * Arithmetic on the reader's own numbers. The page offers prices it already
 * shows -- the pivot, the nearest support, the low of the base, one ordinary
 * day's range under the entry -- as things to fill the boxes with, because
 * typing a number that is printed two inches away is a chore. It does not
 * choose among them, and it has no opinion on where a stop belongs: a
 * reader who wants one of those prices picks it.
 *
 * The risk and the account are kept in this browser, so the next stock
 * opens with them filled. Nothing here is sent anywhere.
 */
type Pick = { label: string; value: number };

const KEY = "tape.position-size";

function parse(text: string): number | null {
  const value = Number(text.replace(/[$,%\s]/g, ""));
  return Number.isFinite(value) && value > 0 ? value : null;
}

export function PositionSize({ symbol, close, entries, stops, atr }: {
  symbol: string;
  close: number;
  /** Prices the page already shows that a reader might enter at. */
  entries: Pick[];
  /** And ones they might put a stop at. */
  stops: Pick[];
  /** An ordinary day's range in dollars, when the page has it. */
  atr?: number | null;
}) {
  const [account, setAccount] = useState("");
  const [riskPct, setRiskPct] = useState("1");
  const [entry, setEntry] = useState(() => (entries[0]?.value ?? close).toFixed(2));
  const [stop, setStop] = useState("");

  useEffect(() => {
    try {
      const held = JSON.parse(window.localStorage.getItem(KEY) ?? "null");
      if (held?.account) setAccount(String(held.account));
      if (held?.riskPct) setRiskPct(String(held.riskPct));
    } catch { /* a browser that will not keep it still does the sum */ }
  }, []);
  useEffect(() => {
    try {
      window.localStorage.setItem(KEY, JSON.stringify({ account, riskPct }));
    } catch { /* as above */ }
  }, [account, riskPct]);

  const sum = useMemo(() => {
    const a = parse(account), r = parse(riskPct), e = parse(entry), s = parse(stop);
    if (!a || !r || !e || !s) return null;
    if (s >= e) return { error: "The stop has to be under the entry: this sizes a purchase." } as const;
    const risk = a * r / 100;
    const each = e - s;
    const shares = Math.floor(risk / each);
    const cost = shares * e;
    return {
      risk, each, shares, cost,
      stopPct: each / e * 100,
      ofAccount: cost / a * 100,
      // What the stop costs if it is hit at its price, which a gap can beat.
      loss: shares * each,
      inside: atr ? each < atr : false,
      over: cost > a,
    } as const;
  }, [account, riskPct, entry, stop, atr]);

  const box = { width: "100%", padding: "8px 10px", font: "inherit", fontFamily: "var(--font-mono)",
                background: "var(--surface-3, transparent)", color: "var(--text-primary)",
                border: "1px solid var(--border)", borderRadius: 0 } as const;
  const chip = { background: "none", border: "1px solid var(--border)", padding: "2px 8px",
                 font: "inherit", fontSize: "var(--size-caption)", color: "var(--text-secondary)",
                 cursor: "pointer" } as const;

  return (
    <div className="card stack" style={{ gap: "var(--gap-md)", padding: "var(--pad-md)" }}>
      <div className="grid-2">
        <label className="stack" style={{ gap: 4 }}>
          <span className="caption muted">Account size, $</span>
          <input inputMode="decimal" value={account} placeholder="25,000" aria-label="Account size in dollars"
                 onChange={(event) => setAccount(event.target.value)} style={box} />
        </label>
        <label className="stack" style={{ gap: 4 }}>
          <span className="caption muted">Risk on this trade, % of it</span>
          <input inputMode="decimal" value={riskPct} aria-label="Risk as a percent of the account"
                 onChange={(event) => setRiskPct(event.target.value)} style={box} />
        </label>
        <div className="stack" style={{ gap: 4 }}>
          <label className="stack" style={{ gap: 4 }}>
            <span className="caption muted">Entry, $</span>
            <input inputMode="decimal" value={entry} aria-label="Entry price"
                   onChange={(event) => setEntry(event.target.value)} style={box} />
          </label>
          <div className="row wrap" style={{ gap: 6 }}>
            {entries.map((pick) => (
              <button key={pick.label} type="button" style={chip}
                      onClick={() => setEntry(pick.value.toFixed(2))}>
                {pick.label} <span className="num">{price(pick.value)}</span>
              </button>
            ))}
          </div>
        </div>
        <div className="stack" style={{ gap: 4 }}>
          <label className="stack" style={{ gap: 4 }}>
            <span className="caption muted">Stop, $</span>
            <input inputMode="decimal" value={stop} placeholder="Yours to choose" aria-label="Stop price"
                   onChange={(event) => setStop(event.target.value)} style={box} />
          </label>
          <div className="row wrap" style={{ gap: 6 }}>
            {stops.map((pick) => (
              <button key={pick.label} type="button" style={chip}
                      onClick={() => setStop(pick.value.toFixed(2))}>
                {pick.label} <span className="num">{price(pick.value)}</span>
              </button>
            ))}
          </div>
        </div>
      </div>

      {sum && "error" in sum && <p className="footnote" style={{ margin: 0 }}>{sum.error}</p>}
      {sum && !("error" in sum) && (
        <div>
          <div className="metric-row">
            <span className="label">Shares</span>
            <span className="value" style={{ fontSize: "var(--size-h3)" }}>
              {sum.shares.toLocaleString("en-US")}
            </span>
          </div>
          <div className="metric-row">
            <span className="label">Cost at the entry<span className="dim"> · of the account</span></span>
            <span className="value">{price(sum.cost, 0)} <span className="dim" style={{ fontWeight: 400 }}>{sum.ofAccount.toFixed(0)}%</span></span>
          </div>
          <div className="metric-row">
            <span className="label">Entry to stop<span className="dim"> · a share</span></span>
            <span className="value">{price(sum.each)} <span className="dim" style={{ fontWeight: 400 }}>{sum.stopPct.toFixed(1)}%</span></span>
          </div>
          <div className="metric-row">
            <span className="label">Lost if the stop is hit at its price</span>
            <span className="value">{price(sum.loss, 0)}</span>
          </div>
          {sum.shares === 0 && (
            <p className="footnote" style={{ margin: "8px 0 0 0" }}>
              The distance to the stop is more than the risk allows for a single share.
            </p>
          )}
          {sum.over && (
            <p className="footnote" style={{ margin: "8px 0 0 0" }}>
              That many shares costs more than the account. The stop is close
              enough that the risk allows it; the cash does not.
            </p>
          )}
          {sum.inside && atr && (
            <p className="footnote" style={{ margin: "8px 0 0 0" }}>
              The stop is {price(sum.each)} from the entry and {symbol} moves
              about {price(atr)} on an ordinary day, so a normal session
              reaches it.
            </p>
          )}
        </div>
      )}
      <p className="caption dim" style={{ margin: 0 }}>
        Shares = the dollars risked ÷ the distance from entry to stop, rounded
        down. A sum on your own numbers, kept in this browser. The prices
        offered under each box are ones this page already shows; none is a
        suggested entry or stop, and a stock that gaps through a stop loses
        more than the figure above.
      </p>
    </div>
  );
}
