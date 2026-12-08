"use client";

import { Locked } from "./Locked";
import { useGated } from "@/lib/useGated";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { heat, pct } from "@/lib/sectorShared";

/**
 * The screener: every stock in the universe, filtered and sorted here in the
 * browser. Market Desk's EQS screen with its presets, on The Tape's nightly
 * data, plus The Tape's RS and the Early leaders signs.
 *
 * The presets set the filters rather than replacing them, so a reader can
 * start from "Finviz upside" and then tighten one dial, and the dials always
 * show what the preset actually asked for.
 */

type Row = (string | number | null | string[] | number[])[];
interface File {
  as_of: string; cols: string[]; presets: Record<string, string>; n: number;
  /** The whole universe. Only in the subscriber's copy, and in files from
   *  before the public one became a sample (2026-12). */
  rows?: Row[];
  /** The public file: each preset's first rows in its own order, keyed by
   *  preset ("" is the unfiltered table), and how many each one found. */
  samples?: Record<string, Row[]>; counts?: Record<string, number>;
  gated?: boolean; free_rows?: number;
}

interface Filters {
  q: string; price: number; avgvol: number; vol: number; dvol: number; mcap: number;
  trend: "" | "up" | "up2050" | "down2050"; ema: "" | "1" | "-1";
  rvol: boolean; near: boolean; setup: string; sp500: boolean; rs: number;
  earn: number; early: boolean; sigs: boolean;
}
const NONE: Filters = {
  q: "", price: 0, avgvol: 0, vol: 0, dvol: 0, mcap: 0, trend: "", ema: "", rvol: false, near: false,
  setup: "", sp500: false, rs: 0, earn: 0, early: false, sigs: false,
};
type SortKey = "symbol" | "close" | "r1" | "r5" | "r21" | "r63" | "hi52" | "rvol" | "dvol" | "rs" | "rs3" | "mcap" | "earn";

/** Market Desk's four presets, with the same thresholds, and Early leaders. */
const PRESETS: { key: string; label: string; set: Partial<Filters>; sort: SortKey }[] = [
  { key: "fvup", label: "Finviz upside", sort: "rvol",
    set: { trend: "up2050", rvol: true, avgvol: 500_000, vol: 500_000, price: 3, mcap: 300e6 } },
  { key: "down", label: "Finviz downside", sort: "rvol",
    set: { trend: "down2050", rvol: true, avgvol: 500_000, vol: 500_000, price: 3, mcap: 300e6 } },
  { key: "up", label: "Upside with trend", sort: "rvol",
    set: { trend: "up2050", rvol: true, avgvol: 500_000, ema: "1", dvol: 1e6 } },
  { key: "lead", label: "Leaders", sort: "r21",
    set: { trend: "up", near: true, ema: "1", dvol: 5e6 } },
  { key: "early", label: "Early leaders", sort: "rs", set: { early: true } },
];

const PAGE = 100;

function money(v: number | null): string {
  if (v == null) return "—";
  if (v >= 1e12) return `${(v / 1e12).toFixed(1)}T`;
  if (v >= 1e9) return `${(v / 1e9).toFixed(1)}B`;
  if (v >= 1e6) return `${(v / 1e6).toFixed(0)}M`;
  return `${(v / 1e3).toFixed(0)}K`;
}

