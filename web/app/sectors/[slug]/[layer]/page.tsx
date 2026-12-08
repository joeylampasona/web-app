import Link from "next/link";
import { notFound } from "next/navigation";
import { DataBanner, NoData } from "@/components/DataBanner";
import { HeldLayer, LayerBody } from "@/components/SeriesGate";
import { ReturnRow, toneVar } from "@/components/Sectors";
import { getMeta, hasData } from "@/lib/data";
import { SITE_NAME } from "@/lib/copy";
import { getSector, layerHighlighted, listSectors, medianReturns, readLayer } from "@/lib/sectors";
import { isHeld } from "@/lib/sectorView";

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
  // Every layer after the first is the subscriber's: the page carries what
  // the layer is and how it moved, and HeldLayer fetches the rest.
  const held = isHeld(index);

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

      {held ? (
        <HeldLayer slug={sector.slug} layer={layer.slug} what={layer.what} names={rows.length}
                   series={sector.title} />
      ) : (
        <LayerBody layer={layer} rows={rows} href={`/sectors/${sector.slug}/${layer.slug}`}
                   written={sector.written} />
      )}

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
