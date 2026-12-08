import Link from "next/link";
import { DataBanner, NoData } from "@/components/DataBanner";
import { getEarlyLeaders, getMeta, hasData } from "@/lib/data";
import { SITE_NAME } from "@/lib/copy";
import { EarlyLists } from "@/components/EarlyLists";
import type { EarlySign } from "@/lib/types";

// Kept here as well as in EarlyLists: a constant exported from a client
// component reaches a server page as a reference, not as the array.
const ORDER: EarlySign[] = ["rs_waking", "new_uptrend", "sales_accelerating", "group_turning", "funds_buying"];

export const metadata = {
  title: `Early leaders · ${SITE_NAME}`,
  description: "Stocks and themes showing the signs that came before the big runs: RS waking up, a new uptrend, sales speeding up, the group turning, funds buying.",
};

export default function EarlyLeadersPage() {
  if (!hasData()) return <NoData />;
  const file = getEarlyLeaders();
  const asOf = getMeta()?.as_of;
  return (
    <div className="page stack sector-page" style={{ gap: "var(--pad-xl)" }}>
      <DataBanner meta={getMeta()} />
      <header className="sx-hero">
        <h1 className="sx-title">Early leaders</h1>
        <p className="sx-dek">
          The stocks that went on to run for years mostly showed the same few signs first. These are the
          names showing them tonight, and the themes whose members are turning together.
        </p>
      </header>

      {!file ? (
        <p className="muted">Early leaders arrive with the next nightly run.</p>
      ) : (
        <>
          <section className="el-signs">
            {ORDER.map((k, i) => (
              <div key={k} className={`el-sign${i < 2 ? " el-sign--core" : ""}`}>
                <div className="el-sign-name">{file.labels[k]}</div>
                <div className="caption muted">
                  {k === "rs_waking" && `RS ${file.rules.rs_now}+ tonight, from ${file.rules.rs_before} or below three months ago.`}
                  {k === "new_uptrend" && "Above a 200-day line that is rising again, after months mostly under a flat or falling one."}
                  {k === "sales_accelerating" && "Year-on-year sales growth higher in each of the last three filed quarters."}
                  {k === "group_turning" && "Its industry's RS up over both the last month and the last three."}
                  {k === "funds_buying" && "More tracked funds opened or added than trimmed or sold last quarter."}
                </div>
              </div>
            ))}
          </section>
          <p className="caption muted" style={{ margin: 0 }}>
            An early leader has both of the first two, the price signs. The other three are evidence beside them;
            a dash means the sign could not be measured for that stock (no filed quarters, no fund data), not that it failed.
          </p>

          <EarlyLists file={file} asOf={asOf} />

          <section className="el-test">
            <div className="label-caps caption">Tested, not proven</div>
            <p style={{ margin: 0 }}>
              We asked the two price signs at six past dates in 2026 and followed each flagged stock for
              three months. <b>14.9%</b> finished in the top tenth of the market, where picking at random
              gets 10%, and <b>53.9%</b> beat the typical stock, where a coin flip gets 50%. The flagged
              stocks held up better when the market fell and lagged when it rallied hard.
            </p>
            <p className="caption" style={{ margin: 0 }}>
              That is a small lean on six dates in one year, not a finding, and most stocks showing these
              signs will not become the next big winner. The full result, with its limits, is entry R18 in{" "}
              <Link href="/research/record/tested" style={{ textDecoration: "underline" }}>what we tested</Link>.
              Not investment advice.
            </p>
          </section>
        </>
      )}
    </div>
  );
}
