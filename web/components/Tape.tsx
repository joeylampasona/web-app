"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { useQuote, useQuotesMeta } from "@/lib/useQuotes";
import { useWatchlist } from "@/lib/useWatchlist";
import type { TapeData, TapeItem } from "@/lib/tape";

/**
 * The tape strip. One line, never wraps, and runs.
 *
 * It moves on its own, right to left, and comes round again without a seam,
 * so a reader who never touches it still sees all of it. A finger or a
 * pointer on it stops it: from there it is an ordinary strip to drag through
 * and tap, and it sets off again a moment after it is let go. A reader who
 * has asked their device for less motion gets the strip standing still.
 *
 * A quoted symbol shows the delayed price when there is one, and the strip
 * says which it is at the end: a price with no time on it invites the reader
 * to assume it is current.
 */
/** Pixels a second. Slow enough to read a figure as it passes. */
const SPEED = 36;
/** How long after the last touch or drag the strip waits before it runs. */
const REST_MS = 2500;

/**
 * Runs a strip that holds its content more than once. The scroll position is
 * what moves, so a hand on the strip is plain scrolling and nothing has to be
 * handed back and forth between an animation and the reader.
 *
 * Returns how many copies the strip needs: enough that the ones after the
 * first fill the screen while the first comes round, which is two on a phone
 * and more on a monitor wider than the strip's content.
 */
