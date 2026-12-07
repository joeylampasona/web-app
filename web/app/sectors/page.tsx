import { DataBanner, NoData } from "@/components/DataBanner";
import { SectorSeries } from "@/components/SectorSeries";
import { StandingKey } from "@/components/Sectors";
import { getMeta, hasData } from "@/lib/data";
import { SITE_NAME } from "@/lib/copy";

export const metadata = {
  title: `Sector research · ${SITE_NAME}`,
  description: "Themes broken into layers, with the established and speculative names in each and where every one sits against its 50-day tonight.",
};

export default function SectorsPage() {
  if (!hasData()) return <NoData />;
  return (
    <div className="page stack sector-page" style={{ gap: "var(--gap-lg)" }}>
      <DataBanner meta={getMeta()} />
      <div>
        <div className="eyebrow">Sectors</div>
        <h1 style={{ margin: "var(--gap-xs) 0" }}>Sector research</h1>
        <p className="muted" style={{ margin: 0, maxWidth: "62ch" }}>
          Each theme broken into the layers it is actually made of: what each layer does,
          how it trades, and the established and speculative names in it. The writing is
          dated; the standings recalculate from tonight&apos;s close.
        </p>
      </div>
      <SectorSeries />
      <div className="stack" style={{ gap: "var(--gap-sm)" }}>
        <div className="ruled-head"><h2>How to read a standing</h2></div>
        <StandingKey />
        <p className="footnote muted" style={{ margin: 0 }}>
          A standing describes where a price sits against its own 50-day average. It is not a
          forecast, and a name on these pages is not a recommendation. Solid and speculative
          describe the business and its risk, not what the stock will do.
        </p>
      </div>
    </div>
  );
}
