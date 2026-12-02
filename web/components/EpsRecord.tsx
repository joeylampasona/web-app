import type { EpsRecord as Record } from "@/lib/types";
import { shortDay } from "./CarriedOver";

/**
 * A company's last few reported quarters against the EPS estimate, in a
 * sentence. Counted, never a surprise percentage: against an estimate near
 * zero a percentage is noise (Market Desk saw one read -1,173%).
 */
export function epsRecordLine(r: Record): string {
  const count = r.beats === 1 ? "once" : `${r.beats} of`;
  const head = r.beats === 1 && r.of === 1
    ? "Beat the EPS estimate the one quarter on file."
    : r.beats === 0
      ? `Did not beat the EPS estimate in the last ${r.of === 1 ? "quarter" : `${r.of} quarters`}.`
      : r.beats === 1
        ? `Beat the EPS estimate ${count} in the last ${r.of} quarters.`
        : `Beat the EPS estimate ${count} the last ${r.of} quarters.`;
  const fmt = (v: number) => v.toFixed(2).replace("-", "−");
  const l = r.latest;
  return `${head} Latest, reported ${shortDay(l.date) ?? l.date}: ${fmt(l.eps)} against ${fmt(l.estimate)} expected.`;
}

export function EpsRecord({ record }: { record?: Record | null }) {
  if (!record || !record.of) return null;
  return <p className="footnote muted" style={{ margin: 0 }}>{epsRecordLine(record)}</p>;
}