function useRunningTape(deps: unknown[]): [React.RefObject<HTMLDivElement | null>, number] {
  const ref = useRef<HTMLDivElement>(null);
  const [copies, setCopies] = useState(2);
  useEffect(() => {
    const strip = ref.current;
    const first = strip?.querySelector<HTMLElement>(".tape-run");
    if (!strip || !first) return;
    const still = window.matchMedia("(prefers-reduced-motion: reduce)");

    let frame = 0;
    let last = 0;
    let at = strip.scrollLeft;
    let held = false;          // a pointer is over it, or it has the focus
    let restUntil = 0;         // a touch has just let go
    let loop = 0;              // one copy's width; 0 when there is nothing to run

    const measure = () => {
      const width = first.offsetWidth;
      loop = width > 0 && !still.matches ? width : 0;
      if (loop) strip.setAttribute("data-running", ""); else strip.removeAttribute("data-running");
      if (loop) setCopies(Math.min(Math.max(2, Math.ceil(strip.clientWidth / width) + 1), 8));
    };
    /** Back into the first copy, at the point showing the same figures. */
    const settle = () => {
      const lead = first.offsetLeft;
      at = strip.scrollLeft;
      while (loop && at >= loop + lead) at -= loop;
      strip.scrollLeft = at;
    };
    const step = (now: number) => {
      const dt = Math.min(now - (last || now), 100);
      last = now;
      if (loop && !held && now >= restUntil) {
        at += (SPEED * dt) / 1000;
        if (at >= loop + first.offsetLeft) at -= loop;
        strip.scrollLeft = at;
      }
      frame = window.requestAnimationFrame(step);
    };

    const hold = () => { held = true; };
    const release = () => { held = false; settle(); };
    // A mouse only. A phone sends a pointer too, on a tap, and never sends
    // the leave that would set the strip going again.
    const over = (event: PointerEvent) => { if (event.pointerType === "mouse") hold(); };
    const out = (event: PointerEvent) => { if (event.pointerType === "mouse") release(); };
    const touched = () => { restUntil = Number.POSITIVE_INFINITY; };
    const letGo = () => { restUntil = performance.now() + REST_MS; };
    // A flick keeps moving after the finger lifts: wait for it to finish.
    const scrolled = () => {
      if (held || performance.now() < restUntil) {
        at = strip.scrollLeft;
        if (Number.isFinite(restUntil)) restUntil = performance.now() + REST_MS;
      }
    };

    measure();
    const watch = typeof ResizeObserver === "undefined" ? null : new ResizeObserver(measure);
    watch?.observe(strip); watch?.observe(first);
    still.addEventListener?.("change", measure);
    strip.addEventListener("pointerenter", over);
    strip.addEventListener("pointerleave", out);
    strip.addEventListener("focusin", hold);
    strip.addEventListener("focusout", release);
    strip.addEventListener("touchstart", touched, { passive: true });
    strip.addEventListener("touchend", letGo, { passive: true });
    strip.addEventListener("touchcancel", letGo, { passive: true });
    strip.addEventListener("scroll", scrolled, { passive: true });
    frame = window.requestAnimationFrame(step);
    return () => {
      window.cancelAnimationFrame(frame);
      watch?.disconnect();
      still.removeEventListener?.("change", measure);
      strip.removeEventListener("pointerenter", over);
      strip.removeEventListener("pointerleave", out);
      strip.removeEventListener("focusin", hold);
      strip.removeEventListener("focusout", release);
      strip.removeEventListener("touchstart", touched);
      strip.removeEventListener("touchend", letGo);
      strip.removeEventListener("touchcancel", letGo);
      strip.removeEventListener("scroll", scrolled);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  return [ref, copies];
}

function Quoted({ item }: { item: TapeItem }) {
  const quote = useQuote(item.symbol);
  const live = Boolean(quote && quote.last > 0);
  const value = live ? quote!.last.toFixed(2) : item.value;
  const change = live ? quote!.change_pct : item.changePct;
  return (
    <>
      <span className="k">{item.label}</span>{" "}
      <span className="v">{value}</span>
      {change != null && (
        <span className={change >= 0 ? "up" : "down"}>
          {" "}{change >= 0 ? "▲" : "▼"} {Math.abs(change).toFixed(2)}%
        </span>
      )}
    </>
  );
}

function Fact({ item }: { item: TapeItem }) {
  return (
    <>
      <span className="k">{item.label}</span>{" "}
      <span className="v">{item.value}</span>
      {item.detail && <span className={item.tone ?? ""}>{" "}{item.detail}</span>}
    </>
  );
}

interface WatchRow { symbol: string; close: number | null; change_pct: number | null; rs_rating: number | null }
/** How many of a reader's names the strip carries before the market's own. */
const WATCH_MAX = 14;

/** A signed-in reader's own names: last close and move, the delayed quote
 *  laid over it when the sweep covers the name. */
function Watched({ row, tab }: { row: WatchRow; tab?: number }) {
  const quote = useQuote(row.symbol);
  const live = Boolean(quote && quote.last > 0);
  const value = live ? quote!.last : row.close;
  const change = live ? quote!.change_pct : row.change_pct;
  return (
    <Link href={`/stocks/${row.symbol}`} tabIndex={tab}>
      <span className="v">{row.symbol}</span>
      {value != null ? <> {value.toFixed(2)}</> : row.rs_rating != null ? <span className="k"> RS {row.rs_rating}</span> : null}
      {change != null && (
        <span className={change >= 0 ? "up" : "down"}>
          {" "}{change >= 0 ? "▲" : "▼"} {Math.abs(change).toFixed(2)}%
        </span>
      )}
    </Link>
  );
}

function useWatchRows(): WatchRow[] {
  const { signedIn, ready, symbols } = useWatchlist();
  const [rows, setRows] = useState<WatchRow[]>([]);
  const key = signedIn && ready ? symbols.slice(0, WATCH_MAX).join(",") : "";
  useEffect(() => {
    if (!key) { setRows([]); return; }
    let alive = true;
    fetch(`/api/tape?symbols=${encodeURIComponent(key)}`)
      .then((r) => (r.ok ? r.json() : { rows: [] }))
      .then((body) => { if (alive) setRows(Array.isArray(body?.rows) ? body.rows : []); })
      .catch(() => { if (alive) setRows([]); });
    return () => { alive = false; };
  }, [key]);
  return rows;
}

export function Tape({ data }: { data: TapeData }) {
  const watched = useWatchRows();
  const { liveAt, liveSymbols, ready } = useQuotesMeta();
  const [strip, copies] = useRunningTape([watched.length, data.items.length]);
  if (!data.items.length) return null;
  const quoted = data.items.filter((i) => i.symbol).map((i) => i.symbol!);
  const covered = quoted.length > 0 && quoted.every((s) => liveSymbols.includes(s));
  const stamp = ready && liveAt && covered
    ? `Prices delayed, read ${new Date(liveAt).toLocaleTimeString("en-US",
        { hour: "numeric", minute: "2-digit" })}`
    : "Prices at the last close";
  // More than once: the later copies are what is on screen while the first
  // comes round. They are the same links, so they are kept out of the tab
  // order and away from a screen reader, which would otherwise read the strip
  // over and over.
  const run = (index: number) => {
    const copy = index > 0;
    const tab = copy ? -1 : undefined;
    return (
      <div className="tape-run" aria-hidden={copy || undefined} key={index}>
        {data.items.filter((item) => item.symbol).map((item) => (
          <Link key={item.key} href={item.href ?? "/"} tabIndex={tab}><Quoted item={item} /></Link>
        ))}
        {/* A signed-in reader's own names come before the market's counts:
            they are what that reader opened the page to check. */}
        {watched.length > 0 && (
          <>
            <Link href="/watchlist" className="tape-tag" tabIndex={tab}>Your list</Link>
            {watched.map((row) => <Watched key={row.symbol} row={row} tab={tab} />)}
            <span className="tape-tag" aria-hidden>Market</span>
          </>
        )}
        {data.items.filter((item) => !item.symbol).map((item) => (
          item.href
            ? <Link key={item.key} href={item.href} tabIndex={tab}><Fact item={item} /></Link>
            : <span key={item.key}><Fact item={item} /></span>
        ))}
        <span className="k">{stamp}</span>
      </div>
    );
  };
  return (
    <div className="tape" role="region" aria-label="The day in numbers" ref={strip}>
      {Array.from({ length: copies }, (_, index) => run(index))}
    </div>
  );
}
