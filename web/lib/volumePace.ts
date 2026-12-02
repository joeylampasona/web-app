import type { Quote } from "./useQuotes";

/**
 * How much of an ordinary day's volume has usually traded by each minute of
 * the session: US stocks trade most at the open and the close, so a straight
 * line through the day calls every morning busy. Minutes after 9:30 New York
 * against the share of the day's volume by then; a typical intraday profile,
 * not any one stock's.
 */
const CURVE: [number, number][] = [
  [0, 0], [15, 0.07], [30, 0.12], [60, 0.2], [90, 0.27], [120, 0.33],
  [150, 0.39], [180, 0.44], [210, 0.49], [240, 0.54], [270, 0.6],
  [300, 0.66], [330, 0.73], [360, 0.82], [375, 0.89], [390, 1],
];
const OPEN_MINUTE = 9 * 60 + 30;
/** Too early to say: in the first twenty minutes any opening print is a
 *  multiple of almost nothing. */
const EARLIEST = 20;

export function sessionShare(minute: number): number {
  if (minute <= 0) return 0;
  if (minute >= 390) return 1;
  for (let i = 1; i < CURVE.length; i += 1) {
    const [m1, s1] = CURVE[i];
    if (minute <= m1) {
      const [m0, s0] = CURVE[i - 1];
      return s0 + (s1 - s0) * ((minute - m0) / (m1 - m0));
    }
  }
  return 1;
}

/**
 * Volume so far against where an ordinary day would usually be by now.
 *
 * `at` is New York wall time with no offset, so the clock is read straight off
 * the string rather than through a Date, which would apply the reader's own
 * timezone. Null without both volumes, before twenty minutes in, or when the
 * quote is not from today's session.
 */
export function volumePace(quote: Quote, today?: string): number | null {
  const { volume, avg_volume: average, at } = quote;
  if (!volume || !average || volume <= 0 || average <= 0 || !at) return null;
  if (today && at.slice(0, 10) !== today) return null;
  const clock = /T(\d{2}):(\d{2})/.exec(at);
  if (!clock) return null;
  const minute = Number(clock[1]) * 60 + Number(clock[2]) - OPEN_MINUTE;
  if (minute < EARLIEST) return null;
  return volume / average / sessionShare(minute);
}
