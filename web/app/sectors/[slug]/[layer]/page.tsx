import Link from "next/link";
import { notFound } from "next/navigation";
import { DataBanner, NoData } from "@/components/DataBanner";
import { NameTable, StandingKey, toneVar } from "@/components/Sectors";
import { getMeta, hasData } from "@/lib/data";
import { longDate } from "@/lib/format";
import { SITE_NAME } from "@/lib/copy";
import { getSector, layerHighlighted, listSectors, readLayer } from "@/lib/sectors";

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

  return (
    <div className="page stack sector-page" style={{ gap: "var(--pad-xl)" }}>
      <DataBanner meta={getMeta()} />

      <div className="stack" style={{ gap: "var(--gap-sm)" }}>
        <div className="eyebrow">
          <Link href="/sectors">Sector research</Link> · <Link href={`/sectors/${sector.slug}`}>{sector.title}</Link>
          {" "}· Layer {index + 1} of {sector.layers.length}
        </div>
        <h1 style={{ margin: 0 }}>{layer.name}</h1>
        <div className="row" style={{ gap: "var(--gap-sm)", flexWrap: "wrap" }}>
          <span className="muted">{layer.tagline}</span>
          <span className="badge" style={{ borderLeft: `3px solid ${toneVar(layer.tone)}` }}>Trades like {layer.style.toLowerCase()}</span>
          {hl && <span className="badge badge--warn">{sector.highlight_label}</span>}
        </div>
      </div>

      <section className="card stack" style={{ gap: "var(--gap-sm)", borderLeft: `4px solid ${toneVar(layer.tone)}` }}>
        <div className="label-caps caption muted">What it is</div>
        <p style={{ margin: 0 }}>{layer.what}</p>
        <div className="label-caps caption muted" style={{ marginTop: "var(--gap-sm)" }}>How it works</div>
        <ol className="sector-list">{layer.how.map((h) => <li key={h}>{h}</li>)}</ol>
      </section>

      <section className="stack" style={{ gap: "var(--gap-md)" }}>
        <div className="ruled-head"><h2>The names</h2><span className="kicker">Solid first, then speculative</span></div>
        {layer.solid.length === 0 && (
          <p className="footnote muted" style={{ margin: 0 }}>No solid name in this layer. {layer.none_note ?? ""}</p>
        )}
        <NameTable rows={rows} />
        <StandingKey />
      </section>

      <section className="grid-2">
        <div className="card">
          <div className="label-caps caption gain">Catalysts</div>
          <ul className="sector-list footnote">{layer.catalysts.map((c) => <li key={c}>{c}</li>)}</ul>
        </div>
        <div className="card">
          <div className="label-caps caption loss">Risks</div>
          <ul className="sector-list footnote">{layer.risks.map((c) => <li key={c}>{c}</li>)}</ul>
        </div>
      </section>

      <section className="card" style={{ borderLeft: `4px solid ${toneVar(layer.tone)}` }}>
        <div className="label-caps caption muted">The read</div>
        <p style={{ margin: "var(--gap-xs) 0 0", fontWeight: 600 }}>{layer.read}</p>
        {layer.next && (
          <p className="footnote" style={{ margin: "var(--gap-sm) 0 0" }}>
            <span className="muted">Next dated: </span>{layer.next}
          </p>
        )}
        <p className="caption dim" style={{ margin: "var(--gap-sm) 0 0" }}>Written {longDate(sector.written)}.</p>
      </section>

      <nav className="between footnote">
        {prev ? <Link href={`/sectors/${sector.slug}/${prev.slug}`}>← {prev.name}</Link> : <span />}
        <Link href={`/sectors/${sector.slug}`} className="muted">All layers</Link>
        {next ? <Link href={`/sectors/${sector.slug}/${next.slug}`}>{next.name} →</Link> : <span />}
      </nav>

      <p className="footnote muted" style={{ margin: 0 }}>
        Research, not advice. <Link href="/legal" style={{ textDecoration: "underline" }}>The full disclaimer</Link>.
      </p>
    </div>
  );
}
