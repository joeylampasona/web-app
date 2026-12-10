import type { Metadata } from "next";
import { Board } from "@/components/Board";
import { DataBanner, NoData } from "@/components/DataBanner";
import { ViewSwitch } from "@/components/ViewSwitch";
import { SITE_NAME } from "@/lib/copy";
import { getAnalysts, getMeta, hasData } from "@/lib/data";
import { longDate } from "@/lib/format";

export const metadata: Metadata = {
  title: `Analyst rating changes — ${SITE_NAME}`,
  description: "Upgrades, downgrades, new coverage and price targets moved over the last "
               + "fortnight, for the companies this site follows: which firm, on which day, "
               + "from what to what.",
};

/**
 * What analysts changed, as a view of Flows.
 *
 * Somebody else's opinion, and labelled as that: a firm, a day, a grade
 * before and after, in the firm's own words. The site does not say an
 * upgrade is good news.
 */
export default function AnalystsPage() {
  if (!hasData()) return <NoData />;
  const file = getAnalysts();
  return (
    <div className="page">
      <ViewSwitch set="flows" />
      <DataBanner meta={getMeta()} />
      <div className="eyebrow">Stocks · flows</div>
      <h1>Analyst rating changes</h1>
      {!file ? (
        <p className="muted">
          The rating changes arrive with the next nightly run. The largest
          companies are asked first.
        </p>
      ) : (
        <>
          <p className="muted footnote" style={{ maxWidth: "74ch" }}>{file.copy.header}</p>
          {file.latest && (
            <p className="caption dim" style={{ maxWidth: "74ch" }}>
              The newest action in Yahoo&rsquo;s record for the companies followed is from{" "}
              {longDate(file.latest)}. When that is more than a few days back, the record
              itself is behind and the lists below are short because of it.
            </p>
          )}
          <Board file={file} path="market/analysts.json" first="upgrades"
                 what="Every upgrade, downgrade, new coverage and target change of the fortnight," />
          <p className="caption dim" style={{ marginTop: "var(--pad-lg)", maxWidth: "88ch" }}>{file.copy.footer}</p>
        </>
      )}
    </div>
  );
}
