import { NextResponse } from "next/server";
import { getScreener } from "@/lib/data";

/**
 * The screener's table, fetched by the page in the browser. Two and a half
 * thousand rows are too many to inline into the page's HTML, and the page is
 * filtered and sorted client-side anyway. Public: nothing in it is gated
 * (see tools/check_public_data.py, which fails a tree whose screener carries
 * any screen column).
 */
export const dynamic = "force-dynamic";

export function GET() {
  const file = getScreener();
  if (!file) return NextResponse.json({ error: "not published yet" }, { status: 404 });
  return NextResponse.json(file, {
    headers: { "Cache-Control": "public, max-age=300, s-maxage=900, stale-while-revalidate=3600" },
  });
}
