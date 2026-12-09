import type { Metadata } from "next";
import { DataBanner, NoData } from "@/components/DataBanner";
import { Filings } from "@/components/Filings";
import { ViewSwitch } from "@/components/ViewSwitch";
import { SITE_NAME } from "@/lib/copy";
import { getFilings, getMeta, hasData } from "@/lib/data";

export const metadata: Metadata = {
  title: `Filings worth knowing — ${SITE_NAME}`,
  description: "Red flags, executive changes, stock offerings and new large holders, from the SEC filings of the companies this site follows: restatements, auditor changes, a chief executive leaving, a company selling stock, an activist stake.",
};

/**
 * Filings, as a view of Flows.
 *
 * The other Flows views are about who is buying and selling. This one is
 * what the company itself has just told the SEC, where it is the kind of
 * thing that changes how a holder reads the stock: its past numbers cannot
 * be relied on, its auditor has gone, its chief executive is leaving.
 */
export default function FilingsPage() {
  if (!hasData()) return <NoData />;
  const file = getFilings();
  return (
    <div className="page">
      <ViewSwitch set="flows" />
      <DataBanner meta={getMeta()} />
      <div className="eyebrow">Stocks · flows</div>
      <h1>Filings worth knowing</h1>
      {!file ? (
        <p className="muted">The filings arrive with the next nightly run.</p>
      ) : (
        <>
          <p className="muted footnote" style={{ maxWidth: "74ch" }}>{file.copy.header}</p>
          <Filings file={file} />
          <p className="caption dim" style={{ marginTop: "var(--pad-lg)", maxWidth: "88ch" }}>{file.copy.footer}</p>
        </>
      )}
    </div>
  );
}
