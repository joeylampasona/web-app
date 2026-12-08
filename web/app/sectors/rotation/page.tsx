import Link from "next/link";
import { DataBanner, NoData } from "@/components/DataBanner";
import { SectorsNav } from "@/components/SectorsNav";
import { getMeta, hasData } from "@/lib/data";
import { shortDate } from "@/lib/format";
import { SITE_NAME } from "@/lib/copy";
import { heat, pct, rotationBoard } from "@/lib/sectors";

export const metadata = {
  title: `Sector rotation · ${SITE_NAME}`,
  description: "Every sector series ranked by its one-month move, with where it ranked a week ago and how many of its names hold the 50-day.",
};

export default function RotationPage() {
  if (!hasData()) return <NoData />;
  const rows = rotationBoard();
  const asOf = getMeta()?.as_of;
  const risers = rows.filter((r) => r.rankWeekAgo != null && r.rankWeekAgo - r.rank >= 5);
  const fallers = rows.filter((r) => r.rankWeekAgo != null && r.rank - r.rankWeekAgo >= 5);
  return (
    <div className="page stack sector-page" style={{ gap: "var(--pad-xl)" }}>
      <DataBanner meta={getMeta()} />
      <header className="sx-hero">
        <h1 className="sx-title">Sector rotation</h1>
        <p className="sx-dek">
          Every series ranked by how its equal-weight basket did over the past month, next to where it ranked a week ago.
          Money moving between themes shows up here first.
        </p>
      </header>
      <SectorsNav active="/sectors/rotation" />

      {(risers.length > 0 || fallers.length > 0) && (
        <section className="grid-2" style={{ gap: "var(--gap-md)" }}>
          <div className="card stack" style={{ gap: "var(--gap-sm)" }}>
            <span className="kicker">Moving up this week</span>
            {risers.length ? risers.map((r) => (
              <div key={r.slug}><Link href={`/sectors/${r.slug}`} style={{ textDecoration: "underline" }}>{r.title}</Link>
                <span className="muted"> · #{r.rankWeekAgo} → #{r.rank}</span></div>
            )) : <span className="muted">No series climbed five or more places.</span>}
          </div>
          <div className="card stack" style={{ gap: "var(--gap-sm)" }}>
            <span className="kicker">Moving down this week</span>
            {fallers.length ? fallers.map((r) => (
              <div key={r.slug}><Link href={`/sectors/${r.slug}`} style={{ textDecoration: "underline" }}>{r.title}</Link>
                <span className="muted"> · #{r.rankWeekAgo} → #{r.rank}</span></div>
            )) : <span className="muted">No series fell five or more places.</span>}
          </div>
        </section>
      )}

      <section className="stack" style={{ gap: "var(--gap-md)" }}>
        <div className="ruled-head"><h2>The board</h2><span className="kicker">Ranked by one month · {shortDate(asOf)} close</span></div>
        <div className="sx-table-wrap">
          <table className="data sx-table">
            <thead>
              <tr>
                <th>#</th><th className="text">Series</th><th className="sx-hide-sm">Week ago</th>
                <th>Day</th><th>Week</th><th>Month</th><th className="sx-hide-sm">3 months</th><th>Over 50-day</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => {
                const move = r.rankWeekAgo == null ? null : r.rankWeekAgo - r.rank;
                return (
                  <tr key={r.slug}>
                    <td className="mono">{r.rank}</td>
                    <td className="text">
                      <Link href={`/sectors/${r.slug}`} className="sx-sym" style={{ textDecoration: "underline" }}>{r.title}</Link>
                      <div className="caption muted">{r.names} names</div>
                    </td>
                    <td className="mono sx-hide-sm">
                      {r.rankWeekAgo ?? "—"}
                      {move ? <span className={move > 0 ? "gain" : "loss"}> {move > 0 ? "▲" : "▼"}{Math.abs(move)}</span> : null}
                    </td>
                    {(["d1", "w1", "m1"] as const).map((k) => (
                      <td key={k}><span className="sx-ret mono" style={{ background: heat(r.ret[k], k) }}>{pct(r.ret[k])}</span></td>
                    ))}
                    <td className="sx-hide-sm"><span className="sx-ret mono" style={{ background: heat(r.ret.m3, "m3") }}>{pct(r.ret.m3)}</span></td>
                    <td className="mono">{r.above == null ? "—" : `${r.above}%`}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>
      <p className="footnote muted" style={{ margin: 0 }}>
        Each basket weights every tracked name equally. A name in two series counts in both. Research, not advice.
      </p>
    </div>
  );
}
