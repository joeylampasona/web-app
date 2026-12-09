import { NextResponse } from "next/server";
import { getStock } from "@/lib/data";

export const dynamic = "force-dynamic";

/**
 * How many of the tracked funds hold one stock, and what they did with it
 * last quarter: the counts that are already on the stock's own page, for the
 * ticker box on the Hedge funds view. Which funds they are is not here. That
 * is a subscriber's document and is asked for separately, with their token.
 */
export function GET(request: Request) {
  const symbol = (new URL(request.url).searchParams.get("symbol") ?? "").trim().toUpperCase();
  if (!/^[A-Z][A-Z0-9.-]{0,11}$/.test(symbol)) {
    return NextResponse.json({ error: "no symbol" }, { status: 400 });
  }
  const stock = getStock(symbol);
  const body = stock
    ? { symbol, known: true, name: stock.name, counts: stock.holders ?? null,
        gated: Boolean(stock.holders_gated) }
    : { symbol, known: false };
  return NextResponse.json(body, {
    headers: { "Cache-Control": "public, max-age=300, s-maxage=3600" },
  });
}
