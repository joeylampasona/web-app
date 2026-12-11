export type Rating = number | string;

/** The fitted geometry behind a shape screen: two trendlines and what they
 *  imply. Every number here is measured off the fit, and several are null by
 *  design rather than by accident -- `apex_pct` is null for a flag because two
 *  parallel lines never meet, and `target` is null for a squeeze because a
 *  volatility state has no measured move to project. */
export interface ShapeGeometry {
  kind: string; start: string; end: string;
  level: number; direction: string;
  convergence: number; depth_pct: number; weeks: number;
  upper_slope_pct: number; lower_slope_pct: number;
  touches: { upper: number; lower: number };
  pole_pct: number | null; pole_sessions: number | null;
  squeeze_fired: boolean;
  /** How far through its own convergence, 0-100. Null when the lines are
   *  parallel or spreading, which is the normal answer for a flag. */
  apex_pct: number | null;
  /** Past the point where there is room left to move inside the shape. */
  stale: boolean;
  height_pct: number | null;
  target: number | null; stop: number | null;
  /** Reward over risk from the published level. Null when any leg is missing:
   *  a shape with no stop has undefined risk, not zero risk. */
  r_multiple: number | null;
  /** Squeezes only. Which way the compression has been leaning -- a reading,
   *  not a claim about the break. */
  momentum: number | null; momentum_slope: number | null;
  /** The two fitted trendlines as drawable geometry: each line's price at
   *  the ends of the shape, and the swing points it was fitted through. */
  lines?: {
    upper: ShapeLine | null;
    lower: ShapeLine | null;
  } | null;
  volume_vs_prior?: number | null; atr_vs_prior?: number | null;
  notes: string[];
}

/** One trendline, ready to draw. `touches` are the swings the least-squares
 *  fit ran through -- not all of them sit on the line. */
export interface ShapeLine {
  from: { date: string; price: number };
  to: { date: string; price: number };
  touches: { date: string; price: number }[];
}

export interface Contraction {
  start: string; end: string; high: number; low: number;
  depth_pct: number; weeks: number;
}

export interface BaseStructure {
  start: string; end: string; pivot: number; low: number;
  depth_pct: number; weeks: number; breakout_date: string | null;
  contractions: Contraction[];
}

export interface CatalystEvent {
  ticker: string; type: string; type_label: string; date: string;
  confirmed: string; days_until: number; title: string; details: string;
  readthrough: { from: string; tag: string; theme: string } | null;
  /** The move the options price into this report, % either way, when the
   *  Market Desk read the chain. */
  priced_move_pct?: number | null;
  /** The night the desk read that chain, and whether that is older than it
   *  should be for a report this close. A stale read keeps its figure and
   *  says its date. */
  priced_read_on?: string | null;
  priced_stale?: boolean;
}

/** A scheduled economic data release. Not ticker-scoped and not a forecast —
 *  the date a number comes out, nothing about what it will say. */
export interface DataRelease {
  date: string; release_id: number; name: string;
  notable: boolean; days_until: number; link: string | null;
}

/** A hand-kept FOMC date, and how much runway the list it came from has left.
 *  `stale` is the alarm: the list cannot run out without saying so. */
export interface FomcMeeting { date: string; label: string; days_until: number }

export interface FomcStatus {
  stale: boolean; runway_days: number | null; checked_on: string;
  source: string; listed: number; message: string;
  meetings: FomcMeeting[];
}

export interface Setup {
  symbol: string; name: string; screen: string; stage: string;
  pivot: number; close: number;
  bases: Contraction[];
  rs_rating: Rating;
  now_vs_pivot_pct: number | null;
  tightening_atr_ratio: number | null;
  volume_dryup_ratio: number | null;
  up_down_volume_net: number | null;
  from_52w_high_pct: number | null;
  price_vs_50ma_pct: number | null;
  base_weeks: number | null;
  base_depth_pct: number | null;
  flags: string[];
  /** Screen rows only: what has been filed about the company lately
   *  (insiders buying, a buyback, a red flag, the company selling stock). */
  signals?: FilingSignal[];
  trend?: TrendAlignment | null;
  /** Last session's volume against the prior fifty. */
  rvol?: number | null;
  /** Heavy volume, decisive close and a real gain, all in the last session. */
  ignition?: Ignition | null;
  criteria?: Criteria | null;
  /** "long" or "short" — which way the screen that found it reads its level. */
  direction?: string;
  /** Fitted geometry, on the shape screens only. */
  shape?: ShapeGeometry | null;
  /** The reclaim screen only: the week whose low was broken, and how. */
  reclaim?: ReclaimDetails | null;
  quadrant: string | null;
  /** Screen rows only: the stock's leadership layer tonight. */
  layer?: LeadershipLayer | null;
  /** Screen rows only: consecutive scanned sessions on this screen ending
   *  tonight, how many of the last `window` it was on. */
  nights?: { run: number; of: number; window: number } | null;
  /** Screen rows only: whether the company is in the S&P 500. Present only
   *  once the nightly has the constituents list on file. */
  sp500?: boolean;
  breakout_date: string | null;
  sessions_since_breakout: number | null;
  breakout_metrics: {
    breakout_day_gain_pct?: number | null;
    one_day_gain_pct?: number | null;
    breakout_volume_multiple?: number | null;
    close_in_range?: number | null;
    price_vs_50ma_pct?: number | null;
    date?: string;
  };
  prior_breakout: { date: string; month: string; outcome_pct: number; reason: string } | null;
  base_history: BaseStructure[];
  catalysts: {
    next_earnings_date: string | null;
    days_until_earnings: number | null;
    earnings_within_7d: boolean;
    catalyst_roadmap: CatalystEvent[];
  };
  themes: string[];
  industry: string;
  /** Null when the share count is unknown; sorts last, not as zero. */
  market_cap?: number | null;
  volume: number | null;
  ohlc: {
    date: string; open: number; high: number; low: number; close: number;
    change_pct: number | null;
  };
}

/** One reading of a forming base: which screen, and where price sits. */
export interface FormingReading {
  screen: string; name: string;
  pivot: number | null; now_vs_pivot_pct: number | null; base_weeks: number | null;
}

/** One stock forming on one or more screens, in one direction. Its own
 *  figures are the nearest reading's; `screens` holds all of them. */
export interface FormingRow {
  symbol: string; name: string; direction: string; industry: string | null;
  market_cap: number | null; rs_rating: Rating; close: number | null;
  next_earnings_date: string | null; days_until_earnings: number | null;
  screen: string; pivot: number | null; now_vs_pivot_pct: number | null;
  base_weeks: number | null;
  screens: FormingReading[];
  /** What has been filed about the company lately, beside its setup. */
  signals?: FilingSignal[];
}

export interface FormingSummary {
  as_of: string;
  screens: Record<string, { name: string; direction: string; count: number }>;
  stocks: { long: number; short: number };
  gated?: boolean;
}

export interface FormingFile extends FormingSummary {
  rows: FormingRow[];
}

export interface ScreenFile {
  /** "long" or "short": which way this screen reads its level. */
  direction?: string;
  /** Whether the follow-through page covers this screen. */
  has_followthrough?: boolean;
  screen: string; name: string; description: string; as_of: string;
  total: number;
  stage_counts: Record<string, number>;
  stage_labels: Record<string, string>;
  stage_help: Record<string, string>;
  setups: Record<string, Setup[]>;
  /** True once screens moved behind the paywall. Undefined in a tree built
   *  before that, which holds every row — treated as "not gated" for the same
   *  reason as the gamma board. */
  gated?: boolean;
  /** How many rows a trimmed stage shows. */
  free_rows?: number;
  /** Stages a free reader sees none of. Their `setups` entry is empty while
   *  `stage_counts` still carries the real number, so the tab can say what it
   *  is withholding instead of looking like an empty screen. */
  locked_stages?: string[];
}

export interface Meta {
  version: number; generated_at: string; as_of: string; provider: string;
  data_source: "live" | "synthetic_demo"; data_source_note?: string;
  universe_count: number; survivorship_safe: boolean; benchmark: string;
  /** Which of the Market Desk's scanners worked on the run we ingested. */
  desk_run?: DeskRun | null;
  /** What each source gave the nightly. Absent in a tree built before the
   *  report existed, which the pages treat as "not reported", never as fine. */
  sources?: SourceReport[];
  /** The S&P 500 list the tags and the screen filter are built from: how many
   *  lines it has, how many of them are in this universe, and the day it was
   *  fetched. Null before the first fetch. */
  sp500?: { members_in_universe: number; listed: number; fetched_on: string | null } | null;
  market_wide_breakouts: number;
  screens: { key: string; name: string; total: number; stages: Record<string, number> }[];
  themes: { slug: string; name: string }[];
  disclaimer: string;
  schema_valid?: boolean;
}

