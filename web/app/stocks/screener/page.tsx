import { DataBanner, NoData } from "@/components/DataBanner";
import { Screener } from "@/components/Screener";
import { getMeta, hasData } from "@/lib/data";
import { SITE_NAME } from "@/lib/copy";

export const metadata = {
  title: `Screener · ${SITE_NAME}`,
  description: "Every stock in the universe, filtered your way: returns, trend, volume, RS, setups and Market Desk's presets.",
};

export default function ScreenerPage() {
  if (!hasData()) return <NoData />;
  return (
    <div className="page stack sector-page" style={{ gap: "var(--pad-xl)" }}>
      <DataBanner meta={getMeta()} />
      <header className="sx-hero">
        <h1 className="sx-title">Screener</h1>
        <p className="sx-dek">
          Every stock in the universe, with Market Desk&apos;s presets. Start from a preset, then turn
          any dial; the table filters as you go.
        </p>
      </header>
      <Screener />
      <p className="footnote muted" style={{ margin: 0 }}>
        Figures from the last close. The breakout and retest flags are a price test (a new 20-session
        closing high with the 8-day average over the 21-day), not the base screens. The screens&apos;
        Forming lists are for subscribers and are not in this table. Not investment advice.
      </p>
    </div>
  );
}
