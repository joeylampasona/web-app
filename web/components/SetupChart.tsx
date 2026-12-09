"use client";

import type { ChartEvent } from "@/lib/chartEvents";
import type { ConePoint } from "@/lib/cone";
import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import type { Contraction, Bar } from "@/lib/types";
import type { MaPlan } from "@/lib/movingAverages";
import type { ShapeGeometry } from "@/lib/types";

/**
 * The chart semantics are constant across every chart on the site: a dashed
 * amber pivot with its price at the left edge, dashed grey boxes on prior
 * contractions each labelled with its duration in weeks, a filled amber box on
 * the current base, a gain triangle on a confirmed breakout, a warn flag at a
 * failed poke, and a volume histogram tinted by direction underneath.
 *
 * A reader learns what the dashed amber line means once and never relearns it.
 *
 * A stock with no setup passes pivot null and no contractions, and gets the
 * same chart without the overlays that would be a lie on it: no pivot line,
 * because it has no pivot. The price and volume are the price and volume
 * either way, and a searched stock deserves to see them.
 */

export type ChartLevel = {
  price: number; touches: number; side: "support" | "resistance" | "other";
  /** Printed on the line in place of the touch count: last week's high and
   *  low are not three-touch levels and have no count to show. */
  label?: string;
};

/** An anchored VWAP for the chart: aligned to its bars, null before the anchor. */
export type ChartAnchored = {
  /** A few letters for the crosshair line. */
  short: string;
  values: (number | null)[];
};

type Box = { from: string; to: string; top: number; bottom: number; label?: string };

/** A gap the price has not been back to: a band from the day it opened to
 *  the right edge. An unfilled gap up sits under the price, a gap down over. */
export type ChartZone = { from: string; top: number; bottom: number; direction: "up" | "down" };

/** Volume by price, approximated from daily bars: one share a bin, lowest
 *  price first, with the bands that stand out. */
export type ChartProfile = {
  low: number; step: number; shares: number[];
  shelves: { low: number; high: number }[];
};

/** The stock against the S&P 500: one value a bar, and the sessions the
 *  line closed at a year's high. */
export type ChartRsLine = { values: (number | null)[]; highs: string[] };

/** A chart asked to size itself picks a height from its own width, held
 *  between these so it stays readable on a phone and does not run off the
 *  bottom of a laptop screen. Rounded to a step so a slow drag across a few
 *  hundred pixels does not rebuild the chart at every intermediate width. */
const RESPONSIVE = { ratio: 0.52, min: 260, max: 460, step: 20 } as const;

/** The stock page is server-rendered, where a layout effect has nothing to
 *  measure and React rightly complains about one. Measuring before paint still
 *  matters in the browser, so the hook is chosen per environment. */
const useMeasureEffect = typeof window === "undefined" ? useEffect : useLayoutEffect;

/** What a responsive chart reserves before it has measured itself. */
export const MIN_CHART_HEIGHT = RESPONSIVE.min;

/** How much of the history a chart opens on: a number of trailing sessions,
 *  or everything it was given. */
export type ChartRange = number | "all";

/** Sessions of empty space kept to the right of the last bar. */
const RIGHT_OFFSET = 4;

type RangeTarget = {
  timeScale(): {
    fitContent(): void;
    setVisibleLogicalRange(range: { from: number; to: number }): void;
  };
};

function showRange(chart: RangeTarget, count: number, range: ChartRange, ahead = 0): void {
  if (range === "all" || range >= count) {
    chart.timeScale().fitContent();
    return;
  }
  chart.timeScale().setVisibleLogicalRange({
    from: count - range - 0.5, to: count - 1 + RIGHT_OFFSET + ahead,
  });
}

/** The crosshair's time, back as the ISO date the bars are keyed by. The
 *  library hands back whatever shape it was given, and has changed its mind
 *  about that between versions, so all three are read. */
