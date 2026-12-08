import type { RatesFile } from "@/lib/types";

/**
 * The Treasury curve tonight against a month ago, and the 2-year, 10-year
 * and the gap between them over the past year.
 *
 * Two small charts rather than one. The curve is a picture of one night
 * across maturities; the history is one gap across nights. A reader asks
 * "is it inverted" of the first and "which way is it going" of the second.
 * Both draw as plain SVG on the server: there is nothing to interact with
 * that the table beside them does not already say.
 */
const W = 520, H = 220, PAD = { l: 34, r: 12, t: 12, b: 26 };

function scale(lo: number, hi: number, pad = 0.08) {
  const span = hi - lo || 1;
  const a = lo - span * pad, b = hi + span * pad;
  return (v: number) => PAD.t + (1 - (v - a) / (b - a)) * (H - PAD.t - PAD.b);
}

export function CurveChart({ rates }: { rates: RatesFile }) {
  const curve = rates.curve ?? [];
  if (curve.length < 3) return null;
  // A month ago, rebuilt from each tenor's change: yield less the move since.
  const then = curve.map((c) => (c.m1 == null ? null : c.yield - c.m1 / 100));
  const all = [...curve.map((c) => c.yield), ...then.filter((v): v is number => v != null)];
  const y = scale(Math.min(...all), Math.max(...all));
  // Evenly spaced by position, not by months: thirty years would otherwise
  // push the whole front of the curve into the first tenth of the chart.
  const x = (i: number) => PAD.l + (i / (curve.length - 1)) * (W - PAD.l - PAD.r);
  const path = (values: (number | null)[]) => values
    .map((v, i) => (v == null ? null : `${x(i).toFixed(1)},${y(v).toFixed(1)}`)).filter(Boolean).join(" ");
  const lo = Math.floor(Math.min(...all) * 4) / 4, hi = Math.ceil(Math.max(...all) * 4) / 4;
  const ticks = [lo, (lo + hi) / 2, hi];
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="rates-chart" role="img"
         aria-label={`Treasury yields by maturity, from ${curve[0].yield}% at ${curve[0].tenor} to ${curve[curve.length - 1].yield}% at ${curve[curve.length - 1].tenor}`}>
      {ticks.map((t) => (
        <g key={t}>
          <line x1={PAD.l} x2={W - PAD.r} y1={y(t)} y2={y(t)} stroke="var(--chart-grid)" />
          <text x={PAD.l - 6} y={y(t) + 4} textAnchor="end" fontSize="11" fill="var(--text-muted)"
                fontFamily="var(--font-mono)">{t.toFixed(2)}</text>
        </g>
      ))}
      <polyline points={path(then)} fill="none" stroke="var(--text-muted)" strokeWidth="1.6" strokeDasharray="5 4" />
      <polyline points={path(curve.map((c) => c.yield))} fill="none" stroke="var(--series-1)" strokeWidth="2.6"
                strokeLinejoin="round" />
      {curve.map((c, i) => (
        <circle key={c.tenor} cx={x(i)} cy={y(c.yield)} r="3" fill="var(--series-1)" />
      ))}
      {curve.map((c, i) => (i % 2 === 0 || i === curve.length - 1) && (
        <text key={c.tenor} x={x(i)} y={H - 6} textAnchor="middle" fontSize="11" fill="var(--text-muted)"
              fontFamily="var(--font-mono)">{c.tenor.replace(" Mo", "m").replace(" Yr", "y")}</text>
      ))}
    </svg>
  );
}

export function SpreadHistory({ rates }: { rates: RatesFile }) {
  const rows = (rates.history ?? []).filter((r) => r[2] != null && r[3] != null);
  if (rows.length < 10) return null;
  const all = rows.flatMap((r) => [r[2] as number, r[3] as number]);
  const y = scale(Math.min(...all), Math.max(...all));
  const x = (i: number) => PAD.l + (i / (rows.length - 1)) * (W - PAD.l - PAD.r);
  const line = (k: 2 | 3) => rows.map((r, i) => `${x(i).toFixed(1)},${y(r[k] as number).toFixed(1)}`).join(" ");
  const lo = Math.floor(Math.min(...all) * 4) / 4, hi = Math.ceil(Math.max(...all) * 4) / 4;
  const month = (iso: string) => new Date(`${iso}T12:00:00Z`)
    .toLocaleDateString("en-US", { month: "short", year: "numeric", timeZone: "UTC" });
  // The gap between the two lines, shaded: the 2s10s spread as a shape.
  const band = `${line(3)} ${[...rows].reverse().map((r, i) => `${x(rows.length - 1 - i).toFixed(1)},${y(r[2] as number).toFixed(1)}`).join(" ")}`;
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="rates-chart" role="img"
         aria-label={`The 2-year and 10-year Treasury yields over the past ${rows.length} sessions`}>
      {[lo, (lo + hi) / 2, hi].map((t) => (
        <g key={t}>
          <line x1={PAD.l} x2={W - PAD.r} y1={y(t)} y2={y(t)} stroke="var(--chart-grid)" />
          <text x={PAD.l - 6} y={y(t) + 4} textAnchor="end" fontSize="11" fill="var(--text-muted)"
                fontFamily="var(--font-mono)">{t.toFixed(2)}</text>
        </g>
      ))}
      <polygon points={band} fill="var(--series-1)" opacity="0.10" />
      <polyline points={line(2)} fill="none" stroke="var(--series-2)" strokeWidth="2.2" strokeLinejoin="round" />
      <polyline points={line(3)} fill="none" stroke="var(--series-1)" strokeWidth="2.2" strokeLinejoin="round" />
      <text x={PAD.l} y={H - 6} fontSize="11" fill="var(--text-muted)" fontFamily="var(--font-mono)">{month(rows[0][0])}</text>
      <text x={W - PAD.r} y={H - 6} textAnchor="end" fontSize="11" fill="var(--text-muted)"
            fontFamily="var(--font-mono)">{month(rows[rows.length - 1][0])}</text>
    </svg>
  );
}
