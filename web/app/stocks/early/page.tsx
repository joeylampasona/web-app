import Link from "next/link";
import { DataBanner, NoData } from "@/components/DataBanner";
import { getEarlyLeaders, getMeta, hasData } from "@/lib/data";
import { shortDate } from "@/lib/format";
import { SITE_NAME } from "@/lib/copy";
import { pct } from "@/lib/sectorShared";
import type { EarlyRow, EarlySign } from "@/lib/types";

export const metadata = {
  title: `Early leaders · ${SITE_NAME}`,
  description: "Stocks and themes showing the signs that came before the big runs: RS waking up, a new uptrend, sales speeding up, the group turning, funds buying.",
};

const ORDER: EarlySign[] = ["rs_waking", "new_uptrend", "sales_accelerating", "group_turning", "funds_buying"];
const SHORT: Record<EarlySign, string> = {
  rs_waking: "Waking", new_uptrend: "Uptrend", sales_accelerating: "Sales", group_turning: "Group", funds_buying: "Funds",
};

function Mark({ v }: { v: boolean | null }) {
  if (v === null) return <span className="el-mark el-mark--na" title="Could not be measured">–</span>;
  return v ? <span className="el-mark el-mark--yes" title="Yes">✓</span> : <span className="el-mark el-mark--no" title="No">·</span>;
}

function Table({ rows, labels }: { rows: EarlyRow[]; labels: Record<EarlySign, string> }) {
  return (
    <div className="scroll-x">
      <table className="data sx-table">
        <thead>
          <tr>
            <th className="text">Stock</th>
            <th>RS</th>
            <th className="sx-hide-sm">vs 200-day</th>
            <th className="sx-hide-sm">3 months</th>
            {ORDER.map((k) => <th key={k} title={labels[k]}>{SHORT[k]}</th>)}
            <th>Signs</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.symbol}>
              <td className="text">
                <Link href={`/stocks/${r.symbol}`} className="mono sx-sym">{r.symbol}</Link>
                <div className="caption muted sx-role">{r.name}{r.industry ? ` · ${r.industry}` : ""}</div>
              </td>
              <td className="mono">
                <span className="dim">{typeof r.rs_before === "number" ? r.rs_before : "—"} → </span>
                {typeof r.rs === "number" ? r.rs : "—"}
              </td>
              <td className="mono sx-hide-sm">{pct(r.vs200)}</td>
              <td className="mono sx-hide-sm">{pct(r.m3)}</td>
              {ORDER.map((k) => <td key={k} style={{ textAlign: "center" }}><Mark v={r.signs[k]} /></td>)}
              <td className="mono"><b>{r.met}</b><span className="dim">/{r.measured}</span></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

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

          <section className="stack" style={{ gap: "var(--gap-md)" }}>
            <div className="ruled-head">
              <h2>Early leaders</h2>
              <span className="kicker">{file.leaders.length} stocks · {shortDate(asOf)} close</span>
            </div>
            {file.leaders.length
              ? <Table rows={file.leaders} labels={file.labels} />
              : <p className="muted footnote" style={{ margin: 0 }}>No stock shows both price signs tonight.</p>}
          </section>

          {file.watch.length > 0 && (
            <section className="stack" style={{ gap: "var(--gap-md)" }}>
              <div className="ruled-head">
                <h2>Close behind</h2>
                <span className="kicker">Three or more signs, not both price signs</span>
              </div>
              <Table rows={file.watch.slice(0, 40)} labels={file.labels} />
            </section>
          )}

          <section className="stack" style={{ gap: "var(--gap-md)" }}>
            <div className="ruled-head">
              <h2>Emerging themes</h2>
              <span className="kicker">Groups turning together</span>
            </div>
            <div className="scroll-x">
              <table className="data sx-table">
                <thead>
                  <tr>
                    <th className="text">Theme</th>
                    <th>Median RS</th>
                    <th>Above 200-day</th>
                    <th className="text sx-hide-sm">Turning up</th>
                  </tr>
                </thead>
                <tbody>
                  {file.themes.slice(0, 20).map((t) => (
                    <tr key={t.slug}>
                      <td className="text">
                        <span style={{ fontWeight: 600 }}>{t.name}</span>
                        {t.emerging && <span className="scr-flag scr-flag--early" style={{ marginLeft: 6 }}>emerging</span>}
                        <div className="caption muted">{t.members} names</div>
                      </td>
                      <td className="mono">
                        <span className="dim">{t.rs_before} → </span>{t.rs_now}
                        <span className={`caption ${t.rs_rise > 0 ? "gain" : t.rs_rise < 0 ? "loss" : "muted"}`}> {t.rs_rise > 0 ? "+" : ""}{t.rs_rise}</span>
                      </td>
                      <td className="mono"><span className="dim">{t.above_before}% → </span>{t.above_now}%</td>
                      <td className="text sx-hide-sm">
                        <div className="scr-flags">
                          {[...new Set([...t.turning, ...t.waking])].slice(0, 8).map((s) => (
                            <Link key={s} href={`/stocks/${s}`} className="scr-flag mono">{s}</Link>
                          ))}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="caption muted" style={{ margin: 0 }}>
              Emerging: median RS up 10 or more over three months, the share above the 200-day up 20 points
              or more, and at least half of the group above it now. Sorted by the rise in RS.
            </p>
          </section>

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
