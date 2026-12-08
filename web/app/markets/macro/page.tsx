import Link from "next/link";
import { DataBanner, NoData } from "@/components/DataBanner";
import { ViewSwitch } from "@/components/ViewSwitch";
import { CurveChart, SpreadHistory } from "@/components/YieldCurve";
import { SITE_NAME } from "@/lib/copy";
import { getMarketContext, getMeta, getRates, getReleases, hasData } from "@/lib/data";
import { longDate, shortDate } from "@/lib/format";

export const metadata = {
  title: `Macro · ${SITE_NAME}`,
  description: "Treasury yields and the curve, the VIX against its three-month version, the put/call ratios and the scheduled releases ahead.",
};

/**
 * Macro: what the whole tape reacts to, on one page.
 *
 * Rates first, because the other three react to them: the Treasury curve
 * tonight against a month ago, and the 2-year and 10-year over a year. Then
 * how nervous the market is (the VIX against its three-month version), how it
 * is positioned for a fall (put/call), and what is scheduled. Futures
 * positioning and seasonals are views of this page, since both are slower
 * readings of the same thing.
 *
 * Nothing here is a forecast. Each block prints a number, its date and where
 * it came from.
 */
function bp(v: number | null | undefined): string {
  if (v == null) return "—";
  return `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v)} bp`;
}
function bpTone(v: number | null | undefined): string {
  // A yield rising is not good or bad on its face, so it is not green or red.
  return v == null || v === 0 ? "muted" : "";
}

