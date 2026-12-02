import type { Bar, ImpliedCone } from "@/lib/types";

/** How far ahead the chart draws the cone, in calendar days. */
export const CONE_HORIZON_DAYS = 62;

export interface ConePoint { time: string; upper: number; lower: number }

const DAY = 86_400_000;
const iso = (t: number) => new Date(t).toISOString().slice(0, 10);

/**
 * One standard deviation either way from the last close, a point each weekday
 * out to the furthest expiry inside two months.
 *
 * Between expiries the variance is interpolated, not the volatility: variance
 * is what adds up over time, so the cone widens like the square root of the
 * days and bends where the options price a dated event. Holidays are not
 * skipped; a cone a day long either way is not a claim about a single day.
 */
export function conePoints(cone: ImpliedCone | null | undefined, bars: Bar[]): ConePoint[] {
  if (!cone || !cone.points?.length || !bars.length) return [];
  const last = bars[bars.length - 1];
  const start = Date.parse(`${last.time}T00:00:00Z`);
  const asOf = Date.parse(`${(cone.as_of || last.time).slice(0, 10)}T00:00:00Z`);
  const known = cone.points
    .map((p) => ({ t: p.days, w: p.iv * p.iv * (p.days / 365) }))
    .filter((p) => p.t > 0 && p.w > 0)
    .sort((a, b) => a.t - b.t);
  if (!known.length) return [];
  const end = Math.min(known[known.length - 1].t, CONE_HORIZON_DAYS);
  const variance = (t: number) => {
    let lo = { t: 0, w: 0 };
    for (const hi of known) {
      if (t <= hi.t) return lo.w + (hi.w - lo.w) * ((t - lo.t) / (hi.t - lo.t));
      lo = hi;
    }
    return lo.w;
  };
  const out: ConePoint[] = [];
  for (let at = start + DAY; (at - asOf) / DAY <= end; at += DAY) {
    const weekday = new Date(at).getUTCDay();
    if (weekday === 0 || weekday === 6) continue;
    const move = Math.sqrt(variance((at - asOf) / DAY));
    out.push({ time: iso(at), upper: last.close * (1 + move), lower: last.close * (1 - move) });
  }
  return out;
}