/** How one source did on the night. `partial` answered with less than it
 *  should have, `behind` answered with an older day, `down` did not answer. */
export type SourceStatus = "ok" | "partial" | "behind" | "down";

export interface SourceReport {
  key: string;
  label: string;
  /** Where the figures come from, in words. */
  from: string;
  status: SourceStatus;
  /** A finished sentence, written by the pipeline that counted. */
  detail: string;
  /** The day the figures cover, when the source dates them. */
  as_of: string | null;
}

/** Which option book a gamma reading was built from. `full` carries the
 *  clearing house's open interest; `partial` is one source's own, thinner
 *  figures, used when the full one is unavailable. */
export type GammaBook = "full" | "partial" | null;

export interface Bar {
  time: string; open: number; high: number; low: number; close: number; volume: number;
}

export interface BacktestSummary {
  settings: Record<string, unknown>;
  hash: string;
  provisional: boolean; provisional_line: string;
  survivorship_safe: boolean;
  survivorship_line: string;
  notes: string[];
  starting_capital: number; ending_capital: number; multiple: number | null;
  years: number;
  metrics: { key: string; label: string; value: number | null; unit: string;
             help: string; provisional: boolean }[];
  summary: string;
  yearly: { year: number; return_pct: number; start_equity: number; end_equity: number }[];
  gross_mean_return_pct: number; net_mean_return_pct: number;
  cost_bps_round_trip: number;
  benchmark: { symbol: string; buy_and_hold_return_pct: number | null; help: string };
  trades: {
    ticker: string; entry_date: string; entry_price: number; exit_date: string;
    exit_price: number; shares: number; return_pct: number;
    gross_return_pct: number; r_multiple: number; exit_reason: string; pnl: number;
  }[];
}

/** One open-market decision on the market-wide calendar.
 *
 *  Distinct from InsiderTrade below, which is the per-stock panel's row and
 *  carries the mechanics (grants, option exercises, tax withholding) alongside
 *  the decisions. This calendar only ever holds P and S. */
export interface EstimateRow {
  period: string; label: string;
  avg: number | null; low: number | null; high: number | null;
  analysts: number | null; year_ago: number | null; growth: number | null;
}

export interface Forecast {
  symbol: string;
  targets: {
    current: number | null; low: number | null;
    mean: number | null; median: number | null; high: number | null;
  };
  upside_pct: number | null;
  eps: EstimateRow[];
  revenue: EstimateRow[];
  ratings: {
    strongBuy: number; buy: number; hold: number; sell: number; strongSell: number;
  } | null;
  analysts: number | null;
  /** When we asked Yahoo, not when the analyst wrote it. */
  fetched_at?: string;
}

export interface SeasonalCell { month: number; return_pct: number | null; sessions: number }
export interface SeasonalYear {
  year: number; months: SeasonalCell[]; year_pct: number | null; partial: boolean;
}
export interface SeasonalTally {
  up: number; down: number;
  avg_pct: number | null; up_rate: number | null; observations: number;
}
export interface SeasonalSymbol {
  symbol: string; name: string; months: string[];
  years: SeasonalYear[];
  tally: Record<string, SeasonalTally>;
  observed_years: number;
}

export interface InsiderDecision {
  symbol: string; name: string; traded_at: string;
  owner: string; role: string; code: string;
  shares: number | null; price: number | null; value: number | null;
  direction: "buy" | "sell";
}

export interface InsiderDay {
  date: string;
  buys: number; sells: number;
  buy_value: number; sell_value: number;
  rows: InsiderDecision[];
}

export interface CriteriaCheck { key: string; label: string; met: boolean }

export interface Criteria {
  met: number;
  total: number;
  checks: CriteriaCheck[];
}

export interface Ignition {
  fired: boolean;
  rvol: number;
  close_in_range: number;
  gain_pct: number;
  date: string;
}

export interface VolumeRow {
  symbol: string;
  name: string;
  industry: string;
  rvol: number;
  volume: number;
  close: number;
  change_pct: number | null;
  close_in_range: number;
  market_cap: number | null;
  rs_rating: number | string | null;
}

export interface GammaBoardRow {
  symbol: string;
  name: string;
  market_cap: number | null;
  spot: number;
  open_interest: number;
  expiries: number;
  total_concentration: number;
  total_net: number;
  flip: number | null;
  stale: boolean;
  /** Absent on rows stored before books were labelled. */
  book?: GammaBook;
  peak_strike: number;
  peak_concentration: number;
  peak_vs_spot_pct: number | null;
  levels: GammaStrike[];
}

export interface GammaStrike {
  strike: number;
  /** Unsigned dollar gamma per 1% move. Assumes nothing about positioning. */
  concentration: number;
  /** Calls positive, puts negative — the conventional signing. */
  net: number;
  call_oi: number;
  put_oi: number;
}

export interface GammaProfile {
  symbol: string;
  spot: number;
  as_of: string;
  levels: GammaStrike[];
  total_concentration: number;
  total_net: number;
  /** Where the conventional signing crosses zero. Null when it never does. */
  flip: number | null;
  contracts: number;
  open_interest: number;
  expiries: number;
  /** Open interest predates the session this page is showing. */
  stale?: boolean;
  /** Absent on profiles stored before books were labelled. */
  book?: GammaBook;
  /** The strikes with the most open interest near the price, with the chance
   *  the options give of closing beyond each (and of touching it) by the
   *  next monthly expiry. Absent on profiles stored before they existed. */
  nodes?: GammaNode[];
}

/** The move each expiry's volatility prices, for the cone on the chart. */
export interface ImpliedCone {
  spot: number | null; as_of: string | null; stale: boolean;
  points: { expiry: string; days: number; iv: number; move_pct: number }[];
}

export interface GammaNode {
  strike: number; open_interest: number; side: "above" | "below";
  close_beyond: number; touch: number; by: string;
}

