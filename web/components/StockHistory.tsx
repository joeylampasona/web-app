import { Locked } from "@/components/Locked";
import { longDate } from "@/lib/format";
import type { StockHistoryBlock } from "@/lib/types";

/**
 * A stock's own calendar: what each month has done for every year on file,
 * and how it has run into its past reports.
 *
 * The bars go back a little over three years, which is three Decembers. That
 * is not enough to average and call a pattern, so the months are a grid of
 * what happened, one cell a month, and the reader can see for themselves
 * whether the three agree. The run into earnings has a dozen reports behind
 * it and gets a count and a median, and no more than that.
 */
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

function signed(pct: number): string {
  return `${pct > 0 ? "+" : pct < 0 ? "−" : ""}${Math.abs(pct).toFixed(1)}%`;
}

/** How strongly a cell is tinted: a 2% month and a 20% month should not look alike. */
function tint(pct: number): string {
  const weight = Math.min(Math.abs(pct) / 15, 1) * 0.5 + 0.08;
  return `color-mix(in srgb, var(${pct >= 0 ? "--gain" : "--loss"}) ${Math.round(weight * 100)}%, transparent)`;
}

export function MonthGrid({ history, symbol }: { history: StockHistoryBlock; symbol: string }) {
  const years = [...new Set(history.months.map((m) => m.year))].sort();
  const cell = new Map(history.months.map((m) => [`${m.year}-${m.month}`, m]));
  // How many of the years each month was up, for the line under the grid.
  const tally = MONTHS.map((_, i) => {
    const rows = history.months.filter((m) => m.month === i + 1 && !m.partial);
    return { up: rows.filter((m) => m.pct > 0).length, of: rows.length };
  });
  return (
    <div className="stack" style={{ gap: "var(--gap-sm)" }}>
      <div className="scroll-x">
        <table className="data month-grid" aria-label={`${symbol}, each month's change by year`}>
          <thead>
            <tr><th className="text">Year</th>{MONTHS.map((m) => <th key={m}>{m}</th>)}</tr>
          </thead>
          <tbody>
            {years.map((year) => (
              <tr key={year}>
                <td className="text num">{year}</td>
                {MONTHS.map((_, i) => {
                  const m = cell.get(`${year}-${i + 1}`);
                  return m ? (
                    <td key={i} style={{ background: tint(m.pct) }}
                        title={m.partial ? "This month so far" : undefined}>
                      {signed(m.pct)}{m.partial ? "*" : ""}
                    </td>
                  ) : <td key={i} className="dim">·</td>;
                })}
              </tr>
            ))}
            <tr className="month-grid-tally">
              <td className="text caption muted">Up</td>
              {tally.map((t, i) => (
                <td key={i} className="caption muted">{t.of ? `${t.up} of ${t.of}` : "·"}</td>
              ))}
            </tr>
          </tbody>
        </table>
      </div>
      <p className="caption dim" style={{ margin: 0, maxWidth: "84ch" }}>
        Each month&rsquo;s change, close to close, since {longDate(history.from)}.
        {history.months.some((m) => m.partial) ? " * is this month so far." : ""} A few years is a few
        of each month: enough to see what {symbol} did, not enough to call a season.
      </p>
    </div>
  );
}

export function EarningsRuns({ history, symbol }: { history: StockHistoryBlock; symbol: string }) {
  const runs = history.runs;
  if (!runs?.rows.length) return null;
  const peak = Math.max(...runs.rows.map((r) => Math.abs(r.pct)), 1);
  return (
    <div className="stack" style={{ gap: "var(--gap-sm)" }}>
      <p className="footnote" style={{ margin: 0 }}>
        Up into <b>{runs.up} of its last {runs.of}</b> reports
        {runs.median != null ? <>, a median of <b className={runs.median >= 0 ? "gain" : "loss"}>{signed(runs.median)}</b></> : null}{" "}
        over the {runs.sessions} sessions before.
      </p>
      <div className="run-bars" role="img"
           aria-label={`${symbol}'s change in the ${runs.sessions} sessions before each report`}>
        {runs.rows.map((r) => (
          <div key={r.date} className="run-bar" title={`Before the report of ${longDate(r.date)}: ${signed(r.pct)}`}>
            <span className="caption num">{signed(r.pct)}</span>
            <span className="run-bar-track">
              <span className={r.pct >= 0 ? "run-bar-fill run-bar-fill--up" : "run-bar-fill run-bar-fill--down"}
                    style={{ height: `${Math.max((Math.abs(r.pct) / peak) * 100, 4)}%` }} />
            </span>
            <span className="caption dim">{MONTHS[Number(r.date.slice(5, 7)) - 1]} ’{r.date.slice(2, 4)}</span>
          </div>
        ))}
      </div>
      <p className="caption dim" style={{ margin: 0, maxWidth: "84ch" }}>
        From the close {runs.sessions + 1} sessions before each report to the close the session before
        it, so the report itself is not in it. What it did going in, not what it will do.
      </p>
    </div>
  );
}

/** A section of the stock page: the grid or the runs, or the offer when the
 *  block is behind the paywall, or nothing when there is nothing to show. */
export function HistorySection({ title, history, locked, checking, what, children }: {
  title: string; history: StockHistoryBlock | null | undefined; locked: boolean; checking: boolean;
  what: string; children: (history: StockHistoryBlock) => React.ReactNode;
}) {
  if (!history && !locked) return null;
  const body = history ? children(history) : null;
  if (history && !body) return null;
  return (
    <section>
      <div className="eyebrow">{title}</div>
      {history ? <div className="card">{body}</div>
        : checking ? <p className="caption dim" style={{ margin: 0 }}>Checking your subscription…</p>
        : <Locked what={what} />}
    </section>
  );
}
