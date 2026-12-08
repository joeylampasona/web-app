"use client";

import { useMemo, useState } from "react";
import { MovingAverageKey } from "@/components/MovingAverageKey";
import { type ChartRange, SetupChart } from "@/components/SetupChart";
import { planMovingAverages } from "@/lib/movingAverages";
import type { Bar } from "@/lib/types";

/** A fund's price chart: the stock chart with its averages, and nothing a
 *  fund does not have — no base, no pivot, no earnings. */
const RANGES: { label: string; value: ChartRange }[] = [
  { label: "1M", value: 21 }, { label: "3M", value: 63 }, { label: "6M", value: 126 },
  { label: "1Y", value: 252 }, { label: "All", value: "all" },
];
const NONE: never[] = [];
const NO_FLAGS: string[] = [];

export function EtfChart({ symbol, bars, sma200 }: { symbol: string; bars: Bar[]; sma200: (number | null)[] }) {
  const ranges = useMemo(() => RANGES.filter((r) => r.value === "all" || r.value <= bars.length - 15), [bars.length]);
  const [range, setRange] = useState<ChartRange>(ranges.some((r) => r.value === 252) ? 252 : "all");
  const [averages, setAverages] = useState(true);
  const plan = useMemo(() => planMovingAverages(bars.map((b) => b.close), sma200.slice(-bars.length)),
                       [bars, sma200]);
  return (
    <div className="card stack" style={{ padding: "var(--pad-md)", gap: "var(--gap-sm)" }}>
      <div className="chart-layers" role="group" aria-label="What the chart draws">
        <span className="label-caps" style={{ color: "var(--text-muted)" }}>Draw</span>
        <button type="button" aria-pressed={averages} onClick={() => setAverages((v) => !v)}>
          <span aria-hidden className="swatch" style={{ borderTop: "2px solid var(--chart-ma-50)" }} />
          Averages
        </button>
        <span className="chart-ranges" role="group" aria-label="How much history the chart shows">
          {ranges.map((option) => (
            <button key={option.label} type="button" aria-pressed={range === option.value}
                    onClick={() => setRange(option.value)}>
              {option.label}
            </button>
          ))}
        </span>
      </div>
      <SetupChart bars={bars} pivot={null} contractions={NONE} breakoutDate={null} flags={NO_FLAGS}
                  symbol={symbol} height="responsive" movingAverages={averages ? plan : null}
                  readout range={range} fallback />
      {averages && <MovingAverageKey plan={plan} />}
    </div>
  );
}
