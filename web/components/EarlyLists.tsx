"use client";

import Link from "next/link";
import { Locked } from "@/components/Locked";
import { useGated } from "@/lib/useGated";
import { shortDate } from "@/lib/format";
import { pct } from "@/lib/sectorShared";
import type { EarlyLeadersFile, EarlyRow, EarlySign } from "@/lib/types";

/**
 * The lists on the Early leaders page: the leaders, the names close behind,
 * and the themes turning together.
 *
 * The published file carries the first few leaders and themes and a count of
 * the rest; the lists are the subscriber's (publish/gated.py, 2026-12).
 * Knowing early is the same proposition as the Forming stage of the screens,
 * and it is sold the same way. The signs themselves, and what the test of
 * them found, stay on the page for everyone.
 */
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

export function EarlyLists({ file: published, asOf }: { file: EarlyLeadersFile; asOf: string | null | undefined }) {
  const full = useGated<EarlyLeadersFile>(published.gated ? "market/early-leaders.json" : null);
  const file = full.state === "ready" && full.data ? full.data : published;
  const locked = Boolean(published.gated) && full.state !== "ready";
  const counts = published.counts;
  return (
    <>
          <section className="stack" style={{ gap: "var(--gap-md)" }}>
            <div className="ruled-head">
              <h2>Early leaders</h2>
              <span className="kicker">{(counts?.leaders ?? file.leaders.length)} stocks · {shortDate(asOf)} close</span>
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

          <p className="footnote" style={{ margin: 0 }}>
            The themes these names belong to are ranked on their own page:{" "}
            <Link href="/research/themes" className="more-link">Emerging themes →</Link>
          </p>

      {locked && (full.state === "loading" ? (
        <p className="caption dim" style={{ margin: 0 }}>Checking your subscription…</p>
      ) : (
        <Locked what="Every early leader, the names close behind them and every emerging theme"
                shown={published.leaders.length} total={counts?.leaders}>
          {counts && (
            <p className="caption dim" style={{ margin: 0 }}>
              Tonight: {counts.leaders} early leaders, {counts.watch} close behind, {counts.themes} themes ranked.
            </p>
          )}
        </Locked>
      ))}
    </>
  );
}

/**
 * The themes turning together, on Research › Emerging themes. The same
 * published file and the same gate as the lists above: the first few themes
 * are free, the ranking is the subscriber's.
 */
export function EmergingThemes({ file: published }: { file: EarlyLeadersFile }) {
  const full = useGated<EarlyLeadersFile>(published.gated ? "market/early-leaders.json" : null);
  const file = full.state === "ready" && full.data ? full.data : published;
  const locked = Boolean(published.gated) && full.state !== "ready";
  const total = published.counts?.themes;
  return (
    <>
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
                  {file.themes.slice(0, 40).map((t) => (
                    <tr key={t.slug}>
                      <td className="text">
                        <Link href={`/themes/${t.slug}`} style={{ fontWeight: 600 }}>{t.name}</Link>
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


      {locked && (full.state === "loading" ? (
        <p className="caption dim" style={{ margin: 0 }}>Checking your subscription…</p>
      ) : (
        <Locked what="Every theme, ranked by how far it has turned" shown={published.themes.length} total={total} />
      ))}
    </>
  );
}
