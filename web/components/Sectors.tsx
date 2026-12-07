import Link from "next/link";
import { TickerLink } from "@/components/StockDrawer";
import {
  STANDING, type NameRead, type SectorFile, type SectorLayer, type SectorSummary, type Standing,
} from "@/lib/sectors";

/** The colour a layer's style is drawn in, down its left edge. Decoration,
 *  not data: the style is also written out in words on every layer. */
export function toneVar(tone: string): string {
  switch (tone) {
    case "gain": return "var(--gain)";
    case "loss": return "var(--loss)";
    case "warn": case "amber": return "var(--warn)";
    case "muted": return "var(--text-muted)";
    case "violet": return "var(--sector-violet)";
    case "teal": return "var(--sector-teal)";
    default: return "var(--brand)";
  }
}

export function StandingBadge({ standing }: { standing: Standing }) {
  const s = STANDING[standing];
  return (
    <span className={`badge ${s.badge}`} title={s.blurb} style={standing === "untracked" ? { opacity: 0.7 } : undefined}>
      {s.label}
    </span>
  );
}

export function Flags({ row }: { row: NameRead }) {
  return (
    <>
      {row.event && (
        <span className="badge badge--warn" title={`${row.event.label}, ${row.event.date}${row.event.firm ? "" : " (estimated)"}`}>
          {row.event.days === 0 ? "Event today" : `Event in ${row.event.days}d`}
        </span>
      )}
      {row.binary && (
        <span className="badge badge--loss" title="Clinical stage: one trial result or FDA decision can make or break it">
          Binary
        </span>
      )}
    </>
  );
}

function pct(v: number | null, digits = 0): string {
  if (v == null) return "—";
  const r = Number(v.toFixed(digits));
  return `${r > 0 ? "+" : ""}${r.toFixed(digits)}%`;
}

function price(v: number | null): string {
  if (v == null) return "—";
  return v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

/** One row per name: what it is, where it sits against its 50-day, and what is dated. */
export function NameTable({ rows, showLayer = false }: { rows: NameRead[]; showLayer?: boolean }) {
  return (
    <div className="scroll-x">
      <table className="data">
        <thead>
          <tr>
            <th className="text">Name</th>
            {showLayer && <th className="text sector-col-layer">Layer</th>}
            <th>Close</th>
            <th>vs 50-day</th>
            <th className="text">Standing</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={`${r.tier}-${r.symbol}`}>
              <td className="text">
                <div className="row" style={{ gap: "var(--gap-xs)", flexWrap: "wrap", alignItems: "center" }}>
                  {/^[A-Z.]{1,6}$/.test(r.symbol) && r.standing !== "untracked"
                    ? <TickerLink symbol={r.symbol} className="badge badge--ticker">{r.symbol}</TickerLink>
                    : <span className="badge" style={{ fontFamily: "var(--font-mono, monospace)" }}>{r.symbol}</span>}
                </div>
                <div className="caption muted" style={{ marginTop: 2 }}>{r.role}</div>
              </td>
              {showLayer && (
                <td className="text caption sector-col-layer">
                  <Link href={`#${r.layerSlug}`} className="muted">{r.layer}</Link>
                </td>
              )}
              <td>{price(r.close)}</td>
              <td className={r.vs50 == null ? "dim" : r.vs50 < 0 ? "loss" : ""}>{pct(r.vs50)}</td>
              <td className="text">
                <div className="row" style={{ gap: "var(--gap-xs)", flexWrap: "wrap" }}>
                  <StandingBadge standing={r.standing} />
                  <Flags row={r} />
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function StandingKey() {
  const keys: Standing[] = ["near", "extended", "stretched", "below", "untracked"];
  return (
    <div className="row footnote muted" style={{ gap: "var(--gap-md)", flexWrap: "wrap" }}>
      {keys.map((k) => (
        <span key={k} className="row" style={{ gap: "var(--gap-xs)", alignItems: "center" }}>
          <StandingBadge standing={k} /> {STANDING[k].blurb.toLowerCase()}
        </span>
      ))}
    </div>
  );
}

export function SummaryStrip({ s }: { s: SectorSummary }) {
  const cells: [string, number, string][] = [
    ["Near 50-day", s.counts.near, "gain"],
    ["Extended", s.counts.extended, "warn"],
    ["Stretched", s.counts.stretched, "loss"],
    ["Below 50-day", s.counts.below, ""],
  ];
  return (
    <div className="sector-strip">
      {cells.map(([label, n, cls]) => (
        <div key={label} className="sector-strip-cell">
          <div className={`sector-strip-figure mono ${cls}`}>{n}</div>
          <div className="caption muted">{label}</div>
        </div>
      ))}
      <div className="sector-strip-cell">
        <div className="sector-strip-figure mono">{s.untracked}</div>
        <div className="caption muted">Not tracked</div>
      </div>
    </div>
  );
}

/** A layer as a tile on the sector map. */
export function LayerTile({
  sector, layer, index, rows, highlighted,
}: {
  sector: SectorFile; layer: SectorLayer; index: number; rows: NameRead[]; highlighted: boolean;
}) {
  const bySymbol = new Map(rows.map((r) => [r.symbol, r]));
  const chip = (symbol: string) => {
    const r = bySymbol.get(symbol);
    const tone = r ? STANDING[r.standing].badge : "";
    return (
      <span key={symbol} className={`badge ${tone}`} title={r ? STANDING[r.standing].blurb : undefined}
            style={{ fontFamily: "var(--font-mono, monospace)" }}>
        {symbol}{r?.binary ? "*" : ""}
      </span>
    );
  };
  return (
    <Link href={`/sectors/${sector.slug}/${layer.slug}`} id={layer.slug}
          className={`card sector-tile${highlighted ? " sector-tile--hl" : ""}`}
          style={{ borderLeftColor: toneVar(layer.tone) }}>
      <div className="between" style={{ alignItems: "baseline", gap: "var(--gap-sm)" }}>
        <span className="card-name" style={{ fontSize: 16 }}>{index + 1}. {layer.name}</span>
        <span className="caption muted" style={{ whiteSpace: "nowrap" }}>{layer.style}</span>
      </div>
      <p className="footnote muted" style={{ margin: "var(--gap-xs) 0 var(--gap-sm)" }}>{layer.summary}</p>
      <div className="stack" style={{ gap: "var(--gap-xs)" }}>
        <div className="row" style={{ gap: "var(--gap-xs)", flexWrap: "wrap", alignItems: "center" }}>
          <span className="label-caps caption">Solid</span>
          {layer.solid.length ? layer.solid.map((n) => chip(n.symbol)) : <span className="caption dim">none</span>}
        </div>
        <div className="row" style={{ gap: "var(--gap-xs)", flexWrap: "wrap", alignItems: "center" }}>
          <span className="label-caps caption">Speculative</span>
          {layer.speculative.length ? layer.speculative.map((n) => chip(n.symbol)) : <span className="caption dim">none</span>}
        </div>
      </div>
      {highlighted && (
        <div className="caption" style={{ marginTop: "var(--gap-sm)", color: "var(--warn)" }}>
          {sector.highlight_label}
        </div>
      )}
    </Link>
  );
}
