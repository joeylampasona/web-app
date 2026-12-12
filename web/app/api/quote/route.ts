import { NextResponse } from "next/server";
import { worthAsking } from "@/lib/cboeQuote";
import { getStock } from "@/lib/data";
import { readLiveQuote } from "@/lib/liveQuote";

/**
 * One stock's price, read now: the number at the top of its page.
 *
 * Only for a stock the site has a page for, so a stranger cannot spend the
 * site's sixty Finnhub requests a minute on symbols nobody reads. Outside
 * the hours a price can still move (4am to 9pm New York, weekdays) nothing
 * is asked and the page keeps the close. A source that will not answer
 * returns `quote: null`, and the page keeps whatever it had.
 */
export const dynamic = "force-dynamic";

export async function GET(request: Request) {
  const symbol = (new URL(request.url).searchParams.get("symbol") ?? "").trim().toUpperCase();
  if (!/^[A-Z.\-]{1,8}$/.test(symbol)) {
    return NextResponse.json({ error: "bad symbol" }, { status: 400 });
  }
  if (!getStock(symbol)) return NextResponse.json({ error: "not found" }, { status: 404 });
  const quote = worthAsking() ? await readLiveQuote(symbol) : null;
  return NextResponse.json(
    { symbol, quote, read_at: quote ? new Date().toISOString() : null },
    { headers: { "Cache-Control": "public, max-age=30" } },
  );
}
