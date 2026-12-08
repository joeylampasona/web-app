/**
 * The parts of sector research a browser component needs: the shapes and the
 * labels, without the file reads in lib/sectors (which is server-only).
 */

export type Standing = "near" | "extended" | "stretched" | "below" | "untracked";

/** Distance from the 50-day, in words a reader can act on without being told to. */
export const STANDING: Record<Standing, { label: string; badge: string; blurb: string }> = {
  near:      { label: "Near 50-day", badge: "badge--gain",  blurb: "0 to 12% above its 50-day average" },
  extended:  { label: "Extended",    badge: "badge--warn",  blurb: "12 to 20% above its 50-day average" },
  stretched: { label: "Stretched",   badge: "badge--loss",  blurb: "More than 20% above its 50-day average" },
  below:     { label: "Below 50-day", badge: "badge--brand", blurb: "Under its 50-day average: a downtrend until it reclaims it" },
  untracked: { label: "Not tracked", badge: "",             blurb: "Outside the universe this site follows; no figure is shown" },
};

export function standingOf(vs50: number | null): Standing {
  if (vs50 == null) return "untracked";
  if (vs50 < 0) return "below";
  if (vs50 <= 12) return "near";
  if (vs50 <= 20) return "extended";
  return "stretched";
}

export interface NameRead {
  symbol: string; role: string; binary: boolean; tier: "solid" | "speculative";
  layer: string; layerSlug: string;
  standing: Standing;
  close: number | null; change_pct: number | null;
  sma50: number | null; vs50: number | null;
  /** The nearest dated event inside the window: a scheduled report from the
   *  pipeline's roadmap, or an entry from the sector's own calendar. */
  event: { date: string; days: number; label: string; firm: boolean } | null;
  /** Close-to-close returns over each window, from the same nightly bars. */
  ret: Returns;
  /** The last three months of closes, stretched 0-100 for a sparkline. */
  spark: number[] | null;
  rs: number | null;
  name: string | null;
  /** Latest regular dividend times its frequency, over tonight's close. Null
   *  for a company that pays none or has not been asked yet. */
  yield: number | null;
}

export type Period = "d1" | "w1" | "m1" | "m3";
export type Returns = Record<Period, number | null>;
/** Sessions back for each window. */
export const PERIOD_BARS: Record<Period, number> = { d1: 1, w1: 5, m1: 21, m3: 63 };
export const PERIOD_LABEL: Record<Period, string> = { d1: "Day", w1: "Week", m1: "Month", m3: "3 months" };

/** The return that gets the strongest shade in each window. A day's 5% is as
 *  loud as a quarter's 35%, so the map has colour in it whatever the window. */
export const FULL: Record<Period, number> = { d1: 5, w1: 10, m1: 20, m3: 35 };

export function heat(v: number | null, period: Period): string | undefined {
  if (v == null || v === 0) return undefined;
  const strength = Math.min(Math.abs(v) / FULL[period], 1);
  const pct = Math.round(10 + strength * 48);
  return `color-mix(in srgb, ${v > 0 ? "var(--gain)" : "var(--loss)"} ${pct}%, var(--surface-1))`;
}

export function pct(v: number | null | undefined, digits = 1): string {
  if (v == null) return "—";
  const r = Number(v.toFixed(digits));
  return `${r > 0 ? "+" : r < 0 ? "−" : ""}${Math.abs(r).toFixed(digits)}%`;
}

