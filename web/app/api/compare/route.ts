import { NextResponse } from "next/server";
import { getEtf, getStock } from "@/lib/data";

export const dynamic = "force-dynamic";

/** The most names one chart is asked to carry. Past five, lines stop being
 *  told apart by colour and the table stops fitting a phone. */
const MAX = 5;

/**
 * What the Compare page draws: for each stock or fund asked for, its closes
 * and the handful of figures the table sets side by side. Everything here is
 * already on the name's own page; this is the same data in one request, so
 * the page does not download five whole stock files to draw five lines.
 */
export function GET(request: Request) {
  const raw = new URL(request.url).searchParams.get("symbols") ?? "";
  const symbols = [...new Set(raw.split(",").map((s) => s.trim().toUpperCase())
    .filter((s) => /^[A-Z][A-Z0-9.-]{0,11}$/.test(s)))].slice(0, MAX);
  if (!symbols.length) return NextResponse.json({ error: "no symbols" }, { status: 400 });

  const items = symbols.map((symbol) => {
    const stock = getStock(symbol);
    if (stock) {
      const f = (stock.fundamentals ?? {}) as Record<string, unknown>;
      const num = (v: unknown) => (typeof v === "number" && Number.isFinite(v) ? v : null);
      return {
        symbol, kind: "stock" as const, name: stock.name, group: stock.industry,
        href: `/stocks/${symbol}`,
        rs: typeof stock.rs_rating === "number" ? stock.rs_rating : null,
        cap: num(stock.market_cap),
        pe: num(f.price_to_earnings), ps: num(f.price_to_sales),
        growth: num(f.revenue_growth), margin: num(f.op_margin),
        closes: stock.bars.map((b) => [b.time, b.close] as [string, number]),
      };
    }
    const fund = getEtf(symbol);
    if (fund) {
      return {
        symbol, kind: "fund" as const, name: fund.name, group: fund.group_name ?? "Fund",
        href: `/etfs/${symbol}`,
        rs: typeof fund.rs === "number" ? fund.rs : null,
        cap: null, pe: null, ps: null, growth: null, margin: null,
        closes: fund.bars.map((b) => [b.time, b.close] as [string, number]),
      };
    }
    return { symbol, kind: "missing" as const };
  });

  return NextResponse.json({ items }, {
    headers: { "Cache-Control": "public, max-age=300, s-maxage=3600" },
  });
}
