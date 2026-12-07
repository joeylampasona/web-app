import Link from "next/link";
import { getSector, listSectors, readSector, summarise } from "@/lib/sectors";
import { shortDate } from "@/lib/format";

/** One card per series: what it covers, where its names sit tonight, and the
 *  next dated event. Used on /sectors and, compact, on the home page. */
export function SectorSeries({ compact = false }: { compact?: boolean }) {
  const series = listSectors();
  return (
    <div className="sector-series">
      {series.map((row) => {
        const sector = getSector(row.slug);
        if (!sector) return null;
        const s = summarise(readSector(sector));
        return (
          <Link key={row.slug} href={`/sectors/${row.slug}`} className="card sector-series-card">
            <div className="between" style={{ alignItems: "baseline" }}>
              <span className="card-name">{row.title}</span>
              <span className="caption muted">{row.part ?? `${row.layers} layers`}</span>
            </div>
            {!compact && <p className="footnote muted" style={{ margin: "var(--gap-xs) 0 0" }}>{row.dek}</p>}
            <div className="row caption" style={{ gap: "var(--gap-sm)", marginTop: "var(--gap-sm)", flexWrap: "wrap" }}>
              <span className="gain">{s.counts.near} near 50-day</span>
              <span style={{ color: "var(--warn)" }}>{s.counts.extended + s.counts.stretched} extended</span>
              <span className="muted">{s.counts.below} below</span>
            </div>
            {s.nextEvent && (
              <div className="caption muted" style={{ marginTop: 4 }}>
                Next: <span className="mono">{s.nextEvent.symbol}</span> {shortDate(s.nextEvent.date)}
                {" "}({s.nextEvent.days === 0 ? "today" : `in ${s.nextEvent.days}d`})
              </div>
            )}
          </Link>
        );
      })}
    </div>
  );
}
