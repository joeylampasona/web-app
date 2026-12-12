import { DataBanner, NoData } from "@/components/DataBanner";
import { MarketCTA } from "@/components/MarketCTA";
import { HeatTable, StrengthTable } from "@/components/SectorStrength";
import { PriceChange } from "@/components/PriceChange";
import { getMeta, getSectors, hasData } from "@/lib/data";
import { ViewSwitch } from "@/components/ViewSwitch";
import Link from "next/link";
import { getSector, readSector, rotationBoard } from "@/lib/sectors";

/** The research series on the same page as the industries: the SEC's
 *  industry codes put uranium miners, quantum computers and drone makers in
 *  groups with names that say nothing of either, so the themes a reader
 *  asks about are only visible here through the series. Each is ranked by
 *  its equal-weight basket's month, with the median rating of its names on
 *  the 1-99 scale the industries above use. */
function seriesRows() {
  return rotationBoard().map((row) => {
    const sector = getSector(row.slug);
    const rated = (sector ? readSector(sector) : [])
      .map((r) => r.rs).filter((v): v is number => typeof v === "number").sort((a, b) => a - b);
    const median = rated.length ? rated[Math.floor(rated.length / 2)] : null;
    return { ...row, rated: rated.length, median };
  });
}

export default function SectorsPage() {
  if (!hasData()) return <NoData />;
  const sectors = getSectors();
  if (!sectors) return <NoData />;
  const series = seriesRows();

  return (
    <div className="page">
      <ViewSwitch set="sectors" />
      <DataBanner meta={getMeta()} />
      <div className="eyebrow">Markets · sectors and themes</div>
      <h1>Sector strength</h1>
      <p className="muted footnote">
        Groups are ranked against each other on the same 1-99 scale their members use.
        Only groups with ten or more names appear.
      </p>

      <StrengthTable strong={sectors.strongest} weak={sectors.weakest} kind="industries" />
      <HeatTable heating={sectors.heating_cooling.heating}
                 cooling={sectors.heating_cooling.cooling} kind="industries" />

      <div style={{ marginTop: "var(--pad-xl)" }}>
        <StrengthTable strong={sectors.themes_strongest} weak={sectors.themes_weakest}
                       kind="themes" />
      </div>

      <section className="stack" style={{ marginTop: "var(--pad-xl)" }}>
        <h2>Research series</h2>
        <p className="caption dim">
          The site&rsquo;s {series.length} hand-built themes, from uranium to quantum, each a basket of the
          companies its research names. Ranked by the basket&rsquo;s month; the rating is the median of its
          names on the same 1-99 scale as the groups above. <Link href="/sectors/rotation">Rotation</Link> has
          the week-on-week moves.
        </p>
        <div className="scroll-x card" style={{ padding: 0 }}>
          <table className="data">
            <thead>
              <tr><th className="text">#</th><th className="text">Series</th><th>Names</th>
                <th>Median RS</th><th>Week</th><th>Month</th><th>Over 50-day</th></tr>
            </thead>
            <tbody>
              {series.map((row) => (
                <tr key={row.slug}>
                  <td className="text">{row.rank}</td>
                  <td className="text"><Link href={`/sectors/${row.slug}`}>{row.title}</Link></td>
                  <td>{row.names}</td>
                  <td>{row.median ?? "—"}</td>
                  <td><PriceChange value={row.ret.w1} digits={1} /></td>
                  <td><PriceChange value={row.ret.m1} digits={1} badge /></td>
                  <td>{row.above != null ? `${row.above}%` : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {sectors.sector_etfs.length > 0 && (
        <section className="stack" style={{ marginTop: "var(--pad-xl)" }}>
          <h2>Sector ETFs</h2>
          <p className="caption dim">Ranked among themselves, separately from the stocks.</p>
          <div className="scroll-x card" style={{ padding: 0 }}>
            <table className="data">
              <thead>
                <tr><th>Symbol</th><th>RS</th><th>Excess return</th></tr>
              </thead>
              <tbody>
                {sectors.sector_etfs.map((etf) => (
                  <tr key={etf.symbol}>
                    <td className="text mono">{etf.symbol}</td>
                    <td>{etf.rs_rating ?? "—"}</td>
                    <td><PriceChange value={etf.excess_return_pct} digits={1} badge /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
      <MarketCTA />
    </div>
  );
}
