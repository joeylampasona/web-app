import Link from "next/link";
import { DataBanner, NoData } from "@/components/DataBanner";
import { SectorMovers, SectorSeries } from "@/components/SectorSeries";
import { SectorsNav } from "@/components/SectorsNav";
import { getMeta, hasData } from "@/lib/data";
import { shortDate } from "@/lib/format";
import { SITE_NAME } from "@/lib/copy";

export const metadata = {
  title: `Sectors · ${SITE_NAME}`,
  description: "Themes broken into the layers they are made of, with every name's move tonight and where it sits against its 50-day.",
};

export default function SectorsPage() {
  if (!hasData()) return <NoData />;
  const asOf = getMeta()?.as_of;
  return (
    <div className="page stack sector-page" style={{ gap: "var(--pad-xl)" }}>
      <DataBanner meta={getMeta()} />
      <header className="sx-hero">
        <h1 className="sx-title">Sectors</h1>
        <p className="sx-dek">
          Big themes taken apart layer by layer, from the companies that own each one to the long shots.
          The writing is dated; every number moves with tonight&apos;s close.
        </p>
      </header>
      <SectorsNav active="/sectors" />

      <section className="stack" style={{ gap: "var(--gap-md)" }}>
        <div className="ruled-head"><h2>The series</h2><span className="kicker">Equal-weight baskets · {shortDate(asOf)} close</span></div>
        <SectorSeries />
      </section>

      <section className="stack" style={{ gap: "var(--gap-md)" }}>
        <div className="ruled-head"><h2>Biggest moves on the day</h2><span className="kicker">Across every series</span></div>
        <SectorMovers />
      </section>

      <p className="footnote muted" style={{ margin: 0 }}>
        Each basket weights every tracked name equally, so the line is the theme rather than its largest
        company. Research, not advice: a name on these pages is part of a map, not a recommendation.{" "}
        <Link href="/legal" style={{ textDecoration: "underline" }}>The full disclaimer</Link>.
      </p>
    </div>
  );
}
