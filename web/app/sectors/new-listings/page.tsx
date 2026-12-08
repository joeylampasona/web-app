import { DataBanner, NoData } from "@/components/DataBanner";
import { SectorsNav } from "@/components/SectorsNav";
import { FiftyMeter } from "@/components/SectorBoard";
import { TickerLink } from "@/components/StockDrawer";
import { getMeta, hasData } from "@/lib/data";
import { shortDate } from "@/lib/format";
import { SITE_NAME } from "@/lib/copy";
import { pct, newListings } from "@/lib/sectors";

export const metadata = {
  title: `New listings · ${SITE_NAME}`,
  description: "Stocks that started trading in the last nine months: IPOs, spin-offs and new tickers, with their move since day one and the usual lockup date.",
};

export default function NewListingsPage() {
  if (!hasData()) return <NoData />;
  const rows = newListings();
  const lockups = rows.filter((r) => r.lockupDays != null && r.lockupDays <= 45).sort((a, b) => (a.lockupDays ?? 0) - (b.lockupDays ?? 0));
  return (
    <div className="page stack sector-page" style={{ gap: "var(--pad-xl)" }}>
      <DataBanner meta={getMeta()} />
      <header className="sx-hero">
        <h1 className="sx-title">New listings</h1>
        <p className="sx-dek">
          Stocks that started trading inside the window the site keeps, about nine months: IPOs, spin-offs and a few new tickers.
          Young stocks have no overhead from old holders, which is why their first bases are worth watching.
        </p>
      </header>
      <SectorsNav active="/sectors/new-listings" />

      {lockups.length > 0 && (
        <section className="stack" style={{ gap: "var(--gap-md)" }}>
          <div className="ruled-head"><h2>Reaching 180 days</h2><span className="kicker">Where IPO lockups usually end · next 45 days</span></div>
          <p className="caption muted" style={{ margin: 0 }}>For an IPO, insiders can usually start to cash out after 180 days. Names the exchange shows as listed earlier (moved or renamed) are left out; a spin-off can still appear and has no lockup.</p>
          <div className="sx-table-wrap">
            <table className="data sx-table">
              <thead><tr><th className="text">Name</th><th className="text">First day</th><th className="text">Day 180</th><th>Since day one</th></tr></thead>
              <tbody>
                {lockups.map((r) => (
                  <tr key={r.symbol}>
                    <td className="text"><TickerLink symbol={r.symbol} className="mono sx-sym">{r.symbol}</TickerLink><div className="caption muted sx-role">{r.name}</div></td>
                    <td className="text mono">{shortDate(r.first)}</td>
                    <td className="text mono">{shortDate(r.lockup)} <span className="caption muted">· {r.lockupDays}d</span></td>
                    <td className={`mono ${r.sinceFirst >= 0 ? "gain" : "loss"}`}>{pct(r.sinceFirst)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      <section className="stack" style={{ gap: "var(--gap-md)" }}>
        <div className="ruled-head"><h2>All new listings</h2><span className="kicker">{rows.length} names · newest first · {shortDate(getMeta()?.as_of)} close</span></div>
        <div className="sx-table-wrap">
          <table className="data sx-table">
            <thead>
              <tr>
                <th className="text">Name</th><th className="text">First day</th><th className="text sx-hide-sm">Kind</th><th className="sx-hide-sm">Sessions</th>
                <th>Since day one</th><th className="sx-hide-sm">From high</th><th className="text">vs 50-day</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.symbol}>
                  <td className="text"><TickerLink symbol={r.symbol} className="mono sx-sym">{r.symbol}</TickerLink><div className="caption muted sx-role">{r.name}</div></td>
                  <td className="text mono">{shortDate(r.first)}</td>
                  <td className="text caption sx-hide-sm">
                    {r.kind === "listed" ? "New listing" : r.kind === "moved"
                      ? <span title={`Listed ${r.listDate}; traded before under another ticker or venue`}>Moved or renamed</span>
                      : <span className="muted">Not checked yet</span>}
                  </td>
                  <td className="mono sx-hide-sm">{r.sessions}</td>
                  <td className={`mono ${r.sinceFirst >= 0 ? "gain" : "loss"}`}>{pct(r.sinceFirst)}</td>
                  <td className="mono sx-hide-sm">{pct(r.fromHigh)}</td>
                  <td className="text">{r.vs50 == null ? <span className="caption dim">under 50 sessions</span> : <FiftyMeter v={r.vs50} />}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      <p className="footnote muted" style={{ margin: 0 }}>
        A stock whose first session falls after the rest of the universe&apos;s is listed here. The exchange&apos;s listing date, checked
        nightly, separates new listings from stocks that moved or changed ticker; a spin-off still looks like a new listing. Lockup dates are the common 180 days after the first session and apply to
        IPOs only; check the prospectus for the real date. Research, not advice.
      </p>
    </div>
  );
}
