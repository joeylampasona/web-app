"use client";

import { Locked } from "./Locked";
import { useGated } from "@/lib/useGated";
import { useMemo, useState } from "react";
import { CriteriaMeter } from "@/components/CriteriaMeter";
import { levelLines, LevelsPanel } from "@/components/LevelsPanel";
import { chartProfile, GapsPanel, gapZones, ShelvesPanel, TonightLine } from "@/components/LevelExtras";
import { MovingAverageKey } from "@/components/MovingAverageKey";
import { PriceMarkers, VwapKey, weekLines } from "@/components/PriceMarkers";
import { type ChartRange, SetupChart } from "@/components/SetupChart";
import { StockCard } from "@/components/StockCard";
import { anchoredLine, anchorOf } from "@/lib/avwap";
import { planMovingAverages } from "@/lib/movingAverages";
import type { EtfFile } from "@/lib/types";

/**
 * A fund's chart, levels and setup: the stock page's own parts, fed from the
 * fund's file. One chart with switches — base and pivot when the fund is on a
 * screen, the averages, its support and resistance and last week's range, and
 * a VWAP anchored to its breakout or, without one, to the start of the year.
 * Nothing a fund does not have: no earnings, no options cone.
 */
const RANGES: { label: string; value: ChartRange }[] = [
  { label: "1M", value: 21 }, { label: "3M", value: 63 }, { label: "6M", value: 126 },
  { label: "1Y", value: 252 }, { label: "All", value: "all" },
];
const NONE: never[] = [];
const NO_FLAGS: string[] = [];

