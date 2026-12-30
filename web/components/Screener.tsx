"use client";

import { Locked } from "./Locked";
import { useGated } from "@/lib/useGated";
import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import { RESUME_WITHIN_MS } from "./ResumePlace";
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
  /** How many different ideas earn a gold star (publish/gated.py GOLD_MIN). */
  gold_min?: number;
  /** The subscriber's copy: when each gold star's current run began, and the close that night. */
  gold_since?: Record<string, [string, number | null]>;
}

interface Filters {
  q: string; price: number; avgvol: number; vol: number; dvol: number; mcap: number;
  trend: "" | "up" | "up2050" | "down2050" | "up200" | "up50"; ema: "" | "1" | "-1";
  /** The business: a ceiling on P/E (and earnings must be positive), floors
   *  on the rest, and whether free cash flow covers the dividend. */
  pe: number; fcfy: number; growth: number; opm: number; div: number; covered: boolean; profit: boolean;
  /** A ceiling on price to sales (market value over the last four quarters' revenue). */
  ps: number;
  /** At least this far, in percent, below the 52-week high. */
  off: number;
  /** Floors on the RS rating's three-month change, and on days to the next report. */
  rs3: number; earnFrom: number;
  /** Sales growth plus operating margin of 40 or more. */
  rule40: boolean;
  /** Who is buying: insiders' purchases in dollars over six months, a year's
   *  buybacks as a share of value, the share count falling, tracked funds
   *  opening or adding, short interest in days to cover. */
  insb: number; bb: number; shrDown: boolean; fnd: number; dtc: number;
  /** Gold stars only: passing long-term presets built on GOLD_MIN or more different ideas. */
  gold: boolean;
  /** A ceiling on market value, for small caps. */
  mcapMax: number;
  /** A ceiling on net debt as a percent of equity (NET_CASH: more cash than
   *  debt), and not using up its cash inside two years. */
  nde: number; noBurn: boolean;
  rvol: boolean; near: boolean; setup: string; sp500: boolean; rs: number;
  earn: number; early: boolean; sigs: boolean;
}
const NONE: Filters = {
  q: "", price: 0, avgvol: 0, vol: 0, dvol: 0, mcap: 0, trend: "", ema: "", rvol: false, near: false,
  setup: "", sp500: false, rs: 0, earn: 0, early: false, sigs: false,
  pe: 0, fcfy: 0, growth: 0, opm: 0, div: 0, covered: false, profit: false, ps: 0, off: 0,
  rs3: 0, earnFrom: 0, rule40: false, insb: 0, bb: 0, shrDown: false, fnd: 0, dtc: 0, gold: false,
  mcapMax: 0, nde: 0, noBurn: false,
};
/** The balance-sheet dial's "net cash" setting: net debt below zero. */
const NET_CASH = -1;
type SortKey = "symbol" | "close" | "r1" | "r5" | "r21" | "r63" | "hi52" | "rvol" | "dvol" | "rs" | "rs3" | "mcap" | "earn"
  | "pe" | "ps" | "growth" | "opm" | "fcfy" | "div" | "insb" | "bb" | "shr" | "fnd" | "dtc" | "stars" | "nde";

