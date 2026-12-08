import "server-only";
import type { BoardLayer } from "@/components/SectorBoard";
import {
  layerHighlighted, medianReturns, readLayer, upcomingCalendar,
  type CalendarEntry, type NameRead, type SectorFile, type SectorLayer,
} from "./sectors";

/**
 * What a series page shows, built once for two readers.
 *
 * A series is free as a preview (2026-12): its first layer whole, and for
 * every other layer its name, what it is and how it moved — but not which
 * stocks are in it, what each one does there, the read, or what could lift or
 * sink it. Those are the research, and they are the subscription.
 *
 * The page is static HTML, so "not shown" has to mean "not in the page": the
 * public view below carries no names for a held layer, and the subscriber's
 * view is served by /api/series to a reader the paywall has checked. Both are
 * built here so the two cannot drift.
 *
 * It is a gate on the site, not on the text. The series are written as JSON
 * in this repository, and anyone who goes looking there can read them.
 */
export const FREE_LAYERS = 1;
const FLAG_DAYS = 14;

export function isHeld(index: number): boolean {
  return index >= FREE_LAYERS;
}

export interface SeriesView {
  layers: BoardLayer[];
  /** Every name the reader can see, for the movers and the table. */
  rows: NameRead[];
  calendar: (CalendarEntry & { days: number | null })[];
  /** Dated events about names the public view does not show. */
  calendarHeld: number;
  heldLayers: number;
  heldNames: number;
}

export function seriesView(sector: SectorFile, full: boolean): SeriesView {
  const rows: NameRead[] = [];
  const shown = new Set<string>();
  let heldLayers = 0, heldNames = 0;
  const layers: BoardLayer[] = sector.layers.map((layer, index) => {
    const read = readLayer(sector, layer);
    const held = !full && isHeld(index);
    // The nearest dated event in the layer, flagged only when it is close:
    // with a two-month window most layers have one, and a flag on most is a
    // flag on none.
    const soonest = Math.min(...read.map((r) => r.event?.days ?? Infinity));
    const flag = soonest <= FLAG_DAYS ? (soonest === 0 ? "event today" : `event in ${soonest}d`)
      : sector.highlight_mode === "editorial" && layer.highlight ? sector.highlight_label : null;
    if (held) { heldLayers += 1; heldNames += read.length; }
    else { rows.push(...read); for (const r of read) shown.add(r.symbol); }
    return {
      slug: layer.slug, name: layer.name, style: layer.style,
      href: `/sectors/${sector.slug}/${layer.slug}`,
      // The middle of the layer's returns is a figure about the layer, not a
      // list of what is in it, so it stays for everyone.
      median: medianReturns(read), rows: held ? [] : read,
      flag: held ? null : flag,
      held: held ? read.length : undefined,
    };
  });
  const every = upcomingCalendar(sector);
  const calendar = full ? every : every.filter((e) => !e.symbol || shown.has(e.symbol));
  return { layers, rows, calendar, calendarHeld: every.length - calendar.length, heldLayers, heldNames };
}

export interface LayerView {
  layer: SectorLayer;
  rows: NameRead[];
  highlighted: boolean;
}

/** One layer whole. Only ever sent to a reader who may see it. */
export function layerView(sector: SectorFile, layer: SectorLayer): LayerView {
  const rows = readLayer(sector, layer);
  const highlighted = sector.highlight_mode === "events" ? layerHighlighted(sector, rows) : layer.highlight;
  return { layer, rows, highlighted: Boolean(highlighted) };
}
