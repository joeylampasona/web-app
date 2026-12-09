import { price, shortDate } from "@/lib/format";
import type { EarningsGap, LevelsSummary, RatingChange, RsLineRead } from "@/lib/types";
import type { ChartProfile, ChartZone } from "./SetupChart";

/**
 * What the Levels tab says beside its three-touch levels: the level tonight's
 * session came to, the gaps the price has not been back to, where the volume
 * changed hands by price, and what the relative strength line is doing.
 *
 * All of it is read off daily bars by the nightly (patterns/gaps.py,
 * shelves.py, rsline.py). Where the price is against prices that mattered.
 * Not a forecast, an entry or a stop.
 */

/** The open gaps as the chart shades them. */
export function gapZones(summary: LevelsSummary | null | undefined): ChartZone[] {
  return (summary?.gaps ?? []).map((gap) => ({
    from: gap.date, top: gap.top, bottom: gap.bottom, direction: gap.direction,
  }));
}

/** Volume by price as the chart draws it. */
export function chartProfile(summary: LevelsSummary | null | undefined): ChartProfile | null {
  const profile = summary?.volume_profile;
  if (!profile) return null;
  return { low: profile.low, step: profile.step, shares: profile.shares, shelves: profile.shelves };
}

function ago(n: number): string {
  if (n === 0) return "today";
  if (n === 1) return "yesterday";
  return `${n} sessions ago`;
}

export function TonightLine({ summary, noun = "stock" }: {
  summary: LevelsSummary | null | undefined; noun?: string;
}) {
  const touch = summary?.tonight?.[0];
  const entered = summary?.gaps_entered ?? [];
  if (!touch && entered.length === 0) return null;
  return (
    <div className="stack" style={{ gap: 4 }}>
      {touch && (
        <p className="footnote" style={{ margin: 0, fontWeight: 600 }}>
          {touch.kind === "support"
            ? `Tonight: the low came to ${price(touch.price)}, tested ${touch.touches} times, and the close held above it.`
            : `Tonight: the high came to ${price(touch.price)}, tested ${touch.touches} times, and the close stayed under it.`}
        </p>
      )}
      {entered.map((gap) => (
        <p key={gap.date} className="footnote" style={{ margin: 0, fontWeight: 600 }}>
          Tonight: the {noun} traded {gap.closed ? "through" : "into"} the gap {gap.direction} of{" "}
          {shortDate(gap.date)} ({price(gap.bottom)} to {price(gap.top)})
          {gap.closed ? ", which is now filled." : "."}
        </p>
      ))}
    </div>
  );
}

export function GapsPanel({ summary, onShow }: {
  summary: LevelsSummary | null | undefined;
  onShow?: () => void;
}) {
  if (!summary || summary.gaps === undefined) return null;
  const gaps = summary.gaps;
  if (gaps.length === 0) {
    return (
      <p className="muted footnote" style={{ margin: 0 }}>
        No open gaps: every jump of the last year or so has been traded back through.
      </p>
    );
  }
  return (
    <div className="stack" style={{ gap: "var(--gap-sm)" }}>
      <div>
        {gaps.map((gap) => (
          <div key={`${gap.date}-${gap.direction}`} className="metric-row">
            <span className="label">
              <span style={{ color: gap.direction === "up" ? "var(--gain)" : "var(--loss)" }}>
                Gap {gap.direction}
              </span>
              <span className="dim">
                {" "}· {shortDate(gap.date)}, {ago(gap.sessions_ago)}
                {gap.earnings ? " · on earnings" : ""}
                {gap.filled_pct > 0 ? ` · ${gap.filled_pct}% filled` : ""}
              </span>
            </span>
            <span className="value">
              {price(gap.bottom)} to {price(gap.top)}{" "}
              <span className="dim" style={{ fontWeight: 400 }}>
                {gap.away_pct > 0 ? "+" : ""}{gap.away_pct.toFixed(1)}%
              </span>
            </span>
          </div>
        ))}
      </div>
      <p className="caption dim" style={{ margin: 0 }}>
        Ranges the price jumped over and has not traded back through, with
        what is left of each and how far its nearer edge is from the close.
        An open gap up sits under the price, an open gap down over it.
        Jumps under 1% or half an ordinary day&rsquo;s range are left out.
        {onShow && (
          <>
            {" "}
            <button type="button" onClick={onShow}
                    style={{ background: "none", border: 0, padding: 0, cursor: "pointer",
                             color: "inherit", font: "inherit", textDecoration: "underline" }}>
              Shade them on the chart
            </button>
          </>
        )}
      </p>
    </div>
  );
}

