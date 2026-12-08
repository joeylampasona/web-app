"use client";

import Link from "next/link";
import { createContext, useContext, useMemo, useState } from "react";
import { Sparkline } from "@/components/Sparkline";
import { TickerLink } from "@/components/StockDrawer";
import {
  FULL, PERIOD_LABEL, STANDING, heat, pct, type NameRead, type Period, type Returns,
} from "@/lib/sectorShared";

/**
 * A sector, live: one switch for the window, and everything below it -- the
 * heat map, the leaders and laggards, the table -- answers for that window.
 *
 * The map is the page's front door. Each layer is a block, each name a tile
 * shaded by its return over the chosen window, so the question a reader opens
 * a theme with ("what is working in it?") is answered before any reading.
 * Colour is never the only channel: every tile prints its figure.
 */

export interface BoardLayer {
  slug: string;
  name: string;
  style: string;
  href: string;
  median: Returns;
  rows: NameRead[];
  /** A short note pinned to the block, such as a dated event inside the window. */
  flag?: string | null;
  /** How many names the layer has when the reader is not shown them: the
   *  series pages are a preview, and the names are the subscriber's. */
  held?: number;
}

const PERIODS: Period[] = ["d1", "w1", "m1", "m3"];

/** What the board is showing. Stocks open the stock drawer; funds link to
 *  their own pages and have no tiers or dated events to filter by. */
interface BoardOptions { linkBase?: string; funds: boolean }
const BoardContext = createContext<BoardOptions>({ funds: false });

function SymLink({ symbol, className, title, style, children }: {
  symbol: string; className?: string; title?: string; style?: React.CSSProperties;
  children: React.ReactNode;
}) {
  const { linkBase } = useContext(BoardContext);
  if (linkBase) {
    return <Link href={`${linkBase}${symbol}`} className={className} title={title} style={style}>{children}</Link>;
  }
  return <TickerLink symbol={symbol} className={className} title={title} style={style}>{children}</TickerLink>;
}

function tracked(r: NameRead) {
  return r.standing !== "untracked";
}

export function PeriodSwitch({ period, onChange }: { period: Period; onChange: (p: Period) => void }) {
  return (
    <div className="sx-switch" role="group" aria-label="Return window">
      {PERIODS.map((p) => (
        <button key={p} type="button" aria-pressed={period === p} onClick={() => onChange(p)}>
          {PERIOD_LABEL[p]}
        </button>
      ))}
    </div>
  );
}

function Tile({ r, period }: { r: NameRead; period: Period }) {
  const v = r.ret[period];
  const cls = `sx-tile${r.tier === "speculative" ? " sx-tile--spec" : ""}${tracked(r) ? "" : " sx-tile--off"}`;
  const body = (
    <>
      <span className="sx-tile-sym">{r.symbol}{r.binary ? <span className="sx-star" aria-label="clinical stage">★</span> : null}</span>
      <span className="sx-tile-val">{tracked(r) ? pct(v) : "n/a"}</span>
    </>
  );
  const title = tracked(r)
    ? `${r.name ?? r.symbol}: ${r.role}. ${PERIOD_LABEL[period]} ${pct(v)}. ${STANDING[r.standing].label}${r.vs50 != null ? ` (${pct(r.vs50, 0)} vs 50-day)` : ""}.`
    : `${r.symbol}: ${r.role}. ${STANDING.untracked.blurb}.`;
  if (!tracked(r) || !/^[A-Z.]{1,6}$/.test(r.symbol)) {
    return <span className={cls} title={title}>{body}</span>;
  }
  return (
    <SymLink symbol={r.symbol} className={cls} title={title} style={{ background: heat(v, period) }}>
      {body}
    </SymLink>
  );
}

function HeatMap({ layers, period }: { layers: BoardLayer[]; period: Period }) {
  return (
    <div className="sx-map">
      {layers.map((l, i) => (
        <div key={l.slug} className="sx-block" id={l.slug}>
          <Link href={l.href} className="sx-block-head">
            <span className="sx-block-num mono">{String(i + 1).padStart(2, "0")}</span>
            <span className="sx-block-name">{l.name}{l.flag && <span className="sx-flag" title={l.flag}>{l.flag}</span>}</span>
            <span className={`sx-block-val mono ${(l.median[period] ?? 0) > 0 ? "gain" : (l.median[period] ?? 0) < 0 ? "loss" : "muted"}`}>
              {pct(l.median[period])}
            </span>
          </Link>
          {l.held ? (
            <Link href={l.href} className="sx-held">
              <span className="mono">{l.held}</span> names <span className="tab-lock">paid</span>
            </Link>
          ) : (
            <div className="sx-tiles">
              {l.rows.map((r) => <Tile key={`${r.tier}-${r.symbol}`} r={r} period={period} />)}
            </div>
          )}
        </div>
      ))}
    </div>
  );
}