export interface StockFile {
  symbol: string; name: string; industry: string; themes: string[];
  list_date: string | null; as_of: string;
  /** The industry's page, when the file carries it. */
  industry_slug?: string;
  rs_rating: Rating; rs_change_m1: number | null; market_cap: number | null;
  /** "share_class" when the cap is one class's shares times its price: a floor. */
  market_cap_basis?: "company" | "share_class";
  /** Whether it is in the S&P 500. Null until the list has been fetched
   *  once, which is not the same as false. */
  sp500?: boolean | null;
  quadrant: string | null;
  bars: Bar[];          // expanded from compact rows by lib/data
  setups: Setup[];
  primary_setup: Setup | null;
  base_history: BaseStructure[];
  insiders: InsiderSummary | null;
  /** Trades in this stock by members of the House over the last year,
   *  newest first. Null (or absent) before the reports have ever been read,
   *  which is not the same as an empty list. */
  congress?: CongressTrade[] | null;
  gamma: GammaProfile | null;
  /** This name has gamma and it is behind the paywall. Distinct from `gamma`
   *  being null, which means there was nothing to publish — most of the
   *  universe has no listed options at all, and a page that conflated the two
   *  would advertise a subscription over companies that have nothing to sell. */
  gamma_gated?: boolean;
  /** One standard deviation by each expiry, from the company's own chain. */
  implied_cone?: ImpliedCone | null;
  forecast: Forecast | null;
  /** This company has analyst coverage and it is behind the paywall. Distinct
   *  from `forecast` being null, which means nobody covers it — a fact about
   *  the company, not about what you have paid for. */
  forecast_gated?: boolean;
  /** Average move across recent earnings reports; the dated reports are
   *  behind the paywall when `earnings_moves_gated` is set. */
  earnings_moves?: EarningsMoves | null;
  earnings_moves_gated?: boolean;
  /** The last four reported quarters against the estimate. */
  eps_record?: EpsRecord | null;
  /** The move the options price into the next report (Market Desk's chain
   *  read), and whether the last priced move held. */
  earnings_priced?: EarningsPriced | null;
  earnings_priced_last?: EarningsPricedLast | null;
  /** FINRA short interest and the desk's squeeze read. Null means the desk
   *  did not look at this name that night, not that nobody is short. */
  short_interest?: ShortInterest | null;
  squeeze?: SqueezeRead | null;
  /** The desk's read of this company's option chain, and FINRA's daily
   *  short volume for it. Null means the desk did not read this name, never
   *  that there is nothing to read. */
  options_read?: OptionsRead | null;
  /** The session's option volume for this name, when it is one of the free
   *  sample. Null for every other name, whether or not it has any. */
  options_volume?: OptionsVolume | null;
  /** This name has a day's option volume and it is behind the paywall. As
   *  with gamma, distinct from having none to publish. */
  options_volume_gated?: boolean;
  short_volume?: ShortVolume | null;
  /** How many of the Market Desk's tracked funds hold it. The fund list is
   *  behind the paywall when `holders_gated` is set. */
  holders?: HolderCounts | null;
  holders_gated?: boolean;
  /** What it has spent on its own stock, the programmes it has announced and
   *  its buyback window. Behind the paywall when `buyback_gated` is set. */
  buyback?: BuybackBlock | null;
  buyback_gated?: boolean;
  /** The days it has reported earnings, oldest first, for the chart. */
  reported?: string[];
  /** Each month's change by year, and its runs into past reports. Behind the
   *  paywall when `history_gated` is set. */
  history?: StockHistoryBlock | null;
  history_gated?: boolean;
  /** The stock against the S&P 500, one value a bar, 100 at the first. */
  rs_line?: (number | null)[];
  /** The sessions the line closed at a year's high. */
  rs_line_highs?: string[];
  rs_line_read?: RsLineRead | null;
  /** The last report it gapped up on. Null when it did not. */
  earnings_gap?: EarningsGap | null;
  /** What analysts changed in the last three months, newest first. Behind
   *  the paywall when `rating_changes_gated` is set. */
  rating_changes?: RatingChange[] | null;
  rating_changes_gated?: boolean;
  /** The days its share supply is expected to change: a lock-up ending, its
   *  buyback window opening or shutting, a programme running out. Behind the
   *  paywall when `supply_gated` is set. */
  supply_dates?: CatalystEvent[] | null;
  supply_gated?: boolean;
  /** Red flags, senior changes and restructurings it has filed lately, newest
   *  first. Behind the paywall when `filings_gated` is set. */
  filings?: FilingEvent[] | null;
  filings_gated?: boolean;
  /** Trailing twelve months from the company's own XBRL filings. */
  fundamentals?: Fundamentals | null;
  /** Prices tested three or more times in the last 120 sessions. */
  levels?: LevelsSummary | null;
  /** Anchored VWAPs, one an anchor the stock has. From daily bars. */
  avwap?: AnchoredVwap[];
  /** Where it sits against its own industry, and the industry against the
   *  S&P 500. Absent on files written before the layers existed. */
  leadership?: LeadershipReading | null;
  /** Lowest low and highest high over up to 252 sessions. */
  range_52w?: { low: number; high: number; sessions: number } | null;
  /** This stock has more completed bases than the free sample shows. Flag
   *  false with an empty `base_history` means there is genuinely nothing to
   *  compare the current structure with. */
  xray_gated?: boolean;
  /** The Levels and Options tabs are the subscriber's on this page: the file
   *  does not carry `levels`, `avwap`, `options_read` or `implied_cone`, and a
   *  subscriber's page fetches them (stocks/paid/<symbol>.json). False on the
   *  few sample pages kept whole; absent on files from before 2026-12. */
  levels_gated?: boolean;
  options_gated?: boolean;
  /** How many completed bases there are in total, so the page can say how
   *  much of the comparison it is showing. */
  base_history_total?: number;
  news: Headline[];
  desk_signals: DeskSignal[];
  /** The one sentence the Market Desk's brief led this name with, from the
   *  run dated `d`. Null when the brief did not rank the name, which says
   *  nothing about it. */
  desk_story?: DeskStory | null;
  /** The published 200-day line, aligned to `bars`. The 9, 21 and 50 are
   *  derived in the browser from those same bars.
   *
   *  Optional on purpose: a file published before moving averages existed has
   *  no such field, and that is a different fact from a stock with under a
   *  year of history, whose field is present and empty. `planMovingAverages`
   *  tells the reader which of the two applies. */
  sma200?: (number | null)[];
  catalyst_roadmap: CatalystEvent[];
  peers: { industry: { symbol: string; name: string; rs_rating: Rating }[];
           theme: { symbol: string; name: string; rs_rating: Rating }[] };
  /** Why this stock is on none of the screens, measured against the
   *  base-and-breakout thresholds. Present only when `setups` is empty --
   *  there is nothing to explain about a stock that is on a screen. Null when
   *  it has too little history for the checks to mean anything. */
  structure_check?: StructureCheckRow[] | null;
}

/** One line of that answer. `met: null` is a third state and not a failure:
 *  the check could not be run at all, which is what "needs a base first"
 *  means. */
export interface StructureCheckRow {
  label: string; met: boolean | null; detail: string;
}

/** A broad-market index row for the home page strip. `above_200` is null when
 *  the symbol has under 200 sessions -- not enough history to have an answer. */
export interface IndexRow {
  symbol: string; name: string; close: number;
  change_pct: number | null;
  above_200: boolean | null;
  vs_200_pct: number | null;
  sessions: number;
  /** Three months of closes, 0-100 across their own range, and the move. */
  spark?: number[] | null;
  spark_change_pct?: number | null;
}

/** Is the benchmark above its 200-day line? `above` is null for "cannot say",
 *  which is a third state and not the same as false. */
export interface RegimeStatus {
  symbol: string;
  above: boolean | null;
  vs_200_pct: number | null;
  sessions: number;
  note: string;
}

export interface IndexesFile {
  as_of: string; benchmark: string;
  regime: RegimeStatus;
  rows: IndexRow[];
  /** Null when the indexes agree; absent on older files. */
  divergence?: IndexDivergence | null;
}

export interface BreadthCard {
  key: string; label: string; unit: "percent" | "count"; value: number;
  counts: Record<string, number>;
  prior_day: number | null; week_ago: number | null; wow_delta: number | null;
  series: { date: string; value: number }[];
  note: string;
}

export interface RotationPoint {
  id: string; label: string; name: string;
  x: number | null; y: number | null; quadrant: string | null;
  size: number; members?: number; leaders?: number; fresh_breakouts?: number;
}

export interface GroupRow {
  slug: string; kind: string; name: string; members: number;
  rs_rating: number | null; avg_member_rs: number; leaders: number;
  fresh_breakouts: number; market_value: number; symbols: string[];
  rs_change_w1: number | null; rs_change_m1: number | null; rs_change_m3: number | null;
  members_detail?: {
    symbol: string; name: string; rs_rating: Rating; rs_change_m1: number | null;
    market_cap: number | null; industry: string; themes: string[];
    screens: string[]; stage: string | null;
  }[];
}

export interface IVRow {
  ticker: string; name: string; event_type: string; event_label: string;
  event_date: string; confirmed: string; days_until: number;
  catalyst_expiry: string; catalyst_iv: number; neighbour_iv: number;
  iv_richness: number; iv_band: string; dots: number; week_of: string;
  neighbours: { expiry: string; iv: number }[];
}

export interface LearnFile {
  screen: string; name: string; shape: string; description: string;
  concepts: { title: string; text: string; anchor: string }[];
  funnel: { title: string; text: string; key: string }[];
  funnel_preface: string;
  funnel_callout: { text: string; cta: string; href: string };
  params: ParamSpec[];
  trade_steps: { step: number; title: string; text: string; tone: string }[];
  trade_steps_preface: string;
}

export interface ParamSpec {
  key: string; label: string; kind: string; default: unknown; value: unknown;
  minimum: number | null; maximum: number | null; step: number | null;
  unit: string; funnel_title: string; funnel_text: string; help: string;
}

export interface BreakoutOutcome {
  symbol: string; name: string; breakout_date: string; sessions_since: number;
  breakout_close: number; pivot: number; last_close: number;
  now_pct: number; peak_pct: number; worst_pct: number;
  failed_fast: boolean; now_below_pivot: boolean;
  rs_at_breakout: number | null;
  /** Return at a fixed number of sessions after the breakout, with the
   *  benchmark over the same sessions. Absent until the breakout is that old. */
  horizons?: Record<string, { pct: number; bench_pct: number | null }>;
}

export interface FollowThroughHorizon {
  n: number;
  median_pct: number | null;
  share_up_pct: number | null;
  /** Median of (breakout return minus benchmark return) over the same sessions. */
  median_vs_bench_pct: number | null;
}

