"use client";

import type { ChartEvent } from "@/lib/chartEvents";
import type { ConePoint } from "@/lib/cone";
import { useCallback, useRef } from "react";
import type { Bar, Setup } from "@/lib/types";
import type { MaPlan } from "@/lib/movingAverages";
import { useLazyBars } from "@/lib/useBars";
import { copy } from "@/lib/copy";
import {
  change, decimal, longDate, price, ratio, rsText, shortDate, signed, tone, volume,
} from "@/lib/format";
import { EarningsBadge, FlagBadge, NightsBadge, QuadrantBadge, SignalBadges, StageBadge } from "./Badges";
import { CriteriaMeter } from "./CriteriaMeter";
import { MetricTile } from "./MetricRow";
import { PriceChange } from "./PriceChange";
import { DelayedGap } from "./DelayedGap";
import { type ChartLevel, type ChartRange, MIN_CHART_HEIGHT, type ChartProfile,
         type ChartRsLine, type ChartZone, type ChartAnchored, SetupChart } from "./SetupChart";
import { ShareButton } from "./ShareButton";
import { TickerLink } from "./StockDrawer";
import { WatchStar } from "./WatchStar";

// Stable empties: a fresh array each render would rebuild the chart each render.
const NO_BASES: Setup["bases"] = [];
const NO_FLAGS: string[] = [];

/**
 * Every surface on this site is a list of these. The metric rows swap on the
 * breakouts view; everything else is identical wherever the card appears.
 */
