import type { Metadata } from "next";
import { Buybacks } from "@/components/Buybacks";
import { DataBanner, NoData } from "@/components/DataBanner";
import { ViewSwitch } from "@/components/ViewSwitch";
import { SITE_NAME } from "@/lib/copy";
import { getBuybacks, getMeta, hasData } from "@/lib/data";

export const metadata: Metadata = {
  title: `Buybacks — ${SITE_NAME}`,
  description: "Share buybacks: the programmes companies have announced, what they actually spent on their own stock, and when their window to buy is likely open.",
};

/**
 * Buybacks, as a view of Flows.
 *
 * Insiders, Congress and the funds are people buying a company's stock. This
 * is the company buying its own, which is usually the largest buyer of the
 * lot. Announced, spent and the window are kept apart on the page because
 * they are three different facts: permission, action and timing.
 */
export default function BuybacksPage() {
  if (!hasData()) return <NoData />;
  const file = getBuybacks();
  return (
    <div className="page">
      <ViewSwitch set="flows" />
      <DataBanner meta={getMeta()} />
      <div className="eyebrow">Stocks · flows</div>
      <h1>Buybacks</h1>
      {!file ? (
        <p className="muted">The buyback figures arrive with the next nightly run.</p>
      ) : (
        <>
          <p className="muted footnote" style={{ maxWidth: "74ch" }}>{file.copy.header}</p>
          <Buybacks file={file} />
          <p className="caption dim" style={{ marginTop: "var(--pad-lg)", maxWidth: "88ch" }}>{file.copy.footer}</p>
        </>
      )}
    </div>
  );
}
