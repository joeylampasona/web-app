import { DataBanner, NoData } from "@/components/DataBanner";
import { MarketCTA } from "@/components/MarketCTA";
import {
  LayerBar, LayerCountsGrid, LayerIndustries, LayerLists, LayerPath,
} from "@/components/Leadership";
import { getLeadership, getMeta, hasData } from "@/lib/data";
import Link from "next/link";
import { ViewSwitch } from "@/components/ViewSwitch";

export default function LeadershipPage() {
  if (!hasData()) return <NoData />;
  const s = getLeadership();
  if (!s || !s.counts) return <NoData />;
  const ia = s.industries_aligned;

  return (
    <div className="page">
      <ViewSwitch set="sectors" />
      <DataBanner meta={getMeta()} />
      <div className="eyebrow">Markets · sectors and themes</div>
      <h1>Leadership layers</h1>
      <p className="muted footnote">
        Every stock at $3 or more, read against an equal-weighted index of its
        own industry over one, three and six months, with the industry read
        against the S&amp;P 500 the way the <Link href="/markets/sectors/radar">strength
        radar</Link> reads its groups. {s.grouped.toLocaleString("en-US")} of{" "}
        {s.n.toLocaleString("en-US")} have an industry large enough to index.
        Of {ia.n} industries, {ia.full} are fully aligned against the S&amp;P
        500, {ia.partial} partly, and {ia.positive} are ahead of it over six
        months. A layer is where a stock sits, not a call on it.
      </p>

      <LayerBar s={s} names={0} />

      <section className="stack" style={{ marginTop: "var(--pad-xl)" }}>
        <h2>What each layer means</h2>
        <LayerCountsGrid s={s} />
      </section>

      <section className="stack" style={{ marginTop: "var(--pad-xl)" }}>
        <h2>The strongest in each layer</h2>
        <p className="caption dim">
          Ranked by six months against the industry; turning by three months,
          since six is behind by definition; caution weakest first.
        </p>
        <LayerLists s={s} />
      </section>

      <section className="stack" style={{ marginTop: "var(--pad-xl)" }}>
        <h2>Where the front line comes from</h2>
        <LayerIndustries s={s} />
      </section>

      <section className="stack" style={{ marginTop: "var(--pad-xl)" }}>
        <h2>The week</h2>
        <LayerPath path={s.path} order={s.order} labels={s.labels} />
      </section>
      <MarketCTA />
    </div>
  );
}
