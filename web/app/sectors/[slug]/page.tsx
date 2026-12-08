import Link from "next/link";
import { notFound } from "next/navigation";
import { DataBanner, NoData } from "@/components/DataBanner";
import { LayerTile, NameTable, StandingKey, SummaryStrip } from "@/components/Sectors";
import { TickerLink } from "@/components/StockDrawer";
import { getMeta, hasData } from "@/lib/data";
import { longDate, shortDate } from "@/lib/format";
import { SITE_NAME } from "@/lib/copy";
import {
  getSector, layerHighlighted, listSectors, readLayer, readSector, summarise, upcomingCalendar,
} from "@/lib/sectors";

export function generateStaticParams() {
  return listSectors().map((s) => ({ slug: s.slug }));
}

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const sector = getSector(slug);
  if (!sector) return {};
  return {
    title: `${sector.title}${sector.part ? ` (${sector.part})` : ""} · Sector research · ${SITE_NAME}`,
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
  const solid = all.filter((r) => r.tier === "solid");
  const speculative = all.filter((r) => r.tier === "speculative");
  const calendar = upcomingCalendar(sector);
  const etfBySymbol = new Map(all.map((r) => [r.symbol, r]));

  return (
    <div className="page stack sector-page" style={{ gap: "var(--pad-xl)" }}>
      <DataBanner meta={getMeta()} />

      <div className="stack" style={{ gap: "var(--gap-sm)" }}>
        <div className="eyebrow">
          <Link href="/sectors">Sector research</Link>{sector.part ? ` · ${sector.part}` : ""}
        </div>
        <h1 style={{ margin: 0 }}>{sector.title}</h1>
        <p className="muted" style={{ margin: 0, maxWidth: "64ch" }}>{sector.dek}</p>
        <p className="footnote" style={{ margin: 0, maxWidth: "64ch" }}>
          {/^Written /.test(sector.note) ? null : <span className="dim">Written {longDate(sector.written)}. </span>}{sector.note}
        </p>
      </div>

      <section className="stack" style={{ gap: "var(--gap-md)" }}>
        <div className="ruled-head">
          <h2>Tonight, against the 50-day</h2>
          <span className="kicker">{all.length} names · {shortDate(getMeta()?.as_of)} close</span>
        </div>
        <SummaryStrip s={summary} />
      </section>

      <section className="stack" style={{ gap: "var(--gap-md)" }}>
        <div className="ruled-head">
          <h2>The map</h2>
          <span className="kicker">{sector.layers.length} layers · * clinical stage</span>
        </div>
        <div className="grid-2 sector-map">
          {sector.layers.map((layer, i) => {
            const rows = readLayer(sector, layer);
            const hl = sector.highlight_mode === "events" ? layerHighlighted(sector, rows) : layer.highlight;
            return <LayerTile key={layer.slug} sector={sector} layer={layer} index={i} rows={rows} highlighted={hl} />;
          })}
        </div>
        <p className="footnote muted" style={{ margin: 0 }}>
          Outlined: {sector.highlight_label.toLowerCase()}
          {sector.highlight_mode === "events" ? ", worked out from tonight's calendar." : ", the writer's call."}
          {" "}Chips are coloured by standing.
        </p>
      </section>

      <section className="stack" style={{ gap: "var(--gap-md)" }}>
        <div className="ruled-head"><h2>Solid</h2><span className="kicker">Established businesses</span></div>
        <NameTable rows={solid} showLayer />
      </section>

      <section className="stack" style={{ gap: "var(--gap-md)" }}>
        <div className="ruled-head"><h2>Speculative</h2><span className="kicker">Smaller, earlier or more volatile</span></div>
        <NameTable rows={speculative} showLayer />
        <StandingKey />
      </section>

      {calendar.length > 0 && (
        <section className="stack" style={{ gap: "var(--gap-md)" }}>
          <div className="ruled-head"><h2>Dated events</h2><span className="kicker">From the research, with tonight&apos;s countdown</span></div>
          <div className="scroll-x">
            <table className="data">
              <thead>
                <tr><th className="text">When</th><th className="text">Name</th><th className="text">Event</th><th className="text">Kind</th></tr>
              </thead>
              <tbody>
                {calendar.map((e, i) => (
                  <tr key={`${e.symbol}-${i}`}>
                    <td className="text">
                      {e.date ? shortDate(e.date) : e.when}
                      {e.days != null && <span className="dim caption"> · {e.days === 0 ? "today" : `${e.days}d`}</span>}
                    </td>
                    <td className="text">
                      {e.symbol
                        ? <TickerLink symbol={e.symbol} className="badge badge--ticker">{e.symbol}</TickerLink>
                        : <span className="caption muted">Sector-wide</span>}
                      {e.binary && <span className="badge badge--loss" style={{ marginLeft: 4 }}>Binary</span>}
                    </td>
                    <td className="text">{e.title}<div className="caption muted">{e.detail}</div></td>
                    <td className="text caption">
                      {e.kind === "fda" ? "FDA decision" : e.kind === "data" ? "Trial data" : e.kind === "event" ? "Event" : "Report"}
                      <span className="dim">{e.date_firm ? " · set" : " · estimated"}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {sector.calendar_note && <p className="footnote muted" style={{ margin: 0 }}>{sector.calendar_note}</p>}
        </section>
      )}

      <section className="stack" style={{ gap: "var(--gap-md)" }}>
        <div className="ruled-head"><h2>ETFs</h2><span className="kicker">Broad ways to hold the theme</span></div>
        <div className="grid-auto">
          {sector.etfs.map((etf) => {
            const tracked = etfBySymbol.get(etf.symbol);
            return (
              <div key={etf.symbol} className="card">
                <div className="between" style={{ alignItems: "baseline" }}>
                  <span className="card-name mono">{etf.symbol}</span>
                  <span className="caption muted">{etf.issuer}</span>
                </div>
                <p className="footnote" style={{ margin: "var(--gap-xs) 0" }}>{etf.holds}</p>
                <div className="caption muted">Suits: {etf.best_for}</div>
                {!tracked && <div className="caption dim" style={{ marginTop: 4 }}>Fund prices are not in this site&apos;s universe.</div>}
              </div>
            );
          })}
        </div>
        {sector.shelf && <p className="footnote muted" style={{ margin: 0 }}>Also: {sector.shelf}. Leveraged funds reset daily and drift over longer holds.</p>}
      </section>

      <p className="footnote muted" style={{ margin: 0 }}>
        Research, not advice. A name here is part of a map of the theme, not a recommendation,
        and a standing is where a price sits tonight, not where it is going.{" "}
        <Link href="/legal" style={{ textDecoration: "underline" }}>The full disclaimer</Link>.
      </p>
    </div>
  );
}
