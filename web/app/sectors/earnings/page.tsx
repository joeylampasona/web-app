import Link from "next/link";
import { DataBanner, NoData } from "@/components/DataBanner";
import { SectorsNav } from "@/components/SectorsNav";
import { FiftyMeter } from "@/components/SectorBoard";
import { TickerLink } from "@/components/StockDrawer";
import { getMeta, hasData } from "@/lib/data";
import { shortDate } from "@/lib/format";
import { SITE_NAME } from "@/lib/copy";
import { heat, pct, seriesEarnings } from "@/lib/sectors";

export const metadata = {
  title: `Earnings ahead · ${SITE_NAME}`,
  description: "Every company in the sector series that reports in the next six weeks, by week, with its series, layer and trend going in.",
};

const WINDOW = 45;

function weekOf(iso: string): string {
  const d = new Date(`${iso}T00:00:00Z`);
  const monday = new Date(d.getTime() - ((d.getUTCDay() + 6) % 7) * 86_400_000);
  return monday.toISOString().slice(0, 10);
}

export default function EarningsAheadPage() {
  if (!hasData()) return <NoData />;
  const rows = seriesEarnings(WINDOW);
  const weeks = new Map<string, typeof rows>();
  for (const r of rows) {
    const w = weekOf(r.date);
    if (!weeks.has(w)) weeks.set(w, []);
    weeks.get(w)!.push(r);
  }
  return (
    <div className="page stack sector-page" style={{ gap: "var(--pad-xl)" }}>
      <DataBanner meta={getMeta()} />
      <header className="sx-hero">
        <h1 className="sx-title">Earnings ahead</h1>
        <p className="sx-dek">
          Every company on the sector maps that reports in the next {WINDOW} days, week by week, with the series it belongs to
          and where it sits against its 50-day going in.
        </p>
      </header>
      <SectorsNav active="/sectors/earnings" />
      {rows.length === 0 && <p className="muted">No reports from series names in the next {WINDOW} days.</p>}
      {[...weeks.entries()].map(([w, list]) => (
        <section key={w} className="stack" style={{ gap: "var(--gap-md)" }}>
          <div className="ruled-head"><h2>Week of {shortDate(w)}</h2><span className="kicker">{list.length} reporting</span></div>
          <div className="sx-table-wrap">
            <table className="data sx-table">
              <thead>
                <tr>
                  <th className="text">Date</th><th className="text">Name</th><th className="text sx-hide-sm">Series · layer</th>
                  <th>Month</th><th className="text">vs 50-day</th>
                </tr>
              </thead>
              <tbody>
                {list.map((r) => (
                  <tr key={r.symbol}>
                    <td className="text mono">{shortDate(r.date)}{!r.firm && <span className="caption muted" title="Estimated from past timing"> est.</span>}</td>
                    <td className="text">
                      <TickerLink symbol={r.symbol} className="mono sx-sym">{r.symbol}</TickerLink>
                      <div className="caption muted sx-role">{r.name}</div>
                    </td>
                    <td className="text caption sx-hide-sm">
                      <Link href={`/sectors/${r.seriesSlug}`} style={{ textDecoration: "underline" }}>{r.series}</Link>
                      <span className="muted"> · {r.layer}</span>
                    </td>
                    <td><span className="sx-ret mono" style={{ background: heat(r.m1, "m1") }}>{pct(r.m1)}</span></td>
                    <td className="text"><FiftyMeter v={r.vs50} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      ))}
      <p className="footnote muted" style={{ margin: 0 }}>
        Dates come from the nightly calendar; &quot;est.&quot; marks a date not yet announced by the company. A company listed in
        several series shows under the first. Research, not advice.
      </p>
    </div>
  );
}
