import { NextResponse } from "next/server";
import { getStock } from "@/lib/data";

export const dynamic = "force-dynamic";

/**
 * One company's buybacks, for the ticker box on the Buybacks view: what its
 * own page publishes, and no more. For most companies that is only the fact
 * that there is something, because the block itself is a subscriber's
 * document and is asked for separately, with their token.
 */
export function GET(request: Request) {
  const symbol = (new URL(request.url).searchParams.get("symbol") ?? "").trim().toUpperCase();
  if (!/^[A-Z][A-Z0-9.-]{0,11}$/.test(symbol)) {
    return NextResponse.json({ error: "no symbol" }, { status: 400 });
  }
  const stock = getStock(symbol);
  const body = stock
    ? { symbol, known: true, name: stock.name, block: stock.buyback ?? null,
        gated: Boolean(stock.buyback_gated) }
    : { symbol, known: false };
  return NextResponse.json(body, {
    headers: { "Cache-Control": "public, max-age=300, s-maxage=3600" },
  });
}
