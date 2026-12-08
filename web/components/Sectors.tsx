import { shortDate } from "@/lib/format";
// Values come from the module a browser can load; lib/sectors reads files and
// is server-only, so only its types are taken from it. That lets the
// subscriber's copy of a series page draw these in the browser.
import { PERIOD_LABEL, STANDING, type Period, type Returns, type Standing } from "@/lib/sectorShared";
import type { CalendarEntry, SectorLine, SectorSummary } from "@/lib/sectors";

/** The colour a layer's style is drawn in. Decoration, not data: the style is
 *  always written out in words beside it. */
export function toneVar(tone: string): string {
  switch (tone) {
    case "gain": return "var(--gain)";
    case "loss": return "var(--loss)";
    case "warn": case "amber": return "var(--warn)";
    case "muted": return "var(--text-muted)";
    case "violet": return "var(--sector-violet)";
    case "teal": return "var(--sector-teal)";
    default: return "var(--brand)";
  }
}

export { pct as signedPct } from "@/lib/sectorShared";
import { pct as signedPct } from "@/lib/sectorShared";

function toneClass(v: number | null | undefined): string {
  return v == null || v === 0 ? "muted" : v > 0 ? "gain" : "loss";
}

/**
 * The sector as one equal-weight line, drawn large enough to read a trend
 * from. The dashed rule is where it started; above it the basket is up.
 */
export function SectorLineChart({ line, height = 132, uid = "sx", caption = true }: {
  line: SectorLine | null; height?: number; uid?: string; caption?: boolean;
}) {
  if (!line) return null;
  const v = line.values;
  const lo = Math.min(...v, 100), hi = Math.max(...v, 100);
  const W = 600, H = 100, PAD = 6;
  const y = (x: number) => PAD + (1 - (x - lo) / (hi - lo || 1)) * (H - PAD * 2);
  const pts = v.map((x, i) => `${((i / (v.length - 1)) * W).toFixed(1)},${y(x).toFixed(1)}`);
  const up = (line.change ?? 0) >= 0;
  const colour = up ? "var(--gain)" : "var(--loss)";
  return (
    <figure className="sx-line" style={{ margin: 0 }}>
      <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" width="100%" height={height}
           role="img" aria-label={`Equal-weight basket since ${shortDate(line.dates[0])}: ${signedPct(line.change)}`}>
        <defs>
          <linearGradient id={`${uid}-fill`} x1="0" x2="0" y1="0" y2="1">
            <stop offset="0%" stopColor={colour} stopOpacity="0.28" />
            <stop offset="100%" stopColor={colour} stopOpacity="0" />
          </linearGradient>
        </defs>
        <line x1="0" x2={W} y1={y(100)} y2={y(100)} stroke="currentColor" strokeOpacity="0.35"
              strokeDasharray="4 4" vectorEffect="non-scaling-stroke" />
        <path d={`M0,${H} L${pts.join(" L")} L${W},${H} Z`} fill={`url(#${uid}-fill)`} />
        <path d={`M${pts.join(" L")}`} fill="none" stroke={colour} strokeWidth="2"
              strokeLinejoin="round" vectorEffect="non-scaling-stroke" />
      </svg>
      {caption && <figcaption className="between caption sx-line-cap">
        <span>{shortDate(line.dates[0])}</span>
        <span>Equal-weight basket of every tracked name</span>
        <span>{shortDate(line.dates[line.dates.length - 1])}</span>
      </figcaption>}
    </figure>
  );
}

/** Four windows of the basket's return, as a row of figures. */
export function ReturnRow({ ret, big = false, periods = ["d1", "w1", "m1", "m3"] }: {
  ret: Returns; big?: boolean; periods?: Period[];
}) {
  return (
    <div className={`sx-returns${big ? " sx-returns--big" : ""}`}>
      {periods.map((p) => (
        <div key={p}>
          <div className={`mono sx-returns-fig ${toneClass(ret[p])}`}>{signedPct(ret[p])}</div>
          <div className="caption sx-returns-label">{PERIOD_LABEL[p]}</div>
        </div>
      ))}
    </div>
  );
}

const STANDING_ORDER: Exclude<Standing, "untracked">[] = ["below", "near", "extended", "stretched"];
const STANDING_COLOUR: Record<Exclude<Standing, "untracked">, string> = {
  below: "var(--text-muted)", near: "var(--gain)", extended: "var(--warn)", stretched: "var(--loss)",
};

/** Every tracked name against its own 50-day, as one bar. */
export function StandingBar({ s }: { s: SectorSummary }) {
  const total = s.tracked || 1;
  return (
    <div className="stack" style={{ gap: "var(--gap-xs)" }}>
      <div className="sx-stack" role="img"
           aria-label={STANDING_ORDER.map((k) => `${s.counts[k]} ${STANDING[k].label.toLowerCase()}`).join(", ")}>
        {STANDING_ORDER.map((k) => s.counts[k] > 0 && (
          <span key={k} style={{ flexGrow: s.counts[k], background: STANDING_COLOUR[k] }}
                title={`${s.counts[k]} ${STANDING[k].label.toLowerCase()}: ${STANDING[k].blurb.toLowerCase()}`}>
            {s.counts[k] / total >= 0.08 ? s.counts[k] : ""}
          </span>
        ))}
      </div>
      <div className="sx-stack-key caption muted">
        {STANDING_ORDER.map((k) => (
          <span key={k} title={STANDING[k].blurb}>
            <span className="sx-swatch" style={{ background: STANDING_COLOUR[k] }} />
            {STANDING[k].label} <span className="mono">{s.counts[k]}</span>
          </span>
        ))}
        {s.untracked > 0 && <span title={STANDING.untracked.blurb}>Not tracked <span className="mono">{s.untracked}</span></span>}
      </div>
    </div>
  );
}

const KIND: Record<CalendarEntry["kind"], string> = { fda: "FDA decision", data: "Trial data", earnings: "Report", event: "Event" };

/** The research's own dated events, as a run of dates down the page. */
export function EventList({ items }: { items: (CalendarEntry & { days: number | null })[] }) {
  return (
    <ol className="sx-events">
      {items.map((e, i) => {
        const d = e.date ? new Date(`${e.date}T12:00:00Z`) : null;
        return (
          <li key={`${e.symbol}-${i}`} className={`sx-event-row${e.days != null && e.days <= 14 ? " sx-event-row--soon" : ""}`}>
            <div className="sx-event-date">
              {d ? (
                <>
                  <span className="sx-event-mon">{d.toLocaleString("en-US", { month: "short", timeZone: "UTC" })}</span>
                  <span className="sx-event-day mono">{d.getUTCDate()}</span>
                </>
              ) : <span className="sx-event-when">{e.when}</span>}
            </div>
            <div className="sx-event-body">
              <div className="row" style={{ gap: "var(--gap-xs)", alignItems: "baseline", flexWrap: "wrap" }}>
                {e.symbol ? <span className="mono sx-sym">{e.symbol}</span> : <span className="caption muted">Sector-wide</span>}
                <span>{e.title}</span>
                {e.binary && <span className="sx-star" title="Clinical stage: one result can make or break it">★</span>}
              </div>
              <div className="caption muted">
                {KIND[e.kind]} · {e.detail} · {e.date_firm ? "date set" : "estimated"}
              </div>
            </div>
            <div className="sx-event-count mono caption">
              {e.days == null ? "" : e.days === 0 ? "today" : `${e.days}d`}
            </div>
          </li>
        );
      })}
    </ol>
  );
}
