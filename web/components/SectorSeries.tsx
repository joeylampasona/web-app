import Link from "next/link";
import { ReturnRow, SectorLineChart } from "@/components/Sectors";
import { shortDate } from "@/lib/format";
import {
  getSector, heat, lineReturns, listSectors, pct, readSector, sectorLine, summarise,
  type NameRead,
} from "@/lib/sectors";

/** Every name in the series as one small square, shaded by the day's move:
 *  the whole theme's session at a glance. The figures are in the title and on
 *  the sector page; the strip is the texture, not the data of record. */
function HeatStrip({ rows }: { rows: NameRead[] }) {
  const sorted = [...rows].filter((r) => r.ret.d1 != null).sort((a, b) => (b.ret.d1 ?? 0) - (a.ret.d1 ?? 0));
  return (
    <div className="sx-strip" aria-hidden="true">
      {sorted.map((r) => (
        <span key={r.symbol} title={`${r.symbol} ${pct(r.ret.d1)}`} style={{ background: heat(r.ret.d1, "d1") ?? "var(--surface-2)" }} />
      ))}
    </div>
  );
}

/** One card per series: the basket's line and returns, the day's texture, and
 *  the next dated event. Used on /sectors and, compact, on the home page. */
export function SectorSeries({ compact = false, top }: { compact?: boolean; top?: number }) {
  // The home page shows only the leaders: the series whose equal-weight basket
  // is up most over the past month, best first. A month rather than the day,
  // so the line-up does not reshuffle on every session's noise. /sectors keeps
  // the full run in publishing order.
  const all = listSectors();
  const series = top
    ? all
        .map((row) => {
          const sector = getSector(row.slug);
          const m1 = sector ? lineReturns(sectorLine(readSector(sector))).m1 : null;
          return { row, m1 };
        })
        .filter((x) => x.m1 != null)
        .sort((a, b) => (b.m1 ?? 0) - (a.m1 ?? 0))
        .slice(0, top)
        .map((x) => x.row)
    : all;
  return (
    <div className={`sx-series${compact ? " sx-series--compact" : ""}`}>
      {series.map((row) => {
        const sector = getSector(row.slug);
        if (!sector) return null;
        const rows = readSector(sector);
        const s = summarise(rows);
        const line = sectorLine(rows);
        const above = s.counts.near + s.counts.extended + s.counts.stretched;
        return (
          <Link key={row.slug} href={`/sectors/${row.slug}`} className="sx-card">
            <div className="between" style={{ alignItems: "baseline", gap: "var(--gap-sm)" }}>
              <span className="sx-card-title">{row.title}</span>
              <span className="caption muted" style={{ whiteSpace: "nowrap" }}>{row.part ?? `${row.layers} layers`}</span>
            </div>
            {!compact && <p className="footnote muted" style={{ margin: 0 }}>{row.dek}</p>}
            <ReturnRow ret={lineReturns(line)} periods={compact ? ["d1", "w1", "m1"] : undefined} />
            <SectorLineChart line={line} uid={`card-${row.slug}`} height={compact ? 40 : 56} caption={false} />
            <HeatStrip rows={rows} />
            <div className="caption muted sx-card-foot">
              <span><span className="mono">{above}</span> of <span className="mono">{s.tracked}</span> above their 50-day</span>
              {s.nextEvent && (
                <span>
                  Next: <span className="mono">{s.nextEvent.symbol}</span> {shortDate(s.nextEvent.date)}
                  {" "}({s.nextEvent.days === 0 ? "today" : `${s.nextEvent.days}d`})
                </span>
              )}
            </div>
          </Link>
        );
      })}
    </div>
  );
}

/** The day's biggest moves across every series, with the theme each sits in. */
export function SectorMovers() {
  const seen = new Set<string>();
  const all: (NameRead & { sector: string; slug: string })[] = [];
  for (const row of listSectors()) {
    const sector = getSector(row.slug);
    if (!sector) continue;
    for (const r of readSector(sector)) {
      if (r.ret.d1 == null || seen.has(r.symbol)) continue;
      seen.add(r.symbol);
      all.push({ ...r, sector: row.title, slug: row.slug });
    }
  }
  if (all.length < 10) return null;
  all.sort((a, b) => (b.ret.d1 as number) - (a.ret.d1 as number));
  const col = (label: string, list: typeof all) => (
    <div className="sx-movers-col">
      <div className="label-caps caption muted">{label}</div>
      {list.map((r) => (
        <Link key={r.symbol} href={`/sectors/${r.slug}/${r.layerSlug}`} className="sx-mover">
          <span className="mono sx-mover-sym">{r.symbol}</span>
          <span className="sx-mover-role caption muted">{r.layer} · {r.sector}</span>
          <span className={`mono sx-mover-val ${(r.ret.d1 ?? 0) >= 0 ? "gain" : "loss"}`}
                style={{ background: heat(r.ret.d1, "d1"), color: "var(--text-primary)" }}>{pct(r.ret.d1)}</span>
        </Link>
      ))}
    </div>
  );
  return (
    <div className="sx-movers">
      {col("Up the most", all.slice(0, 5))}
      {col("Down the most", all.slice(-5).reverse())}
    </div>
  );
}