export function ShelvesPanel({ summary, onShow }: {
  summary: LevelsSummary | null | undefined;
  onShow?: () => void;
}) {
  const profile = summary?.volume_profile;
  if (!summary || !profile) return null;
  const close = summary.close;
  const where = close > profile.value_area[1] ? "above" : close < profile.value_area[0] ? "below" : "inside";
  return (
    <div className="stack" style={{ gap: "var(--gap-sm)" }}>
      <div>
        <div className="metric-row">
          <span className="label">Busiest price<span className="dim"> · where the most changed hands</span></span>
          <span className="value">
            {price(profile.poc)}{" "}
            <span className="dim" style={{ fontWeight: 400 }}>
              {((profile.poc / close - 1) * 100 > 0 ? "+" : "")}{((profile.poc / close - 1) * 100).toFixed(1)}%
            </span>
          </span>
        </div>
        <div className="metric-row">
          <span className="label">Where 70% of the volume was<span className="dim"> · the close is {where} it</span></span>
          <span className="value">{price(profile.value_area[0])} to {price(profile.value_area[1])}</span>
        </div>
        {profile.shelves.map((shelf) => (
          <div key={shelf.low} className="metric-row">
            <span className="label">
              Shelf {shelf.side === "at" ? "at the price" : `${shelf.side} the price`}
              <span className="dim"> · {shelf.share_pct.toFixed(0)}% of the volume</span>
            </span>
            <span className="value">{price(shelf.low)} to {price(shelf.high)}</span>
          </div>
        ))}
      </div>
      <p className="caption dim" style={{ margin: 0 }}>
        An approximation. The last {profile.sessions} sessions, each
        day&rsquo;s volume spread evenly across that day&rsquo;s range,
        because this site holds one bar a session and not every trade. The
        bands where the stock traded heavily for weeks stand out either way;
        the fine detail of a true volume profile does not.
        {onShow && (
          <>
            {" "}
            <button type="button" onClick={onShow}
                    style={{ background: "none", border: 0, padding: 0, cursor: "pointer",
                             color: "inherit", font: "inherit", textDecoration: "underline" }}>
              Draw it on the chart
            </button>
          </>
        )}
      </p>
    </div>
  );
}

export function RsLineNote({ read }: { read: RsLineRead | null | undefined }) {
  if (!read) return null;
  const line = read.new_high
    ? read.before_price
      ? `The relative strength line is at its highest in a year while the price is ${Math.abs(read.price_off_high_pct).toFixed(1)}% under its own high: the stock has been stronger than the S&P 500 on the way.`
      : "The relative strength line is at its highest in a year, with the price at or near its own high."
    : `The relative strength line is ${Math.abs(read.off_high_pct).toFixed(1)}% under its high of ${read.high_sessions_ago} sessions ago.`;
  return (
    <p className="footnote" style={{ margin: 0 }}>
      {line}
      {read.change_3m_pct !== null && (
        <span className="dim">
          {" "}Over three months the line is {read.change_3m_pct > 0 ? "up" : "down"}{" "}
          {Math.abs(read.change_3m_pct).toFixed(1)}%: the stock against the index, not the stock.
        </span>
      )}
    </p>
  );
}