export default function MacroPage() {
  if (!hasData()) return <NoData />;
  const rates = getRates();
  const context = getMarketContext();
  const releases = getReleases();
  const vol = context?.volatility ?? null;
  const pc = context?.put_call ?? null;
  const two = rates?.curve?.find((c) => c.tenor === "2 Yr");
  const ten = rates?.curve?.find((c) => c.tenor === "10 Yr");
  const gap = rates?.spreads?.["2s10s"];
  const upcoming = (releases?.releases ?? []).filter((r) => r.notable).slice(0, 8);

  return (
    <div className="page stack" style={{ gap: "var(--pad-xl)" }}>
      <DataBanner meta={getMeta()} />
      <div>
        <ViewSwitch set="macro" />
        <div className="eyebrow">Markets · macro</div>
        <h1>Macro</h1>
        <p className="muted" style={{ margin: 0, maxWidth: "64ch" }}>
          What the whole tape reacts to: rates, how nervous the market is, how it is hedged, and what is
          on the calendar. Numbers with their dates, not a forecast.
        </p>
      </div>

      <section className="ruled stack" style={{ gap: "var(--gap-lg)", paddingTop: "var(--pad-md)" }}>
        <div className="ruled-head">
          <h2>Rates and the yield curve</h2>
          <span className="kicker">
            {rates?.available ? `Treasury par yields · ${shortDate(rates.as_of)}` : "Treasury par yields"}
          </span>
        </div>
        {!rates ? (
          <p className="muted footnote" style={{ margin: 0 }}>Treasury yields arrive with the next nightly run.</p>
        ) : !rates.available ? (
          <p className="muted footnote" style={{ margin: 0 }}>
            No curve tonight: {rates.why ?? "the Treasury's file could not be read"}. The page shows none rather
            than an older one under tonight&apos;s date.
          </p>
        ) : (
          <>
            {rates.stale && (
              <p className="caption" style={{ margin: 0, color: "var(--warn)" }}>
                The Treasury&apos;s latest curve is for {longDate(rates.as_of)}, a session behind the rest of this page.
              </p>
            )}
            <div className="macro-stats">
              <div><b>{two ? `${two.yield.toFixed(2)}%` : "—"}</b><span>2-year<br /><i className={bpTone(two?.m1)}>{bp(two?.m1)} on the month</i></span></div>
              <div><b>{ten ? `${ten.yield.toFixed(2)}%` : "—"}</b><span>10-year<br /><i className={bpTone(ten?.m1)}>{bp(ten?.m1)} on the month</i></span></div>
              <div>
                <b>{gap?.now != null ? `${gap.now > 0 ? "+" : ""}${Math.round(gap.now * 100)} bp` : "—"}</b>
                <span>10-year minus 2-year<br /><i>{rates.inverted ? "Inverted: short rates above long" : "Upward: long rates above short"}</i></span>
              </div>
              <div>
                <b>{bp(gap?.m3)}</b>
                <span>That gap over three months<br /><i>{gap?.m3 == null ? "" : gap.m3 > 0 ? "Steepening" : gap.m3 < 0 ? "Flattening" : "Unchanged"}</i></span>
              </div>
            </div>
            <div className="macro-charts">
              <figure>
                <CurveChart rates={rates} />
                <figcaption className="caption muted">
                  <span className="rates-key" style={{ background: "var(--series-1)" }} /> Tonight
                  <span className="rates-key rates-key--dash" /> A month ago · percent, by maturity
                </figcaption>
              </figure>
              <figure>
                <SpreadHistory rates={rates} />
                <figcaption className="caption muted">
                  <span className="rates-key" style={{ background: "var(--series-1)" }} /> 10-year
                  <span className="rates-key" style={{ background: "var(--series-2)" }} /> 2-year · the shaded gap is the spread
                </figcaption>
              </figure>
            </div>
            <div className="scroll-x">
              <table className="data">
                <thead>
                  <tr><th className="text">Maturity</th><th>Yield</th><th>Week</th><th>Month</th><th>3 months</th></tr>
                </thead>
                <tbody>
                  {(rates.curve ?? []).map((c) => (
                    <tr key={c.tenor}>
                      <td className="text">{c.tenor.replace(" Mo", "-month").replace(" Yr", "-year")}</td>
                      <td>{c.yield.toFixed(2)}%</td>
                      <td className={bpTone(c.w1)}>{bp(c.w1)}</td>
                      <td className={bpTone(c.m1)}>{bp(c.m1)}</td>
                      <td className={bpTone(c.m3)}>{bp(c.m3)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="caption muted" style={{ margin: 0 }}>
              {rates.source}. A basis point (bp) is a hundredth of a percentage point. Changes are not coloured:
              a yield rising is not good or bad on its face.
            </p>
          </>
        )}
      </section>

      <div className="today-two">
        <section className="ruled stack" style={{ gap: "var(--gap-md)", paddingTop: "var(--pad-md)" }}>
          <div className="ruled-head">
            <h2>Volatility</h2>
            <span className="kicker">{vol ? shortDate(vol.as_of) : "Not read tonight"}</span>
          </div>
          {vol ? (
            <>
              <div className="macro-stats">
                <div><b>{vol.vix.toFixed(2)}</b><span>VIX{vol.previous_vix != null ? <><br /><i>was {vol.previous_vix.toFixed(2)}</i></> : null}</span></div>
                <div><b>{vol.vix3m != null ? vol.vix3m.toFixed(2) : "—"}</b><span>VIX, three months out</span></div>
                <div><b>{vol.ratio != null ? vol.ratio.toFixed(2) : "—"}</b><span>Near against far<br /><i>reads as {vol.state}</i></span></div>
              </div>
              <p className="caption muted" style={{ margin: 0 }}>
                A ratio above 1 means the market is paying more for protection now than three months out,
                which is what stress looks like. {vol.source ?? ""}
              </p>
            </>
          ) : <p className="muted footnote" style={{ margin: 0 }}>No recent reading of the VIX on this run.</p>}
        </section>

        <section className="ruled stack" style={{ gap: "var(--gap-md)", paddingTop: "var(--pad-md)" }}>
          <div className="ruled-head">
            <h2>How it is hedged</h2>
            <span className="kicker">{pc ? `Put/call · ${shortDate(pc.as_of)}` : "Put/call"}</span>
          </div>
          {pc ? (
            <>
              <div className="macro-stats">
                <div><b>{pc.total != null ? pc.total.toFixed(2) : "—"}</b><span>All options</span></div>
                <div><b>{pc.equity != null ? pc.equity.toFixed(2) : "—"}</b><span>Stocks only</span></div>
                <div><b>{pc.index != null ? pc.index.toFixed(2) : "—"}</b><span>Indexes only</span></div>
              </div>
              <p className="caption muted" style={{ margin: 0 }}>
                Puts traded for each call. Above 1 on stocks alone is unusual fear; index options run higher
                because funds hedge with them. {pc.source}
                {context?.regime ? ` The Market Desk reads the regime as ${context.regime.label}.` : ""}
              </p>
            </>
          ) : <p className="muted footnote" style={{ margin: 0 }}>No put/call reading on this run.</p>}
        </section>
      </div>

      <section className="ruled stack" style={{ gap: "var(--gap-md)", paddingTop: "var(--pad-md)" }}>
        <div className="ruled-head">
          <h2>On the calendar</h2>
          <Link href="/markets/calendar" className="more-link">Calendar →</Link>
        </div>
        {upcoming.length ? (
          <div className="today-rows">
            {upcoming.map((r, i) => (
              <div key={`${r.date}-${i}`} className="today-row today-row--group">
                <span>{r.name}</span>
                <span className="caption muted">{r.days_until === 0 ? "today" : `in ${r.days_until}d`}</span>
                <span className="mono">{shortDate(r.date)}</span>
              </div>
            ))}
          </div>
        ) : <p className="muted footnote" style={{ margin: 0 }}>No scheduled release in the window.</p>}
      </section>

      <div className="today-two">
        <Link href="/markets/macro/positioning" className="card stack" style={{ gap: 4 }}>
          <span className="kicker">A view of this page</span>
          <h3>Positioning</h3>
          <span className="footnote muted">How hedge funds are positioned in futures, and where stocks are sold short.</span>
        </Link>
        <Link href="/markets/macro/seasonals" className="card stack" style={{ gap: 4 }}>
          <span className="kicker">A view of this page</span>
          <h3>Seasonals</h3>
          <span className="footnote muted">What each month did, year by year.</span>
        </Link>
      </div>
    </div>
  );
}
