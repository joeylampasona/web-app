"use client";

import { EpsRecord } from "./EpsRecord";
import { conePoints } from "@/lib/cone";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { CatalystCountdown } from "./CatalystCountdown";
import { CatalystTimeline } from "./CatalystTimeline";
import { DeskSignals } from "./DeskSignals";
import { ShortInterestBlock } from "./ShortPressure";
import { OptionsRead } from "./OptionsRead";
import { CriteriaMeter } from "./CriteriaMeter";
import { GatedForecastPanel } from "./GatedForecastPanel";
import { GatedEarningsMoves } from "./EarningsMoves";
import { EarningsPriced } from "./EarningsPriced";
import { FundamentalsPanel } from "./FundamentalsPanel";
import { GatedHolders } from "./Holders";
import { levelLines, LevelsPanel } from "./LevelsPanel";
import { chartProfile, EarningsGapNote, GapsPanel, gapZones, RatingChangesPanel, RsLineKey,
         RsLineNote, ShelvesPanel, TonightLine } from "./LevelExtras";
import { PositionSize } from "./PositionSize";
import { PriceMarkers, ReclaimReadout, VwapKey, weekLines } from "./PriceMarkers";
import { StockLeadership } from "./Leadership";
import { StockPassport } from "./StockPassport";
import { GatedXRay } from "./GatedXRay";
import { Locked } from "./Locked";
import { useGated } from "@/lib/useGated";
import { GatedGammaPanel } from "./GatedGammaPanel";
import { GatedOptionsVolume } from "./GatedOptionsVolume";
import { InsiderPanel } from "./InsiderPanel";
import { CongressCard } from "./CongressTrades";
import { StockBuybacks } from "./Buybacks";
import { StockFilings } from "./Filings";
import { EarningsRuns, HistorySection, MonthGrid } from "./StockHistory";
import { MovingAverageKey } from "./MovingAverageKey";
import { NewsPanel } from "./NewsPanel";
import { PeerBars } from "./PeerBars";
import { type ChartRange, SetupChart } from "./SetupChart";
import { type ChartEvent, EVENT_KEY, stockEvents } from "@/lib/chartEvents";
import { ShapeReadout } from "./ShapeReadout";
import { StructureCheck } from "./StructureCheck";
import { StockCard } from "./StockCard";
import { rsText, shortDate } from "@/lib/format";
import { anchoredLine, anchorOf } from "@/lib/avwap";
import { planMovingAverages } from "@/lib/movingAverages";
import type { DeskRun, StockFile } from "@/lib/types";

// Stable empties, so the chart is not rebuilt on every render.
/** The ranges worth offering for a history of `count` sessions. A range has
 *  to leave something out to be a choice, so one that would show nearly
 *  everything is dropped in favour of "All". */
function chartRanges(count: number): { label: string; value: ChartRange }[] {
  const offered = [{ label: "1M", value: 21 }, { label: "3M", value: 63 },
                   { label: "6M", value: 126 }]
    .filter((option) => option.value <= count - 15);
  return [...offered, { label: "All", value: "all" as const }];
}

/** Six months when there is that much, else everything. */
function defaultRange(ranges: { value: ChartRange }[]): ChartRange {
  return ranges.some((option) => option.value === 126) ? 126 : "all";
}

const NONE: never[] = [];
const NONE_FLAGS: string[] = [];

/** Reads plainly, and never says what the stock is going to do next. */
function plainRead(stock: StockFile): string {
  const setup = stock.primary_setup;
  const rank = rsText(stock.rs_rating);
  if (!setup) {
    return `${stock.name} is not on any of the screens right now. Its relative ` +
      `strength rating is ${rank}, and it sits in ${stock.industry}.`;
  }
  const weeks = setup.base_weeks?.toFixed(1) ?? "—";
  const depth = setup.base_depth_pct?.toFixed(0) ?? "—";
  const gap = setup.now_vs_pivot_pct ?? 0;
  const where = gap >= 0
    ? `${gap.toFixed(1)}% above that pivot`
    : `${Math.abs(gap).toFixed(1)}% below it`;
  return `The base has run ${weeks} weeks and fell ${depth}% from its ceiling at its ` +
    `deepest. The pivot is $${setup.pivot.toFixed(2)}, and the stock closed ${where}. ` +
    `Its relative strength rating is ${rank}.`;
}

