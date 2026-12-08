import Link from "next/link";
import { TOTAL_TESTS, type MarketRead } from "@/lib/marketRead";

/**
 * The lead story: the market read, set as the front page's splash.
 *
 * A claret block with the claim as its headline, the count of checks in gear
 * as a figure large enough to read from across a room, and the four checks
 * that produced the claim directly under it — each with its own reading, its
 * verdict in words and the last twenty sessions of the number it reads. The
 * evidence stays attached to the claim so a reader can disagree with it.
 *
 * Colour never carries the verdict alone: every cell says in words, with a
 * glyph, whether it is in gear.
 */
const STATE: Record<string, string> = { "1": "▲ In gear", "0": "● Neither", "-1": "▼ Against" };

export function LeadRead({ read, session, series, actions }: {
  read: MarketRead;
  session: string;
  /** The last twenty sessions of each check's own number, by check key. */
  series: Record<string, number[]>;
  actions?: React.ReactNode;
}) {
  const inGear = read.tests.filter((t) => t.score === 1).length;
  return (
    <section className="hero lead-read">
      <div className="lead-read-top">
        <div>
          <div className="kicker">The read · {session}</div>
          <h1>{read.headline}.</h1>
        </div>
        {read.tests.length > 0 && (
          <div className="lead-score" aria-label={`${inGear} of ${read.tests.length} checks in gear`}>
            <b>{inGear}<span>/{read.tests.length}</span></b>
            <i>checks in gear</i>
          </div>
        )}
      </div>
      <p className="lead-stand">{read.blurb}</p>

      {read.tests.length > 0 && (
        <div className="lead-checks">
          {read.tests.map((test) => {
            const points = series[test.key] ?? [];
            const max = Math.max(...points, 0);
            return (
              <div key={test.key} className="lead-check">
                <b className="mono">{test.value}</b>
                <span>{test.label}</span>
                <i>{STATE[String(test.score)]}</i>
                {points.length > 1 && max > 0 && (
                  <div className="minibars" role="img"
                       aria-label={`${test.label}, last ${points.length} sessions`}>
                    {points.map((v, i) => (
                      <span key={i} style={{ height: `${Math.max(6, (v / max) * 100)}%` }} />
                    ))}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      <p className="caption lead-note">
        {read.measured === TOTAL_TESTS
          ? "Four checks on the published numbers, nothing else. Bars are the last twenty sessions."
          : `${read.measured} of ${TOTAL_TESTS} checks had data in the last run.`}{" "}
        <Link href="/markets/breadth" style={{ textDecoration: "underline" }}>What each one counts</Link>
      </p>
      {actions && <div className="row wrap lead-actions" style={{ gap: "var(--gap-sm)", alignItems: "center" }}>{actions}</div>}
    </section>
  );
}