export interface FollowThroughScreen {
  screen: string; name: string; window_days: number;
  total: number; settled: number; too_soon: number;
  up: number; down: number; failed_fast: number; below_pivot: number;
  median_now_pct: number | null; median_peak_pct: number | null;
  share_up_pct: number | null; share_failed_pct: number | null;
  horizons?: Record<string, FollowThroughHorizon>;
  breakouts: BreakoutOutcome[];
}

export interface FollowThroughFile {
  as_of: string | null;
  window_days: number;
  benchmark?: string;
  horizons?: number[];
  screens: Record<string, FollowThroughScreen>;
}

export interface InsiderTrade {
  traded_at: string; owner: string; role: string; code: string;
  what: string;
  /** True only for an open-market buy or sell — someone's decision. Awards,
   *  option exercises and tax withholding are mechanics, not decisions. */
  decision: boolean;
  shares: number | null; price: number | null; value: number | null;
  direction: "buy" | "sell";
}

export interface InsiderSummary {
  symbol: string; window_days: number;
  buys: number; sells: number;
  buy_value: number; sell_value: number;
  buyers: string[]; sellers: string[];
  /** Awards, exercises, gifts and tax withholding — counted, never mixed in. */
  mechanics: number;
  recent: InsiderTrade[];
}

export interface Headline {
  published_at: string; title: string; publisher: string; url: string;
}

/** A headline on the market-wide list, which also carries the names the
 *  article was filed against. One story usually names several. */
export interface MarketHeadline extends Headline {
  tickers: string[];
  /** "analysis" | "legal" | "release" — what sort of thing was published. */
  kind?: string;
  /** Per ticker: "setting_up", "failing", or null when it is on no screen. */
  status?: Record<string, string | null>;
  /** The article names one of the largest companies this site tracks. */
  prominent?: boolean;
}

export interface NewsFile {
  as_of: string;
  articles: MarketHeadline[];
}

export interface DeskSignal {
  as_of: string; source: string; reason: string; detail: string;
  magnitude: number | null; url: string;
  /** The desk believes this reading is a corporate action, not a real move. */
  suspect: boolean;
  /** The desk's own scorecard on this type of signal, or null when unscored. */
  track?: DeskTrack | null;
}

/** How a signal type has done, measured by the desk against random unflagged
 *  stocks over the following three sessions. */
export interface DeskTrack {
  /** "edge" | "inverted" | "noise" | "unclear" | "thin". "edge" on a type
   *  with no claimed direction means only a reliable effect, either way. */
  read: string;
  n: number | null;
  /** Excess three-session return over random stocks, in per cent. */
  excess3: number | null;
  /** +1 the type claims the stock rises, -1 falls, 0 makes no claim. */
  thesis: number;
  /** Sign of a measured effect, for types that claim none. */
  direction?: number;
  /** Excess over the stock's own sector ETF across the same sessions. */
  excess_sector3?: number | null;
  n_sector?: number | null;
  /** Separate nights the verdict rests on. */
  nights?: number | null;
}

export interface EarningsPriced {
  report_date: string; hour: string; expiry: string | null;
  /** ATM straddle at the first expiry covering the reaction, % of spot. */
  implied_pct: number;
  /** The night the chain was read. */
  d: string;
  /** True when that night is more than a couple of sessions behind the
   *  edition: the desk kept sending the last read it had. */
  stale?: boolean;
}

export interface EarningsPricedLast {
  report_date: string; implied_pct: number; realised_pct: number | null;
  inside: boolean | null;
  /** The night of the last read before the report, and whether it was taken
   *  too long before the print to be called what the options priced. */
  d?: string | null;
  stale?: boolean;
}

/** FINRA's consolidated short interest for one name, as the Market Desk
 *  carried it. Published twice a month, about nine business days after the
 *  settlement date; `chg_pct` is against the settlement before. */
export interface ShortInterest {
  settlement: string | null;
  shares: number | null;
  chg_pct: number | null;
  days_to_cover: number | null;
}

/** The Market Desk's nightly read of one option chain. Any field can be
 *  null when the chain could not give it. */
export interface OptionsRead {
  /** At-the-money implied volatility at thirty days, in percent. */
  iv30: number | null;
  /** Where iv30 sits between the lowest and highest stored reads, 0 to 100.
   *  Null, with iv_pct, until the desk holds twenty reads. */
  iv_rank: number | null;
  iv_pct: number | null;
  /** How many nightly reads the rank rests on. */
  iv_days: number | null;
  /** The at-the-money straddle as a percent of spot, at exp_move_expiry. */
  exp_move_pct: number | null;
  exp_move_expiry: string | null;
  /** Puts over calls, by open interest and by the session's volume. */
  pc_oi: number | null;
  pc_vol: number | null;
  /** The strikes holding the most open interest above and below spot, and
   *  their distance from it in percent. */
  call_wall: number | null; call_wall_pct: number | null;
  put_wall: number | null; put_wall_pct: number | null;
  max_pain: number | null;
  term: number | null;
  skew: number | null;
  oi_total: number | null;
  vol_total: number | null;
  /** The night the chain was read, and whether that is older than it
   *  should be for this edition. */
  d: string | null;
  stale?: boolean;
}

/** FINRA's daily short volume for one name: the share of a session's volume
 *  marked short (0.444 is 44.4%), and the mean of the twenty sessions
 *  before. `sessions` is how many the mean rests on; `d` is the session. */
export interface ShortVolume {
  ratio: number | null;
  ratio_20d: number | null;
  sessions: number | null;
  d: string | null;
}

/** The desk's squeeze read for a name its brief ranked. `short_ratio` is
 *  FINRA short volume over total for the latest session (0.58 is 58%).
 *  The options fields are null when the name has no listed options. */
export interface SqueezeRead {
  spot: number | null;
  net_gex: number | null;
  call_oi: number | null; put_oi: number | null;
  call_vol: number | null; put_vol: number | null;
  call_wall: number | null; call_wall_pct: number | null;
  iv30: number | null;
  short_ratio: number | null; short_ratio_20d: number | null;
  short_days: number | null;
  /** How many of the desk's three conditions are met, and which, in words. */
  met: number | null;
  why: string[] | null;
  watch: boolean | null;
}

export interface SqueezeRow extends SqueezeRead {
  symbol: string;
  name: string;
  /** Whether this site has a page for the name. */
  in_universe: boolean;
  short_interest: ShortInterest | null;
}

/** One transaction from a periodic transaction report filed with the Clerk
 *  of the House. The amount is the band the form offers, never a figure. */
export interface CongressTrade {
  member: string;
  district: string;
  type: "buy" | "sell" | "partial sale" | "exchange" | string;
  /** Whose account, when the report lets it be told: null when it does not. */
  owner: "self" | "spouse" | "joint" | "child" | null;
  traded: string | null;
  notified: string | null;
  filed: string | null;
  amount_low: number | null;
  /** Null for the open-ended top band. */
  amount_high: number | null;
  /** The band as the form states it. */
  amount: string;
  /** The Clerk's own PDF of the report. */
  url: string;
}

export interface CongressFile {
  as_of: string;
  days: number;
  count: number;
  rows: (CongressTrade & { symbol: string; name: string })[];
  by_ticker: Record<string, number>;
  filings_read: number | null;
  filings_unread: number | null;
  newest_filed: string | null;
  copy?: { header: string; footer: string };
  source: string;
}

export interface SqueezeFile {
  as_of: string;
  count: number;
  rows: SqueezeRow[];
  source: string;
}

/** Dealer gamma for one index or sector fund, in dollars per 1% move, on the
 *  convention that dealers are long calls and short puts. */
export interface DealerGammaRow {
  symbol: string; label: string;
  spot: number | null;
  net: number | null; call: number | null; put: number | null;
  /** The level where the signed total crosses zero, and its distance from
   *  spot in per cent. Null when it does not cross inside the chain. */
  flip: number | null; flip_pct: number | null;
  call_wall: number | null; put_wall: number | null;
  front_share: number | null;
  n?: number | null;
  regime: string | null;
}

export interface DealerGammaFile {
  as_of: string;
  /** The night the chains were read, and whether that is older than the
   *  edition it is printed in. */
  read_on: string | null;
  stale: boolean;
  index: DealerGammaRow[];
  sectors: DealerGammaRow[];
  source: string;
}