export function StockCard({
  setup, bars, variant = "setup", chartHeight = 210, showHeader = true,
  overlays, chartHead, chartFoot, strip = false, sharePath,
}: {
  /** The page a shared card links to. A stock's page unless told otherwise. */
  sharePath?: string;
  setup: Setup;
  /** Passed only for the handful of cards above the fold. The rest fetch their
   *  own chart when they come into view — see lib/useBars. */
  bars?: Bar[];
  variant?: "setup" | "breakout";
  /** Cards in a list keep the fixed height that makes the list scroll evenly.
   *  The one card on a stock's own page sizes itself to the width it has. */
  chartHeight?: number | "responsive";
  /** Off on a stock's own page, whose header already carries the name and
   *  the price; printing them again on the card below was a repeat. */
  showHeader?: boolean;
  /** The stock page's one chart: the base, the averages and the levels drawn
   *  together, each switched by the controls passed as `chartHead`. Cards in a
   *  list pass none of these and draw the base alone. */
  overlays?: { base: boolean; movingAverages?: MaPlan | null; levels?: ChartLevel[] | null;
               /** The options' one-standard-deviation cone past the last bar. */
               cone?: ConePoint[] | null;
               /** What happened at the company, as letters at their bars. */
               events?: ChartEvent[] | null;
               /** Open gaps, volume by price and the relative strength line. */
               zones?: ChartZone[] | null;
               profile?: ChartProfile | null;
               rsLine?: ChartRsLine | null;
               /** The session under the crosshair, spelled out above the chart.
                *  It takes the place of the card's own one-line bar. */
               readout?: boolean;
               /** How much history the chart opens on. */
               range?: ChartRange;
               /** An anchored VWAP, on the stock's own page. */
               anchored?: ChartAnchored | null; };
  chartHead?: React.ReactNode;
  chartFoot?: React.ReactNode;
  /** The six readings as one ruled strip rather than a block of tiles. */
  strip?: boolean;
}) {
  const ohlc = setup.ohlc;
  const base = overlays?.base ?? true;
  const lazy = useLazyBars(setup.symbol, !bars);
  const drawn = bars ?? lazy.bars;
  // Eager cards (above the fold) always draw. The rest draw only while they
  // are near the viewport, so the page never holds hundreds of live charts.
  const show = bars ? true : lazy.visible;
  const rows = variant === "breakout" ? breakoutRows(setup) : setupRows(setup);
  // Heavy volume, a decisive close and a real gain, all in the last session.
  const fired = Boolean(setup.ignition?.fired);

  // The chart hands its canvas up so Share can put the real thing in the image
  // rather than redrawing an approximation of it.
  const chartRef = useRef<(() => HTMLCanvasElement | null) | null>(null);
  const handleChartReady = useCallback(
    (screenshot: (() => HTMLCanvasElement | null) | null) => {
      chartRef.current = screenshot;
    }, []);

  return (
    <article
      className="card stack"
      style={{
        gap: "var(--gap-md)",
        // A steady edge, not an animation. The data behind it is the session
        // that just closed and will not change until tomorrow, so a pulsing
        // "live" effect would be claiming something the site cannot do. It is
        // also the accessible choice: a flashing element is a problem for some
        // readers and this one would be on screen for as long as the page is.
        ...(fired ? {
          borderColor: "var(--brand-ink)",
          boxShadow: "0 0 0 1px var(--brand-muted), 0 0 18px -6px var(--brand)",
        } : null),
      }}
    >
      {fired && setup.ignition && (
        <div
          className="row caption"
          style={{ gap: "var(--gap-xs)", alignItems: "center",
                   color: "var(--brand-ink)" }}
        >
          <span aria-hidden style={{
            width: 6, height: 6, borderRadius: "50%",
            background: "var(--brand)", flexShrink: 0,
          }} />
          <span>
            Ignition · {setup.ignition.rvol.toFixed(1)}&#215; volume,
            {" "}closed {Math.round(setup.ignition.close_in_range * 100)}% up its range
          </span>
        </div>
      )}
      {showHeader && (
      <header className="between" style={{ alignItems: "flex-start" }}>
        <div className="grow">
          <div className="row">
            <TickerLink symbol={setup.symbol} className="card-name">
              {setup.name}
            </TickerLink>
            <WatchStar symbol={setup.symbol} />
          </div>
          <div className="num dim footnote">{setup.symbol}</div>
        </div>
        <div style={{ textAlign: "right" }}>
          <div className="num" style={{ fontSize: 18, fontWeight: 600, lineHeight: 1.1 }}>
            {price(setup.close)}
          </div>
          <PriceChange value={ohlc?.change_pct} />
        </div>
      </header>
      )}

      {/* One line. The close and the day's change are in the header above,
          so this carries only the rest of the bar. */}
      {!overlays?.readout && (
      <div className="caption num dim">
        {shortDate(ohlc?.date)}
        {"  "}O {decimal(ohlc?.open)}
        {"  "}H {decimal(ohlc?.high)}
        {"  "}L {decimal(ohlc?.low)}
        {"  "}Vol {volume(setup.volume)}
      </div>
      )}

      {chartHead}
      {/* Holds the card's height steady whether or not the chart is mounted, so
          the list does not jump about as charts appear and are torn down. */}
      <div ref={lazy.ref} style={{
        minHeight: chartHeight === "responsive" ? MIN_CHART_HEIGHT : chartHeight,
      }}>
        {show && drawn && drawn.length > 0 && (
        <SetupChart
          bars={drawn}
          pivot={base ? setup.pivot : null}
          contractions={base ? setup.bases : NO_BASES}
          breakoutDate={base ? setup.breakout_date : null}
          flags={base ? setup.flags : NO_FLAGS}
          symbol={setup.symbol}
          height={chartHeight}
          onReady={handleChartReady}
          shape={base ? setup.shape : null}
          movingAverages={overlays?.movingAverages}
          levels={overlays?.levels}
          cone={overlays?.cone}
          events={overlays?.events}
          zones={overlays?.zones}
          profile={overlays?.profile}
          rsLine={overlays?.rsLine}
          anchored={overlays?.anchored}
          readout={overlays?.readout}
          range={overlays?.range}
          fallback={Boolean(overlays?.readout)}
        />
        )}
      </div>
      {chartFoot}

      <div className={strip ? "metric-grid metric-grid--strip" : "metric-grid"}>
        {rows.map((row) => (
          <MetricTile key={row.label} {...row} />
        ))}
      </div>

      <div className="row wrap" style={{ gap: "var(--gap-sm)" }}>
        {setup.flags.map((flag) => (
          <FlagBadge key={flag} flag={flag} />
        ))}
        {setup.catalysts?.earnings_within_7d &&
          setup.catalysts.days_until_earnings !== null && (
            <EarningsBadge days={setup.catalysts.days_until_earnings} />
          )}
        <StageBadge stage={setup.stage} />
        <NightsBadge nights={setup.nights} />
        {/* A long setup only: the tones are written for one. */}
        {setup.direction !== "short" && <SignalBadges signals={setup.signals} />}
        <CriteriaMeter criteria={setup.criteria} />
      </div>

      {setup.prior_breakout && (
        <div
          className="footnote"
          style={{
            border: "0.5px solid var(--border)",
            borderRadius: "var(--radius)",
            padding: "var(--pad-sm) var(--pad-md)",
            color: "var(--text-secondary)",
          }}
        >
          Previous breakout {setup.prior_breakout.reason}{" "}
          <span className={`num ${tone(setup.prior_breakout.outcome_pct)}`}>
            {change(setup.prior_breakout.outcome_pct)}
          </span>{" "}
          in {setup.prior_breakout.month}
        </div>
      )}

      <footer className="between">
        <ShareButton
          pathBase={sharePath}
          symbol={setup.symbol}
          name={setup.name}
          close={setup.close}
          changePct={ohlc?.change_pct ?? null}
          stage={setup.stage}
          rs={setup.rs_rating}
          rows={rows.map((row) => ({
            label: row.label,
            value: typeof row.share === "string" ? row.share : String(row.value),
            tone: row.tone,
          }))}
          getChart={() => chartRef.current?.() ?? null}
          text={`${setup.symbol} — ${setup.stage.replace("_", " ")}, pivot ${price(
            setup.pivot,
          )}, RS ${rsText(setup.rs_rating)}`}
        />
        <QuadrantBadge quadrant={setup.quadrant} />
      </footer>
    </article>
  );
}

