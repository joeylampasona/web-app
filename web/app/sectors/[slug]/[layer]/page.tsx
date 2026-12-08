import Link from "next/link";
import { notFound } from "next/navigation";
import { DataBanner, NoData } from "@/components/DataBanner";
import { SectorBoard, type BoardLayer } from "@/components/SectorBoard";
import { ReturnRow, toneVar } from "@/components/Sectors";
import { getMeta, hasData } from "@/lib/data";
import { longDate } from "@/lib/format";
import { SITE_NAME } from "@/lib/copy";
import { getSector, layerHighlighted, listSectors, medianReturns, readLayer } from "@/lib/sectors";

export function generateStaticParams() {
  return listSectors().flatMap((s) =>
    (getSector(s.slug)?.layers ?? []).map((l) => ({ slug: s.slug, layer: l.slug })));
}

export async function generateMetadata({ params }: { params: Promise<{ slug: string; layer: string }> }) {
  const { slug, layer } = await params;
  const sector = getSector(slug);
  const l = sector?.layers.find((x) => x.slug === layer);
  if (!sector || !l) return {};
  return { title: `${l.name} · ${sector.title} · ${SITE_NAME}`, description: l.what };
}

export default async function LayerPage({ params }: { params: Promise<{ slug: string; layer: string }> }) {
  if (!hasData()) return <NoData />;
  const { slug, layer: layerSlug } = await params;
  const sector = getSector(slug);
  const index = sector?.layers.findIndex((l) => l.slug === layerSlug) ?? -1;
  if (!sector || index < 0) notFound();
  const layer = sector.layers[index];
  const rows = readLayer(sector, layer);
  const hl = sector.highlight_mode === "events" ? layerHighlighted(sector, rows) : layer.highlight;
  const prev = index > 0 ? sector.layers[index - 1] : null;
  const next = index < sector.layers.length - 1 ? sector.layers[index + 1] : null;
  const board: BoardLayer[] = [{
    slug: layer.slug, name: layer.name, style: layer.style,
    href: `/sectors/${sector.slug}/${layer.slug}`, median: medianReturns(rows), rows,
  }];

  return (
    <div className="page stack sector-page" style={{ gap: "var(--pad-xl)" }}>
      <DataBanner meta={getMeta()} />

      <header className="sx-hero" style={{ ["--sx-accent" as string]: toneVar(layer.tone) }}>
        <nav className="sx-crumbs caption">
          <Link href="/sectors">Sector series</Link> / <Link href={`/sectors/${sector.slug}`}>{sector.title}</Link>
          {" "}/ layer {index + 1} of {sector.layers.length}
        </nav>
        <div className="sx-hero-top">
          <div className="stack" style={{ gap: "var(--gap-xs)", minWidth: 0 }}>
            <h1 className="sx-title">{layer.name}</h1>
            <p className="sx-dek">{layer.tagline}</p>
            <div className="row" style={{ gap: "var(--gap-xs)", flexWrap: "wrap" }}>
              <span className="sx-pill sx-pill--accent">Trades like {layer.style.toLowerCase()}</span>
              {hl && <span className="sx-pill sx-pill--warn">{sector.highlight_label}</span>}
              <span className="sx-pill">{rows.length} names</span>
            </div>
          </div>
          <div className="stack" style={{ gap: 4 }}>
            <ReturnRow ret={medianReturns(rows)} big />
            <span className="caption sx-returns-note">The middle name in the layer, each window</span>
          </div>
        </div>
      </header>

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
            {layer.read_date && layer.read_date !== sector.written
              ? <>Updated {longDate(layer.read_date)} · first written {longDate(sector.written)}</>
              : <>Written {longDate(sector.written)}</>}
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

      <nav className="sx-pager">
        {prev ? (
          <Link href={`/sectors/${sector.slug}/${prev.slug}`} className="sx-pager-card">
            <span className="caption muted">← Layer {index}</span><span>{prev.name}</span>
          </Link>
        ) : <span />}
        <Link href={`/sectors/${sector.slug}`} className="sx-pager-card sx-pager-mid">
          <span className="caption muted">All {sector.layers.length} layers</span><span>{sector.title}</span>
        </Link>
        {next ? (
          <Link href={`/sectors/${sector.slug}/${next.slug}`} className="sx-pager-card" style={{ textAlign: "right" }}>
            <span className="caption muted">Layer {index + 2} →</span><span>{next.name}</span>
          </Link>
        ) : <span />}
      </nav>

      <p className="footnote muted" style={{ margin: 0 }}>
        Research, not advice. <Link href="/legal" style={{ textDecoration: "underline" }}>The full disclaimer</Link>.
      </p>
    </div>
  );
}