export interface HolderCounts {
  n: number; new: number; added: number; trimmed: number; sold: number;
  /** The quarter the 13F filings are for, and how many funds were counted. */
  period: string | null; counted: number | null;
}

export interface HolderFund {
  name: string;
  change: "new" | "increased" | "decreased" | "static" | "sold";
  /** The position's share of that fund's book, %. */
  pct: number;
}

export interface HolderDetail extends HolderCounts {
  value: number;
  funds: HolderFund[];
}

export interface Fundamentals {
  /** The end of the latest quarter in the trailing twelve months (ISO date). */
  period_end: string;
  revenue_ttm: number; revenue_growth: number | null;
  gross_margin: number | null; op_margin: number | null; net_margin: number | null;
  net_income_ttm: number | null; fcf_ttm: number | null;
  cash: number | null; net_debt: number | null; equity: number | null;
  price_to_sales: number | null; price_to_earnings: number | null;
  fcf_yield: number | null;
  /** The latest quarter read by fixed rules, with the quarters it draws.
   *  Absent until the company has been fetched since quarters were kept. */
  quarterly?: QuarterlyRead | null;
}

export interface ReadLine {
  key: string;
  /** 1 good, -1 bad, 0 neutral. */
  tone: 1 | 0 | -1;
  text: string;
}

export interface QuarterlyGlance {
  end: string;
  revenue: number | null; rev_qoq: number | null; rev_yoy: number | null;
  gm: number | null; gm_prev: number | null; gm_pp: number | null;
  op_income: number | null; op_margin: number | null;
  net_income: number | null; net_prev: number | null;
  cfo: number | null; capex: number | null; fcf: number | null; fcf_prev: number | null;
  dilution: number | null;
  cash: number | null; debt: number | null; net_cash: number | null;
  runway_q: number | null;
}

/** A filed quarter read by Market Desk's rules. */
/** The last few reported quarters against the EPS estimate. */
export interface EpsRecord {
  beats: number; misses: number; inline: number; of: number;
  latest: { date: string; eps: number; estimate: number };
}

export interface QuarterlyRead {
  /** Set when the read belongs to a recent report; `covers` says whether the
   *  quarter on file is the one reported or the one before it. */
  report_date: string | null;
  covers: boolean | null;
  glance: QuarterlyGlance;
  flags: ReadLine[];
  forensic: ReadLine[];
  takeaway: string;
  verdict: { growth: "REAL" | "WEAK" | "FLAT"; proof: "SHOWN" | "PENDING"; question: string };
  test: string;
  desk: {
    surprise_pct?: number; implied_pct?: number; realised_pct?: number;
    drift?: string; drift_date?: string;
  } | null;
  bars: { end: string; revenue: number | null; fcf: number | null; net_income: number | null }[];
  /** Set on a recent reporter's read. */
  eps_record?: EpsRecord | null;
}

export interface EarningsReadRow extends QuarterlyRead {
  symbol: string;
  name: string;
}

export interface PricedRow {
  ticker: string; report_date: string; hour?: string | null; d?: string;
  /** The read is older than it should be for this report. */
  stale?: boolean;
  expiry?: string | null; implied_pct: number | null;
  hist_avg_pct?: number | null; hist_n?: number | null; ratio?: number | null;
  realised_pct?: number | null; inside?: boolean | null;
  realised_ratio?: number | null; surprise_pct?: number | null;
}

export interface EarningsFile {
  as_of: string;
  priced: {
    as_of: string | null;
    upcoming: PricedRow[];
    settled: PricedRow[];
    tally: { n?: number; inside_pct?: number; mean_ratio?: number };
    rich: number;
  } | null;
  reads: EarningsReadRow[];
  more: { symbol: string; name: string; report_date: string;
          growth: string; proof: string }[];
  read_days: number;
}

export type LeadershipLayer =
  | "front" | "specific" | "developing" | "weak_in_strong"
  | "turning" | "caution" | "unconfirmed";

export type Alignment = "full" | "partial" | "none";

export interface LeadershipReading {
  layer: LeadershipLayer;
  label: string;
  /** The industry it is read against, or "S&P 500" when the industry is too
   *  small to make an index of. */
  vs: string;
  vs_slug: string | null;
  rs21: number | null; rs63: number | null; rs126: number | null;
  group: { aligned: Alignment | null; pos126: boolean; rs126: number | null;
           rs21: number | null } | null;
}

export interface LeadershipRow {
  symbol: string; name: string; vs: string; vs_slug: string | null;
  layer: LeadershipLayer;
  rs21: number | null; rs63: number | null; rs126: number | null;
}

export type LayerCounts = { date: string; n: number } & Record<LeadershipLayer, number>;

export interface LeadershipSummary {
  as_of: string;
  order: LeadershipLayer[];
  labels: Record<LeadershipLayer, string>;
  n: number;
  grouped: number;
  counts: LayerCounts | null;
  yesterday: LayerCounts | null;
  week_ago: LayerCounts | null;
  path: LayerCounts[];
  top: Partial<Record<LeadershipLayer, LeadershipRow[]>>;
  industries: ({ slug: string; name: string; aligned: Alignment | null;
                 rs126: number | null; n: number } & Record<LeadershipLayer, number>)[];
  industries_aligned: { full: number; partial: number; none: number;
                        positive: number; n: number };
}

export interface RadarReading {
  date: string;
  rs21: number | null; rs42: number | null; rs63: number | null;
  rs126: number | null; rs252: number | null;
  t21_63: boolean | null; t42_126: boolean | null; t63_126: boolean | null;
}

export interface RadarPair {
  a: string; b: string; label: string;
  now: RadarReading; start: RadarReading | null;
  /** The six-month reading over the last six sessions, oldest first. */
  path: (number | null)[];
  chg126: number | null;
  aligned: Alignment | null;
  /** The ratio over the last 63 sessions, rebased to 100. */
  spark: number[];
}

export interface RadarGroup {
  symbol: string; label: string; kind: "sector" | "group";
  now: RadarReading; start: RadarReading | null;
  aligned: Alignment | null; aligned_start: Alignment | null;
  chg126: number | null; chg21: number | null;
}

export interface RadarBreadth {
  date: string; n: number;
  pos21: number; pos42: number; pos63: number; pos126: number;
  full: number; partial: number; none: number;
}

export interface Radar {
  as_of: string; from: string | null; to: string | null;
  windows: number[];
  pairs: RadarPair[];
  groups: RadarGroup[];
  breadth: RadarBreadth[];
  map: { leaders: string[]; cooling: string[]; improving: string[];
         weakest: string[]; fell: string[] };
  /** Funds left out because their price history holds a bad bar. */
  unreadable?: { symbol: string; label: string }[];
  spy_week: number | null;
  read: { label: string; sub: string; reasons: string[];
          full_share: number; pos126_share: number };
  watch: { q: string; now: string; met: boolean }[];
}

export interface PriceLevel {
  price: number; touches: number;
  /** Sessions since the most recent touch. */
  sessions_ago: number;
}

/** One trip under a previous week's low, as the reclaim screen found it. */
export interface ReclaimDetails {
  /** The Monday of the week whose low was broken. */
  week_of: string;
  level: number;
  undercut_date: string;
  low: number; low_date: string; undercut_pct: number;
  /** Null while the stock is still under the level with time left. */
  reclaim_date: string | null;
  /** 0 is under it and back above it in one session. */
  sessions_to_reclaim: number | null;
  /** Where in its own range the reclaim session closed, 0 to 100. */
  close_position?: number | null;
}

/** The average price paid since a day that mattered, from daily bars: each
 *  session's typical price weighted by its volume. Not a tick VWAP. */
export interface AnchoredVwap {
  anchor: "earnings" | "breakout" | "year";
  label: string;
  /** The first session counted. */
  from: string;
  sessions: number;
  value: number;
  above: boolean;
  /** The close against the line, in percent. */
  vs_pct: number;
  /** Set on the session the close changed sides. */
  crossed: "up" | "down" | null;
  /** Running totals before the first published bar, so the browser can draw
   *  the line from the bars it has. Both zero when the anchor is inside them. */
  seed_money: number; seed_volume: number;
}

/** What the indexes disagree about at an extreme. */
export interface IndexDivergence {
  window: number;
  kinds: { kind: "high" | "low"; alone: string[]; others: string[] }[];
  sentence: string;
}

