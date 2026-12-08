import type { DeskRun, DeskSignal, DeskStory, DeskTrack } from "@/lib/types";
import { eightKItems, eightKLabel, eightKSerious } from "@/lib/eightK";

/**
 * Signals from the Market Desk — a separate overnight scanner that sweeps the
 * whole US market for filings, insider clusters, tape anomalies and sentiment.
 *
 * Kept visibly separate from everything else on the page, and labelled as
 * another system's reading rather than folded in as though this site computed
 * it. When it is wrong, it should be obvious whose it was.
 *
 * Two things carried through from its contract rather than dropped:
 * an unrecognised reason is shown plainly instead of being discarded, because
 * new ones appear within a major version; and a reading the desk marks as a
 * suspected corporate action is labelled, because an unadjusted reverse split
 * reads as a several-thousand-per-cent gap and is not a move anyone can trade.
 */
const SOURCE_LABEL: Record<string, string> = {
  FILING: "Filing", INSIDER: "Insider", TAPE: "Tape",
  SENTIMENT: "Chatter", EVENT: "Event",
};

const REASON_LABEL: Record<string, string> = {
  CLUSTER_BUY: "Several insiders bought",
  MASS_SELL: "Several insiders sold",
  BIG_INSIDER_BUY: "Large insider purchase",
  RED_FLAG: "Red flag in a filing",
  "13D_ACTIVIST": "An activist took a stake",
  VOLUME_SPIKE: "Unusual volume",
  GAP: "Gapped",
  "52W_HIGH": "New 52-week high",
  "52W_LOW": "New 52-week low",
  MENTION_SPIKE: "Spike in online mentions",
  EARNINGS_UPCOMING: "Earnings coming",
  EARNINGS_DATE_MOVED: "Earnings date moved",
  PEAD_UP: "Moved 5%+ up on earnings",
  PEAD_DOWN: "Moved 5%+ down on earnings",
  BREAKOUT: "Closed above its 20- and 50-day on heavy volume",
  BREAKDOWN: "Closed below its 20- and 50-day on heavy volume",
  THEME_PULLBACK: "Pulled back while its group leads",
  THRUST_COMPRESSION: "Tightening after a sharp run",
  OI_BUILD: "A new options position opened",
};

/** A row's headline. 8-K rows are named item by item from the filing's own
 *  list (lib/eightK), not from the one item in `reason`. */
function label(reason: string, items: string[] | null): string {
  if (items) return eightKLabel(items);
  if (REASON_LABEL[reason]) return REASON_LABEL[reason];
  // New reasons appear within a major version. Informational, not an error.
  return reason.replace(/_/g, " ").toLowerCase();
}

/**
 * What the desk's own scorecard says about this type of signal, in words.
 *
 * Never the desk's verdict word on its own. "Edge" on a type that claims no
 * direction means only a reliable effect, and for gaps that effect is down:
 * stocks that gapped have lagged random ones. Printed bare, "edge" beside
 * "Gapped" reads as a reason to buy. So the sentence says which way the type
 * has actually gone, against what, and on how many cases.
 */
function trackSentence(t: DeskTrack): string | null {
  const base = trackVerdict(t);
  if (!base || t.read === "thin" || t.read === "noise") return base;
  // Against the stock's own sector too, when the desk could map enough of
  // them: a type whose whole effect was its sector's good week says so here.
  const xs = t.excess_sector3;
  if (xs == null || !t.n_sector) return base;
  if (Math.abs(xs) < 0.1) return `${base} Against their own sector, about level.`;
  const way = xs >= 0 ? "outrun" : "lagged";
  return `${base} Against their own sector they have ${way} by `
    + `${Math.abs(xs).toFixed(1)}%.`;
}

