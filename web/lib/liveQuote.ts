/**
 * One price for one symbol, read when a page asks for it.
 *
 * Two free sources, in order. Cboe's delayed quotes first: fifteen minutes
 * behind and published on its own site. Since December 2026 it has answered
 * automated requests with a 403 (the nightly logs "http_403" on every name),
 * so it is asked, and when it refuses, Finnhub is: real-time on the free plan,
 * sixty requests a minute, and only when FINNHUB_API_KEY is set on the site.
 *
 * Each source's answer is cached for LIVE_CACHE_SECONDS, so one request a
 * minute per symbol reaches either of them however many people are looking.
 * A refusal or an outage returns null and the page shows the last close,
 * which is what it showed before any of this existed.
 */
import { fetchLiveQuote as fetchCboe, LIVE_CACHE_SECONDS, type LiveQuote } from "./cboeQuote";

export type QuoteSource = "cboe" | "finnhub";

export interface SourcedQuote extends LiveQuote {
  source: QuoteSource;
}

const FINNHUB_URL = "https://finnhub.io/api/v1/quote";

function finnhubKey(): string {
  // An explicit "off" stands the source down without removing the key.
  if ((process.env.LIVE_QUOTES_FINNHUB ?? "").trim().toLowerCase() === "off") return "";
  return (process.env.FINNHUB_API_KEY ?? "").trim();
}

/** Finnhub's quote object, mapped to the same shape as Cboe's. */
export function mapFinnhub(data: Record<string, unknown>): LiveQuote | null {
  const n = (v: unknown) => (typeof v === "number" && Number.isFinite(v) ? v : 0);
  const last = n(data.c);
  // An unknown symbol answers with zeros, not an error.
  if (last <= 0) return null;
  const previous = n(data.pc);
  const seconds = n(data.t);
  return {
    last: Math.round(last * 1e4) / 1e4,
    prev_close: previous > 0 ? Math.round(previous * 1e4) / 1e4 : null,
    change_pct: previous > 0 ? Math.round((last / previous - 1) * 1e4) / 100 : null,
    at: seconds > 0 ? new Date(seconds * 1000).toISOString() : null,
  };
}

export async function fetchFinnhub(symbol: string): Promise<LiveQuote | null> {
  const token = finnhubKey();
  if (!token) return null;
  try {
    const url = `${FINNHUB_URL}?symbol=${encodeURIComponent(symbol.trim().toUpperCase())}`;
    const response = await fetch(url, {
      headers: { Accept: "application/json", "X-Finnhub-Token": token },
      next: { revalidate: LIVE_CACHE_SECONDS },
    });
    if (!response.ok) return null;
    return mapFinnhub((await response.json()) ?? {});
  } catch {
    return null;
  }
}

/** Cboe, then Finnhub. Null when neither answers. */
export async function readLiveQuote(symbol: string): Promise<SourcedQuote | null> {
  const cboe = await fetchCboe(symbol);
  if (cboe) return { ...cboe, source: "cboe" };
  const finnhub = await fetchFinnhub(symbol);
  if (finnhub) return { ...finnhub, source: "finnhub" };
  return null;
}
