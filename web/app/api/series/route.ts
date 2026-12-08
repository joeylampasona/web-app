import { NextResponse } from "next/server";
import { entitled } from "@/lib/entitled";
import { getSector } from "@/lib/sectors";
import { layerView, seriesView } from "@/lib/sectorView";

export const dynamic = "force-dynamic";

const SLUG = /^[a-z0-9-]{1,80}$/;

/**
 * A series, or one of its layers, whole — for a subscriber.
 *
 * The public pages carry a series' first layer and the outline of the rest.
 * This is the rest: the names in each layer, what each does there, the read,
 * and what could lift or sink it. Answers 404 to anyone the paywall does not
 * know, the same as the gate does, so a refusal says nothing about what is
 * here.
 */
export async function GET(request: Request) {
  const url = new URL(request.url);
  const slug = url.searchParams.get("slug") ?? "";
  const layerSlug = url.searchParams.get("layer");
  if (!SLUG.test(slug) || (layerSlug !== null && !SLUG.test(layerSlug))) {
    return NextResponse.json({ error: "bad request" }, { status: 400 });
  }
  const verdict = await entitled(request);
  if (verdict === "unknown") return NextResponse.json({ error: "not configured" }, { status: 503 });
  if (verdict === "no") return NextResponse.json({ error: "not found" }, { status: 404 });

  const sector = getSector(slug);
  if (!sector) return NextResponse.json({ error: "not found" }, { status: 404 });
  const headers = { "Cache-Control": "private, no-store" };
  if (layerSlug === null) {
    return NextResponse.json({ payload: seriesView(sector, true) }, { headers });
  }
  const layer = sector.layers.find((l) => l.slug === layerSlug);
  if (!layer) return NextResponse.json({ error: "not found" }, { status: 404 });
  return NextResponse.json({ payload: { ...layerView(sector, layer), written: sector.written,
                                        highlight_label: sector.highlight_label } }, { headers });
}
