import type { Metadata } from "next";
import { DataBanner, NoData } from "@/components/DataBanner";
import { FundFlows } from "@/components/FundFlows";
import { ViewSwitch } from "@/components/ViewSwitch";
import { SITE_NAME } from "@/lib/copy";
import { getFunds, getMeta, hasData } from "@/lib/data";
import { longDate } from "@/lib/format";

export const metadata: Metadata = {
  title: `Hedge funds — ${SITE_NAME}`,
  description: "What the tracked hedge funds held at the end of the quarter, from their 13F filings: the stocks most of them hold, opened, added to or sold, and each fund's largest positions.",
};

export default function FundsPage() {
  if (!hasData()) return <NoData />;
  const file = getFunds();
  return (
    <div className="page">
      <ViewSwitch set="flows" />
      <DataBanner meta={getMeta()} />
      <div className="eyebrow">Stocks · flows</div>
      <h1>Hedge funds</h1>
      {!file ? (
        <p className="muted">The funds&rsquo; holdings arrive with the next nightly run.</p>
      ) : (
        <>
          <p className="muted footnote" style={{ maxWidth: "74ch" }}>
            What {file.counted ?? "the"} tracked funds held{file.period ? <> on {longDate(file.period)}</> : null},
            from the 13F each files with the SEC: the stocks most of them hold, opened, added to or sold
            out of, and each fund&rsquo;s own largest positions.
          </p>
          <p className="caption dim" style={{ maxWidth: "74ch" }}>
            A 13F is filed up to 45 days after the quarter ends and lists long US positions only. It says
            where a fund was, not where it is, and nothing about its shorts or its options. From the
            Market Desk&rsquo;s reading of the filings.
          </p>
          <FundFlows file={file} />
        </>
      )}
    </div>
  );
}
