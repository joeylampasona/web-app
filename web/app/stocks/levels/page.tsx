import type { Metadata } from "next";
import { Board } from "@/components/Board";
import { DataBanner, NoData } from "@/components/DataBanner";
import { SITE_NAME } from "@/lib/copy";
import { getBoard, getMeta, hasData } from "@/lib/data";

export const metadata: Metadata = {
  title: `At a level tonight — ${SITE_NAME}`,
  description: "Which stocks closed on support, against resistance or back inside an open gap, "
               + "whose relative strength line is at a new high before the price, and which "
               + "earnings gaps are holding.",
};

/**
 * The universe read against its own chart.
 *
 * Every stock page says where that stock's levels and gaps are. This page
 * turns the question round: which stocks are at one tonight. Five lists,
 * none of them a screen in the site's sense: there is no base, no pivot and
 * no stage here, only where the price is against prices that have mattered.
 */
export default function LevelsPage() {
  if (!hasData()) return <NoData />;
  const file = getBoard();
  return (
    <div className="page">
      <DataBanner meta={getMeta()} />
      <div className="eyebrow">Stocks · levels</div>
      <h1>At a level tonight</h1>
      {!file ? (
        <p className="muted">The lists arrive with the next nightly run.</p>
      ) : (
        <>
          <p className="muted footnote" style={{ maxWidth: "74ch" }}>{file.copy.header}</p>
          <Board file={file} path="market/levels.json"
                 what="Each list in full: every stock at a level, in a gap or leading on its RS line tonight," />
          <p className="caption dim" style={{ marginTop: "var(--pad-lg)", maxWidth: "88ch" }}>{file.copy.footer}</p>
        </>
      )}
    </div>
  );
}