function trackVerdict(t: DeskTrack): string | null {
  const cases = t.n ? `${t.n.toLocaleString("en-US")} cases` : "";
  // The verdict is computed per night, so the nights are the honest sample.
  const n = cases && t.nights ? `${cases} over ${t.nights} nights` : cases;
  const x = t.excess3;
  const size = x == null ? "" : `${Math.abs(x).toFixed(1)}%`;
  const way = x == null ? "" : x >= 0 ? "outrun" : "lagged";
  switch (t.read) {
    case "edge":
      return x == null ? null
        : `After this signal, stocks have ${way} random stocks by ${size} over `
          + `the next three sessions (${n}).`;
    case "inverted":
      return `This signal has moved against its own claim: stocks have ${way} `
        + `random stocks by ${size} over three sessions (${n}).`;
    case "noise":
      return `No measurable effect: stocks behave like random ones over the `
        + `next three sessions (${n}).`;
    case "unclear":
      return x == null ? null
        : `Mixed: stocks have ${way} random stocks by ${size} over three `
          + `sessions, not consistently enough to call (${n}).`;
    case "thin":
      return `Too few cases to judge yet (${n}).`;
    default:
      return null;
  }
}

/** The sentence the desk's brief led this name with, in its own words and
 *  marked as the desk's. Dated, and flagged when the run is an old one. */
function Story({ story }: { story: DeskStory }) {
  return (
    <div className="card" style={{ padding: "var(--pad-sm) var(--pad-md)" }}>
      <div className="footnote">{story.text}</div>
      <div className="caption dim">
        The desk&apos;s brief{story.d ? `, ${story.d}` : ""}
        {story.stale && " — an older run; the desk has not sent a newer one"}
      </div>
    </div>
  );
}

export function DeskSignals({
  signals, run, story,
}: {
  signals: DeskSignal[];
  run?: DeskRun | null;
  story?: DeskStory | null;
}) {
  const broken = run
    ? Object.entries(run.stage_status).filter(([, v]) => v !== "ok")
    : [];

  if (!signals?.length) {
    return (
      <div className="stack" style={{ gap: "var(--gap-xs)" }}>
        {story && <Story story={story} />}
        {!story && (
          <p className="muted footnote" style={{ margin: 0 }}>
            Nothing flagged for this company on the last market sweep.
          </p>
        )}
        {broken.length > 0 && <Degraded broken={broken} />}
      </div>
    );
  }

  return (
    <div className="stack" style={{ gap: "var(--gap-sm)" }}>
      {story && <Story story={story} />}
      {signals.map((s, i) => {
        const items = eightKItems(s.reason, s.detail);
        const serious = eightKSerious(items);
        const body = (
          <>
            <div className="between">
              <span className="footnote" style={serious ? { color: "var(--warn)", fontWeight: 600 } : undefined}>
                {label(s.reason, items)}
              </span>
              <span className="caption dim">
                {SOURCE_LABEL[s.source] ?? s.source} · {s.as_of}
              </span>
            </div>
            {items ? (
              <div className="caption dim">
                8-K item{items.length > 1 ? "s" : ""} {items.join(", ")}
                {serious && " — an auditor change or a restatement notice; read the filing."}
              </div>
            ) : s.detail && (
              <div className="caption dim">
                {s.detail}
                {s.suspect && " — the scanner believes this is a corporate action "
                  + "rather than a real move."}
              </div>
            )}
            {s.track && trackSentence(s.track) && (
              <div className="caption" style={{
                color: s.track.read === "inverted" ? "var(--warn)" : "var(--text-secondary)",
              }}>
                {trackSentence(s.track)}
              </div>
            )}
          </>
        );
        return s.url ? (
          <a key={`${s.reason}-${i}`} href={s.url} target="_blank"
             rel="noopener noreferrer nofollow" className="card stack"
             style={{ gap: 2, padding: "var(--pad-md) var(--pad-lg)" }}>
            {body}
          </a>
        ) : (
          <div key={`${s.reason}-${i}`} className="card stack"
               style={{ gap: 2, padding: "var(--pad-md) var(--pad-lg)" }}>
            {body}
          </div>
        );
      })}
      {broken.length > 0 && <Degraded broken={broken} />}
      <p className="caption dim" style={{ margin: 0 }}>
        From a separate overnight market sweep, not from the screens on this
        site. What it flagged, not what it means. The track record is the
        sweep's own, measured against random stocks over the last 90 days.
      </p>
    </div>
  );
}

function Degraded({ broken }: { broken: [string, string][] }) {
  return (
    <p className="caption" style={{ color: "var(--warn)", margin: 0 }}>
      {broken.map(([k, v]) => `${k} (${v})`).join(", ")} did not run on the last
      sweep, so an empty result from {broken.length === 1 ? "it" : "them"} means
      nothing either way.
    </p>
  );
}