export function RsLineKey({ read }: { read: RsLineRead | null | undefined }) {
  return (
    <div className="row caption" style={{ gap: 6, color: "var(--text-secondary)",
                                         alignItems: "baseline", flexWrap: "wrap" }}>
      <span aria-hidden style={{ width: 16, height: 0, flexShrink: 0, alignSelf: "center",
                                 borderTop: "2px solid var(--chart-rs, var(--brand))" }} />
      <span>
        <span style={{ color: "var(--text-primary)" }}>RS line</span>
        <span className="dim">
          {" "}· the price divided by the S&amp;P 500&rsquo;s, under the candles: rising when
          the stock is beating the index.
          {read?.new_high ? " The dot marks a year's high for the line" : ""}
          {read?.new_high ? (read.before_price ? ", made ahead of the price." : ".") : ""}
        </span>
      </span>
    </div>
  );
}

export function EarningsGapNote({ gap }: { gap: EarningsGap | null | undefined }) {
  if (!gap) return null;
  return (
    <div className="card stack" style={{ gap: 4, padding: "var(--pad-sm) var(--pad-md)" }}>
      <div className="caption muted">The gap on its last report</div>
      <p className="footnote" style={{ margin: 0 }}>
        Opened <span className="num">{gap.gap_pct.toFixed(1)}%</span> higher on{" "}
        {shortDate(gap.date)}, on <span className="num">{gap.volume_x.toFixed(1)}×</span> its usual
        volume. The low of that day was <span className="num">{price(gap.day_low)}</span>.{" "}
        <strong>
          {gap.held
            ? `It has not closed under it in the ${gap.sessions_since} sessions since.`
            : "It has since closed under it."}
        </strong>
        <span className="dim">
          {" "}The close is {gap.close_vs_low_pct > 0 ? "+" : ""}{gap.close_vs_low_pct.toFixed(1)}% from that low
          {gap.gap_filled ? ", and the gap itself has been filled." : ", and the gap is still open."}
        </span>
      </p>
    </div>
  );
}

const ACTION: Record<RatingChange["action"], string> = {
  up: "Upgrade", down: "Downgrade", init: "New coverage", main: "Maintained", reit: "Reiterated",
};
const ACTION_TONE: Record<RatingChange["action"], string> = {
  up: "var(--gain)", down: "var(--loss)", init: "var(--text-primary)",
  main: "var(--text-secondary)", reit: "var(--text-secondary)",
};

export function RatingChangesPanel({ rows }: { rows: RatingChange[] | null | undefined }) {
  if (!rows || rows.length === 0) return null;
  return (
    <div className="stack" style={{ gap: "var(--gap-sm)" }}>
      <div>
        {rows.map((row) => (
          <div key={`${row.day}-${row.firm}`} className="metric-row">
            <span className="label">
              <span style={{ color: ACTION_TONE[row.action] }}>{ACTION[row.action]}</span>
              <span className="dim"> · {row.firm}, {shortDate(row.day)}</span>
            </span>
            <span className="value" style={{ fontWeight: 400 }}>
              {row.from_grade && row.to_grade && row.from_grade !== row.to_grade
                ? `${row.from_grade} to ${row.to_grade}` : row.to_grade ?? row.from_grade ?? ""}
              {row.target !== null && (
                <span className="num dim">
                  {" "}· {price(row.target, 0)}
                  {row.prior_target !== null && row.prior_target !== row.target
                    ? ` from ${price(row.prior_target, 0)}` : ""}
                </span>
              )}
            </span>
          </div>
        ))}
      </div>
      <p className="caption dim" style={{ margin: 0 }}>
        Each firm&rsquo;s own words for its grades, and its own price target.
        Their opinion on that day, from Yahoo&rsquo;s record. Not this
        site&rsquo;s, and not a forecast it stands behind.
      </p>
    </div>
  );
}
