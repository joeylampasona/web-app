"use client";

import { useCallback, useEffect, useId, useState } from "react";

/**
 * One ticker box for the three views of Flows.
 *
 * Insiders, Congress and Hedge funds each answer "who did what" across the
 * whole market, and a reader who came with one stock in mind had to read
 * every row to find it. This asks for the stock first. The ticker is kept as
 * the reader moves between the three views, and written into the address so a
 * filtered view can be sent to somebody.
 */
const KEY = "tape-flows-ticker";
const SHAPE = /^[A-Z][A-Z0-9.-]{0,11}$/;

export interface TickerOption { symbol: string; name?: string }

export function useFlowTicker(): [string, (next: string) => void] {
  const [query, setQuery] = useState("");

  // Read after the first paint: the page is built ahead of time and knows
  // nothing of this reader's address or last search.
  useEffect(() => {
    let found = "";
    try {
      found = new URLSearchParams(window.location.search).get("t")
        ?? window.sessionStorage.getItem(KEY) ?? "";
    } catch { /* a private window may refuse storage; the box starts empty */ }
    found = found.trim().toUpperCase();
    if (SHAPE.test(found)) setQuery(found);
  }, []);

  const set = useCallback((next: string) => {
    const clean = next.trimStart().toUpperCase().slice(0, 24);
    setQuery(clean);
    const keep = SHAPE.test(clean.trim()) ? clean.trim() : "";
    try {
      if (keep) window.sessionStorage.setItem(KEY, keep);
      else window.sessionStorage.removeItem(KEY);
    } catch { /* as above */ }
    try {
      const url = new URL(window.location.href);
      if (keep) url.searchParams.set("t", keep); else url.searchParams.delete("t");
      window.history.replaceState(window.history.state, "", url);
    } catch { /* the filter still works without the address */ }
  }, []);

  return [query, set];
}

/** The option the box names exactly, and the ones it could be the start of. */
export function resolve<T extends TickerOption>(query: string, options: T[]): { exact: T | null; near: T[] } {
  const q = query.trim().toUpperCase();
  if (!q) return { exact: null, near: [] };
  const exact = options.find((o) => o.symbol === q) ?? null;
  if (exact) return { exact, near: [] };
  const starts = options.filter((o) => o.symbol.startsWith(q));
  const named = q.length < 3 ? [] : options.filter((o) =>
    !o.symbol.startsWith(q) && (o.name ?? "").toUpperCase().includes(q));
  return { exact: null, near: [...starts, ...named].slice(0, 12) };
}

export function TickerSearch({ value, onChange, options, hint, placeholder = "A ticker or a company" }: {
  value: string;
  onChange: (next: string) => void;
  /** What the box can complete to. */
  options: TickerOption[];
  /** One line under the box: what a search here will show. */
  hint?: string;
  placeholder?: string;
}) {
  const id = useId();
  return (
    <div className="tk-search">
      <label htmlFor={id} className="label-caps">Find a ticker</label>
      <div className="tk-search-box">
        <input id={id} type="search" value={value} list={`${id}-list`}
               onChange={(event) => onChange(event.target.value)}
               placeholder={placeholder} autoCapitalize="characters"
               autoCorrect="off" autoComplete="off" spellCheck={false} enterKeyHint="search" />
        {value && (
          <button type="button" className="control footnote" onClick={() => onChange("")}>
            Show everything
          </button>
        )}
      </div>
      <datalist id={`${id}-list`}>
        {options.slice(0, 400).map((o) => <option key={o.symbol} value={o.symbol}>{o.name}</option>)}
      </datalist>
      {hint && <p className="caption dim" style={{ margin: 0 }}>{hint}</p>}
    </div>
  );
}

/** A row of tickers to tap instead of typing. */
export function TickerPicks({ title, rows, onPick }: {
  title: string;
  rows: { symbol: string; note?: React.ReactNode }[];
  onPick: (symbol: string) => void;
}) {
  if (!rows.length) return null;
  return (
    <div className="tk-picks">
      <span className="label-caps caption muted">{title}</span>
      {rows.map((row) => (
        <button key={row.symbol} type="button" className="badge tk-pick" onClick={() => onPick(row.symbol)}>
          <span className="mono" style={{ fontWeight: 700 }}>{row.symbol}</span>
          {row.note}
        </button>
      ))}
    </div>
  );
}

/** Two amounts as one bar: how much of the whole each side is. */
export function SplitBar({ left, right, leftLabel, rightLabel }: {
  left: number; right: number; leftLabel: React.ReactNode; rightLabel: React.ReactNode;
}) {
  const total = left + right;
  const share = total > 0 ? (left / total) * 100 : 0;
  return (
    <div className="tk-split">
      <div className="tk-split-bar" aria-hidden>
        {left > 0 && <span className="tk-split-buy" style={{ width: `${Math.max(share, 2)}%` }} />}
        {right > 0 && <span className="tk-split-sell" style={{ width: `${Math.max(100 - share, 2)}%` }} />}
      </div>
      <div className="between footnote" style={{ gap: "var(--gap-md)", flexWrap: "wrap" }}>
        <span>{leftLabel}</span>
        <span style={{ textAlign: "right" }}>{rightLabel}</span>
      </div>
    </div>
  );
}