function Movers({ rows, period }: { rows: NameRead[]; period: Period }) {
  const ranked = rows.filter((r) => r.ret[period] != null)
    .sort((a, b) => (b.ret[period] as number) - (a.ret[period] as number));
  if (ranked.length < 4) return null;
  const n = Math.min(3, Math.floor(ranked.length / 2));
  const col = (label: string, list: NameRead[]) => (
    <div className="sx-movers-col">
      <div className="label-caps caption muted">{label}</div>
      {list.map((r) => (
        <SymLink key={r.symbol} symbol={r.symbol} className="sx-mover" title={r.role}>
          <span className="mono sx-mover-sym">{r.symbol}</span>
          <span className="sx-mover-role caption muted">{r.role}</span>
          <span className={`mono sx-mover-val ${(r.ret[period] ?? 0) >= 0 ? "gain" : "loss"}`}>{pct(r.ret[period])}</span>
        </SymLink>
      ))}
    </div>
  );
  return (
    <div className="sx-movers">
      {col("Leading", ranked.slice(0, n))}
      {col("Lagging", ranked.slice(-n).reverse())}
    </div>
  );
}

/** Where the close sits against the 50-day, as a bar either side of zero. */
export function FiftyMeter({ v }: { v: number | null }) {
  if (v == null) return <span className="caption dim">—</span>;
  const w = Math.min(Math.abs(v) / 30, 1) * 50;
  return (
    <span className="sx-meter" title={`${pct(v, 0)} against the 50-day average`}>
      <span className="sx-meter-track">
        <span className="sx-meter-zero" />
        <span className="sx-meter-bar"
              style={{ width: `${w}%`, left: v >= 0 ? "50%" : `${50 - w}%`,
                       background: v > 20 ? "var(--loss)" : v > 12 ? "var(--warn)" : v >= 0 ? "var(--gain)" : "var(--text-muted)" }} />
      </span>
      <span className="mono caption">{pct(v, 0)}</span>
    </span>
  );
}

/** Rows shown before "show all": enough to see the top and the shape. */
const ROWS = 15;

type Filter = "all" | "solid" | "speculative" | "dated";
type SortKey = "ret" | "vs50" | "rs" | "symbol";

