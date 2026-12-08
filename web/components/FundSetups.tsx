"use client";

import Link from "next/link";
import { Locked } from "@/components/Locked";
import { useGated } from "@/lib/useGated";
import { pct } from "@/lib/sectorShared";
import type { FundScreenRow } from "@/lib/types";

/**
 * Funds building a setup or just broken out, on the Indexes & ETFs page.
 *
 * The published board carries the first few; the list is the subscriber's
 * (publish/gated.py, 2026-12). `total` is how many there are, so the page
 * says what it is not showing.
 */
export function FundSetups({ rows, gated, total }: {
  rows: FundScreenRow[]; gated: boolean; total: number;
}) {
  const full = useGated<{ screens: FundScreenRow[] }>(gated ? "market/etf-screens.json" : null);
  const shown = full.state === "ready" && full.data?.screens ? full.data.screens : rows;
  if (shown.length === 0) {
    return <p className="muted footnote" style={{ margin: 0 }}>No fund is building a setup or breaking out tonight.</p>;
  }
  return (
    <div className="stack" style={{ gap: "var(--gap-md)" }}>
      <div className="scroll-x">
        <table className="data">
          <thead>
            <tr>
              <th className="text">Fund</th><th className="text">Screen</th><th className="text">Stage</th>
              <th>Pivot</th><th>From pivot</th><th>Checks</th><th>RS</th>
            </tr>
          </thead>
          <tbody>
            {shown.map((r) => (
              <tr key={`${r.symbol}-${r.screen}`}>
                <td className="text">
                  <Link href={`/etfs/${r.symbol}`} className="mono" style={{ fontWeight: 700 }}>{r.symbol}</Link>
                  <div className="caption muted">{r.name}{r.group ? ` · ${r.group}` : ""}</div>
                </td>
                <td className="text">{r.screen_name}</td>
                <td className="text">
                  <span className={`badge ex-stage ex-stage--${r.stage}`}>{r.stage_label}</span>
                </td>
                <td className="mono">{r.pivot.toFixed(2)}</td>
                <td className="mono">{pct(r.now_vs_pivot_pct)}</td>
                <td className="mono">{r.met != null ? `${r.met}/${r.total}` : "—"}</td>
                <td className="mono">{r.rs ?? "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {gated && full.state !== "ready" && total > rows.length && (
        full.state === "loading"
          ? <p className="caption dim" style={{ margin: 0 }}>Checking your subscription…</p>
          : <Locked what="Every fund on a screen tonight" shown={rows.length} total={total} />
      )}
    </div>
  );
}
