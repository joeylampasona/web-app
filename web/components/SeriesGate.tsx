"use client";

import { Locked } from "@/components/Locked";
import { SectorBoard, type BoardLayer } from "@/components/SectorBoard";
import { EventList } from "@/components/Sectors";
import { longDate } from "@/lib/format";
import { useGatedUrl } from "@/lib/useGated";
import type { NameRead } from "@/lib/sectorShared";
import type { SectorLayer } from "@/lib/sectors";
import type { LayerView, SeriesView } from "@/lib/sectorView";

/**
 * The parts of a series a reader may or may not be shown.
 *
 * A series is free as a preview: its first layer whole, the rest in outline.
 * The page is built with the public view and carries nothing more; a
 * subscriber's browser asks /api/series for the whole of it and these draw
 * that instead. The same components draw both, so the subscriber's page is
 * the free page with the blanks filled, not a second design.
 */
export function SeriesGate({ slug, view, kicker, calendarNote, between }: {
  slug: string;
  view: SeriesView;
  kicker: string;
  calendarNote?: string | null;
  /** Drawn between the board and the calendar: the page's own sections. */
  between?: React.ReactNode;
}) {
  const whole = useGatedUrl<SeriesView>(view.heldLayers > 0 ? `/api/series?slug=${slug}` : null);
  const v = whole.state === "ready" && whole.data ? whole.data : view;
  const locked = view.heldLayers > 0 && whole.state !== "ready";
  const dated = v.calendar.filter((e) => e.date);
  const undated = v.calendar.filter((e) => !e.date);

  return (
    <>
      <section className="stack" style={{ gap: "var(--gap-md)" }}>
        <div className="ruled-head">
          <h2>What&apos;s working</h2>
          <span className="kicker">{kicker}</span>
        </div>
        <SectorBoard layers={v.layers} rows={v.rows} />
        {locked && (whole.state === "loading" ? (
          <p className="caption dim" style={{ margin: 0 }}>Checking your subscription…</p>
        ) : (
          <Locked what={`The other ${view.heldLayers} layer${view.heldLayers === 1 ? "" : "s"} of this series: `
                        + `${view.heldNames} names, what each does there, the read on each layer and what could move it`}>
            <p className="caption dim" style={{ margin: 0 }}>
              The first layer is free and whole. Each layer&apos;s move above is the middle name in it.
            </p>
          </Locked>
        ))}
      </section>

      {between}

      {(v.calendar.length > 0 || (locked && view.calendarHeld > 0)) && (
        <section className="stack" style={{ gap: "var(--gap-md)" }}>
          <div className="ruled-head">
            <h2>Coming up</h2>
            <span className="kicker">
              {v.calendar.length} dated event{v.calendar.length === 1 ? "" : "s"}
              {locked && view.calendarHeld > 0 ? ` · ${view.calendarHeld} more for subscribers` : ""}
            </span>
          </div>
          {dated.length > 0 && <EventList items={dated} />}
          {undated.length > 0 && (
            <div className="sx-later">
              <div className="label-caps caption muted">Expected, no date set yet</div>
              <ul>
                {undated.map((e, i) => (
                  <li key={`${e.symbol}-${i}`}>
                    <span className="mono sx-sym">{e.symbol || "Sector-wide"}</span> {e.title}
                    <span className="caption muted"> · {e.when}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
          {calendarNote && <p className="footnote muted" style={{ margin: 0 }}>{calendarNote}</p>}
        </section>
      )}
    </>
  );
}

/** A layer's own page below its header: what it is, the read, the names, and
 *  what could lift or sink it. */
export function LayerBody({ layer, rows, href, written }: {
  layer: SectorLayer; rows: NameRead[]; href: string; written: string;
}) {
  const board: BoardLayer[] = [{
    slug: layer.slug, name: layer.name, style: layer.style, href,
    median: { d1: null, w1: null, m1: null, m3: null }, rows,
  }];
  return (
    <>
      <section className="sx-explain">
        <div className="stack" style={{ gap: "var(--gap-md)" }}>
          <p className="sx-lead">{layer.what}</p>
          <ol className="sx-steps">
            {layer.how.map((h, i) => (
              <li key={h}><span className="sx-step-num mono">{i + 1}</span><span>{h}</span></li>
            ))}
          </ol>
        </div>
        <blockquote className="sx-read">
          <div className="label-caps caption">The read</div>
          <p>{layer.read}</p>
          {layer.next && <div className="caption">Next dated: {layer.next}</div>}
          <div className="caption sx-read-date">
            {layer.read_date && layer.read_date !== written
              ? <>Updated {longDate(layer.read_date)} · first written {longDate(written)}</>
              : <>Written {longDate(written)}</>}
          </div>
        </blockquote>
      </section>

      <section className="stack" style={{ gap: "var(--gap-md)" }}>
        <div className="ruled-head"><h2>The names</h2><span className="kicker">Solid and speculative</span></div>
        {layer.solid.length === 0 && (
          <p className="footnote muted" style={{ margin: 0 }}>No solid name in this layer. {layer.none_note ?? ""}</p>
        )}
        <SectorBoard layers={board} rows={rows} showLayer={false} showMap={false} showMovers={false} />
      </section>

      <section className="sx-twin">
        <div>
          <div className="label-caps caption gain">What could lift it</div>
          <ul className="sx-ticks sx-ticks--up">{layer.catalysts.map((c) => <li key={c}>{c}</li>)}</ul>
        </div>
        <div>
          <div className="label-caps caption loss">What could sink it</div>
          <ul className="sx-ticks sx-ticks--down">{layer.risks.map((c) => <li key={c}>{c}</li>)}</ul>
        </div>
      </section>
    </>
  );
}

/** A held layer's page: what the layer is, for everyone, and the rest for a
 *  subscriber. The page itself carries only the first of those. */
export function HeldLayer({ slug, layer, what, names, series }: {
  slug: string; layer: string; what: string; names: number; series: string;
}) {
  const whole = useGatedUrl<LayerView & { written: string }>(`/api/series?slug=${slug}&layer=${layer}`);
  if (whole.state === "ready" && whole.data) {
    return <LayerBody layer={whole.data.layer} rows={whole.data.rows}
                      href={`/sectors/${slug}/${layer}`} written={whole.data.written} />;
  }
  return (
    <>
      <section className="sx-explain">
        <p className="sx-lead">{what}</p>
      </section>
      {whole.state === "loading" ? (
        <p className="caption dim" style={{ margin: 0 }}>Checking your subscription…</p>
      ) : (
        <Locked what={`This layer's ${names} names, what each does here, the read on it and what could lift or sink it`}>
          <p className="caption dim" style={{ margin: 0 }}>
            The first layer of {series} is free and whole.
          </p>
        </Locked>
      )}
    </>
  );
}