export function EtfDetail({ fund: published }: { fund: EtfFile }) {
  // A fund's levels are the subscriber's, as a stock's are, on all but the
  // sample pages. The public file says so and does not carry them.
  const paid = useGated<Partial<EtfFile>>(
    published.levels_gated ? `etfs/paid/${published.symbol.toLowerCase()}.json` : null);
  const fund = useMemo(
    () => (paid.state === "ready" && paid.data ? { ...published, ...paid.data } : published),
    [published, paid.state, paid.data]);
  const levelsLocked = Boolean(published.levels_gated) && paid.state !== "ready";
  const bars = fund.bars;
  const setup = fund.primary_setup ?? null;
  const ranges = useMemo(() => RANGES.filter((r) => r.value === "all" || r.value <= bars.length - 15), [bars.length]);
  const [range, setRange] = useState<ChartRange | undefined>(
    () => (setup?.shape ? undefined : ranges.some((r) => r.value === 252) ? 252 : "all"));
  const [layers, setLayers] = useState({ base: true, averages: true, levels: false, vwap: true,
                                         volume: false });
  const zones = useMemo(() => gapZones(fund.levels), [fund.levels]);
  const profile = useMemo(() => chartProfile(fund.levels), [fund.levels]);
  const plan = useMemo(() => planMovingAverages(bars.map((b) => b.close), fund.sma200.slice(-bars.length)),
                       [bars, fund.sma200]);
  const lines = useMemo(() => [...levelLines(fund.levels), ...weekLines(fund.levels)], [fund.levels]);
  const anchor = anchorOf(fund.avwap, "breakout") ?? anchorOf(fund.avwap, "year");
  const vwapLine = useMemo(() => (anchor ? { short: "VWAP", values: anchoredLine(bars, anchor) } : null),
                           [bars, anchor]);
  const flip = (key: keyof typeof layers) => setLayers((held) => ({ ...held, [key]: !held[key] }));

  const toggles = (
    <div className="chart-layers" role="group" aria-label="What the chart draws">
      <span className="label-caps" style={{ color: "var(--text-muted)" }}>Draw</span>
      {setup && (
        <button type="button" aria-pressed={layers.base} onClick={() => flip("base")}>
          <span aria-hidden className="swatch" style={{ borderTop: "2px dashed var(--chart-pivot, var(--warn))" }} />
          Base and pivot
        </button>
      )}
      <button type="button" aria-pressed={layers.averages} onClick={() => flip("averages")}>
        <span aria-hidden className="swatch" style={{ borderTop: "2px solid var(--chart-ma-50)" }} />
        Averages
      </button>
      {(lines.length > 0 || zones.length > 0) && (
        <button type="button" aria-pressed={layers.levels} onClick={() => flip("levels")}>
          <span aria-hidden className="swatch" style={{ borderTop: "2px dotted var(--text-secondary)" }} />
          Levels and gaps <span className="num dim">{lines.length + zones.length}</span>
        </button>
      )}
      {profile && (
        <button type="button" aria-pressed={layers.volume} onClick={() => flip("volume")}>
          <span aria-hidden className="swatch" style={{ borderTop: "4px solid var(--text-muted)" }} />
          Volume by price
        </button>
      )}
      {vwapLine && (
        <button type="button" aria-pressed={layers.vwap} onClick={() => flip("vwap")}>
          <span aria-hidden className="swatch" style={{ borderTop: "2px dashed var(--chart-avwap, var(--text-secondary))" }} />
          {anchor?.anchor === "breakout" ? "Breakout VWAP" : "Year VWAP"}
        </button>
      )}
      <span className="chart-ranges" role="group" aria-label="How much history the chart shows">
        {ranges.map((option) => (
          <button key={option.label} type="button" aria-pressed={range === option.value}
                  onClick={() => setRange(option.value)}>
            {option.label}
          </button>
        ))}
      </span>
    </div>
  );
  const foot = (
    <div className="stack" style={{ gap: "var(--gap-xs)" }}>
      {layers.averages && <MovingAverageKey plan={plan} stacked={setup?.trend?.stacked} />}
      {layers.vwap && anchor && <VwapKey row={anchor} />}
    </div>
  );

  return (
    <div className="stack" style={{ gap: "var(--pad-xl)" }}>
      <div id="chart" style={{ scrollMarginTop: 120 }}>
        {setup ? (
          <StockCard setup={setup} bars={bars} chartHeight="responsive" showHeader={false} strip
                     sharePath="/etfs/"
                     overlays={{ base: layers.base, movingAverages: layers.averages ? plan : null,
                                 levels: layers.levels ? lines : null,
                                 zones: layers.levels ? zones : null,
                                 profile: layers.volume ? profile : null,
                                 anchored: layers.vwap ? vwapLine : null, readout: true, range }}
                     chartHead={toggles} chartFoot={foot} />
        ) : (
          <div className="card stack" style={{ padding: "var(--pad-md)", gap: "var(--gap-sm)" }}>
            {toggles}
            <SetupChart bars={bars} pivot={null} contractions={NONE} breakoutDate={null} flags={NO_FLAGS}
                        symbol={fund.symbol} height="responsive"
                        movingAverages={layers.averages ? plan : null}
                        levels={layers.levels ? lines : null}
                        zones={layers.levels ? zones : null}
                        profile={layers.volume ? profile : null}
                        anchored={layers.vwap ? vwapLine : null}
                        readout range={range} fallback />
            {foot}
          </div>
        )}
      </div>

      {levelsLocked && (paid.state === "loading" ? (
        <p className="caption dim" style={{ margin: 0 }}>Checking your subscription…</p>
      ) : (
        <Locked what={`${fund.symbol}'s support and resistance, its anchored VWAPs and last week's range`} />
      ))}
      {fund.levels !== undefined && (
        <section className="stack" style={{ gap: "var(--gap-sm)" }}>
          <div className="eyebrow">Support and resistance</div>
          <LevelsPanel summary={fund.levels} symbol={fund.symbol} noun="fund"
                       onShow={() => {
                         setLayers((held) => ({ ...held, levels: true }));
                         document.getElementById("chart")?.scrollIntoView({ behavior: "smooth" });
                       }} />
          <TonightLine summary={fund.levels} noun="fund" />
          <PriceMarkers summary={fund.levels} avwap={fund.avwap} noun="fund" />
        </section>
      )}
      {fund.levels?.gaps !== undefined && (
        <section className="stack" style={{ gap: "var(--gap-sm)" }}>
          <div className="eyebrow">Open gaps</div>
          <GapsPanel summary={fund.levels}
                     onShow={() => {
                       setLayers((held) => ({ ...held, levels: true }));
                       document.getElementById("chart")?.scrollIntoView({ behavior: "smooth" });
                     }} />
        </section>
      )}
      {fund.levels?.volume_profile && (
        <section className="stack" style={{ gap: "var(--gap-sm)" }}>
          <div className="eyebrow">Volume by price</div>
          <ShelvesPanel summary={fund.levels}
                        onShow={() => {
                          setLayers((held) => ({ ...held, volume: true }));
                          document.getElementById("chart")?.scrollIntoView({ behavior: "smooth" });
                        }} />
        </section>
      )}

      {setup?.criteria && (
        <section className="stack" style={{ gap: "var(--gap-xs)" }}>
          <div className="eyebrow">What lines up</div>
          <CriteriaMeter criteria={setup.criteria} detailed />
          <p className="caption muted" style={{ margin: 0 }}>
            The stock checks, on the fund&apos;s own prices. The relative-strength check reads its RS
            among the funds, not against stocks.
          </p>
        </section>
      )}
    </div>
  );
}
