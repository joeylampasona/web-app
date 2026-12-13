import Link from "next/link";
import { AskAbout } from "@/components/AskAbout";
import { notFound } from "next/navigation";
import { DataBanner, NoData } from "@/components/DataBanner";
import { SeriesGate } from "@/components/SeriesGate";
import { ReturnRow, SectorLineChart, StandingBar } from "@/components/Sectors";
import { etfPrices, getMeta, hasData } from "@/lib/data";
import { heat, pct } from "@/lib/sectorShared";
import { longDate, shortDate } from "@/lib/format";
import { SITE_NAME } from "@/lib/copy";
import {
  getSector, lineReturns, listSectors, readSector, sectorLine, summarise,
} from "@/lib/sectors";
import { seriesView } from "@/lib/sectorView";


export function generateStaticParams() {
  return listSectors().map((s) => ({ slug: s.slug }));
}

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const sector = getSector(slug);
  if (!sector) return {};
  return {
    title: `${sector.title}${sector.part ? ` (${sector.part})` : ""} · Sectors · ${SITE_NAME}`,
    description: sector.dek,
  };
}

export default async function SectorPage({ params }: { params: Promise<{ slug: string }> }) {
  if (!hasData()) return <NoData />;
  const { slug } = await params;
  const sector = getSector(slug);
  if (!sector) notFound();

  const all = readSector(sector);
  const summary = summarise(all);
  const line = sectorLine(all);
  const funds = etfPrices();
  // What everyone is shown: the first layer whole, the rest in outline. The
  // names in a held layer are not in this page at all; SeriesGate fetches
  // them for a subscriber.
  const view = seriesView(sector, false);
  const asOf = getMeta()?.as_of;

  return (
    <div className="page stack sector-page" style={{ gap: "var(--pad-xl)" }}>
      <DataBanner meta={getMeta()} />

      <header className="sx-hero">
        <nav className="sx-crumbs caption">
          <Link href="/sectors">Sector series</Link>
          {sector.part && <span> / {sector.part}</span>}
        </nav>
        <div className="sx-hero-top">
          <div className="stack" style={{ gap: "var(--gap-xs)", minWidth: 0 }}>
            <h1 className="sx-title">{sector.title}</h1>
            <p className="sx-dek">{sector.dek}</p>
            <div><AskAbout question={`In the ${sector.title} series, which names are leading, which layers are strongest, and who is buying: funds, insiders or Congress?`} /></div>
          </div>
          <ReturnRow ret={lineReturns(line)} big />
        </div>
        <SectorLineChart line={line} uid={sector.slug} />
      </header>

      <SeriesGate slug={sector.slug} view={view}
                  kicker={`${all.length} names · ${sector.layers.length} layers · ${shortDate(asOf)} close`}
                  calendarNote={sector.calendar_note}
                  between={(
                    <section className="stack" style={{ gap: "var(--gap-md)" }}>
                      <div className="ruled-head">
                        <h2>Against the 50-day</h2>
                        <span className="kicker">{summary.tracked} tracked names</span>
                      </div>
                      <StandingBar s={summary} />
                    </section>
                  )} />

      <section className="stack" style={{ gap: "var(--gap-md)" }}>
        <div className="ruled-head"><h2>One-ticket versions</h2><span className="kicker">ETFs that hold the theme</span></div>
        <div className="sx-etfs">
          {sector.etfs.map((etf) => {
            const fund = funds.get(etf.symbol);
            const body = (
              <>
                <div className="between" style={{ alignItems: "baseline", gap: "var(--gap-sm)" }}>
                  <span className="mono sx-etf-sym">{etf.symbol}</span>
                  <span className="caption muted">{etf.issuer}</span>
                </div>
                {fund && !fund.suspect && (
                  <div className="row" style={{ gap: "var(--gap-sm)", alignItems: "baseline", flexWrap: "wrap" }}>
                    <span className="mono">{fund.close.toFixed(2)}</span>
                    <span className="mono caption" style={{ background: heat(fund.d1 ?? null, "d1"), padding: "0 4px" }}>{pct(fund.d1)}</span>
                    <span className="caption muted">month <span className="mono">{pct(fund.m1)}</span></span>
                  </div>
                )}
                <div className="footnote">{etf.holds}</div>
                <div className="caption muted">For: {etf.best_for}</div>
              </>
            );
            return fund
              ? <Link key={etf.symbol} href={`/etfs/${etf.symbol}`} className="sx-etf sx-etf--link">{body}</Link>
              : <div key={etf.symbol} className="sx-etf">{body}</div>;
          })}
        </div>
        <p className="footnote muted" style={{ margin: 0 }}>
          {sector.etfs.some((e) => !funds.has(e.symbol)) && "A fund with no price here has no bars in tonight's data. "}
          {sector.shelf && <>Also: {sector.shelf}. Leveraged funds reset daily and drift over longer holds.</>}
        </p>
      </section>

      <aside className="sx-note">
        <div className="label-caps caption muted">
          From the research{/^Written /.test(sector.note) ? "" : `, ${longDate(sector.written)}`}
        </div>
        <p style={{ margin: "var(--gap-xs) 0 0" }}>{sector.note}</p>
      </aside>

      <p className="footnote muted" style={{ margin: 0 }}>
        Research, not advice. A name here is part of a map of the theme, not a recommendation; the
        colours are where prices have been, not where they are going.{" "}
        <Link href="/legal" style={{ textDecoration: "underline" }}>The full disclaimer</Link>.
      </p>
    </div>
  );
}