export interface LevelsSummary {
  /** The average true range as a percent of the close: a normal day, top to
   *  bottom. Absent on files written before it was published. */
  atr_pct?: number | null;
  /** Last calendar week's high and low. */
  prior_week?: { week_of: string; high: number; low: number; sessions: number } | null;
  close: number; atr: number | null; lookback: number;
  support: PriceLevel | null; resistance: PriceLevel | null;
  /** Every level within 25% of the close, by price. */
  levels: PriceLevel[];
  /** The level the last session came to, if any: one row at most. */
  tonight?: LevelTouch[];
  /** Gaps the price has not been back to, nearest the close first. */
  gaps?: OpenGap[];
  /** The open gaps the last session traded into. */
  gaps_entered?: { date: string; direction: "up" | "down"; top: number; bottom: number;
                   closed: boolean; sessions_ago: number; earnings: boolean }[];
  /** Volume by price, approximated from daily bars. */
  volume_profile?: VolumeProfile | null;
}

export interface LevelTouch {
  kind: "support" | "resistance"; price: number; touches: number;
  sessions_ago: number; away_pct: number;
}

export interface OpenGap {
  date: string; direction: "up" | "down"; top: number; bottom: number;
  /** The nearer edge against the close: negative is below the price. */
  away_pct: number; filled_pct: number; sessions_ago: number; earnings: boolean;
}

export interface VolumeProfile {
  /** The lowest price, the width of a bin, and each bin's share per mille. */
  low: number; step: number; shares: number[];
  /** The middle of the busiest bin. */
  poc: number;
  /** The band around it holding 70% of the volume. */
  value_area: [number, number];
  shelves: { low: number; high: number; share_pct: number; side: "above" | "below" | "at" }[];
  sessions: number;
}

/** What the relative strength line is doing tonight (patterns/rsline.py). */
export interface RsLineRead {
  new_high: boolean; high_sessions_ago: number; off_high_pct: number;
  price_off_high_pct: number; before_price: boolean;
  change_3m_pct: number | null; sessions: number;
}

/** The last report the stock gapped up on, and whether it has held. */
export interface EarningsGap {
  date: string; gap_pct: number; volume_x: number; day_low: number; day_high: number;
  gap_bottom: number; close_vs_low_pct: number; close_vs_high_pct: number;
  sessions_since: number; held: boolean; gap_filled: boolean;
}

/** One firm's action on one company on one day. */
export interface RatingChange {
  day: string; firm: string; action: "up" | "down" | "init" | "main" | "reit";
  from_grade: string | null; to_grade: string | null;
  target: number | null; prior_target: number | null;
  target_move_pct: number | null; target_vs_close_pct: number | null;
}

/** A row on the At a level page or the analyst page: the stock, then the
 *  fields its own list adds. */
export interface BoardRow {
  symbol: string; name: string | null; industry?: string | null;
  close: number | null; change_pct?: number | null; rs?: number | null;
  market_cap?: number | null;
  [field: string]: string | number | boolean | null | undefined;
}

export interface BoardFile {
  as_of: string;
  lists: Record<string, { title: string; note: string; total: number; rows: BoardRow[] }>;
  copy: { header: string; footer: string };
  gated?: boolean; free_rows?: number;
  days?: number;
  asked?: { companies?: number; last?: string | null };
  /** The newest analyst action on file, for the analysts page. */
  latest?: string | null;
}

export interface MarketContextFile {
  as_of: string;
  put_call: { total: number | null; equity: number | null; index: number | null;
              spx: number | null; as_of: string; source: string } | null;
  regime: { label: string; score: number; as_of: string } | null;
  earnings_priced: { n: number; inside_pct?: number; mean_ratio?: number;
                     as_of?: string } | null;
  /** Scheduled macro releases inside the next five sessions. Usually empty. */
  events_crossing?: { date: string; name: string; label?: string | null }[];
  /** The VIX against its three-month version, from Yahoo. Absent in a tree
   *  built before it was read; null on a night with no recent reading. */
  volatility?: Volatility | null;
  source: string;
}

/** The VIX, the three-month VIX and the ratio between them for one session.
 *  `state` is one of four plain words whose bands the page states. */
export interface Volatility {
  as_of: string;
  vix: number;
  vix3m: number | null;
  ratio: number | null;
  state: "calm" | "ordinary" | "uneasy" | "stressed" | string;
  previous_vix?: number | null;
  /** The thresholds the word was chosen by: at or above for stressed and
   *  uneasy (either figure), below for calm (both). */
  bands?: Record<"stressed" | "uneasy" | "calm", { ratio: number; vix: number }>;
  source?: string;
}

/** One of the busiest contracts in a company's option trading for a session. */
export interface OptionsVolumeContract {
  expiry: string;
  side: "call" | "put";
  strike: number;
  volume: number;
  open_interest: number;
  /** Volume over open interest. Null where nothing was open. */
  multiple: number | null;
  /** Traded at least twice its open interest and at least 500 contracts. */
  unusual: boolean;
  vs_spot_pct: number | null;
}

/** One company's option trading for a session: what the nightly's chain read
 *  carried, counted only where the contract traded on the latest session. */
export interface OptionsVolume {
  symbol: string;
  /** The day the chain last traded, which the volume is of. */
  session: string | null;
  spot: number | null;
  volume: number;
  call_volume: number;
  put_volume: number;
  /** Puts for every call. Null when no calls traded. */
  put_call: number | null;
  open_interest: number;
  /** The day's volume as a share of open interest. Null with no book. */
  volume_oi: number | null;
  contracts_traded: number;
  /** How many contracts met the unusual rule. */
  unusual: number;
  expiries: number;
  /** "occ" is the clearing house's open interest; "yahoo" the thinner book. */
  oi_source: "occ" | "yahoo" | string;
  top: OptionsVolumeContract[];
  /** The edition this was stored on, and whether that is an earlier one. */
  as_of?: string;
  stale?: boolean;
  /** The mean of the company's earlier stored sessions, once there are five. */
  usual_volume?: number | null;
  usual_sessions?: number;
  vs_usual?: number | null;
  name?: string | null;
  market_cap?: number | null;
}

export interface OptionsVolumeFile {
  as_of: string;
  /** Every name that traded enough to be ranked, not the rows below. */
  count: number;
  /** Every name whose chain was read. */
  read?: number;
  rows: OptionsVolume[];
  gated?: boolean;
  free_rows?: number;
  board_rows?: number;
  thresholds?: { board_min_volume: number; unusual_multiple: number;
                 unusual_min_volume: number };
  copy: { header: string; subhead: string; footer: string };
}

/** How a stock has moved across its recent earnings reports, close before the
 *  report day to close after it. The free half is `count` and `avg_abs_pct`. */
export interface EarningsMoves {
  count: number;
  avg_abs_pct: number;
  largest?: { date: string; move_pct: number };
  up?: number;
  reports?: { date: string; move_pct: number }[];
}

/** One market in the CFTC Commitments of Traders table, from the Market Desk. */
export interface PositioningMarket {
  key: string; label: string; report: string;
  /** Whose net is shown: leveraged funds in financial futures, large
   *  speculators in commodities. */
  group: string;
  date: string; oi: number | null; net: number; chg: number | null;
  net_oi: number | null;
  pct52: number | null; pct156: number | null;
  extreme: string | null;
  weeks: number;
  history: [string, number][];
}

export interface PositioningFile {
  as_of: string;
  markets: PositioningMarket[];
  count?: number;
  gated?: boolean;
}

export interface DeskStory { text: string; d: string | null; stale: boolean }

/** One slice of the desk's fade record: `x` the mean excess return in
 *  percent against other liquid names, over `n` gaps on `nights` nights;
 *  `neg` the percent of nights below zero; `thin` while too few to read. */
export interface FadeReading {
  n: number; x: number | null; nights: number; t: number | null;
  neg: number | null; thin: boolean;
}

export interface GapFadeRow {
  ticker: string; name: string; in_universe: boolean;
  /** Signed, in percent. */
  gap: number;
  /** The name's median daily dollar volume. */
  dollar_vol: number | null;
}

export interface GapFadeFile {
  as_of: string;
  read_on: string;
  stale: boolean;
  up: GapFadeRow[]; down: GapFadeRow[];
  n_up: number; n_down: number;
  floor: number | null;
  record: {
    up?: { h3?: FadeReading | null; h20?: FadeReading | null };
    down?: { h3?: FadeReading | null; h20?: FadeReading | null };
  };
  source: string;
}