/** Market Desk's four presets, with the same thresholds, and Early leaders. */
const PRESETS: { key: string; label: string; set: Partial<Filters>; sort: SortKey; long?: boolean; asc?: boolean;
                  /** A column the preset reads, for a table published before it existed. */
                  needs?: string }[] = [
  { key: "fvup", label: "Finviz upside", sort: "rvol",
    set: { trend: "up2050", rvol: true, avgvol: 500_000, vol: 500_000, price: 3, mcap: 300e6 } },
  { key: "down", label: "Finviz downside", sort: "rvol",
    set: { trend: "down2050", rvol: true, avgvol: 500_000, vol: 500_000, price: 3, mcap: 300e6 } },
  { key: "up", label: "Upside with trend", sort: "rvol",
    set: { trend: "up2050", rvol: true, avgvol: 500_000, ema: "1", dvol: 1e6 } },
  { key: "lead", label: "Leaders", sort: "r21",
    set: { trend: "up", near: true, ema: "1", dvol: 5e6 } },
  { key: "early", label: "Early leaders", sort: "rs", set: { early: true } },
  // The long-term four read the business, not the tape. The same thresholds
  // as publish/gated.py, which counts what each finds for the public file.
  // Gold stars first: the nightly works out which long-term presets each
  // stock passes (publish/gated.py), and three different ideas earn one.
  { key: "gold", needs: "stars", label: "★ Gold stars", sort: "stars", long: true, set: { gold: true } },
  { key: "value", label: "Value", sort: "fcfy", long: true, set: { pe: 15, fcfy: 5, mcap: 2e9 } },
  { key: "growth", label: "Growth", sort: "growth", long: true, set: { growth: 25, profit: true, rs: 70, mcap: 1e9 } },
  { key: "quality", label: "Quality", sort: "opm", long: true,
    set: { opm: 20, fcfy: 3, growth: 5, trend: "up200", mcap: 10e9 } },
  { key: "div", label: "Dividend", sort: "div", long: true, set: { div: 3, pe: 1e9, covered: true, mcap: 2e9 } },
  // Cheapest on sales first.
  { key: "sales", label: "Under 2.5x sales", sort: "ps", long: true, asc: true, set: { ps: 2.5, mcap: 2e9 } },
  // Intel in 2024: a large company cheap on its sales and far below its high.
  // Largest first.
  { key: "fallen", label: "The next Intel", sort: "mcap", long: true,
    set: { ps: 2.5, off: 40, mcap: 2e9 } },
  { key: "turning", label: "Turning from the bottom", sort: "rs3", long: true,
    set: { ps: 2.5, off: 40, mcap: 2e9, trend: "up50", rs3: 15 } },
  { key: "garp", label: "Growth at a reasonable price", sort: "growth", long: true,
    set: { pe: 20, growth: 15, rs: 60, mcap: 2e9 } },
  { key: "rule40", label: "Rule of 40", sort: "growth", long: true, set: { rule40: true, mcap: 1e9 } },
  { key: "cash", label: "Cash machines", sort: "fcfy", long: true, set: { fcfy: 8, profit: true, mcap: 5e9 } },
  { key: "runup", label: "Earnings run-up", sort: "rs", set: { earnFrom: 10, earn: 20, trend: "up50", rs: 70 } },
  { key: "insiders", needs: "insb", label: "Insiders buying the dip", sort: "insb", long: true, set: { insb: 100_000, off: 30 } },
  { key: "buyback", needs: "insb", label: "Buying back while beaten down", sort: "bb", long: true,
    set: { bb: 3, shrDown: true, off: 30 } },
  { key: "funds", needs: "insb", label: "Hedge funds piling in", sort: "fnd", long: true, set: { fnd: 5 } },
  { key: "squeeze", needs: "insb", label: "Squeeze setup", sort: "dtc", long: true, set: { dtc: 5, trend: "up50", rs3: 10 } },
  // Small, cheap on sales, a sound balance sheet, and insiders buying.
  { key: "small", needs: "nde", label: "Small caps insiders are buying", sort: "insb", long: true,
    set: { mcap: 300e6, mcapMax: 2e9, ps: 2, nde: 50, noBurn: true, insb: 100_000 } },
];

const PAGE = 100;

/** Each long-term preset's label, for the gold star's tooltip. */
const LABEL: Record<string, string> = Object.fromEntries(PRESETS.map((p) => [p.key, p.label]));

function day(iso: string): string {
  return new Date(`${iso}T12:00:00Z`).toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" });
}

function money(v: number | null): string {
  if (v == null) return "—";
  if (v >= 1e12) return `${(v / 1e12).toFixed(1)}T`;
  if (v >= 1e9) return `${(v / 1e9).toFixed(1)}B`;
  if (v >= 1e6) return `${(v / 1e6).toFixed(0)}M`;
  return `${(v / 1e3).toFixed(0)}K`;
}

/** The reader's last preset, dials and sort, so coming back finds them as left. */
const KEPT = "tape:screener";
interface Kept { preset: string; f: Filters; sort: SortKey; desc: boolean; at: number }

