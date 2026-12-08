"use client";

import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import { useAuth } from "@/lib/auth";
import { useSubscription } from "@/lib/useSubscription";

/**
 * Two to five stocks or funds on one chart, each from the same start.
 *
 * The question it answers is "which of these has been the better hold", and
 * that is a question about change, so every line starts at zero on the first
 * day of the window and the axis is percent. Price would put a $900 stock and
 * a $12 one on a chart where the second is a flat line.
 *
 * The names live in the address (?s=NVDA,AMD,SMH), so a comparison can be
 * sent to someone as a link. Two names are free; a subscription takes it to
 * five.
 */
interface Item {
  symbol: string; kind: "stock" | "fund" | "missing";
  name?: string; group?: string; href?: string;
  rs?: number | null; cap?: number | null; pe?: number | null; ps?: number | null;
  growth?: number | null; margin?: number | null;
  closes?: [string, number][];
}

const FREE = 2;
const PAID = 5;
const RANGES: { key: string; label: string; bars: number }[] = [
  { key: "1m", label: "1M", bars: 21 }, { key: "3m", label: "3M", bars: 63 },
  { key: "6m", label: "6M", bars: 126 }, { key: "all", label: "All", bars: 9999 },
];
const COLOURS = ["var(--series-1)", "var(--series-2)", "var(--series-4)", "var(--series-5)", "var(--series-3)"];
const W = 920, H = 340, PAD = { l: 8, r: 64, t: 14, b: 26 };

function pct(v: number | null | undefined, digits = 1): string {
  if (v == null || !Number.isFinite(v)) return "—";
  return `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(digits)}%`;
}
function tone(v: number | null | undefined): string {
  return v == null || v === 0 ? "muted" : v > 0 ? "gain" : "loss";
}
function money(v: number | null | undefined): string {
  if (v == null) return "—";
  if (v >= 1e12) return `$${(v / 1e12).toFixed(2)}T`;
  if (v >= 1e9) return `$${(v / 1e9).toFixed(1)}B`;
  return `$${(v / 1e6).toFixed(0)}M`;
}
function change(closes: [string, number][], bars: number): number | null {
  if (closes.length <= bars) return null;
  const from = closes[closes.length - 1 - bars][1];
  return from ? (closes[closes.length - 1][1] / from - 1) * 100 : null;
}

