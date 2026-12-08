import { DataBanner, NoData } from "@/components/DataBanner";
import { Compare } from "@/components/Compare";
import { SITE_NAME } from "@/lib/copy";
import { getMeta, hasData } from "@/lib/data";

export const metadata = {
  title: `Compare · ${SITE_NAME}`,
  description: "Two to five stocks or funds on one chart, each from the same start, with their numbers side by side.",
};

export default async function ComparePage({ searchParams }: { searchParams: Promise<{ s?: string }> }) {
  if (!hasData()) return <NoData />;
  const { s } = await searchParams;
  const initial = (s ?? "").split(",").map((x) => x.trim().toUpperCase())
    .filter((x) => /^[A-Z][A-Z0-9.-]{0,11}$/.test(x)).slice(0, 5);
  return (
    <div className="page stack" style={{ gap: "var(--pad-lg)" }}>
      <DataBanner meta={getMeta()} />
      <div>
        <div className="eyebrow">Stocks · compare</div>
        <h1>Compare</h1>
        <p className="muted" style={{ margin: 0, maxWidth: "62ch" }}>
          Put a stock beside its rival, or beside the fund that holds it, and see which has been the better hold.
        </p>
      </div>
      <Compare initial={initial.length ? initial : ["NVDA", "AMD"]} />
    </div>
  );
}
