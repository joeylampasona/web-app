import Link from "next/link";
import { DataBanner, NoData } from "@/components/DataBanner";
import { IndexStrip, IndexStripNote } from "@/components/IndexStrip";
import { FundSetups } from "@/components/FundSetups";
import { SectorBoard } from "@/components/SectorBoard";
import { getEtfBoard, getMeta, hasData } from "@/lib/data";
import { boardLayers } from "@/lib/etfView";
import { shortDate } from "@/lib/format";
import { SITE_NAME } from "@/lib/copy";

export const metadata = {
  title: `Indexes & ETFs · ${SITE_NAME}`,
  description: "The S&P 500, Nasdaq, Dow, Russell 2000 and VIX, and about a hundred hand-picked ETFs across sectors, themes, countries, bonds and commodities, on one heat map.",
};

export default function EtfsPage() {
  if (!hasData()) return <NoData />;
  const board = getEtfBoard();
  const meta = getMeta();
  return (
    <div className="page stack sector-page" style={{ gap: "var(--pad-xl)" }}>
      <DataBanner meta={meta} />
      <header className="sx-hero">
        <nav className="sx-crumbs caption">Markets</nav>
        <h1 className="sx-title">Indexes &amp; ETFs</h1>
        <p className="sx-dek">
          The indexes, then about a hundred funds across the market: sectors, themes, countries,
          bonds, commodities and currencies. Kept apart from the stock screens, so a fund never
          ranks against a company.
        </p>
      </header>

      {!board ? (
        <p className="muted">The fund board arrives with the next nightly run.</p>
      ) : (
        <>
          <section className="stack" style={{ gap: "var(--gap-sm)" }}>
            <div className="ruled-head"><h2>The indexes</h2><span className="kicker">{shortDate(board.indexes.as_of)} close</span></div>
            <IndexStrip rows={board.indexes.rows} />
            {board.indexes.rows.length > 0 && <IndexStripNote asOf={board.indexes.as_of} />}
          </section>

          <section className="stack" style={{ gap: "var(--gap-md)" }}>
            <div className="ruled-head">
              <h2>Across the market</h2>
              <span className="kicker">{board.count} funds · {board.groups.length} groups · {shortDate(board.as_of)} close</span>
            </div>
            <SectorBoard {...boardLayers(board)} linkBase="/etfs/" funds />
          </section>

          {board.screens && (
            <section className="stack" style={{ gap: "var(--gap-md)" }}>
              <div className="ruled-head">
                <h2>Fund setups</h2>
                <span className="kicker">Building or just broke out · {board.screen_count ?? 12} screens</span>
              </div>
              <FundSetups rows={board.screens} gated={Boolean(board.screens_gated)}
                          total={board.screens_total ?? board.screens.length} />
              <p className="caption muted" style={{ margin: 0 }}>
                The stock screens&apos; rules on the funds&apos; own prices, kept apart from the stock
                lists. Their RS floor reads each fund&apos;s RS among the funds. A fund on several
                screens is listed once for each.
              </p>
            </section>
          )}

          <p className="footnote muted" style={{ margin: 0 }}>
            Each block shows its middle fund&apos;s return for the window. RS ranks each fund 1 to 99
            against the other funds here, with the same windows the stocks use; it is not comparable
            to a stock&apos;s RS. Leveraged and inverse funds are left out: they reset daily, so their
            weekly and monthly returns are not the index&apos;s.
            {board.missing.length > 0 && ` No prices tonight for ${board.missing.join(", ")}.`}
            {" "}<Link href="/legal" style={{ textDecoration: "underline" }}>Not investment advice</Link>.
          </p>
        </>
      )}
    </div>
  );
}
