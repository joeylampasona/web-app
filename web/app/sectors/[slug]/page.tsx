import Link from "next/link";
import { notFound } from "next/navigation";
import { DataBanner, NoData } from "@/components/DataBanner";
import { SectorBoard, type BoardLayer } from "@/components/SectorBoard";
import { EventList, ReturnRow, SectorLineChart, StandingBar } from "@/components/Sectors";
import { etfPrices, getMeta, hasData } from "@/lib/data";
import { heat, pct } from "@/lib/sectorShared";
import { longDate, shortDate } from "@/lib/format";
import { SITE_NAME } from "@/lib/copy";
import {
  getSector, lineReturns, listSectors, medianReturns, readLayer, readSector,
  sectorLine, summarise, upcomingCalendar,
} from "@/lib/sectors";

const FLAG_DAYS = 14;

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
  const calendar = upcomingCalendar(sector);
  const funds = etfPrices();
  const layers: BoardLayer[] = sector.layers.map((layer) => {
    const rows = readLayer(sector, layer);
    // The nearest dated event in the layer, flagged only when it is close:
    // with a two-month window most layers have one, and a flag on most is a
    // flag on none.
    const soonest = Math.min(...rows.map((r) => r.event?.days ?? Infinity));
    const flag = soonest <= FLAG_DAYS ? (soonest === 0 ? "event today" : `event in ${soonest}d`)
      : sector.highlight_mode === "editorial" && layer.highlight ? sector.highlight_label : null;
    return {
      slug: layer.slug, name: layer.name, style: layer.style,
      href: `/sectors/${sector.slug}/${layer.slug}`,
      median: medianReturns(rows), rows,
      flag,
    };
  });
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
          </div>
          <ReturnRow ret={lineReturns(line)} big />
        </div>
        <SectorLineChart line={line} uid={sector.slug} />
      </header>

      <section className="stack" style={{ gap: "var(--gap-md)" }}>
        <div className="ruled-head">
          <h2>What&apos;s working</h2>
          <span className="kicker">{all.length} names · {sector.layers.length} layers · {shortDate(asOf)} close</span>
        </div>
        <SectorBoard layers={layers} rows={all} />
      </section>

      <section className="stack" style={{ gap: "var(--gap-md)" }}>
        <div className="ruled-head">
          <h2>Against the 50-day</h2>
          <span className="kicker">{summary.tracked} tracked names</span>
        </div>
        <StandingBar s={summary} />
      </section>

      {calendar.length > 0 && (
        <section className="stack" style={{ gap: "var(--gap-md)" }}>
          <div className="ruled-head"><h2>Coming up</h2><span className="kicker">{calendar.length} dated events</span></div>
          <EventList items={calendar.filter((e) => e.date)} />
          {calendar.some((e) => !e.date) && (
            <div className="sx-later">
              <div className="label-caps caption muted">Expected, no date set yet</div>
              <ul>
                {calendar.filter((e) => !e.date).map((e, i) => (
                  <li key={`${e.symbol}-${i}`}>
                    <span className="mono sx-sym">{e.symbol || "Sector-wide"}</span> {e.title}
                    <span className="caption muted"> · {e.when}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
          {sector.calendar_note && <p className="footnote muted" style={{ margin: 0 }}>{sector.calendar_note}</p>}
        </section>
      )}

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
