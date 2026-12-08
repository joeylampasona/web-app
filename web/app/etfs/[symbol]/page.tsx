import Link from "next/link";
import { notFound } from "next/navigation";
import { DataBanner, NoData } from "@/components/DataBanner";
import { EtfDetail } from "@/components/EtfChart";
import { FiftyMeter } from "@/components/SectorBoard";
import { getEtf, getEtfBoard, getMeta, hasData, listEtfs } from "@/lib/data";
import { shortDate } from "@/lib/format";
import { SITE_NAME } from "@/lib/copy";
import { heat, pct } from "@/lib/sectorShared";

export function generateStaticParams() {
  return listEtfs().map((symbol) => ({ symbol }));
}

export async function generateMetadata({ params }: { params: Promise<{ symbol: string }> }) {
  const { symbol } = await params;
  const fund = getEtf(symbol);
  if (!fund) return {};
  return {
    title: `${fund.symbol} · ${fund.name} · Indexes & ETFs · ${SITE_NAME}`,
    description: `${fund.symbol} (${fund.name}): its chart, returns, distance from the 50- and 200-day lines and the funds beside it.`,
  };
}

function tone(v: number | null | undefined): string {
  return v == null || v === 0 ? "muted" : v > 0 ? "gain" : "loss";
}

// The day is in the price block beside the symbol, so the row starts at the week.
const WINDOWS: [string, "w1" | "m1" | "m3" | "ytd" | "y1"][] = [
  ["Week", "w1"], ["Month", "m1"], ["3 months", "m3"], ["Year to date", "ytd"], ["1 year", "y1"],
];

