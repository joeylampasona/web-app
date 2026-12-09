import { NextResponse } from "next/server";
import { getStock } from "@/lib/data";

export const dynamic = "force-dynamic";

/**
 * One company's recent filings, for the ticker box on the Filings view: what
 * its own page publishes, and no more. For most companies that is only the
 * fact that there is something, because the rows themselves are a
 * subscriber's document and are asked for separately, with their token.
 */
export function GET(request: Request) {
  const symbol = (new URL(request.url).searchParams.get("symbol") ?? "").trim().toUpperCase();
  if (!/^[A-Z][A-Z0-9.-]{0,11}$/.test(symbol)) {
    return NextResponse.json({ error: "no symbol" }, { status: 400 });
  }
  const stock = getStock(symbol);
  const body = stock
    ? { symbol, known: true, name: stock.name, rows: stock.filings ?? null,
        gated: Boolean(stock.filings_gated) }
    : { symbol, known: false };
  return NextResponse.json(body, {
    headers: { "Cache-Control": "public, max-age=300, s-maxage=3600" },
  });
}
