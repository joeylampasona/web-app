"use client";

import { useState } from "react";
import type { Bar, Setup } from "@/lib/types";
import { longDate } from "@/lib/format";
import { Locked } from "./Locked";
import { StockCard } from "./StockCard";
import { useGated } from "@/lib/useGated";

export function BreakoutBrowser({
  dates, initialDate, setups, bars, gated = false, count,
}: {
  dates: string[];
  initialDate: string;
  setups: Setup[];
  bars: Record<string, Bar[]>;
  /** The published session is a sample: the strongest few by RS. The whole
   *  session is the subscriber's (publish/gated.py, 2026-12). */
  gated?: boolean;
  /** How many names cleared a pivot on the session, sample or not. */
  count?: number;
}) {
  const [date, setDate] = useState(initialDate);
  const [rows, setRows] = useState(setups);
  const [barsByDate, setBars] = useState(bars);
  const [loading, setLoading] = useState(false);
  const [sample, setSample] = useState({ gated, count: count ?? setups.length });
  // Sessions from before the change were published whole and carry no flag,
  // so only a sampled session asks for the subscriber's copy.
  const whole = useGated<{ setups: Setup[] }>(sample.gated ? `breakouts/${date}.json` : null);
  const locked = sample.gated && whole.state !== "ready";

  const pick = async (next: string) => {
    setDate(next);
    if (next === initialDate) {
      setRows(setups);
      setBars(bars);
      setSample({ gated, count: count ?? setups.length });
      return;
    }
    setLoading(true);
    try {
      const response = await fetch(`/api/breakouts?date=${next}`);
      const payload = await response.json();
      setRows(payload.setups ?? []);
      setBars(payload.bars ?? {});
      setSample({ gated: Boolean(payload.gated), count: payload.count ?? (payload.setups ?? []).length });
    } finally {
      setLoading(false);
    }
  };

  const listed = whole.state === "ready" && whole.data?.setups ? whole.data.setups : rows;
  const sorted = [...listed].sort(
    (a, b) =>
      (b.breakout_metrics?.breakout_day_gain_pct ?? -Infinity) -
      (a.breakout_metrics?.breakout_day_gain_pct ?? -Infinity),
  );

  return (
    <>
      <label className="row footnote" style={{ gap: "var(--gap-sm)", marginBottom: "var(--gap-lg)" }}>
        <span className="dim">Session</span>
        <select
          className="control"
          value={date}
          onChange={(event) => pick(event.target.value)}
          style={{ background: "var(--surface-2)", minHeight: "var(--h-control)" }}
        >
          {dates.map((option) => (
            <option key={option} value={option}>{longDate(option)}</option>
          ))}
        </select>
        <span className="dim">
          {locked ? `the strongest ${rows.length} of ${sample.count} by RS` : "sorted by breakout-day gain"}
        </span>
      </label>

      {loading && <p className="muted footnote">Loading…</p>}

      {!loading && sorted.length === 0 && (
        <div className="card muted footnote">
          Nothing cleared its pivot on this session. Quiet days are the common case.
        </div>
      )}

      <div className="grid-auto">
        {sorted.map((setup) => (
          <StockCard key={setup.symbol} setup={setup} bars={barsByDate[setup.symbol]}
                     variant="breakout" />
        ))}
      </div>

      {locked && sample.count > rows.length && (whole.state === "loading" ? (
        <p className="caption dim" style={{ marginTop: "var(--gap-lg)" }}>Checking your subscription…</p>
      ) : (
        <div style={{ marginTop: "var(--gap-lg)" }}>
          <Locked what="Every breakout on the session, with its chart" shown={rows.length} total={sample.count} />
        </div>
      ))}
    </>
  );
}
