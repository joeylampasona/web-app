import { DataBanner, NoData } from "@/components/DataBanner";
import { EmergingThemes } from "@/components/EarlyLists";
import { SITE_NAME } from "@/lib/copy";
import { getEarlyLeaders, getMeta, hasData } from "@/lib/data";

export const metadata = {
  title: `Emerging themes · ${SITE_NAME}`,
  description: "Themes whose stocks are turning up together: median RS rising and more of them back above their 200-day line.",
};

/**
 * Themes turning together. It was the last table on the Early leaders page;
 * it answers a different question — which group, not which stock — and reads
 * as research rather than as a screen, so it has its own page here.
 */
export default function EmergingThemesPage() {
  if (!hasData()) return <NoData />;
  const file = getEarlyLeaders();
  return (
    <div className="page stack" style={{ gap: "var(--pad-lg)" }}>
      <DataBanner meta={getMeta()} />
      <div>
        <div className="eyebrow">Research · emerging themes</div>
        <h1>Emerging themes</h1>
        <p className="muted" style={{ margin: 0, maxWidth: "64ch" }}>
          A stock that leads usually has company. These are the themes whose members are turning up
          together: the group&apos;s middle RS rating rising over three months, and more of its stocks
          back above their 200-day line.
        </p>
      </div>
      {file ? <EmergingThemes file={file} /> : (
        <p className="muted">Emerging themes arrive with the next nightly run.</p>
      )}
    </div>
  );
}