function isoDate(time: unknown): string | null {
  if (typeof time === "string") return time.slice(0, 10);
  if (typeof time === "number") return new Date(time * 1000).toISOString().slice(0, 10);
  if (time && typeof time === "object" && "year" in time) {
    const t = time as { year: number; month: number; day: number };
    return `${t.year}-${String(t.month).padStart(2, "0")}-${String(t.day).padStart(2, "0")}`;
  }
  return null;
}

const READOUT_DATE = new Intl.DateTimeFormat("en-US", {
  month: "short", day: "numeric", year: "numeric", timeZone: "UTC",
});

function compactVolume(value: number): string {
  if (value >= 1e9) return `${(value / 1e9).toFixed(2)}B`;
  if (value >= 1e6) return `${(value / 1e6).toFixed(2)}M`;
  if (value >= 1e3) return `${(value / 1e3).toFixed(0)}K`;
  return String(Math.round(value));
}

/** One session, spelled out: the line a reader gets under the crosshair. It
 *  shows the last session when nothing is pointed at, so it is never empty
 *  and the chart beneath it never moves. */
function Readout({ bar, previous, pointed, anchored }: {
  bar: Bar; previous: Bar | undefined; pointed: boolean;
  /** The anchored line's value on this session, when one is drawn. */
  anchored?: { short: string; value: number | null } | null;
}) {
  const change = previous && previous.close > 0
    ? 100 * (bar.close / previous.close - 1) : null;
  return (
    <div className="chart-readout num" aria-live="off">
      <span className={pointed ? undefined : "dim"}>
        {READOUT_DATE.format(new Date(`${bar.time.slice(0, 10)}T00:00:00Z`))}
      </span>
      <span><i>O</i> {bar.open.toFixed(2)}</span>
      <span><i>H</i> {bar.high.toFixed(2)}</span>
      <span><i>L</i> {bar.low.toFixed(2)}</span>
      <span><i>C</i> {bar.close.toFixed(2)}</span>
      {change !== null && (
        <span style={{ color: change >= 0 ? "var(--gain)" : "var(--loss)" }}>
          {change >= 0 ? "+" : ""}{change.toFixed(2)}%
        </span>
      )}
      <span><i>Vol</i> {compactVolume(bar.volume)}</span>
      {anchored && anchored.value !== null && (
        <span><i>{anchored.short}</i> {anchored.value.toFixed(2)}</span>
      )}
    </div>
  );
}

/**
 * The closes as one line, drawn by the server. It is what a reader sees
 * before the chart library has loaded, and all a reader without JavaScript
 * ever sees: the shape of the price, with none of the overlays, which is
 * better than a blank box the height of a chart.
 */
export function ChartFallback({ bars, height }: { bars: Bar[]; height: number }) {
  if (bars.length < 2) return null;
  const closes = bars.map((b) => b.close);
  const low = Math.min(...closes);
  const high = Math.max(...closes);
  const span = high - low || 1;
  const points = closes
    .map((close, i) => `${((i / (closes.length - 1)) * 1000).toFixed(1)},`
      + `${(8 + (1 - (close - low) / span) * 84).toFixed(1)}`)
    .join(" ");
  return (
    <svg className="chart-fallback" viewBox="0 0 1000 100" preserveAspectRatio="none"
         width="100%" height={height} aria-hidden>
      <polyline points={points} fill="none" stroke="var(--text-muted)" strokeWidth={1.25}
                vectorEffect="non-scaling-stroke" />
    </svg>
  );
}

function heightFor(width: number): number {
  const raw = Math.min(RESPONSIVE.max, Math.max(RESPONSIVE.min, width * RESPONSIVE.ratio));
  return Math.round(raw / RESPONSIVE.step) * RESPONSIVE.step;
}

// Colours are read from the tokens at paint time, so no component ever writes
// a colour down. A missing token fails visibly rather than silently picking
// some other colour.
function token(name: string, fallback = "transparent"): string {
  if (typeof window === "undefined") return fallback;
  const value = getComputedStyle(document.documentElement).getPropertyValue(name);
  return value.trim() || fallback;
}