export interface DeskRun {
  as_of: string; generated_at: string; universe_size: number | null;
  /** Per scanner: "ok" | "failed" | "missing". An empty signal set means
   *  nothing at all if the scanner that produces it did not run. */
  stage_status: Record<string, string>;
}

export interface TrendAlignment {
  sma: Record<string, number | null>;
  /** How many of 9>21, 21>50, 50>200 hold. Three is a full stack. */
  rungs: number;
  stacked: boolean;
  price_above_all: boolean;
  /** Sessions the stack has held, or null when it is not stacked. */
  stacked_sessions: number | null;
  cooling: boolean;
}

/** Every ranked stock as one character, strongest first: 3 above both the
 *  50 and 200-day lines, 2 above the 200 only, 1 above the 50 only, 0 under
 *  both. */
export interface BreadthBarcode {
  as_of: string;
  n: number;
  ticks: string;
  counts: Record<string, number>;
  labels: Record<string, string>;
  /** Share above both lines in each tenth of the ranking, strongest first. */
  healthy_by_tenth: (number | null)[];
}

/** One night's front page, kept: the read, its four checks, where strength
 *  sat and the breadth strip. `rebuilt` editions were recomputed from the
 *  breadth history and carry the read and its checks only. */
export interface EditionCheck { label: string; value: string; score: -1 | 0 | 1 }
export interface Edition {
  date: string; headline: string; blurb: string;
  meter: EditionCheck[]; checks: string[];
  indexes?: { symbol: string; close: number | null; vs_200_pct: number | null; above_200: boolean | null }[];
  radar?: {
    label: string; sub: string;
    pairs: { label: string; rs126: number | null; start126?: number | null }[];
    leaders: string[]; weakest: string[];
    front: number | null; front_week_ago: number | null;
  } | null;
  layers?: {
    counts: LayerCounts; order: LeadershipLayer[];
    labels: Record<LeadershipLayer, string>; front: string[];
  } | null;
  tenths?: number[];
  barcode?: { n: number; counts: Record<string, number>; labels: Record<string, string> } | null;
  breadth: { key: string; label: string; value: number; unit: "percent" | "count" }[];
  screens?: { key: string; name: string; total: number }[];
  universe?: number | null;
  rebuilt: boolean;
  newer: string | null; older: string | null;
}
export interface EditionIndex {
  as_of: string; count: number;
  editions: {
    date: string; headline: string; scores: (-1 | 0 | 1)[];
    label: string | null; front: number | null;
    breakouts: number | null; failed: number | null; rebuilt: boolean;
  }[];
}

/** One screen at one horizon on the record: counted from follow-through. */
export interface ScreenRecordHorizon {
  n: number;
  up: number;
  share_up_pct: number | null;
  /** Closed above the pivot it cleared, at the horizon. */
  held: number;
  share_held_pct: number | null;
  mean_pct: number | null;
  median_pct: number | null;
  bench_mean_pct: number | null;
  bench_median_pct: number | null;
  median_vs_bench_pct: number | null;
}

export type ScreenRecordStatus = "holding" | "on_watch" | "too_few";

export interface ScreenRecordRow {
  screen: string;
  name: string;
  status: ScreenRecordStatus;
  label: string;
  /** The sentence, with its numbers, that says why the status is what it is. */
  reason: string;
  /** False for a screen whose past breakouts cannot be rebuilt at all. */
  measured: boolean;
  total: number;
  settled: number;
  failed_fast: number;
  share_failed_pct: number | null;
  horizons: Record<string, ScreenRecordHorizon>;
}

/** market/record.json: every screen's results and which are on watch. */
export interface ScreenRecordFile {
  as_of: string | null;
  window_days: number | null;
  benchmark: string;
  horizons: number[];
  rule: { judge_horizon: number; min_to_judge: number; min_share_up_pct: number; text: string };
  counts: Record<ScreenRecordStatus, number>;
  copy: { baseline: string; survivorship: string; held: string };
  screens: ScreenRecordRow[];
}

export type LedgerVerdict = "held" | "refuted" | "refused" | "adopted" | "open";

export interface LedgerEntry {
  id: string;
  date: string;
  question: string;
  measured: string;
  result: string;
  verdict: LedgerVerdict;
  /** Where in the repository the measurement is recorded. */
  source: string[];
  /** Only on an open question. */
  waiting_for: string | null;
}

/** research/ledger.json: every question put to real data, failures kept. */
export interface LedgerFile {
  as_of: string;
  verdicts: Record<LedgerVerdict, string>;
  counts: Record<LedgerVerdict, number>;
  note: string;
  entries: LedgerEntry[];
}

/** One fund on the Indexes & ETFs page (market/etfs.json, rankings/etfs.py).
 *  Returns are close to close, in per cent; null where the history is short.
 *  `suspect` marks a fund whose recent bars hold a move no fund makes (a bad
 *  print or an unadjusted split): it carries no figures, by design. */
export interface EtfRow {
  symbol: string; name: string; group: string; as_of: string;
  close: number; sessions: number; suspect?: boolean;
  d1?: number | null; w1?: number | null; m1?: number | null; m3?: number | null;
  y1?: number | null; ytd?: number | null;
  vs50?: number | null; vs200?: number | null;
  high_52w?: number; low_52w?: number; from_high?: number | null;
  spark?: number[] | null;
  /** 1-99 against the other funds on the page, not against stocks. */
  rs: number | null;
}

/** An index level from Yahoo. `available: false` carries no figure and says why. */
export interface IndexLevel {
  symbol: string; name: string; tracks: string | null; available: boolean;
  why?: string; as_of?: string; close?: number;
  d1?: number | null; w1?: number | null; m1?: number | null; m3?: number | null;
  high_52w?: number; from_high?: number | null; spark?: number[] | null;
}

export interface EtfBoard {
  as_of: string; count: number; missing: string[];
  groups: { slug: string; name: string; rows: EtfRow[] }[];
  /** Funds the Sectors pages name that are not on the map: priced and given
   *  pages, unranked. Absent on files from before they were read. */
  others?: EtfRow[];
  indexes: { as_of: string; rows: IndexLevel[]; available: number };
  /** Fund setups that are building or just broke out. Absent on older files. */
  screens?: FundScreenRow[];
  screen_count?: number;
  /** `screens` is a sample; the list is the subscriber's (market/etf-screens.json). */
  screens_gated?: boolean;
  screens_total?: number;
}

/** A fund on a screen, for the board's list (stages forming and fresh only). */
export interface FundScreenRow {
  symbol: string; name: string; group: string | null;
  screen: string; screen_name: string; stage: string; stage_label: string;
  direction: string; pivot: number; close: number; now_vs_pivot_pct: number | null;
  breakout_date: string | null; rs: number | null; met: number | null; total: number | null;
}

/** One fund's page (etfs/<SYMBOL>.json). */
export interface EtfFile extends EtfRow {
  /** Support, resistance, last week's range: the stock page's levels. */
  levels?: LevelsSummary | null;
  avwap?: AnchoredVwap[];
  /** Levels are the subscriber's on this fund's page (etfs/paid/<symbol>.json). */
  levels_gated?: boolean;
  /** The stock screens' detectors run on this fund, best stage first. */
  setups?: Setup[];
  primary_setup?: Setup | null;
  screen_names?: Record<string, string>;
  stage_labels?: Record<string, string>;
  group_name: string | null;
  bars: Bar[];
  sma200: (number | null)[];
  peers: { symbol: string; name: string; d1: number | null; w1: number | null;
           m1: number | null; m3: number | null; rs: number | null }[];
  funds_ranked: number;
}

/** Early leaders (market/early-leaders.json, rankings/early.py). A sign is
 *  true, false, or null when it could not be measured for that stock. */
export type EarlySign = "rs_waking" | "new_uptrend" | "sales_accelerating" | "group_turning" | "funds_buying";
export interface EarlyRow {
  symbol: string; name: string; industry: string; close: number | null;
  rs: number | string | null; rs_before: number | string | null;
  vs200: number | null; m3: number | null;
  signs: Record<EarlySign, boolean | null>; met: number; measured: number; core: boolean;
  themes: string[];
}
export interface EmergingTheme {
  slug: string; name: string; members: number;
  rs_now: number; rs_before: number; rs_rise: number;
  above_now: number; above_before: number;
  turning: string[]; waking: string[]; emerging: boolean;
}
export interface EarlyLeadersFile {
  as_of: string; labels: Record<EarlySign, string>;
  rules: { rs_now: number; rs_before: number; lookback: number };
  leaders: EarlyRow[]; watch: EarlyRow[]; themes: EmergingTheme[];
  /** The public file is a sample: the first few leaders and themes, no watch
   *  list, and `counts` of the whole. Absent on files from before 2026-12. */
  gated?: boolean; free_rows?: number;
  counts?: { leaders: number; watch: number; themes: number };
}