export function Compare({ initial }: { initial: string[] }) {
  const { requireSignUp, signedIn } = useAuth();
  const { ready, active } = useSubscription();
  const limit = ready && active ? PAID : FREE;
  const [symbols, setSymbols] = useState<string[]>(initial.slice(0, PAID));
  const [items, setItems] = useState<Item[]>([]);
  const [range, setRange] = useState("6m");
  const [draft, setDraft] = useState("");
  const [note, setNote] = useState<string | null>(null);
  const [hover, setHover] = useState<number | null>(null);
  const svg = useRef<SVGSVGElement>(null);

  // A link can carry five names; a free reader's page draws the first two
  // and says so, rather than refusing the link.
  const drawn = symbols.slice(0, limit);
  const key = drawn.join(",");

  useEffect(() => {
    if (!key) { setItems([]); return; }
    let alive = true;
    fetch(`/api/compare?symbols=${encodeURIComponent(key)}`)
      .then((r) => (r.ok ? r.json() : { items: [] }))
      .then((body) => { if (alive) setItems(Array.isArray(body.items) ? body.items : []); })
      .catch(() => { if (alive) setItems([]); });
    return () => { alive = false; };
  }, [key]);

  useEffect(() => {
    const url = symbols.length ? `?s=${symbols.join(",")}` : window.location.pathname;
    window.history.replaceState(null, "", url);
  }, [symbols]);

  const found = items.filter((i) => i.kind !== "missing" && (i.closes?.length ?? 0) > 1);
  const missing = items.filter((i) => i.kind === "missing").map((i) => i.symbol);

  // One calendar for every line: the dates all of them traded, last `bars`.
  const plot = useMemo(() => {
    if (!found.length) return null;
    const bars = RANGES.find((r) => r.key === range)!.bars;
    const shared = found.map((i) => new Set(i.closes!.map((c) => c[0])))
      .reduce((a, b) => new Set([...a].filter((d) => b.has(d))));
    const dates = [...shared].sort().slice(-(bars + 1));
    if (dates.length < 2) return null;
    const lines = found.map((item) => {
      const by = new Map(item.closes!);
      const base = by.get(dates[0])!;
      return { item, values: dates.map((d) => ((by.get(d)! / base) - 1) * 100) };
    });
    const all = lines.flatMap((l) => l.values);
    const lo = Math.min(...all, 0), hi = Math.max(...all, 0);
    const span = hi - lo || 1;
    const x = (i: number) => PAD.l + (i / (dates.length - 1)) * (W - PAD.l - PAD.r);
    const y = (v: number) => PAD.t + (1 - (v - lo) / span) * (H - PAD.t - PAD.b);
    const step = [1, 2, 5, 10, 20, 25, 50, 100, 200].find((s) => span / s <= 6) ?? 500;
    const ticks: number[] = [];
    for (let t = Math.ceil(lo / step) * step; t <= hi; t += step) ticks.push(t);
    return { dates, lines, x, y, ticks };
  }, [found, range]);

  const add = () => {
    const next = draft.trim().toUpperCase();
    setDraft("");
    if (!/^[A-Z][A-Z0-9.-]{0,11}$/.test(next)) { setNote("That does not look like a ticker."); return; }
    if (symbols.includes(next)) { setNote(`${next} is already on the chart.`); return; }
    if (symbols.length >= limit) {
      setNote(limit === FREE
        ? `Two names are free. A subscription compares up to ${PAID}.`
        : `${PAID} is the most one chart carries.`);
      return;
    }
    setNote(null);
    setSymbols([...symbols, next]);
  };
  const move = (event: React.PointerEvent) => {
    if (!plot || !svg.current) return;
    const box = svg.current.getBoundingClientRect();
    const at = ((event.clientX - box.left) / box.width) * W;
    const i = Math.round(((at - PAD.l) / (W - PAD.l - PAD.r)) * (plot.dates.length - 1));
    setHover(Math.max(0, Math.min(plot.dates.length - 1, i)));
  };
  const day = (iso: string) => new Date(`${iso}T12:00:00Z`)
    .toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });
  const at = plot ? (hover ?? plot.dates.length - 1) : 0;

  return (
    <div className="stack" style={{ gap: "var(--gap-lg)" }}>
      <div className="cmp-bar">
        {drawn.map((symbol, i) => (
          <span key={symbol} className="cmp-chip">
            <i style={{ background: COLOURS[i] }} />
            <span className="mono" style={{ fontWeight: 700 }}>{symbol}</span>
            <button type="button" aria-label={`Remove ${symbol}`}
                    onClick={() => { setSymbols(symbols.filter((s) => s !== symbol)); setNote(null); }}>×</button>
          </span>
        ))}
        <form onSubmit={(event) => { event.preventDefault(); add(); }} className="cmp-add">
          <input value={draft} onChange={(event) => setDraft(event.target.value)} placeholder="Add a ticker"
                 aria-label="Add a stock or fund by its ticker" autoCapitalize="characters" spellCheck={false} />
          <button type="submit" className="control footnote" style={{ minHeight: 36 }}>Add</button>
        </form>
        <span className="view-switch" role="group" aria-label="Window" style={{ marginLeft: "auto" }}>
          {RANGES.map((r) => (
            <a key={r.key} role="button" tabIndex={0} aria-current={range === r.key ? "page" : undefined}
               onClick={() => setRange(r.key)}
               onKeyDown={(event) => { if (event.key === "Enter" || event.key === " ") setRange(r.key); }}>
              {r.label}
            </a>
          ))}
        </span>
      </div>
      {note && <p className="caption" style={{ margin: 0, color: "var(--warn)" }}>{note}</p>}
      {missing.length > 0 && (
        <p className="caption muted" style={{ margin: 0 }}>
          Not found: {missing.join(", ")}. The site covers liquid US stocks and the funds on Indexes &amp; ETFs.
        </p>
      )}
      {symbols.length > limit && (
        <p className="caption muted" style={{ margin: 0 }}>
          This link names {symbols.length}; the first {limit} are drawn.{" "}
          {!active && (
            <button type="button" className="more-link" style={{ background: "none", border: 0, cursor: "pointer", padding: 0 }}
                    onClick={() => (signedIn ? (window.location.href = "/settings") : requireSignUp("Subscribe to The Tape"))}>
              Compare up to {PAID} with a subscription →
            </button>
          )}
        </p>
      )}

      {!plot ? (
        <div className="card muted footnote">
          {symbols.length < 1
            ? "Add two tickers to start: a stock against its rival, or against the fund that holds it."
            : found.length < 1 ? "Loading…" : "These names share too little history to draw."}
        </div>
      ) : (
        <section className="ruled stack" style={{ gap: "var(--gap-sm)", paddingTop: "var(--pad-md)" }}>
          <div className="ruled-head">
            <h2>{found.map((i) => i.symbol).join(" against ")}</h2>
            <span className="kicker">Percent change since {day(plot.dates[0])}</span>
          </div>
          <svg ref={svg} viewBox={`0 0 ${W} ${H}`} className="cmp-chart" role="img"
               aria-label={`Percent change of ${found.map((i) => i.symbol).join(", ")} since ${day(plot.dates[0])}`}
               onPointerMove={move} onPointerLeave={() => setHover(null)}>
            {plot.ticks.map((t) => (
              <g key={t}>
                <line x1={PAD.l} x2={W - PAD.r} y1={plot.y(t)} y2={plot.y(t)}
                      stroke={t === 0 ? "var(--text-muted)" : "var(--chart-grid)"} strokeDasharray={t === 0 ? "5 5" : undefined} />
                <text x={W - PAD.r + 8} y={plot.y(t) + 4} fontSize="12" fill="var(--text-muted)"
                      fontFamily="var(--font-mono)">{t > 0 ? "+" : ""}{t}%</text>
              </g>
            ))}
            {plot.lines.map((line, i) => (
              <polyline key={line.item.symbol} fill="none" stroke={COLOURS[i]} strokeWidth="2.4" strokeLinejoin="round"
                        points={line.values.map((v, k) => `${plot.x(k).toFixed(1)},${plot.y(v).toFixed(1)}`).join(" ")} />
            ))}
            <line x1={plot.x(at)} x2={plot.x(at)} y1={PAD.t} y2={H - PAD.b} stroke="var(--border-strong)" />
            {plot.lines.map((line, i) => (
              <circle key={line.item.symbol} cx={plot.x(at)} cy={plot.y(line.values[at])} r="4.5"
                      fill={COLOURS[i]} stroke="var(--surface-0)" strokeWidth="2" />
            ))}
            <text x={PAD.l} y={H - 6} fontSize="12" fill="var(--text-muted)" fontFamily="var(--font-mono)">{day(plot.dates[0])}</text>
            <text x={W - PAD.r} y={H - 6} fontSize="12" fill="var(--text-muted)" fontFamily="var(--font-mono)"
                  textAnchor="end">{day(plot.dates[plot.dates.length - 1])}</text>
          </svg>
          <div className="cmp-read">
            <span className="kicker">{day(plot.dates[at])}</span>
            {plot.lines.map((line, i) => (
              <span key={line.item.symbol}>
                <i style={{ background: COLOURS[i] }} />
                <span className="mono" style={{ fontWeight: 700 }}>{line.item.symbol}</span>{" "}
                <span className={`mono ${tone(line.values[at])}`}>{pct(line.values[at])}</span>
              </span>
            ))}
          </div>
        </section>
      )}

      {found.length > 0 && (
        <div className="scroll-x">
          <table className="data">
            <thead>
              <tr>
                <th className="text">Name</th><th>Close</th><th>Day</th><th>Month</th><th>3 months</th>
                <th>6 months</th><th>RS</th><th>Value</th><th>P/E</th><th>Sales growth</th>
              </tr>
            </thead>
            <tbody>
              {found.map((item, i) => {
                const c = item.closes!;
                return (
                  <tr key={item.symbol}>
                    <td className="text">
                      <i className="cmp-dot" style={{ background: COLOURS[i] }} />
                      <Link href={item.href ?? "#"} className="mono" style={{ fontWeight: 700 }}>{item.symbol}</Link>
                      <div className="caption muted">{item.name}{item.group ? ` · ${item.group}` : ""}</div>
                    </td>
                    <td>{c[c.length - 1][1].toFixed(2)}</td>
                    {[1, 21, 63, 126].map((bars) => {
                      const v = change(c, bars);
                      return <td key={bars} className={tone(v)}>{pct(v)}</td>;
                    })}
                    <td>{item.rs ?? "—"}{item.kind === "fund" && item.rs != null ? <span className="caption dim"> funds</span> : null}</td>
                    <td>{money(item.cap)}</td>
                    <td>{item.pe != null ? `${item.pe.toFixed(1)}×` : "—"}</td>
                    <td className={tone(item.growth)}>{pct(item.growth)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      <p className="caption muted" style={{ margin: 0 }}>
        Each line starts at zero on the first day of the window and shows the percent change since. A fund&apos;s RS
        ranks it among the funds, a stock&apos;s among stocks, so the two are not the same scale.
      </p>
    </div>
  );
}