type HubTab = "overview" | "levels" | "earnings" | "options" | "ownership" | "news";
const HUB_TABS: { key: HubTab; label: string }[] = [
  { key: "overview", label: "Overview" },
  { key: "levels", label: "Chart & levels" },
  { key: "earnings", label: "Earnings" },
  { key: "options", label: "Options" },
  { key: "ownership", label: "Ownership" },
  { key: "news", label: "News" },
];
/** Anchors the passport and older links use, and the tab each now lives on. */
const HASH_TAB: Record<string, HubTab> = {
  overview: "overview", industry: "overview", levels: "levels", xray: "levels",
  earnings: "earnings", roadmap: "earnings", business: "earnings",
  options: "options", ownership: "ownership", news: "news",
};

export function StockDetail({ stock: published, run, deskNote, hub = false }: {
  stock: StockFile;
  /** On the stock's own page the open tab follows the address, so a tab can
   *  be linked to. In the drawer it does not: the address there belongs to
   *  the page underneath. */
  hub?: boolean;
  /** Which of the market sweep's scanners worked — so an empty signal
   *  set can be told apart from a scanner that did not run. */
  run?: DeskRun | null;
  /** Set by the page on a night the sweep's last run is older than the
   *  session shown, so these flags are not read as tonight's. */
  deskNote?: React.ReactNode;
}) {
  // Levels and the options read are the subscriber's on all but a few sample
  // pages (publish/gated.py, 2026-12): the public file says they exist and
  // does not carry them. A subscriber's page fetches the four fields and lays
  // them over the published file, so everything below reads one `stock`.
  const paid = useGated<Partial<StockFile>>(
    published.levels_gated || published.options_gated || published.buyback_gated
      || published.filings_gated || published.history_gated || published.rating_changes_gated
      || published.supply_gated
      ? `stocks/paid/${published.symbol.toLowerCase()}.json` : null);
  const stock = useMemo(
    () => (paid.state === "ready" && paid.data ? { ...published, ...paid.data } : published),
    [published, paid.state, paid.data]);
  const levelsLocked = Boolean(published.levels_gated) && paid.state !== "ready";
  const optionsLocked = Boolean(published.options_gated) && paid.state !== "ready";
  const checking = paid.state === "loading";
  const filingsLocked = Boolean(published.filings_gated || published.buyback_gated) && paid.state !== "ready";
  const historyLocked = Boolean(published.history_gated) && paid.state !== "ready";
  const ratingsLocked = Boolean(published.rating_changes_gated) && paid.state !== "ready";
  const setup = stock.primary_setup;
  // The roadmap with the days its share supply is expected to change set
  // among the rest, by date: a lock-up ending, a buyback window, a
  // programme running out.
  const roadmap = useMemo(
    () => (stock.supply_dates?.length
      ? [...stock.catalyst_roadmap, ...stock.supply_dates]
        .sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : 0))
      : stock.catalyst_roadmap),
    [stock.catalyst_roadmap, stock.supply_dates]);
  const [tab, setTab] = useState<HubTab>("overview");
  useEffect(() => {
    if (!hub) return;
    const fromHash = () => {
      const anchor = window.location.hash.slice(1);
      const next = HASH_TAB[anchor];
      if (!next) return;
      setTab(next);
      // An anchor inside a tab (the passport's "Against its industry") is
      // drawn only once its tab is; wait for that, then go to it.
      requestAnimationFrame(() => {
        (document.getElementById(anchor) ?? document.getElementById("hub"))
          ?.scrollIntoView({ block: "start" });
      });
    };
    fromHash();
    window.addEventListener("hashchange", fromHash);
    return () => window.removeEventListener("hashchange", fromHash);
  }, [hub]);
  const choose = (next: HubTab) => {
    setTab(next);
    if (hub) window.history.replaceState(null, "", next === "overview" ? window.location.pathname : `#${next}`);
  };
  // The shape screens publish a fitted geometry; the base screens do not.
  const shaped = stock.setups.filter((s) => s.shape);
  // The reclaim screen publishes four prices in place of a geometry.
  const reclaimed = stock.setups.find((s) => s.reclaim)?.reclaim ?? null;

  // One slice and one plan, shared by the chart and the key beneath it. Both
  // are memoised because a fresh array on every render would rebuild the chart
  // on every render.
  //
  // Every bar the file carries, about eight months of them. The chart used
  // to be cut to the last hundred and forty sessions; now it opens on the
  // last six months and the rest is a drag or a button away.
  const chartBars = stock.bars;
  const maPlan = useMemo(
    () => planMovingAverages(
      chartBars.map((b) => b.close),
      // Absent and empty mean different things here — a file written before
      // moving averages existed, versus a stock with under a year of history —
      // so the distinction is passed through rather than flattened.
      stock.sma200 ? stock.sma200.slice(-chartBars.length) : stock.sma200,
    ),
    [chartBars, stock.sma200],
  );

  // Last week's high and low ride on the levels switch: two more prices on
  // the same layer, told apart by their labels.
  const lines = useMemo(() => [...levelLines(stock.levels), ...weekLines(stock.levels)],
                        [stock.levels]);
  // The earnings VWAP, drawn from the bars already here. The other anchors
  // are figures in the levels block; three more lines on this chart would
  // be three too many.
  const earningsVwap = anchorOf(stock.avwap, "earnings");
  const vwapLine = useMemo(
    () => (earningsVwap
      ? { short: "VWAP", values: anchoredLine(chartBars, earningsVwap) } : null),
    [chartBars, earningsVwap]);
  const [layers, setLayers] = useState({ base: true, averages: true, levels: false,
                                         vwap: true, cone: true, events: true,
                                         volume: false, rs: true });
  // Open gaps ride on the levels switch: they are prices that matter, drawn
  // as bands where a level is a line. Volume by price and the relative
  // strength line are switches of their own.
  const zones = useMemo(() => gapZones(stock.levels), [stock.levels]);
  const profile = useMemo(() => chartProfile(stock.levels), [stock.levels]);
  const rsLine = useMemo(
    () => (stock.rs_line && stock.rs_line.some((v) => v !== null)
      // One dot, on the line's latest high, and only while that high is
      // tonight's reading. A dot on every past high buried the line.
      ? { values: stock.rs_line.slice(-chartBars.length),
          highs: stock.rs_line_read?.new_high ? (stock.rs_line_highs ?? []).slice(-1) : [] }
      : null),
    [stock.rs_line, stock.rs_line_highs, stock.rs_line_read, chartBars.length]);
  // What happened at the company, set on its price: earnings, insider and
  // Congress trades, and for a subscriber its filings and buybacks.
  const events = useMemo(() => stockEvents(stock, chartBars), [stock, chartBars]);
  // The move the options price, a standard deviation either way, past the
  // last bar. Only for a company whose own chain was read and believed.
  const cone = useMemo(() => conePoints(stock.implied_cone, chartBars),
                       [stock.implied_cone, chartBars]);
  // The key quotes the cone's own far end, not the nearest expiry to it.
  const lastClose = chartBars.at(-1)?.close;
  const furthest = cone.length && lastClose
    ? { move_pct: (cone[cone.length - 1].upper / lastClose - 1) * 100 } : null;
  // How much history the chart opens on. A formation frames itself, so a
  // stock on a shape screen starts with no range chosen and the chart shows
  // the formation; everything else opens on six months.
  const ranges = useMemo(() => chartRanges(chartBars.length), [chartBars.length]);
  const [range, setRange] = useState<ChartRange | undefined>(
    () => (setup?.shape ? undefined : defaultRange(ranges)));
  const flip = (key: keyof typeof layers) =>
    setLayers((held) => ({ ...held, [key]: !held[key] }));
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
      {rsLine && (
        <button type="button" aria-pressed={layers.rs} onClick={() => flip("rs")}>
          <span aria-hidden className="swatch" style={{ borderTop: "2px solid var(--chart-rs, var(--brand))" }} />
          RS line
        </button>
      )}
      {vwapLine && (
        <button type="button" aria-pressed={layers.vwap} onClick={() => flip("vwap")}>
          <span aria-hidden className="swatch" style={{ borderTop: "2px dashed var(--chart-avwap, var(--text-secondary))" }} />
          Earnings VWAP
        </button>
      )}
      {cone.length > 0 && (
        <button type="button" aria-pressed={layers.cone} onClick={() => flip("cone")}>
          <span aria-hidden className="swatch" style={{ borderTop: "2px dotted var(--text-muted)" }} />
          Options cone
        </button>
      )}
      {events.length > 0 && (
        <button type="button" aria-pressed={layers.events} onClick={() => flip("events")}>
          <span aria-hidden className="swatch swatch--dot" />
          Events <span className="num dim">{events.length}</span>
        </button>
      )}
      {levelsLocked && !checking && (
        <button type="button" aria-pressed={false} onClick={() => choose("levels")}
                title="Support, resistance and the anchored VWAPs come with a subscription">
          Levels and VWAP <span className="tab-lock">paid</span>
        </button>
      )}
      {ranges.length > 1 && (
        <span className="chart-ranges" role="group" aria-label="How much history the chart shows">
          {ranges.map((option) => (
            <button key={option.label} type="button" aria-pressed={range === option.value}
                    onClick={() => setRange(option.value)}>
              {option.label}
            </button>
          ))}
        </span>
      )}
    </div>
  );

  return (
    <div className="stack" style={{ gap: "var(--pad-xl)" }}>
      <StockPassport stock={stock} />

      {/* One chart. The page used to draw the same hundred and forty sessions
          three times: once with the base, once with the averages, once with
          the levels. They are layers of one picture, so they are switches on
          one chart, and a reader can see a pivot against a level against the
          50-day line without holding two charts in their head. */}
      <div id="chart" style={{ scrollMarginTop: 120 }}>
        {setup ? (
          <StockCard setup={setup} bars={chartBars} chartHeight="responsive"
                     showHeader={false} strip
                     overlays={{ base: layers.base,
                                 movingAverages: layers.averages ? maPlan : null,
                                 levels: layers.levels ? lines : null,
                                 anchored: layers.vwap ? vwapLine : null,
                                 cone: layers.cone ? cone : null,
                                 events: layers.events ? events : null,
                                 zones: layers.levels ? zones : null,
                                 profile: layers.volume ? profile : null,
                                 rsLine: layers.rs ? rsLine : null,
                                 readout: true, range }}
                     chartHead={toggles}
                     chartFoot={(layers.averages || (layers.vwap && earningsVwap)
                                 || (layers.cone && cone.length > 0)
                                 || (layers.events && events.length > 0)
                                 || (layers.rs && rsLine)) ? (
                       <div className="stack" style={{ gap: "var(--gap-xs)" }}>
                         {layers.averages
                           && <MovingAverageKey plan={maPlan} stacked={setup.trend?.stacked} />}
                         {layers.vwap && earningsVwap && <VwapKey row={earningsVwap} />}
                         {layers.cone && furthest && cone.length > 0 && <ConeKey move={furthest.move_pct} />}
                         {layers.events && <EventsKey events={events} locked={filingsLocked} />}
                         {layers.rs && rsLine && <RsLineKey read={stock.rs_line_read} />}
                       </div>
                     ) : null} />
        ) : (
          <div id="structure" className="stack" style={{ gap: "var(--gap-sm)", scrollMarginTop: 120 }}>
            <StructureCheck rows={stock.structure_check} name={stock.symbol} />
            {chartBars.length > 0 && (
              <div className="card stack" style={{ padding: "var(--pad-md)",
                                                   gap: "var(--gap-sm)" }}>
                {toggles}
                <SetupChart
                  bars={chartBars}
                  pivot={null}
                  contractions={NONE}
                  breakoutDate={null}
                  flags={NONE_FLAGS}
                  symbol={stock.symbol}
                  height="responsive"
                  movingAverages={layers.averages ? maPlan : null}
                  levels={layers.levels ? lines : null}
                  anchored={layers.vwap ? vwapLine : null}
                  cone={layers.cone ? cone : null}
                  events={layers.events ? events : null}
                  zones={layers.levels ? zones : null}
                  profile={layers.volume ? profile : null}
                  rsLine={layers.rs ? rsLine : null}
                  readout
                  range={range}
                  fallback
                />
                {layers.averages && <MovingAverageKey plan={maPlan} />}
                {layers.vwap && earningsVwap && <VwapKey row={earningsVwap} />}
                {layers.cone && furthest && cone.length > 0 && <ConeKey move={furthest.move_pct} />}
                {layers.events && <EventsKey events={events} locked={filingsLocked} />}
                {layers.rs && rsLine && <RsLineKey read={stock.rs_line_read} />}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Six tabs under the chart. The page was twenty sections in one scroll;
          a reader after the options read went past the peers, the business
          and the insiders to reach it. Price, strength and the chart stay
          above, whichever tab is open. Only the open tab is drawn, so the
          subscriber panels in the others are not fetched until asked for. */}
      <div className="hub-tabs" role="tablist" aria-label="About this stock" id="hub">
        {HUB_TABS.map((entry) => (
          <button key={entry.key} type="button" role="tab" aria-selected={tab === entry.key}
                  onClick={() => choose(entry.key)}>
            {entry.label}
            {((entry.key === "levels" && levelsLocked) || (entry.key === "options" && optionsLocked))
              && !checking && <span className="tab-lock" title="Part of a subscription">paid</span>}
          </button>
        ))}
      </div>

      {tab === "overview" && (
      <div className="detail-sections" role="tabpanel">
      <section>
        <div className="eyebrow">The read</div>
        <p className="muted footnote">{plainRead(stock)}</p>
      </section>


      {stock.leadership !== undefined && (
        <section id="industry">
          <div className="eyebrow">Against its industry</div>
          <StockLeadership r={stock.leadership} />
        </section>
      )}


      {stock.setups.length > 1 && (
        <section>
          <div className="eyebrow">Also on</div>
          <div className="row wrap" style={{ gap: "var(--gap-xs)" }}>
            {stock.setups.map((s) => (
              <Link key={s.screen} href={`/stocks/setups/${s.screen}`} className="badge">
                {s.screen.replace("_", " ")} · {s.stage.replace("_", " ")}
              </Link>
            ))}
          </div>
        </section>
      )}


      {setup?.criteria && (
        <section>
          <div className="eyebrow">What lines up</div>
          <CriteriaMeter criteria={setup.criteria} detailed />
        </section>
      )}


      <section>
        <div className="eyebrow">Peers</div>
        <div className="grid-2">
          <div className="card stack" style={{ gap: "var(--gap-sm)" }}>
            <div className="footnote muted">Same industry</div>
            <PeerBars peers={stock.peers.industry} self={stock.symbol} empty="None" />
          </div>
          <div className="card stack" style={{ gap: "var(--gap-sm)" }}>
            <div className="footnote muted">Same theme</div>
            <PeerBars peers={stock.peers.theme} self={stock.symbol}
                      empty="No themes — common and fine." />
          </div>
        </div>
      </section>

      </div>
      )}

      {tab === "levels" && (
      <div className="stack" style={{ gap: "var(--pad-xl)" }} role="tabpanel">
      {levelsLocked && (checking ? (
        <p className="caption dim" style={{ margin: 0 }}>Checking your subscription…</p>
      ) : (
        <Locked what={`${stock.symbol}'s support and resistance, its anchored VWAPs and last week's range`}>
          <p className="caption dim" style={{ margin: 0 }}>
            The chart above, with its base, pivot and averages, is free on every stock.
          </p>
        </Locked>
      ))}
      {stock.levels !== undefined && (
        <section className="stack" style={{ gap: "var(--gap-sm)" }}>
          <div className="eyebrow">Support and resistance</div>
          <LevelsPanel summary={stock.levels} symbol={stock.symbol}
                       onShow={() => {
                         setLayers((held) => ({ ...held, levels: true }));
                         document.getElementById("chart")?.scrollIntoView({ behavior: "smooth" });
                       }} />
          <TonightLine summary={stock.levels} />
          <PriceMarkers summary={stock.levels} avwap={stock.avwap} />
        </section>
      )}

      {stock.levels?.gaps !== undefined && (
        <section className="stack" style={{ gap: "var(--gap-sm)" }}>
          <div className="eyebrow">Open gaps</div>
          <GapsPanel summary={stock.levels}
                     onShow={() => {
                       setLayers((held) => ({ ...held, levels: true }));
                       document.getElementById("chart")?.scrollIntoView({ behavior: "smooth" });
                     }} />
        </section>
      )}

      {stock.levels?.volume_profile && (
        <section className="stack" style={{ gap: "var(--gap-sm)" }}>
          <div className="eyebrow">Volume by price</div>
          <ShelvesPanel summary={stock.levels}
                        onShow={() => {
                          setLayers((held) => ({ ...held, volume: true }));
                          document.getElementById("chart")?.scrollIntoView({ behavior: "smooth" });
                        }} />
        </section>
      )}

      {stock.rs_line_read && (
        <section className="stack" style={{ gap: "var(--gap-sm)" }}>
          <div className="eyebrow">Against the S&amp;P 500</div>
          <RsLineNote read={stock.rs_line_read} />
        </section>
      )}

      {chartBars.length > 0 && (
        <section className="stack" style={{ gap: "var(--gap-sm)" }}>
          <div className="eyebrow">Position size</div>
          <PositionSize symbol={stock.symbol} close={chartBars[chartBars.length - 1].close}
                        atr={stock.levels?.atr ?? null}
                        entries={[
                          ...(setup && setup.stage === "forming" ? [{ label: "Pivot", value: setup.pivot }] : []),
                          { label: "Last close", value: chartBars[chartBars.length - 1].close },
                        ]}
                        stops={[
                          ...(stock.levels?.support ? [{ label: "Support", value: stock.levels.support.price }] : []),
                          ...(setup && setup.bases.length
                            ? [{ label: "Base low", value: Math.min(...setup.bases.map((b) => b.low)) }] : []),
                          ...(stock.levels?.atr
                            ? [{ label: "One normal day under the close",
                                 value: chartBars[chartBars.length - 1].close - stock.levels.atr }] : []),
                        ].filter((pick) => pick.value > 0 && pick.value < chartBars[chartBars.length - 1].close * 1.0)} />
        </section>
      )}


      {reclaimed && (
        <section className="stack" style={{ gap: "var(--gap-sm)" }}>
          <div className="eyebrow">The reclaim</div>
          <ReclaimReadout reclaim={reclaimed} />
          <p className="caption dim" style={{ margin: 0 }}>
            Under last week&rsquo;s low and back above it by the close. A fact
            about four prices on the daily chart, not a forecast.
          </p>
        </section>
      )}


      {shaped.length > 0 && (
        <section>
          <div className="eyebrow">The geometry</div>
          {/* Every shape this stock is currently inside, not just the one the
              publisher picked as primary. A name on both the triangle and the
              descending-triangle screen is inside two readings of the same
              price action, and showing one of them silently would make the
              other screen's listing look unexplained. */}
          <div className="stack" style={{ gap: "var(--gap-lg)" }}>
            {shaped.map((s) => (
              <div key={s.screen} className="stack" style={{ gap: "var(--gap-sm)" }}>
                {shaped.length > 1 && (
                  <div className="footnote muted">{s.screen.replace(/_/g, " ")}</div>
                )}
                {/* The formation drawn, next to the numbers describing it. Not
                    on the card at the top of the page: that one draws whichever
                    setup the publisher picked as primary, which for a stock on
                    both a base screen and a shape screen is usually the base —
                    so the wedge would have been described here and drawn
                    nowhere. */}
                {chartBars.length > 0 && (
                  <SetupChart
                    bars={chartBars}
                    pivot={s.pivot}
                    contractions={[]}
                    breakoutDate={s.breakout_date}
                    flags={[]}
                    symbol={`${stock.symbol}-${s.screen}`}
                    height="responsive"
                    shape={s.shape}
                  />
                )}
                <ShapeReadout shape={s.shape} />
              </div>
            ))}
          </div>
        </section>
      )}


      {/* Full width: it is a chart of every base this stock has built, and
          halving it would defeat the point of showing them together. */}
      <section>
        <div className="eyebrow">X-ray</div>
        <GatedXRay symbol={stock.symbol} bars={stock.bars}
                   bases={stock.base_history}
                   total={stock.base_history_total ?? stock.base_history.length}
                   locked={Boolean(stock.xray_gated)} />
      </section>

      <HistorySection title="Month by month" history={stock.history}
                      locked={historyLocked} checking={checking}
                      what={`What ${stock.symbol} did in each month of every year on file`}>
        {(history) => <MonthGrid history={history} symbol={stock.symbol} />}
      </HistorySection>
      </div>
      )}

      {tab === "earnings" && (
      <div className="detail-sections" role="tabpanel">
      <section id="roadmap">
        <div className="eyebrow">Catalyst roadmap</div>
        <div className="stack" style={{ gap: "var(--gap-sm)" }}>
          <CatalystCountdown events={stock.catalyst_roadmap} />
          <CatalystTimeline events={roadmap} />
          {Boolean(published.supply_gated) && paid.state !== "ready" && !checking && (
            <p className="caption dim" style={{ margin: 0 }}>
              {stock.symbol} also has lock-up or buyback dates ahead. Those are part of a subscription.
            </p>
          )}
        </div>
      </section>


      <section>
        <div className="eyebrow">How it moves on earnings</div>
        <div className="stack" style={{ gap: "var(--gap-sm)" }}>
          <EarningsPriced next={stock.earnings_priced} last={stock.earnings_priced_last}
                          usual={stock.earnings_moves} />
          <GatedEarningsMoves symbol={stock.symbol} moves={stock.earnings_moves}
                              locked={Boolean(stock.earnings_moves_gated)} />
          <EpsRecord record={stock.eps_record} />
          <EarningsGapNote gap={stock.earnings_gap} />
        </div>
      </section>


      {stock.fundamentals !== undefined && (
        <section id="business">
          <div className="eyebrow">The business</div>
          <FundamentalsPanel f={stock.fundamentals} symbol={stock.symbol} name={stock.name} />
        </section>
      )}


      <section>
        <div className="eyebrow">What analysts expect</div>
        <GatedForecastPanel symbol={stock.symbol} forecast={stock.forecast}
                            locked={Boolean(stock.forecast_gated)} />
      </section>

      {(stock.rating_changes?.length || ratingsLocked) ? (
        <section className="stack" style={{ gap: "var(--gap-sm)" }}>
          <div className="eyebrow">What analysts changed</div>
          {ratingsLocked ? (checking
            ? <p className="caption dim" style={{ margin: 0 }}>Checking your subscription…</p>
            : <Locked what={`The upgrades, downgrades and target changes on ${stock.symbol} in the last three months`} />)
            : <RatingChangesPanel rows={stock.rating_changes} />}
        </section>
      ) : null}

      <HistorySection title="The run into earnings" history={stock.history}
                      locked={historyLocked} checking={checking}
                      what={`How ${stock.symbol} has moved in the ten sessions before each of its reports`}>
        {(history) => (history.runs?.rows.length
          ? <EarningsRuns history={history} symbol={stock.symbol} /> : null)}
      </HistorySection>

      </div>
      )}

      {tab === "options" && (
      <div className="detail-sections" role="tabpanel">
      {optionsLocked && (checking ? (
        <p className="caption dim" style={{ margin: 0 }}>Checking your subscription…</p>
      ) : (
        <section>
          <div className="eyebrow">The options read</div>
          <Locked what={`The options read for ${stock.symbol}: IV rank, the move the chain prices, and where the open interest sits`} />
        </section>
      ))}
      {stock.options_read && (
        <section>
          <div className="eyebrow">The options read</div>
          <OptionsRead read={stock.options_read} />
        </section>
      )}


      {(stock.options_volume || stock.options_volume_gated) && (
        <section style={{ minWidth: 0 }}>
          <div className="eyebrow">Options volume</div>
          <GatedOptionsVolume symbol={stock.symbol} volume={stock.options_volume ?? null}
                              locked={Boolean(stock.options_volume_gated)} />
        </section>
      )}


      <section>
        <div className="eyebrow">Gamma concentration</div>
        <GatedGammaPanel symbol={stock.symbol} gamma={stock.gamma}
                         locked={Boolean(stock.gamma_gated)} />
      </section>
      </div>
      )}

      {tab === "ownership" && (
      <div className="detail-sections" role="tabpanel">
      {stock.holders !== undefined && (
        <section>
          <div className="eyebrow">Tracked funds</div>
          <GatedHolders symbol={stock.symbol} counts={stock.holders}
                        locked={Boolean(stock.holders_gated)} />
        </section>
      )}


      <section>
        <div className="eyebrow">Insiders</div>
        <InsiderPanel insiders={stock.insiders} />
      </section>


      <CongressCard trades={stock.congress} />

      <StockBuybacks symbol={stock.symbol} block={stock.buyback}
                     locked={Boolean(published.buyback_gated) && paid.state !== "ready"}
                     checking={checking} />

      <section>
        <div className="eyebrow">Short interest</div>
        <ShortInterestBlock held={stock.short_interest} squeeze={stock.squeeze}
                            volume={stock.short_volume} asOf={stock.as_of} />
      </section>
      </div>
      )}

      {tab === "news" && (
      <div className="detail-sections" role="tabpanel">
      <StockFilings symbol={stock.symbol} rows={stock.filings}
                    locked={Boolean(published.filings_gated) && paid.state !== "ready"}
                    checking={checking} />

      <section>
        <div className="eyebrow">In the news</div>
        <NewsPanel news={stock.news} symbol={stock.symbol} />
      </section>


      <section>
        <div className="eyebrow">Flagged by the market sweep</div>
        {deskNote}
        <DeskSignals signals={stock.desk_signals} run={run} story={stock.desk_story} />
      </section>
      </div>
      )}
    </div>
  );
}

/** What the letters on the chart are, and the latest few in words. */
function EventsKey({ events, locked }: { events: ChartEvent[]; locked: boolean }) {
  if (!events.length) return null;
  const letters = new Set(events.map((e) => e.letter));
  const latest = [...events].reverse().slice(0, 5);
  return (
    <div className="caption dim chart-events">
      <p style={{ margin: 0 }}>
        {EVENT_KEY.filter(([letter]) => letters.has(letter)).map(([letter, name], i) => (
          <span key={letter}>{i > 0 ? " · " : ""}<b className="mono">{letter}</b> {name}</span>
        ))}
        <span>. Below the bar is buying, above it selling and warnings.</span>
        {locked && <span> Filings and buybacks are marked for subscribers.</span>}
      </p>
      <ul>
        {latest.map((e) => (
          <li key={`${e.time}-${e.key}`}>
            <span className="num">{shortDate(e.date)}</span>{" "}
            <b className={`mono ${e.tone === "gain" ? "gain" : e.tone === "loss" ? "loss" : ""}`}>{e.letter}</b>{" "}
            <span className="muted">{e.label}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function ConeKey({ move }: { move: number }) {
  return (
    <p className="caption dim" style={{ margin: 0 }}>
      Dotted cone: the move the options price, one standard deviation either way
      ({`±${move.toFixed(1)}%`} by its far end). About two closes in three land
      inside it if the options are right about size; they say nothing about direction.
    </p>
  );
}