export function SetupChart({
  bars, pivot, contractions, breakoutDate, flags, symbol, height = 210, onReady,
  movingAverages, shape, levels, anchored, readout = false, range, fallback = false, cone, events,
  zones, profile, rsLine,
}: {
  bars: Bar[];
  /** Null when the stock is not on a screen: there is no pivot to draw. */
  pivot: number | null;
  contractions: Contraction[];
  breakoutDate: string | null;
  flags: string[];
  symbol: string;
  /** A number fixes the height. "responsive" sizes the chart from its own
   *  width, which is what a page given over to a single stock wants. */
  height?: number | "responsive";
  /** Hands back a screenshot function so a card can put the chart in an image. */
  onReady?: (screenshot: (() => HTMLCanvasElement | null) | null) => void;
  /** Which averages to draw, decided by `planMovingAverages` so this chart and
   *  the key beneath it cannot disagree about what is on screen. Card charts
   *  leave it out and stay as they were — four extra lines on a chart the size
   *  of a business card is noise. */
  movingAverages?: MaPlan | null;
  /** The fitted formation, on the shape screens only. Draws the two
   *  trendlines and marks the swings they were fitted through, so the reader
   *  can see the structure the screen claims rather than take it on trust. */
  shape?: ShapeGeometry | null;
  /** Three-touch support and resistance, drawn dotted with their touch
   *  counts. Only the stock page's levels chart passes these. */
  levels?: ChartLevel[] | null;
  /** An anchored VWAP, one value a bar and null before its anchor. Drawn as
   *  a long-dashed line in the page's own ink: every colour on this chart
   *  already means something, and a dash is not a moving average. */
  anchored?: ChartAnchored | null;
  /** A line above the chart giving the session under the crosshair: date,
   *  open, high, low, close, the change on the day and the volume. The
   *  stock's own page asks for it; a card the size of a business card does
   *  not have the room. */
  readout?: boolean;
  /** How much history to open on. Left out, the chart frames its formation
   *  if it has one and otherwise shows every bar, as it always has.
   *  Changing it moves the view without rebuilding the chart. */
  range?: ChartRange;
  /** Draw the closes as a plain line until the chart is ready. */
  fallback?: boolean;
  /** The move the options price, one standard deviation either way from the
   *  last close, a point a weekday ahead (lib/cone.ts). Drawn as two thin
   *  dotted lines past the last bar. */
  cone?: ConePoint[] | null;
  /** What happened at the company, a letter at the bar it happened on
   *  (lib/chartEvents.ts): earnings, insider and Congress trades, filings,
   *  buybacks. Only the stock's own page passes these. */
  events?: ChartEvent[] | null;
  /** Open gaps, shaded from the day each opened to the right edge. */
  zones?: ChartZone[] | null;
  /** Volume by price, drawn as bars from the left edge. */
  profile?: ChartProfile | null;
  /** The relative strength line, in its own band between the price and the
   *  volume, with a dot on each session it closed at a year's high. */
  rsLine?: ChartRsLine | null;
}) {
  const container = useRef<HTMLDivElement>(null);
  const chartHandle = useRef<RangeTarget | null>(null);
  const rangeRef = useRef(range);
  rangeRef.current = range;
  const ahead = cone?.length ?? 0;
  const aheadRef = useRef(ahead);
  aheadRef.current = ahead;
  const [ready, setReady] = useState(false);
  const [pointed, setPointed] = useState<number | null>(null);
  useEffect(() => {
    if (range !== undefined && chartHandle.current) {
      showRange(chartHandle.current, bars.length, range, ahead);
    }
  }, [range, bars.length, ahead]);
  const [measured, setMeasured] = useState<number | null>(null);
  const responsive = height === "responsive";
  const drawnHeight = responsive ? (measured ?? RESPONSIVE.min) : height;

  // Measured before paint, so a responsive chart is built once at the right
  // size rather than built small and then rebuilt.
  useMeasureEffect(() => {
    if (!responsive) return;
    const element = container.current;
    if (!element) return;
    const apply = () => setMeasured(heightFor(element.clientWidth));
    apply();
    const observer = new ResizeObserver(apply);
    observer.observe(element);
    return () => observer.disconnect();
  }, [responsive]);
  const [overlay, setOverlay] = useState<{
    boxes: (Box & { x1: number; x2: number; y1: number; y2: number })[];
    /** The swings the formation's lines were fitted through, already in pixels.
     *  Drawn here rather than as chart markers because the library's markers
     *  come at one fixed size, which on a card this small is a dot bigger than
     *  the candles it is annotating. */
    swings: { x: number; y: number; side: "upper" | "lower" }[];
    zones: { x1: number; x2: number; y1: number; y2: number; direction: "up" | "down" }[];
    bins: { y1: number; y2: number; width: number; shelf: boolean }[];
    width: number;
  }>({ boxes: [], swings: [], zones: [], bins: [], width: 0 });

  const boxes = useMemo<Box[]>(() => {
    if (!contractions.length || pivot === null) return [];
    const base: Box = {
      from: contractions[0].start,
      to: contractions[contractions.length - 1].end,
      top: pivot,
      bottom: Math.min(...contractions.map((c) => c.low)),
      label: "current base",
    };
    const priors: Box[] = contractions.slice(0, -1).map((c) => ({
      from: c.start, to: c.end, top: c.high, bottom: c.low,
      label: `${c.weeks.toFixed(1)}w`,
    }));
    return [base, ...priors];
  }, [contractions, pivot]);

  useEffect(() => {
    const element = container.current;
    if (!element || bars.length === 0) return;
    let disposed = false;
    let cleanup = () => {};

    (async () => {
      const lw = await import("lightweight-charts");
      if (disposed || !container.current) return;

      const chart = lw.createChart(element, {
        height: drawnHeight,
        layout: {
          background: { color: "transparent" },
          textColor: token("--chart-axis"),
          fontFamily: token("--font-mono", "monospace"),
          fontSize: 10,
        },
        grid: {
          vertLines: { color: token("--chart-grid") },
          horzLines: { color: token("--chart-grid") },
        },
        // With the RS line on, the price gives up a band to it: price on
        // top, the line under it, volume at the foot.
        rightPriceScale: { borderColor: token("--border"),
                           scaleMargins: { top: 0.08, bottom: rsLine ? 0.44 : 0.32 } },
        timeScale: { borderColor: token("--border"), rightOffset: 4, fixLeftEdge: true },
        crosshair: { mode: lw.CrosshairMode.Normal },
        handleScale: { axisPressedMouseMove: false },
        // A finger dragged up or down over a chart is scrolling the page.
        // Left on, the chart keeps the gesture and a phone reader is stuck
        // on it until they find a margin to scroll by. Sideways still pans.
        handleScroll: { vertTouchDrag: false },
        // Pinned rather than taken from navigator.language. A browser whose
        // language string Intl rejects (a POSIX locale such as
        // "en-US@posix" is one) makes the library throw while formatting
        // the axis, and the chart is left blank.
        localization: { locale: "en-US" },
      });

      const candles = chart.addCandlestickSeries({
        upColor: token("--gain"), downColor: token("--loss"),
        wickUpColor: token("--gain"), wickDownColor: token("--loss"),
        borderVisible: false,
      });
      candles.setData(
        bars.map((b) => ({
          time: b.time, open: b.open, high: b.high, low: b.low, close: b.close,
        })) as never,
      );

      const volumes = chart.addHistogramSeries({
        priceScaleId: "volume",
        priceFormat: { type: "volume" },
      });
      chart.priceScale("volume").applyOptions({ scaleMargins: { top: rsLine ? 0.82 : 0.76, bottom: 0 } });
      volumes.setData(
        bars.map((b, i) => ({
          time: b.time,
          value: b.volume,
          color: i > 0 && b.close < bars[i - 1].close
            ? token("--chart-vol-down")
            : token("--chart-vol-up"),
        })) as never,
      );

      if (rsLine) {
        const points = bars
          .map((b, i) => ({ time: b.time, value: rsLine.values[i] }))
          .filter((p) => p.value !== null && p.value !== undefined);
        if (points.length >= 2) {
          const line = chart.addLineSeries({
            priceScaleId: "rs",
            color: token("--chart-rs", token("--brand")),
            lineWidth: 2,
            priceLineVisible: false,
            lastValueVisible: false,
            crosshairMarkerVisible: false,
          });
          chart.priceScale("rs").applyOptions({ scaleMargins: { top: 0.6, bottom: 0.22 } });
          line.setData(points as never);
          const drawn = new Set(points.map((p) => p.time));
          const dots = rsLine.highs.filter((day) => drawn.has(day)).map((day) => ({
            time: day, position: "inBar", color: token("--chart-rs", token("--brand")),
            shape: "circle", size: 1,
          }));
          if (dots.length) line.setMarkers(dots as never);
        }
      }

      // Moving averages. The plan is already in slowest-first order, so a fast
      // line crossing a slow one is drawn on top of it rather than hidden
      // underneath, and each line is heavier as its window lengthens.
      for (const { window, values, weight } of movingAverages?.drawn ?? []) {
        const points = bars
          .map((b, i) => ({ time: b.time, value: values[i] }))
          .filter((p) => p.value !== null && p.value !== undefined);
        if (points.length < 2) continue;
        const line = chart.addLineSeries({
          color: token(`--chart-ma-${window}`),
          lineWidth: weight,
          priceLineVisible: false,
          lastValueVisible: false,
          crosshairMarkerVisible: false,
        });
        line.setData(points as never);
      }

      if (anchored) {
        const points = bars
          .map((b, i) => ({ time: b.time, value: anchored.values[i] }))
          .filter((p) => p.value !== null && p.value !== undefined);
        if (points.length >= 2) {
          const line = chart.addLineSeries({
            color: token("--chart-avwap", token("--text-secondary")),
            lineWidth: 2,
            lineStyle: lw.LineStyle.LargeDashed,
            priceLineVisible: false,
            lastValueVisible: false,
            crosshairMarkerVisible: false,
          });
          line.setData(points as never);
        }
      }

      if (cone && cone.length && bars.length) {
        const last = bars[bars.length - 1];
        for (const edge of ["upper", "lower"] as const) {
          const series = chart.addLineSeries({
            color: token("--text-muted"),
            lineWidth: 1,
            lineStyle: lw.LineStyle.Dotted,
            priceLineVisible: false,
            lastValueVisible: false,
            crosshairMarkerVisible: false,
          });
          series.setData([{ time: last.time, value: last.close },
            ...cone.map((p) => ({ time: p.time, value: p[edge] }))] as never);
        }
      }

      for (const level of levels ?? []) {
        candles.createPriceLine({
          price: level.price,
          color: level.side === "support" ? token("--gain")
            : level.side === "resistance" ? token("--loss")
              : token("--chart-prior-base"),
          lineWidth: level.side === "other" ? 1 : 2,
          lineStyle: lw.LineStyle.Dotted,
          axisLabelVisible: level.side !== "other",
          title: level.label ?? `${level.touches}×`,
        });
      }

      if (pivot !== null) {
        candles.createPriceLine({
          price: pivot,
          color: token("--chart-pivot"),
          lineWidth: 1,
          lineStyle: lw.LineStyle.Dashed,
          axisLabelVisible: true,
          title: "pivot",
        });
      }

      // The formation itself. Two straight segments between the endpoints the
      // publisher computed, never refitted here: the browser has the same
      // bars but not the same swing detection, and a second opinion about
      // where the line goes is exactly how an overlay ends up not touching
      // the highs it claims to be drawn through.
      if (shape?.lines) {
        const boundary = shape.direction === "short"
          ? token("--loss") : token("--gain");
        for (const side of ["upper", "lower"] as const) {
          const line = shape.lines[side];
          if (!line) continue;
          // The line that the break happens through is the one that matters,
          // so it is drawn solid and the other dashed. For a long shape that
          // is the ceiling; for a short one, the floor.
          const isBoundary = shape.direction === "short"
            ? side === "lower" : side === "upper";
          const series = chart.addLineSeries({
            color: isBoundary ? boundary : token("--text-muted"),
            lineWidth: isBoundary ? 2 : 1,
            lineStyle: isBoundary ? lw.LineStyle.Solid : lw.LineStyle.Dashed,
            priceLineVisible: false,
            lastValueVisible: false,
            crosshairMarkerVisible: false,
          });
          series.setData([
            { time: line.from.date, value: line.from.price },
            { time: line.to.date, value: line.to.price },
          ] as never);
        }
      }

      const markers: { time: string; position: string; color: string; shape: string; text: string }[] = [];

      if (breakoutDate && bars.some((b) => b.time === breakoutDate)) {
        markers.push({
          time: breakoutDate, position: "aboveBar", color: token("--gain"),
          shape: "arrowUp", text: "breakout",
        });
      }
      if (flags.includes("failed_poke") && pivot !== null) {
        const poke = [...bars].reverse().find((b) => b.high > pivot && b.close <= pivot);
        if (poke) {
          markers.push({
            time: poke.time, position: "aboveBar", color: token("--warn"),
            shape: "circle", text: "⚑",
          });
        }
      }
      const tones = { gain: "--gain", warn: "--warn", loss: "--loss", plain: "--text-secondary" };
      for (const event of events ?? []) {
        markers.push({
          time: event.time, position: event.above ? "aboveBar" : "belowBar",
          color: token(tones[event.tone]), shape: "circle", text: event.letter,
        });
      }
      // lightweight-charts requires markers in ascending time order and
      // silently drops the whole set otherwise, which is how an overlay
      // disappears without any error to explain it.
      if (markers.length) {
        markers.sort((a, b) => (a.time < b.time ? -1 : a.time > b.time ? 1 : 0));
        candles.setMarkers(markers as never);
      }

      // Frame the formation when there is one. fitContent shows every bar
      // passed in, which for a four-session flag means the thing the chart
      // exists to show occupies the last few pixels and is unreadable. The
      // window is padded generously to the left so the move the formation is
      // a pause in stays on screen — a flag without its pole is just a gap.
      const framed = (() => {
        if (!shape?.lines?.upper) return false;
        const startIdx = bars.findIndex((b) => b.time === shape.lines!.upper!.from.date);
        if (startIdx < 0) return false;
        const span = bars.length - startIdx;
        const from = bars[Math.max(0, startIdx - Math.max(20, span * 2))];
        if (!from) return false;
        try {
          chart.timeScale().setVisibleRange({
            from: from.time as never, to: bars[bars.length - 1].time as never,
          });
          return true;
        } catch {
          return false;
        }
      })();
      if (rangeRef.current !== undefined) {
        showRange(chart, bars.length, rangeRef.current, aheadRef.current);
      }
      else if (!framed) chart.timeScale().fitContent();
      chartHandle.current = chart;
      setReady(true);

      const indexOf = new Map(bars.map((b, i) => [b.time.slice(0, 10), i]));
      const onCrosshair = (param: { time?: unknown }) => {
        const date = isoDate(param.time);
        const index = date === null ? undefined : indexOf.get(date);
        setPointed(index === undefined ? null : index);
      };
      if (readout) chart.subscribeCrosshairMove(onCrosshair as never);

      onReady?.(() => {
        try {
          return chart.takeScreenshot();
        } catch {
          return null;
        }
      });

      const project = () => {
        const width = element.clientWidth;
        const scale = chart.timeScale();
        const projected = boxes
          .map((box) => {
            const x1 = scale.timeToCoordinate(box.from as never);
            const x2 = scale.timeToCoordinate(box.to as never);
            const y1 = candles.priceToCoordinate(box.top);
            const y2 = candles.priceToCoordinate(box.bottom);
            if (x1 === null || x2 === null || y1 === null || y2 === null) return null;
            return { ...box, x1, x2, y1, y2 };
          })
          .filter(Boolean) as (Box & { x1: number; x2: number; y1: number; y2: number })[];

        const swings: { x: number; y: number; side: "upper" | "lower" }[] = [];
        for (const side of ["upper", "lower"] as const) {
          for (const point of shape?.lines?.[side]?.touches ?? []) {
            const x = scale.timeToCoordinate(point.date as never);
            const y = candles.priceToCoordinate(point.price);
            if (x === null || y === null) continue;
            swings.push({ x, y, side });
          }
        }
        const edge = scale.width();
        const gapBands = (zones ?? []).map((zone) => {
          const start = scale.timeToCoordinate(zone.from as never);
          const y1 = candles.priceToCoordinate(zone.top);
          const y2 = candles.priceToCoordinate(zone.bottom);
          if (y1 === null || y2 === null) return null;
          // A gap older than the first bar here starts at the left edge.
          return { x1: Math.max(0, start ?? 0), x2: edge, y1, y2, direction: zone.direction };
        }).filter(Boolean) as { x1: number; x2: number; y1: number; y2: number; direction: "up" | "down" }[];

        const bins: { y1: number; y2: number; width: number; shelf: boolean }[] = [];
        if (profile && profile.shares.length) {
          const peak = Math.max(...profile.shares) || 1;
          const reach = Math.min(130, edge * 0.24);
          profile.shares.forEach((share, index) => {
            const bottom = profile.low + index * profile.step;
            const y1 = candles.priceToCoordinate(bottom + profile.step);
            const y2 = candles.priceToCoordinate(bottom);
            if (y1 === null || y2 === null || share <= 0) return;
            const middle = bottom + profile.step / 2;
            bins.push({ y1, y2, width: (share / peak) * reach,
                        shelf: profile.shelves.some((s) => middle >= s.low && middle <= s.high) });
          });
        }
        setOverlay({ boxes: projected, swings, zones: gapBands, bins, width });
      };

      project();
      chart.timeScale().subscribeVisibleTimeRangeChange(project);
      const observer = new ResizeObserver(() => {
        chart.applyOptions({ width: element.clientWidth });
        project();
      });
      observer.observe(element);

      cleanup = () => {
        onReady?.(null);
        observer.disconnect();
        chartHandle.current = null;
        setPointed(null);
        chart.remove();
      };
    })();

    return () => {
      disposed = true;
      cleanup();
    };
  }, [bars, pivot, boxes, breakoutDate, flags, drawnHeight, onReady,
      movingAverages, shape, levels, anchored, readout, cone, events, zones, profile, rsLine]);

  const shown = pointed !== null && pointed < bars.length ? pointed : bars.length - 1;

  return (
    <>
    {readout && bars.length > 0 && (
      <Readout bar={bars[shown]} previous={bars[shown - 1]} pointed={pointed !== null}
               anchored={anchored ? { short: anchored.short,
                                      value: anchored.values[shown] ?? null } : null} />
    )}
    <div style={{ position: "relative" }} aria-label={`${symbol} price chart`}>
      {fallback && !ready && (
        <div style={{ position: "absolute", inset: 0 }}>
          <ChartFallback bars={bars} height={drawnHeight} />
        </div>
      )}
      <div ref={container} style={{ width: "100%", height: drawnHeight }} />
      <svg
        style={{ position: "absolute", inset: 0, pointerEvents: "none" }}
        width="100%"
        height={drawnHeight}
        aria-hidden
      >
        {rsLine && (
          <text x={4} y={Math.round(drawnHeight * 0.6) - 3} fill="var(--chart-rs, var(--brand))"
                fontSize="9" fontFamily="var(--font-mono)" letterSpacing="0.08em">
            RS LINE · VS S&amp;P 500
          </text>
        )}
        {/* Volume by price, from the left edge: how much changed hands in
            each band of prices, longest where the most did. The bands that
            stand out are drawn heavier. */}
        {overlay.bins.map((bin, index) => (
          <rect key={`bin-${index}`} x={0} y={Math.min(bin.y1, bin.y2) + 0.5}
                width={Math.max(1, bin.width)}
                height={Math.max(1, Math.abs(bin.y2 - bin.y1) - 1)}
                fill="var(--text-secondary)" opacity={bin.shelf ? 0.34 : 0.13} />
        ))}
        {/* Open gaps: shaded from the session each opened to the right edge. */}
        {overlay.zones.map((zone, index) => (
          <g key={`zone-${index}`}>
            <rect x={zone.x1} y={Math.min(zone.y1, zone.y2)}
                  width={Math.max(2, zone.x2 - zone.x1)}
                  height={Math.max(2, Math.abs(zone.y2 - zone.y1))}
                  fill={zone.direction === "up" ? "var(--gain)" : "var(--loss)"} opacity={0.1} />
            <line x1={zone.x1} x2={zone.x2} y1={zone.y1} y2={zone.y1}
                  stroke={zone.direction === "up" ? "var(--gain)" : "var(--loss)"}
                  strokeWidth={0.75} strokeDasharray="2 3" opacity={0.7} />
            <line x1={zone.x1} x2={zone.x2} y1={zone.y2} y2={zone.y2}
                  stroke={zone.direction === "up" ? "var(--gain)" : "var(--loss)"}
                  strokeWidth={0.75} strokeDasharray="2 3" opacity={0.7} />
            <text x={zone.x1 + 3} y={Math.min(zone.y1, zone.y2) - 3}
                  fill={zone.direction === "up" ? "var(--gain)" : "var(--loss)"}
                  fontSize="9" fontFamily="var(--font-mono)">gap</text>
          </g>
        ))}
        {/* The tops and bottoms the two trendlines were fitted through. Hollow,
            so a candle underneath still reads; offset off the extreme so the
            ring sits beside the wick rather than on it. */}
        {overlay.swings.map((swing, index) => (
          <circle
            key={`swing-${index}`}
            cx={swing.x}
            cy={swing.y + (swing.side === "upper" ? -4 : 4)}
            r={2.5}
            fill="none"
            stroke="var(--text-muted)"
            strokeWidth={1}
          />
        ))}
        {overlay.boxes.map((box, index) => {
          const current = index === 0;
          return (
            <g key={`${box.from}-${box.to}-${index}`}>
              <rect
                x={Math.min(box.x1, box.x2)}
                y={Math.min(box.y1, box.y2)}
                width={Math.max(2, Math.abs(box.x2 - box.x1))}
                height={Math.max(2, Math.abs(box.y2 - box.y1))}
                fill={current ? "var(--chart-base-fill)" : "none"}
                stroke={current ? "var(--chart-base-line)" : "var(--chart-prior-base)"}
                strokeWidth={current ? 1 : 0.75}
                strokeDasharray={current ? undefined : "3 3"}
                rx={2}
              />
              {!current && box.label && (
                <text
                  x={Math.min(box.x1, box.x2) + 3}
                  y={Math.min(box.y1, box.y2) - 3}
                  fill="var(--chart-prior-base)"
                  fontSize="9"
                  fontFamily="var(--font-mono)"
                >
                  {box.label}
                </text>
              )}
            </g>
          );
        })}
      </svg>
    </div>
    </>
  );
}