export default async function EtfPage({ params }: { params: Promise<{ symbol: string }> }) {
  if (!hasData()) return <NoData />;
  const { symbol } = await params;
  const fund = getEtf(symbol);
  if (!fund) notFound();
  const board = getEtfBoard();
  const index = board?.indexes.rows.find((r) => r.tracks === fund.symbol && r.available);
  const range = fund.high_52w && fund.low_52w && fund.high_52w > fund.low_52w
    ? ((fund.close - fund.low_52w) / (fund.high_52w - fund.low_52w)) * 100 : null;

  return (
    <div className="page stack sector-page" style={{ gap: "var(--pad-xl)" }}>
      <DataBanner meta={getMeta()} />

      <header className="sx-hero">
        <nav className="sx-crumbs caption">
          <Link href="/markets/etfs">Markets</Link> / <Link href="/markets/etfs">Indexes &amp; ETFs</Link>
          {fund.group_name && <> / <Link href={`/markets/etfs#${fund.group}`}>{fund.group_name}</Link></>}
        </nav>
        <div className="sx-hero-top">
          <div className="stack" style={{ gap: "var(--gap-xs)", minWidth: 0 }}>
            <h1 className="sx-title mono">{fund.symbol}</h1>
            <p className="sx-dek">{fund.name}{fund.group_name ? ` · ${fund.group_name}` : ""}</p>
          </div>
          <div className="stack ex-price" style={{ gap: 2 }}>
            <div className="mono" style={{ fontSize: 34, fontWeight: 700 }}>{fund.close.toFixed(2)}</div>
            {!fund.suspect && <div className={`mono ${tone(fund.d1)}`} style={{ fontSize: 18 }}>{pct(fund.d1, 2)} on the day</div>}
            <div className="caption sx-returns-note">{shortDate(fund.as_of)} close</div>
          </div>
        </div>
        {!fund.suspect && (
          <div className="sx-returns sx-returns--big" style={{ flexWrap: "wrap" }}>
            {WINDOWS.map(([label, key]) => (
              <div key={key}>
                <div className={`mono sx-returns-fig ${tone(fund[key])}`}>{pct(fund[key])}</div>
                <div className="caption sx-returns-label">{label}</div>
              </div>
            ))}
          </div>
        )}
      </header>

      {index && index.close != null && (
        <p className="footnote" style={{ margin: 0 }}>
          Tracks the <b>{index.name}</b>, which closed at{" "}
          <span className="mono">{index.close.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</span>{" "}
          (<span className={`mono ${tone(index.d1)}`}>{pct(index.d1, 2)}</span>).
        </p>
      )}

      {fund.suspect ? (
        <p className="footnote muted" style={{ margin: 0 }}>
          This fund&apos;s recent prices hold a one-day move no fund makes, which is a bad print or a
          split the data has not caught up with. Its returns are left out until the history is clean.
        </p>
      ) : (
        <section className="ex-stats">
          <div>
            <div className="label-caps caption muted">Against the 50-day</div>
            <FiftyMeter v={fund.vs50 ?? null} />
          </div>
          <div>
            <div className="label-caps caption muted">Against the 200-day</div>
            {fund.vs200 != null ? <FiftyMeter v={fund.vs200} /> : <span className="caption muted">Under a year of history</span>}
          </div>
          <div>
            <div className="label-caps caption muted">52-week range</div>
            {range != null && (
              <div className="ex-range" title={`${fund.low_52w} to ${fund.high_52w}`}>
                <span className="mono caption">{fund.low_52w?.toFixed(2)}</span>
                <span className="ex-range-track"><span style={{ left: `${range}%` }} /></span>
                <span className="mono caption">{fund.high_52w?.toFixed(2)}</span>
              </div>
            )}
            <div className="caption muted">
              {fund.from_high === 0 ? "At its high" : <><span className="mono">{pct(fund.from_high)}</span> from the high</>}
            </div>
          </div>
          <div>
            <div className="label-caps caption muted">RS among the funds</div>
            <div className="mono" style={{ fontSize: 22, fontWeight: 700 }}>{fund.rs ?? "—"}</div>
            <div className="caption muted">
              {fund.rs != null ? `1 to 99 against the ${fund.funds_ranked} funds ranked tonight` : "Under 200 sessions: not ranked yet"}
            </div>
          </div>
        </section>
      )}

      {(fund.setups?.length ?? 0) > 0 && (
        <section className="stack" style={{ gap: "var(--gap-sm)" }}>
          <div className="ruled-head">
            <h2>On the fund screens</h2>
            <span className="kicker">{fund.setups!.length} of {board?.screen_count ?? "the"} screens</span>
          </div>
          <div className="ex-setups">
            {fund.setups!.map((s, i) => (
              <div key={s.screen} className={`ex-setup${i === 0 ? " ex-setup--lead" : ""}`}>
                <div className="between" style={{ alignItems: "baseline", gap: "var(--gap-sm)" }}>
                  <span className="ex-setup-name">{fund.screen_names?.[s.screen] ?? s.screen}</span>
                  <span className={`badge ex-stage ex-stage--${s.stage}`}>{fund.stage_labels?.[s.screen] ?? s.stage}</span>
                </div>
                <div className="caption muted">
                  Pivot <span className="mono">{s.pivot.toFixed(2)}</span>
                  {s.now_vs_pivot_pct != null && <> · <span className="mono">{pct(s.now_vs_pivot_pct)}</span> from it</>}
                  {s.criteria && <> · <span className="mono">{s.criteria.met}/{s.criteria.total}</span> checks</>}
                  {s.direction === "short" && " · reads downward"}
                </div>
              </div>
            ))}
          </div>
          <p className="caption muted" style={{ margin: 0 }}>
            The stock screens&apos; own rules, run on the fund&apos;s prices and kept apart from the stock
            lists. The chart below draws the first one.
          </p>
        </section>
      )}

      {fund.bars.length > 1 && <EtfDetail fund={fund} />}

      {fund.peers.length > 1 && (
        <section className="stack" style={{ gap: "var(--gap-md)" }}>
          <div className="ruled-head"><h2>{fund.group_name ?? "Its group"}</h2><span className="kicker">The day&apos;s move</span></div>
          <div className="sx-tiles sx-tiles--wide">
            {fund.peers.map((p) => (
              <Link key={p.symbol} href={`/etfs/${p.symbol}`} className="sx-tile"
                    title={`${p.name}: day ${pct(p.d1)}, month ${pct(p.m1)}`}
                    style={{ background: heat(p.d1, "d1"),
                             outline: p.symbol === fund.symbol ? "2px solid var(--text-primary)" : undefined }}>
                <span className="sx-tile-sym">{p.symbol}</span>
                <span className="caption" style={{ lineHeight: 1.2 }}>{p.name}</span>
                <span className="sx-tile-val">{pct(p.d1)}</span>
              </Link>
            ))}
          </div>
        </section>
      )}

      <p className="footnote muted" style={{ margin: 0 }}>
        A fund on this site is read from its own daily closes. It is kept apart from the stock
        screens and rankings, and RS here is against the other funds, not against stocks.{" "}
        <Link href="/legal" style={{ textDecoration: "underline" }}>Not investment advice</Link>.
      </p>
    </div>
  );
}