function setupRows(setup: Setup) {
  return [
    { label: "RS rating", short: "RS", value: rsText(setup.rs_rating), help: copy("metric.rs_rating") },
    {
      label: "Now vs pivot (%)", short: "vs pivot",
      // The one figure on the card that goes stale during the session, and
      // the one the screen is about. Falls back to the published close when
      // there is no quote.
      value: (
        <DelayedGap symbol={setup.symbol} pivot={setup.pivot}
                    published={setup.now_vs_pivot_pct} />
      ),
      // A shared image is a still of a moment, and it outlives the quote that
      // would have been in it. It carries the close, which stays true.
      share: signed(setup.now_vs_pivot_pct),
      help: copy("metric.now_vs_pivot"),
      tone: tone(setup.now_vs_pivot_pct),
    },
    {
      label: "Tightening (ATR ratio)", short: "Tightening",
      value: ratio(setup.tightening_atr_ratio),
      help: copy("metric.tightening"),
    },
    {
      label: "Volume dry-up", short: "Dry-up",
      value: ratio(setup.volume_dryup_ratio),
      help: copy("metric.volume_dryup"),
    },
    {
      label: "Up/down volume, net", short: "Up/down vol",
      value: decimal(setup.up_down_volume_net),
      help: copy("metric.up_down_volume"),
      tone: tone(setup.up_down_volume_net),
    },
    {
      label: "From 52-week high", short: "From high",
      value: setup.from_52w_high_pct === null ? "—" : `${setup.from_52w_high_pct.toFixed(0)}%`,
      help: copy("metric.from_52w_high"),
    },
  ];
}

function breakoutRows(setup: Setup) {
  const m = setup.breakout_metrics ?? {};
  return [
    {
      label: "Breakout-day gain", short: "Breakout day",
      value: signed(m.breakout_day_gain_pct ?? null),
      help: copy("metric.breakout_day_gain"),
      tone: tone(m.breakout_day_gain_pct ?? null),
    },
    {
      label: "1-day gain", short: "1-day",
      value: signed(m.one_day_gain_pct ?? null),
      help: copy("metric.one_day_gain"),
      tone: tone(m.one_day_gain_pct ?? null),
    },
    {
      label: "Now vs pivot (%)", short: "vs pivot",
      // The one figure on the card that goes stale during the session, and
      // the one the screen is about. Falls back to the published close when
      // there is no quote.
      value: (
        <DelayedGap symbol={setup.symbol} pivot={setup.pivot}
                    published={setup.now_vs_pivot_pct} />
      ),
      // A shared image is a still of a moment, and it outlives the quote that
      // would have been in it. It carries the close, which stays true.
      share: signed(setup.now_vs_pivot_pct),
      help: copy("metric.now_vs_pivot"),
      tone: tone(setup.now_vs_pivot_pct),
    },
    {
      label: "Breakout volume vs normal day", short: "Volume ×",
      value: ratio(m.breakout_volume_multiple ?? null),
      help: copy("metric.breakout_volume"),
    },
    {
      label: "Breakout close in range", short: "Close in range",
      value: decimal(m.close_in_range ?? null),
      help: copy("metric.close_in_range"),
    },
    { label: "RS rating", short: "RS", value: rsText(setup.rs_rating), help: copy("metric.rs_rating") },
    {
      label: "Price vs 50-MA", short: "vs 50-day",
      value: signed(m.price_vs_50ma_pct ?? setup.price_vs_50ma_pct),
      help: copy("metric.price_vs_50ma"),
      tone: tone(m.price_vs_50ma_pct ?? setup.price_vs_50ma_pct),
    },
  ];
}