/** Treasury yields (market/rates.json, data/treasury.py). Changes are in
 *  basis points: hundredths of a percentage point. */
export interface RatesFile {
  as_of: string;
  available: boolean;
  why?: string;
  /** The session being published, when the curve's own date is older. */
  session?: string;
  stale?: boolean;
  curve?: { tenor: string; months: number; yield: number;
            w1: number | null; m1: number | null; m3: number | null }[];
  spreads?: Record<string, { label: string; now: number | null;
                             w1: number | null; m1: number | null; m3: number | null }>;
  inverted?: boolean;
  /** [date, 3-month, 2-year, 10-year, 2s10s] a session, oldest first. */
  history?: [string, number | null, number | null, number | null, number | null][];
  source?: string;
}

/** Hedge funds (market/funds.json, publish/funds.py): the tracked funds'
 *  13F holdings across stocks and fund by fund. The public file carries the
 *  first rows of each list and each fund's counts; a subscriber's copy has
 *  the full lists and each fund's positions. */
export interface FundStockRow {
  symbol: string; name: string; page: boolean;
  n: number; new: number; added: number; trimmed: number; sold: number; value: number | null;
}
export interface FundPosition { symbol: string; name: string; page: boolean; change: string; pct: number }
export interface TrackedFund {
  name: string; positions: number; new: number; added: number; trimmed: number; sold: number;
  top?: FundPosition[]; opened?: FundPosition[]; exited?: FundPosition[];
}
export interface FundsFile {
  period: string | null; counted: number | null; tracked: number | null; stocks: number;
  labels: Record<string, string>;
  lists: Record<string, { total: number; rows: FundStockRow[] }>;
  funds: TrackedFund[];
  gated?: boolean; free_rows?: number;
}

/** Buybacks, from each company's own filings (data/buybacks.py). Every figure
 *  carries the date it is for. */
export interface BuybackStated { amount: number; as_of: string; first_stated?: string }
/** Whether its window to buy is, by common practice, open. An estimate. */
export interface BuybackWindow {
  state: "open" | "closed";
  since: string | null;
  until: string;
  basis: "reported" | "expected" | "typical";
}
export interface BuybackAnnouncement {
  filed: string;
  kind: "new" | "increase" | "accelerated" | "tender" | string;
  amount: number | null; total: number | null; shares: number | null;
  expires: string | null; pct_cap: number | null;
  quote: string; url: string;
  /** Set when it was taken from a press report, not a filing: who reported it. */
  reported_by?: string;
}
/** A stock's own calendar (publish/history.py). */
export interface StockHistoryBlock {
  /** Each calendar month's change, close to close, oldest first. */
  months: { year: number; month: number; pct: number; partial: boolean }[];
  /** The change over the sessions before each past report. */
  runs: { sessions: number; rows: { date: string; pct: number }[];
          median: number | null; up: number; of: number } | null;
  from: string;
}
/** Whether the share count is actually falling: the weighted-average diluted
 *  count for the latest quarter or year filed, against the same period a
 *  year before (restated for splits). */
export interface BuybackShares {
  shares: number; as_of: string; period: "quarter" | "year";
  year_ago: number; year_ago_as_of: string; change_pct: number;
}
/** One company's buybacks, on its own page. */
export interface BuybackBlock {
  quarters: { end: string; spent: number }[];
  spent_ttm: number | null; spent_prior_ttm: number | null;
  pct_cap: number | null;
  authorized: BuybackStated | null;
  remaining: BuybackStated | null;
  window: BuybackWindow | null;
  announced: BuybackAnnouncement[];
  shares?: BuybackShares | null;
}
export interface BuybackRow {
  symbol: string; name: string;
  spent_ttm: number | null; spent_prior_ttm: number | null; pct_cap: number | null;
  last_quarter: { end: string; spent: number } | null;
  authorized: BuybackStated | null; remaining: BuybackStated | null;
  window: BuybackWindow | null;
  shares?: BuybackShares | null;
}
export type BuybackAnnouncedRow = BuybackAnnouncement & { symbol: string; name: string };
export interface BuybacksFile {
  as_of: string;
  counts: { companies: number; buying: number; announced: number; announced_days: number;
            opening: number; opened: number; spent_ttm: number;
            counted?: number; shrinking?: number; diluting?: number; buying_not_shrinking?: number };
  lists: {
    announced: { total: number; rows: BuybackAnnouncedRow[] };
    spenders: { total: number; rows: BuybackRow[] };
    by_size: { total: number; rows: BuybackRow[] };
    opening: { total: number; rows: BuybackRow[] };
    opened: { total: number; rows: BuybackRow[] };
    /** Absent on a file from before the share count was read. */
    shrinking?: { total: number; rows: BuybackRow[] };
    diluting?: { total: number; rows: BuybackRow[] };
  };
  labels: Record<string, string>;
  copy: { header: string; footer: string };
  gated?: boolean; free_rows?: number;
}

/** Filings worth knowing, from 8-Ks (data/filings.py). One event is one thing
 *  a filing said: a flag by its item number, or a senior change read from it. */
export interface FilingEvent {
  filed: string;
  kind: string;
  /** The event in a line of plain words. */
  what: string;
  role?: string | null; person?: string | null;
  effective?: string | null; reason?: string | null;
  /** The filing's own sentence, where the event was read from its text. */
  quote: string;
  url: string;
  group?: FilingList;
  /** The form filed, where it is not an 8-K: 424B5, 13D and so on. */
  form?: string | null;
  /** An offering: how it is sold, its gross size and that against market value. */
  how?: string | null; amount?: number | null; pct_cap?: number | null;
  /** An offering whose filing states a lock-up: its length and the day it ends. */
  lockup_days?: number | null; lockup_ends?: string | null;
  /** A lock-up row: "offering" when it came with an offering and not an IPO. */
  after?: string | null;
  /** A large holder: per cent of the class, as of `effective`. */
  percent?: number | null;
  /** A notice of sale made under a plan set in advance. */
  planned?: boolean;
  /** A lock-up: days until its estimated end; negative once past. `priced`
   *  when the 180 days run from an IPO pricing date on file. */
  days_left?: number;
  priced?: boolean;
  /** The cross-reference: what lined up at this company, each with its date. */
  signals?: FilingSignal[];
  /** A stock on a screen: which way its signals lean, and the screens. */
  tone?: "tailwind" | "warning" | "mixed";
  screens?: { screen: string; name: string; stage: string }[];
}
/** Something filed about a company in the last thirty days, as a short
 *  signal. `tone` is how it leans for somebody looking at a long setup. */
export interface FilingSignal {
  family: string; label: string; date: string;
  tone?: "tailwind" | "warning" | "neutral";
}
export type FilingList = "lined_up" | "setups" | "flags" | "executives" | "restructuring" | "offerings"
  | "stakes" | "deals" | "planned" | "dividends" | "contracts" | "ipos" | "lockups" | "index";
/** `also`: what else is going on at the same company, beside this row.
 *  `followed` is false on an IPO row for a company the site has no page for. */
export type FilingRow = FilingEvent & { symbol: string; name: string; also?: string[]; followed?: boolean };
export interface FilingsFile {
  as_of: string;
  days: number;
  counts: { flags: number; executives: number; restructuring: number; week: number }
    & Partial<Record<FilingList, number>>;
  /** A file from before a list existed does not carry it. */
  lists: Record<"flags" | "executives" | "restructuring", { total: number; rows: FilingRow[] }>
    & Partial<Record<FilingList, { total: number; rows: FilingRow[] }>>;
  labels: Record<string, string>;
  copy: { header: string; footer: string };
  gated?: boolean;
  free_rows?: number;
  /** What stocks went on to do after each kind of event (data/outcomes.py). */
  record?: FilingRecord | null;
}
export interface FilingRecord {
  as_of: string; since: string | null; benchmark: string | null;
  horizons: number[]; min_events: number;
  /** `median5`, `up5` and the like are absent until enough events have settled. */
  rows: { key: string; label: string; events: number;
          n5?: number; median5?: number; up5?: number;
          n20?: number; median20?: number; up20?: number }[];
}
