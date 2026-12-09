import type { Metadata } from "next";
import Link from "next/link";
import { CongressRecent } from "@/components/CongressTrades";
import { DataBanner, NoData } from "@/components/DataBanner";
import { ViewSwitch } from "@/components/ViewSwitch";
import { SITE_NAME } from "@/lib/copy";
import { getCongress, getMeta, hasData } from "@/lib/data";

export const metadata: Metadata = {
  title: `Congress trades — ${SITE_NAME}`,
  description: "Stock trades reported by members of the House of Representatives, in the names this site follows.",
};

/**
 * Congress, as a view of Flows.
 *
 * It was the last section of the Insider activity page, under a month of
 * Form 4s, where a reader looking for it did not find it. It is the same
 * table with its own address, and a count of the names reported most above
 * it. Free, like the rest of what is on the public record about people in
 * office.
 */
export default function CongressPage() {
  if (!hasData()) return <NoData />;
  const file = getCongress();
  const tally = new Map<string, { buys: number; sells: number }>();
  for (const row of file?.rows ?? []) {
    const held = tally.get(row.symbol) ?? { buys: 0, sells: 0 };
    if (row.type === "buy") held.buys += 1; else if (row.type !== "exchange") held.sells += 1;
    tally.set(row.symbol, held);
  }
  const most = [...tally.entries()].sort((a, b) => (b[1].buys + b[1].sells) - (a[1].buys + a[1].sells)).slice(0, 12);
  const buys = (file?.rows ?? []).filter((r) => r.type === "buy").length;
  const sells = (file?.rows ?? []).filter((r) => r.type === "sell" || r.type === "partial sale").length;

  return (
    <div className="page">
      <ViewSwitch set="flows" />
      <DataBanner meta={getMeta()} />
      <div className="eyebrow">Stocks · flows</div>
      <h1>Congress trades</h1>
      {!file ? (
        <p className="muted">No report from the Clerk of the House has been read yet.</p>
      ) : (
        <>
          <div className="macro-stats" style={{ margin: "var(--pad-md) 0 var(--pad-lg)" }}>
            <div><b>{file.count.toLocaleString("en-US")}</b><span>trades reported<br /><i>in the last {file.days} days</i></span></div>
            <div><b>{buys}</b><span>purchases</span></div>
            <div><b>{sells}</b><span>sales</span></div>
            <div><b>{tally.size}</b><span>stocks named</span></div>
          </div>
          {most.length > 0 && (
            <section className="ruled stack" style={{ gap: "var(--gap-sm)", paddingTop: "var(--pad-md)" }}>
              <div className="ruled-head"><h2>Named most</h2><span className="kicker">Reports, bought and sold</span></div>
              <div className="row wrap" style={{ gap: 6 }}>
                {most.map(([symbol, n]) => (
                  <Link key={symbol} href={`/stocks/${symbol}#ownership`} className="badge">
                    <span className="mono" style={{ fontWeight: 700 }}>{symbol}</span>
                    {n.buys > 0 && <span className="gain">▲ {n.buys}</span>}
                    {n.sells > 0 && <span className="loss">▼ {n.sells}</span>}
                  </Link>
                ))}
              </div>
            </section>
          )}
          <CongressRecent file={file} />
        </>
      )}
    </div>
  );
}