export function Screener() {
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [f, setF] = useState<Filters>(NONE);
  const [preset, setPreset] = useState<string>("");
  const [sort, setSort] = useState<SortKey>("dvol");
  const [desc, setDesc] = useState(true);
  const [shown, setShown] = useState(PAGE);
  // Back as the reader left it, within the same sitting (the place-keeper's window).
  const restored = useRef(false);
  useEffect(() => {
    try {
      const kept = JSON.parse(window.localStorage.getItem(KEPT) ?? "null") as Kept | null;
      if (kept && Date.now() - kept.at <= RESUME_WITHIN_MS && kept.f) {
        setPreset(kept.preset ?? ""); setF({ ...NONE, ...kept.f }); setSort(kept.sort ?? "dvol"); setDesc(kept.desc ?? true);
      }
    } catch { /* nothing kept */ }
    restored.current = true;
  }, []);
  useEffect(() => {
    if (!restored.current) return;
    try { window.localStorage.setItem(KEPT, JSON.stringify({ preset, f, sort, desc, at: Date.now() })); } catch { /* not kept */ }
  }, [preset, f, sort, desc]);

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
  const goldMin = file?.gold_min ?? 3;
  const since = whole.state === "ready" ? whole.data?.gold_since ?? {} : {};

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
      if (f.mcapMax) { const v = n(r, "mcap"); if (v == null || v > f.mcapMax) return false; }
      if (f.nde) { const v = n(r, "nde"); if (v == null || v > f.nde) return false; }
      if (f.noBurn && n(r, "burn") !== 0) return false;
      if (f.trend === "up" && (ma & 6) !== 6) return false;
      if (f.trend === "up2050" && (ma & 3) !== 3) return false;
      if (f.trend === "down2050" && (ma & 3) !== 0) return false;
      if (f.trend === "up200" && (ma & 4) !== 4) return false;
      if (f.trend === "up50" && (ma & 2) !== 2) return false;
      if (f.rs3) { const v = n(r, "rs3"); if (v == null || v < f.rs3) return false; }
      if (f.earnFrom) { const e = n(r, "earn"); if (e == null || e < f.earnFrom) return false; }
      if (f.rule40) { const g = n(r, "growth"), o = n(r, "opm"); if (g == null || o == null || g + o < 40) return false; }
      if (f.insb) { const v = n(r, "insb"); if (v == null || v < f.insb) return false; }
      if (f.bb) { const v = n(r, "bb"); if (v == null || v < f.bb) return false; }
      if (f.shrDown) { const v = n(r, "shr"); if (v == null || v >= 0) return false; }
      if (f.fnd) { const v = n(r, "fnd"); if (v == null || v < f.fnd) return false; }
      if (f.dtc) { const v = n(r, "dtc"); if (v == null || v < f.dtc) return false; }
      if (f.gold && (n(r, "stars") ?? 0) < goldMin) return false;
      // A stock that has not filed the figure is left out of a screen on it,
      // not read as zero.
      if (f.pe) { const v = n(r, "pe"); if (v == null || v > f.pe) return false; }
      if (f.ps) { const v = n(r, "ps"); if (v == null || v > f.ps) return false; }
      if (f.off) { const v = n(r, "hi52"); if (v == null || v > -f.off) return false; }
      if (f.fcfy) { const v = n(r, "fcfy"); if (v == null || v < f.fcfy) return false; }
      if (f.growth) { const v = n(r, "growth"); if (v == null || v < f.growth) return false; }
      if (f.opm) { const v = n(r, "opm"); if (v == null || v < f.opm) return false; }
      if (f.profit) { const v = n(r, "opm"); if (v == null || v <= 0) return false; }
      if (f.div) { const v = n(r, "div"); if (v == null || v < f.div) return false; }
      if (f.covered) { const d = n(r, "div"), c = n(r, "fcfy"); if (d == null || c == null || c < d) return false; }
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
  }, [file, table, locked, f, sort, desc, C, goldMin]);

  // The business columns join the table when a filter on the business is on,
  // so the tape presets keep the table they always had.
  const longTerm = C.pe !== undefined
    && Boolean(f.pe || f.ps || f.off || f.rule40 || f.fcfy || f.growth || f.opm || f.div || f.covered || f.profit
               || ["pe", "ps", "growth", "opm", "fcfy", "div"].includes(sort));
  // Net debt against equity, when a filter or the sort is on the balance sheet.
  const sheet = C.nde !== undefined && Boolean(f.nde || f.noBurn || sort === "nde");
  // The who-is-buying columns, when a filter or the sort is on one of them.
  const who = C.insb !== undefined
    && Boolean(f.insb || f.bb || f.shrDown || f.fnd || f.dtc || ["insb", "bb", "shr", "fnd", "dtc"].includes(sort));
  const apply = (key: string) => {
    if (preset === key) { setPreset(""); setF(NONE); setSort("dvol"); setDesc(true); return; }
    const p = PRESETS.find((x) => x.key === key)!;
    setPreset(key); setF({ ...NONE, ...p.set }); setSort(p.sort); setDesc(!p.asc); setShown(PAGE);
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
        {PRESETS.filter((p) => (!p.long || C.pe !== undefined) && (!p.needs || C[p.needs] !== undefined)).map((p) => (
          <button key={p.key} type="button" aria-pressed={preset === p.key} onClick={() => apply(p.key)}
                  title={file.presets[p.key] ?? p.label}>
            {p.label}
            {p.long && locked && whole.state !== "loading" && <span className="tab-lock">paid</span>}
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
          <option value="up200">above 200d</option><option value="up50">above 50d</option>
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
        <label>Max cap <select value={f.mcapMax} onChange={(e) => set("mcapMax", Number(e.target.value))}>
          {[0, 1e9, 2e9, 10e9].map((v) => <option key={v} value={v}>{v ? `≤ $${money(v)}` : "any"}</option>)}
        </select></label>
        <label>Min RS <select value={f.rs} onChange={(e) => set("rs", Number(e.target.value))}>
          {[0, 50, 70, 80, 90].map((v) => <option key={v} value={v}>{v || "any"}</option>)}
        </select></label>
        <label>Reports within <select value={f.earn} onChange={(e) => set("earn", Number(e.target.value))}>
          {[0, 7, 14, 20, 30].map((v) => <option key={v} value={v}>{v ? `${v} days` : "any"}</option>)}
        </select></label>
        <label>RS change, 3 mo <select value={f.rs3} onChange={(e) => set("rs3", Number(e.target.value))}>
          {[0, 10, 15, 25].map((v) => <option key={v} value={v}>{v ? `+${v} or more` : "any"}</option>)}
        </select></label>
        {C.pe !== undefined && (
          <>
            <label>Max P/E <select value={f.pe} onChange={(e) => set("pe", Number(e.target.value))}>
              {[0, 10, 15, 25, 40].map((v) => <option key={v} value={v}>{v ? `${v}×` : "any"}</option>)}
            </select></label>
            <label>Max P/S <select value={f.ps} onChange={(e) => set("ps", Number(e.target.value))}>
              {[0, 1, 2, 2.5, 3, 5].map((v) => <option key={v} value={v}>{v ? `${v}×` : "any"}</option>)}
            </select></label>
            {C.nde !== undefined && (
              <>
                <label>Net debt <select value={f.nde} onChange={(e) => set("nde", Number(e.target.value))}>
                  <option value={0}>any</option><option value={NET_CASH}>none (net cash)</option>
                  {[50, 100].map((v) => <option key={v} value={v}>{`≤ ${v}% of equity`}</option>)}
                </select></label>
                <label className="scr-check"><input type="checkbox" checked={f.noBurn} onChange={(e) => set("noBurn", e.target.checked)} /> Not running through its cash</label>
              </>
            )}
            <label>Insiders bought <select value={f.insb} onChange={(e) => set("insb", Number(e.target.value))}>
              {[0, 100_000, 1_000_000].map((v) => <option key={v} value={v}>{v ? `≥ ${money(v)}` : "any"}</option>)}
            </select></label>
            <label>Buyback <select value={f.bb} onChange={(e) => set("bb", Number(e.target.value))}>
              {[0, 1, 3, 5].map((v) => <option key={v} value={v}>{v ? `≥ ${v}% of value` : "any"}</option>)}
            </select></label>
            <label>Funds adding <select value={f.fnd} onChange={(e) => set("fnd", Number(e.target.value))}>
              {[0, 3, 5, 10].map((v) => <option key={v} value={v}>{v ? `${v}+ funds` : "any"}</option>)}
            </select></label>
            <label>Days to cover <select value={f.dtc} onChange={(e) => set("dtc", Number(e.target.value))}>
              {[0, 3, 5, 10].map((v) => <option key={v} value={v}>{v ? `≥ ${v}` : "any"}</option>)}
            </select></label>
            <label className="scr-check"><input type="checkbox" checked={f.shrDown} onChange={(e) => set("shrDown", e.target.checked)} /> Share count falling</label>
            <label className="scr-check"><input type="checkbox" checked={f.rule40} onChange={(e) => set("rule40", e.target.checked)} /> Rule of 40</label>
            <label>Off its high <select value={f.off} onChange={(e) => set("off", Number(e.target.value))}>
              {[0, 20, 40, 60].map((v) => <option key={v} value={v}>{v ? `${v}%+ below` : "any"}</option>)}
            </select></label>
            <label>Sales growth <select value={f.growth} onChange={(e) => set("growth", Number(e.target.value))}>
              {[0, 5, 15, 25, 50].map((v) => <option key={v} value={v}>{v ? `≥ ${v}%` : "any"}</option>)}
            </select></label>
            <label>Op margin <select value={f.opm} onChange={(e) => set("opm", Number(e.target.value))}>
              {[0, 10, 20, 30].map((v) => <option key={v} value={v}>{v ? `≥ ${v}%` : "any"}</option>)}
            </select></label>
            <label>FCF yield <select value={f.fcfy} onChange={(e) => set("fcfy", Number(e.target.value))}>
              {[0, 3, 5, 8].map((v) => <option key={v} value={v}>{v ? `≥ ${v}%` : "any"}</option>)}
            </select></label>
            <label>Dividend <select value={f.div} onChange={(e) => set("div", Number(e.target.value))}>
              {[0, 1, 2, 3, 5].map((v) => <option key={v} value={v}>{v ? `≥ ${v}%` : "any"}</option>)}
            </select></label>
          </>
        )}
        {C.stars !== undefined && (
          <label className="scr-check"><input type="checkbox" checked={f.gold} onChange={(e) => set("gold", e.target.checked)} /> <span className="scr-gold">★</span> Gold stars only</label>
        )}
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
              {longTerm && head("pe", "P/E")}
              {longTerm && head("ps", "P/S")}
              {longTerm && head("growth", "Sales")}
              {longTerm && head("opm", "Margin", "sx-hide-sm")}
              {longTerm && head("fcfy", "FCF yld", "sx-hide-sm")}
              {longTerm && head("div", "Div")}
              {sheet && head("nde", "Net debt / equity")}
              {who && head("insb", "Insiders", "sx-hide-sm")}
              {who && head("bb", "Buyback")}
              {who && head("shr", "Shares", "sx-hide-sm")}
              {who && head("fnd", "Funds")}
              {who && head("dtc", "Days cover", "sx-hide-sm")}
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
              const stars = n(r, "stars") ?? 0;
              const passes = (C.passes !== undefined ? r[C.passes] as string[] | null : null) ?? [];
              const run = since[sym];
              const gain = run && run[1] ? ((n(r, "close") ?? 0) / run[1] - 1) * 100 : null;
              const goldNote = stars >= goldMin
                ? `Gold star: passes ${passes.map((k) => LABEL[k] ?? k).join(", ")}`
                  + (run ? `. Gold since ${day(run[0])}${gain != null ? `, ${gain >= 0 ? "+" : ""}${gain.toFixed(1)}% since` : ""}` : "")
                : "";
              return (
                <tr key={sym}>
                  <td className="text">
                    <Link href={`/stocks/${sym}`} className="mono sx-sym">{sym}</Link>
                    {goldNote && <span className="scr-gold" title={goldNote} aria-label={goldNote}> ★</span>}
                    <div className="caption muted sx-role">{String(r[C.name])}{r[C.industry] ? ` · ${r[C.industry]}` : ""}</div>
                    {goldNote && (
                      <div className="caption scr-gold-note">
                        {passes.map((k) => LABEL[k] ?? k).join(" · ")}
                        {run && <> · since {day(run[0])}{gain != null && <span className="mono"> {gain >= 0 ? "+" : ""}{gain.toFixed(1)}%</span>}</>}
                      </div>
                    )}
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
                  {longTerm && <td className="mono">{n(r, "pe") != null ? `${n(r, "pe")}×` : "—"}</td>}
                  {longTerm && <td className="mono">{n(r, "ps") != null ? `${n(r, "ps")}×` : "—"}</td>}
                  {longTerm && <td className="mono">{pct(n(r, "growth"))}</td>}
                  {longTerm && <td className="mono sx-hide-sm">{n(r, "opm") != null ? `${n(r, "opm")}%` : "—"}</td>}
                  {longTerm && <td className="mono sx-hide-sm">{n(r, "fcfy") != null ? `${n(r, "fcfy")}%` : "—"}</td>}
                  {longTerm && <td className="mono">{n(r, "div") != null ? `${n(r, "div")}%` : "—"}</td>}
                  {sheet && <td className="mono">{n(r, "nde") == null ? "—" : (n(r, "nde") as number) < 0 ? "net cash" : `${n(r, "nde")}%`}</td>}
                  {who && <td className="mono sx-hide-sm">{n(r, "insb") ? money(n(r, "insb")) : "—"}</td>}
                  {who && <td className="mono">{n(r, "bb") != null ? `${n(r, "bb")}%` : "—"}</td>}
                  {who && <td className="mono sx-hide-sm">{pct(n(r, "shr"))}</td>}
                  {who && <td className="mono">{n(r, "fnd") ?? "—"}</td>}
                  {who && <td className="mono sx-hide-sm">{n(r, "dtc") ?? "—"}</td>}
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
        <Locked what={PRESETS.find((p) => p.key === preset)?.long
                        ? `The ${PRESETS.find((p) => p.key === preset)!.label} screen: ${file.counts?.[preset] ?? "the"} stocks tonight, and the whole screener with it`
                        : "The whole screener: every stock, every filter, in any order"}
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