export function Screener() {
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [f, setF] = useState<Filters>(NONE);
  const [preset, setPreset] = useState<string>("");
  const [sort, setSort] = useState<SortKey>("dvol");
  const [desc, setDesc] = useState(true);
  const [shown, setShown] = useState(PAGE);

  useEffect(() => {
    fetch("/api/screener").then((r) => (r.ok ? r.json() : Promise.reject(new Error(`${r.status}`))))
      .then(setFile).catch((e) => setError(String(e.message ?? e)));
  }, []);

  // Filtering the whole universe is the subscriber's half. The public file
  // carries each preset's first rows; a subscriber's page fetches the table.
  const whole = useGated<File>(file?.gated ? "screener/all.json" : null);
  const locked = Boolean(file?.gated) && whole.state !== "ready";
  const table: Row[] = useMemo(() => {
    if (!file) return [];
    if (whole.state === "ready" && whole.data?.rows) return whole.data.rows;
    if (file.rows) return file.rows;
    return file.samples?.[preset] ?? file.samples?.[""] ?? [];
  }, [file, whole.state, whole.data, preset]);

  const C = useMemo(() => Object.fromEntries((file?.cols ?? []).map((c, i) => [c, i])) as Record<string, number>, [file]);
  const n = (r: Row, k: string) => r[C[k]] as number | null;

  const results = useMemo(() => {
    if (!file) return [];
    const q = f.q.trim().toLowerCase();
    // A free reader's rows are already the preset's answer, chosen from the
    // whole universe by the nightly; filtering five rows again would only
    // hide some of them.
    const kept = locked ? [...table] : table.filter((r) => {
      const ma = (n(r, "ma") ?? 0) as number;
      if (q && !String(r[C.symbol]).toLowerCase().startsWith(q)
          && !String(r[C.name]).toLowerCase().includes(q)
          && !String(r[C.industry]).toLowerCase().includes(q)) return false;
      if (f.price && (n(r, "close") ?? 0) < f.price) return false;
      if (f.avgvol && (n(r, "avgvol") ?? 0) < f.avgvol) return false;
      if (f.vol && (n(r, "vol") ?? 0) < f.vol) return false;
      if (f.dvol && (n(r, "dvol") ?? 0) < f.dvol) return false;
      if (f.mcap && (n(r, "mcap") ?? 0) < f.mcap) return false;
      if (f.trend === "up" && (ma & 6) !== 6) return false;
      if (f.trend === "up2050" && (ma & 3) !== 3) return false;
      if (f.trend === "down2050" && (ma & 3) !== 0) return false;
      if (f.ema && String(n(r, "ema")) !== f.ema) return false;
      if (f.rvol && (n(r, "rvol") ?? 0) < 1.5) return false;
      if (f.near && (n(r, "hi52") ?? -100) < -5) return false;
      if (f.setup && r[C.setup] !== f.setup) return false;
      if (f.sp500 && !n(r, "sp500")) return false;
      if (f.rs && (n(r, "rs") ?? 0) < f.rs) return false;
      if (f.earn) { const e = n(r, "earn"); if (e == null || e > f.earn) return false; }
      if (f.early) { const e = r[C.early] as number[] | null; if (!e || !e[1]) return false; }
      if (f.sigs && !((r[C.sigs] as string[]) ?? []).length) return false;
      return true;
    });
    const key = C[sort];
    kept.sort((a, b) => {
      if (sort === "symbol") return String(a[key]).localeCompare(String(b[key])) * (desc ? -1 : 1);
      const x = a[key] as number | null, y = b[key] as number | null;
      if (x == null && y == null) return 0;
      if (x == null) return 1;
      if (y == null) return -1;
      return desc ? y - x : x - y;
    });
    return kept;
  }, [file, table, locked, f, sort, desc, C]);

  const apply = (key: string) => {
    if (preset === key) { setPreset(""); setF(NONE); setSort("dvol"); setDesc(true); return; }
    const p = PRESETS.find((x) => x.key === key)!;
    setPreset(key); setF({ ...NONE, ...p.set }); setSort(p.sort); setDesc(true); setShown(PAGE);
  };
  const set = <K extends keyof Filters>(k: K, v: Filters[K]) => { setF((o) => ({ ...o, [k]: v })); setPreset(""); setShown(PAGE); };
  const head = (k: SortKey, label: string, cls = "") => (
    <th className={cls}>
      <button type="button" className="sx-sort" aria-pressed={sort === k}
              onClick={() => { if (sort === k) setDesc((d) => !d); else { setSort(k); setDesc(k !== "symbol"); } }}>
        {label}{sort === k ? (desc ? " ↓" : " ↑") : ""}
      </button>
    </th>
  );

  if (error) return <p className="muted">The screener could not load ({error}). It is written by the nightly run.</p>;
  if (!file) return <p className="muted">Loading every stock…</p>;

  return (
    <div className="stack" style={{ gap: "var(--gap-md)" }}>
      <div className="sx-filters" role="group" aria-label="Presets">
        {PRESETS.map((p) => (
          <button key={p.key} type="button" aria-pressed={preset === p.key} onClick={() => apply(p.key)}
                  title={file.presets[p.key] ?? p.label}>
            {p.label}
          </button>
        ))}
        <button type="button" onClick={() => { setPreset(""); setF(NONE); setSort("dvol"); setDesc(true); }}>Clear</button>
      </div>
      {preset && <p className="caption muted" style={{ margin: 0 }}>{file.presets[preset]}</p>}

      {locked && whole.state !== "loading" && (
        <p className="caption muted" style={{ margin: 0 }}>
          Each preset shows its first {file.free_rows ?? 5} names here. The filters below, and the
          whole table, come with a subscription.
        </p>
      )}
      <fieldset className="scr-dials" disabled={locked} style={{ border: 0, margin: 0, minWidth: 0,
                                                                  opacity: locked ? 0.45 : 1 }}>
        <label>Search <input type="search" value={f.q} placeholder="Ticker, name or industry"
                             onChange={(e) => set("q", e.target.value)} /></label>
        <label>Trend <select value={f.trend} onChange={(e) => set("trend", e.target.value as Filters["trend"])}>
          <option value="">any</option><option value="up">above 50d &amp; 200d</option>
          <option value="up2050">above 20d &amp; 50d</option><option value="down2050">below 20d &amp; 50d</option>
        </select></label>
        <label>8 / 21 <select value={f.ema} onChange={(e) => set("ema", e.target.value as Filters["ema"])}>
          <option value="">any</option><option value="1">8 above 21</option><option value="-1">8 below 21</option>
        </select></label>
        <label>Setup <select value={f.setup} onChange={(e) => set("setup", e.target.value)}>
          <option value="">any</option><option value="breakout">breakout</option><option value="retest">retest</option>
          <option value="breakdown">breakdown</option><option value="retest-down">retest down</option>
        </select></label>
        <label>Min price <select value={f.price} onChange={(e) => set("price", Number(e.target.value))}>
          {[0, 3, 5, 10, 20, 50].map((v) => <option key={v} value={v}>{v ? `$${v}` : "any"}</option>)}
        </select></label>
        <label>Avg volume <select value={f.avgvol} onChange={(e) => set("avgvol", Number(e.target.value))}>
          {[0, 200_000, 500_000, 1_000_000, 2_000_000].map((v) => <option key={v} value={v}>{v ? `> ${money(v)}` : "any"}</option>)}
        </select></label>
        <label>Today&apos;s volume <select value={f.vol} onChange={(e) => set("vol", Number(e.target.value))}>
          {[0, 200_000, 500_000, 1_000_000, 2_000_000].map((v) => <option key={v} value={v}>{v ? `> ${money(v)}` : "any"}</option>)}
        </select></label>
        <label>$ volume <select value={f.dvol} onChange={(e) => set("dvol", Number(e.target.value))}>
          {[0, 1e6, 5e6, 20e6, 100e6].map((v) => <option key={v} value={v}>{v ? `≥ $${money(v)}` : "any"}</option>)}
        </select></label>
        <label>Market cap <select value={f.mcap} onChange={(e) => set("mcap", Number(e.target.value))}>
          {[0, 300e6, 2e9, 10e9, 200e9].map((v) => <option key={v} value={v}>{v ? `≥ $${money(v)}` : "any"}</option>)}
        </select></label>
        <label>Min RS <select value={f.rs} onChange={(e) => set("rs", Number(e.target.value))}>
          {[0, 50, 70, 80, 90].map((v) => <option key={v} value={v}>{v || "any"}</option>)}
        </select></label>
        <label>Reports within <select value={f.earn} onChange={(e) => set("earn", Number(e.target.value))}>
          {[0, 7, 14, 30].map((v) => <option key={v} value={v}>{v ? `${v} days` : "any"}</option>)}
        </select></label>
        <label className="scr-check"><input type="checkbox" checked={f.rvol} onChange={(e) => set("rvol", e.target.checked)} /> Rel vol ≥ 1.5</label>
        <label className="scr-check"><input type="checkbox" checked={f.near} onChange={(e) => set("near", e.target.checked)} /> Within 5% of 52w high</label>
        <label className="scr-check"><input type="checkbox" checked={f.sp500} onChange={(e) => set("sp500", e.target.checked)} /> S&amp;P 500</label>
        <label className="scr-check"><input type="checkbox" checked={f.sigs} onChange={(e) => set("sigs", e.target.checked)} /> Desk flagged tonight</label>
        <label className="scr-check"><input type="checkbox" checked={f.early} onChange={(e) => set("early", e.target.checked)} /> Early leader</label>
      </fieldset>

      <div className="between caption muted">
        <span>
          {locked ? (
            <>First <span className="mono">{results.length}</span> of{" "}
              <span className="mono">{(file.counts?.[preset] ?? file.n).toLocaleString()}</span>{" "}
              {preset ? "this preset finds" : "stocks"}</>
          ) : (
            <><span className="mono">{results.length.toLocaleString()}</span> of {file.n.toLocaleString()} stocks</>
          )}
        </span>
        <span>{file.as_of} close</span>
      </div>

      <div className="scroll-x">
        <table className="data sx-table scr-table">
          <thead>
            <tr>
              {head("symbol", "Stock", "text")}
              {head("close", "Close")}
              {head("r1", "Day")}
              {head("r5", "Week", "sx-hide-sm")}
              {head("r21", "Month")}
              {head("r63", "3 mo", "sx-hide-sm")}
              {head("hi52", "From high")}
              {head("rvol", "Rel vol")}
              {head("dvol", "$ vol", "sx-hide-sm")}
              {head("rs", "RS")}
              {head("mcap", "Cap", "sx-hide-sm")}
              <th className="text sx-hide-sm">Flags</th>
              {head("earn", "Reports", "sx-hide-sm")}
            </tr>
          </thead>
          <tbody>
            {results.slice(0, shown).map((r) => {
              const sym = String(r[C.symbol]);
              const early = r[C.early] as number[] | null;
              const setup = r[C.setup] as string | null;
              const sigs = (r[C.sigs] as string[]) ?? [];
              const rs3 = n(r, "rs3");
              return (
                <tr key={sym}>
                  <td className="text">
                    <Link href={`/stocks/${sym}`} className="mono sx-sym">{sym}</Link>
                    <div className="caption muted sx-role">{String(r[C.name])}{r[C.industry] ? ` · ${r[C.industry]}` : ""}</div>
                  </td>
                  <td className="mono">{(n(r, "close") ?? 0).toFixed(2)}</td>
                  <td><span className="sx-ret mono" style={{ background: heat(n(r, "r1"), "d1") }}>{pct(n(r, "r1"))}</span></td>
                  <td className="mono sx-hide-sm">{pct(n(r, "r5"))}</td>
                  <td><span className="sx-ret mono" style={{ background: heat(n(r, "r21"), "m1") }}>{pct(n(r, "r21"))}</span></td>
                  <td className="mono sx-hide-sm">{pct(n(r, "r63"))}</td>
                  <td className="mono">{pct(n(r, "hi52"))}</td>
                  <td className="mono">{n(r, "rvol")?.toFixed(1) ?? "—"}×</td>
                  <td className="mono sx-hide-sm">{money(n(r, "dvol"))}</td>
                  <td className="mono">
                    {n(r, "rs") ?? "—"}
                    {rs3 != null && rs3 !== 0 && <span className={`caption ${rs3 > 0 ? "gain" : "loss"}`}> {rs3 > 0 ? "+" : ""}{rs3}</span>}
                  </td>
                  <td className="mono sx-hide-sm">{money(n(r, "mcap"))}</td>
                  <td className="text sx-hide-sm">
                    <div className="scr-flags">
                      {early?.[1] ? <span className="scr-flag scr-flag--early" title={`${early[0]} of 5 early signs`}>early {early[0]}/5</span> : null}
                      {setup && <span className={`scr-flag scr-flag--${setup}`}>{setup.replace("-", " ")}</span>}
                      {n(r, "sp500") ? <span className="scr-flag">S&amp;P</span> : null}
                      {sigs.length > 0 && <span className="scr-flag scr-flag--desk" title={sigs.join(", ")}>desk {sigs.length}</span>}
                    </div>
                  </td>
                  <td className="mono caption sx-hide-sm">{n(r, "earn") != null ? `${n(r, "earn")}d` : "—"}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {locked && (whole.state === "loading" ? (
        <p className="caption dim" style={{ margin: 0 }}>Checking your subscription…</p>
      ) : (
        <Locked what="The whole screener: every stock, every filter, in any order"
                shown={results.length} total={file.counts?.[preset] ?? file.n} />
      ))}
      {results.length > shown && (
        <button type="button" className="sx-more" onClick={() => setShown((s) => s + PAGE * 3)}>
          Show {Math.min(PAGE * 3, results.length - shown)} more
        </button>
      )}
    </div>
  );
}
