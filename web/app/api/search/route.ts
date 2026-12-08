import { NextResponse } from "next/server";
import { getEtfBoard, getSearchIndex } from "@/lib/data";

/**
 * The best dozen matches for what has been typed, for the search that opens
 * from any page. The search page itself ships the whole index, which is right
 * for a page that exists to search; a palette on every page cannot, so it
 * asks here and gets back only the rows it draws.
 *
 * Ranked the way a ticker box is expected to behave: the exact symbol, then
 * symbols that start with it, then company names, then industries.
 */
export const dynamic = "force-dynamic";
const MAX = 12;

export function GET(request: Request) {
  const needle = (new URL(request.url).searchParams.get("q") ?? "").trim().toLowerCase().slice(0, 40);
  if (!needle) return NextResponse.json({ rows: [] });
  const scored: { score: number; row: ReturnType<typeof getSearchIndex>[number] }[] = [];
  for (const row of getSearchIndex()) {
    const symbol = row.symbol.toLowerCase();
    const name = row.name.toLowerCase();
    const score = symbol === needle ? 0
      : symbol.startsWith(needle) ? 1
      : name.startsWith(needle) ? 2
      : name.includes(needle) ? 3
      : row.industry.toLowerCase().includes(needle) ? 4 : -1;
    if (score >= 0) scored.push({ score, row });
  }
  const rs = (v: number | string) => (typeof v === "number" ? v : -1);
  type Hit = {
    symbol: string; name: string; industry: string; rs_rating: number | string;
    spark: number[] | null; close: number | null; change_pct: number | null;
    layer: unknown; screens: number; href?: string; fund?: boolean;
  };
  const hits: { score: number; rank: number; hit: Hit }[] = scored.map(({ score, row }) => ({
    score, rank: rs(row.rs_rating),
    hit: {
      symbol: row.symbol, name: row.name, industry: row.industry,
      rs_rating: row.rs_rating, spark: row.spark ?? null,
      close: row.close ?? null, change_pct: row.change_pct ?? null,
      layer: row.layer ?? null, screens: row.on_screen?.length ?? 0,
    },
  }));
  // The funds of the Indexes & ETFs page, by the same rules. They open their
  // own page, and their RS (among funds) is not shown beside a stock's.
  const board = getEtfBoard();
  const fundGroups = [...(board?.groups ?? []),
                      { slug: "sector-research", name: "Sector research", rows: board?.others ?? [] }];
  for (const group of fundGroups) {
    for (const f of group.rows) {
      const symbol = f.symbol.toLowerCase();
      const name = f.name.toLowerCase();
      const score = symbol === needle ? 0
        : symbol.startsWith(needle) ? 1
        : name.startsWith(needle) ? 2
        : name.includes(needle) ? 3
        : group.name.toLowerCase().includes(needle) || "etf".startsWith(needle) ? 4 : -1;
      if (score < 0 || hits.some((h) => h.hit.symbol === f.symbol)) continue;
      hits.push({ score, rank: -1, hit: {
        symbol: f.symbol, name: f.name, industry: `ETF · ${group.name}`, rs_rating: "",
        spark: f.spark ?? null, close: f.close, change_pct: f.d1 ?? null,
        layer: null, screens: 0, href: `/etfs/${f.symbol}`, fund: true,
      } });
    }
  }
  hits.sort((a, b) => a.score - b.score || b.rank - a.rank);
  const rows = hits.slice(0, MAX).map(({ hit }) => hit);
  return NextResponse.json({ rows, total: hits.length },
    { headers: { "Cache-Control": "public, max-age=300" } });
}