function NamesTable({ rows, period, showLayer }: { rows: NameRead[]; period: Period; showLayer: boolean }) {
  const { funds } = useContext(BoardContext);
  const [filter, setFilter] = useState<Filter>("all");
  const [sort, setSort] = useState<SortKey>("ret");
  const [open, setOpen] = useState(false);
  const shown = useMemo(() => {
    const kept = rows.filter((r) =>
      filter === "all" ? true : filter === "dated" ? r.event !== null : r.tier === filter);
    const key = (r: NameRead): number | string | null =>
      sort === "ret" ? r.ret[period] : sort === "vs50" ? r.vs50 : sort === "rs" ? r.rs : r.symbol;
    return [...kept].sort((a, b) => {
      const x = key(a), y = key(b);
      if (sort === "symbol") return String(x).localeCompare(String(y));
      return ((y as number | null) ?? -Infinity) - ((x as number | null) ?? -Infinity);
    });
  }, [rows, filter, sort, period]);

  const counts = {
    all: rows.length,
    solid: rows.filter((r) => r.tier === "solid").length,
    speculative: rows.filter((r) => r.tier === "speculative").length,
    dated: rows.filter((r) => r.event !== null).length,
  };
  const head = (key: SortKey, label: string, cls = "") => (
    <th className={cls}>
      <button type="button" className="sx-sort" aria-pressed={sort === key} onClick={() => setSort(key)}>
        {label}{sort === key ? (key === "symbol" ? " ↑" : " ↓") : ""}
      </button>
    </th>
  );

  return (
    <div className="stack" style={{ gap: "var(--gap-sm)" }}>
      {!funds && <div className="sx-filters" role="group" aria-label="Show">
        {(["all", "solid", "speculative", "dated"] as Filter[]).map((f) => (
          <button key={f} type="button" aria-pressed={filter === f} onClick={() => setFilter(f)} disabled={!counts[f]}>
            {f === "all" ? "Every name" : f === "dated" ? "Event soon" : f[0].toUpperCase() + f.slice(1)}
            <span className="sx-count">{counts[f]}</span>
          </button>
        ))}
      </div>}
      <div className="scroll-x">
        <table className="data sx-table">
          <thead>
            <tr>
              {head("symbol", "Name", "text")}
              {showLayer && <th className="text sx-hide-sm">{funds ? "Group" : "Layer"}</th>}
              {head("ret", PERIOD_LABEL[period])}
              <th className="sx-hide-sm">3 months</th>
              {head("vs50", "vs 50-day", "text")}
              {head("rs", funds ? "RS among funds" : "RS")}
              {!funds && <th className="text sx-hide-sm">Next</th>}
            </tr>
          </thead>
          <tbody>
            {(open ? shown : shown.slice(0, ROWS)).map((r) => (
              <tr key={`${r.tier}-${r.symbol}`} className={tracked(r) ? undefined : "sx-row-off"}>
                <td className="text">
                  <div className="sx-name">
                    {tracked(r)
                      ? <SymLink symbol={r.symbol} className="mono sx-sym">{r.symbol}</SymLink>
                      : <span className="mono sx-sym">{r.symbol}</span>}
                    {r.binary && <span className="sx-star" title="Clinical stage: one result can make or break it">★</span>}
                    {r.tier === "speculative" && <span className="sx-spec-tag">spec</span>}
                  </div>
                  <div className="caption muted sx-role">
                    {r.role}{r.yield != null && <span className="sx-yield" title="Latest regular dividend times its frequency, over tonight's close"> · {r.yield.toFixed(1)}% yield</span>}
                  </div>
                </td>
                {showLayer && <td className="text caption muted sx-hide-sm">{r.layer}</td>}
                <td>
                  {tracked(r)
                    ? <span className="sx-ret mono" style={{ background: heat(r.ret[period], period) }}>{pct(r.ret[period])}</span>
                    : <span className="caption dim">not tracked</span>}
                </td>
                <td className="sx-hide-sm"><Sparkline points={r.spark} changePct={r.ret.m3} width={72} height={22} label="Closes over the last three months" /></td>
                <td className="text"><FiftyMeter v={r.vs50} /></td>
                <td className="mono">{r.rs ?? "—"}</td>
                {!funds && (
                <td className="text caption sx-hide-sm">
                    {r.event
                      ? <span className="sx-event" title={`${r.event.label}${r.event.firm ? "" : " (estimated)"}`}>
                          {r.event.days === 0 ? "today" : `${r.event.days}d`}
                          <span className="muted"> · {r.event.label.split(":")[0]}</span>
                        </span>
                      : <span className="dim">—</span>}
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {shown.length > ROWS && (
        <button type="button" className="sx-more" onClick={() => setOpen((v) => !v)}>
          {open ? "Show fewer" : `Show all ${shown.length} ${funds ? "funds" : "names"}`}
        </button>
      )}
    </div>
  );
}

export function SectorBoard({
  layers, rows, showLayer = true, showMap = true, showMovers = true, initial = "d1",
  linkBase, funds = false,
}: {
  layers: BoardLayer[];
  rows: NameRead[];
  showLayer?: boolean;
  showMap?: boolean;
  showMovers?: boolean;
  /** When set, names link here plus the symbol instead of opening the stock drawer. */
  linkBase?: string;
  /** Funds, not stocks: no tiers, no dated events, and RS is among the funds. */
  funds?: boolean;
  initial?: Period;
}) {
  const [period, setPeriod] = useState<Period>(initial);
  return (
    <BoardContext.Provider value={{ linkBase, funds }}>
    <div className="stack" style={{ gap: "var(--gap-lg)" }}>
      <div className="sx-board-bar">
        <PeriodSwitch period={period} onChange={setPeriod} />
        <div className="sx-legend caption muted">
          <span><span className="sx-swatch" style={{ background: heat(-FULL[period], period) }} />{pct(-FULL[period], 0)}</span>
          <span><span className="sx-swatch" style={{ background: "var(--surface-1)" }} />0</span>
          <span><span className="sx-swatch" style={{ background: heat(FULL[period], period) }} />{pct(FULL[period], 0)}</span>
          {!funds && <span><span className="sx-swatch sx-swatch--spec" />speculative</span>}
          {!funds && <span>★ clinical stage</span>}
        </div>
      </div>
      {showMap && <HeatMap layers={layers} period={period} />}
      {showMovers && <Movers rows={rows} period={period} />}
      <NamesTable rows={rows} period={period} showLayer={showLayer} />
    </div>
    </BoardContext.Provider>
  );
}
