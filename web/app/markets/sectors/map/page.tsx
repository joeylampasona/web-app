import { DataBanner, NoData } from "@/components/DataBanner";
import { IndustryHeatGrid } from "@/components/IndustryHeatGrid";
import { MarketCTA } from "@/components/MarketCTA";
import { Treemap } from "@/components/Treemap";
import { getMeta, getTreemap, hasData } from "@/lib/data";
import { ViewSwitch } from "@/components/ViewSwitch";

export default function MapPage() {
  if (!hasData()) return <NoData />;
  const treemap = getTreemap();
  if (!treemap) return <NoData />;
  return (
    <div className="page">
      <ViewSwitch set="sectors" />
      <DataBanner meta={getMeta()} />
      <div className="eyebrow">Markets · sectors and themes</div>
      <h1>The map</h1>
      <p className="muted footnote">
        Every industry with ten or more names, sized by the combined market value of its
        members. The badge counts fresh breakouts inside it. Tap to drill in.
      </p>
      <Treemap tiles={treemap.tiles} />
      <IndustryHeatGrid rows={treemap.tiles} />
      <MarketCTA />
    </div>
  );
}
