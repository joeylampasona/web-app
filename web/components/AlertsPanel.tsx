"use client";

import Link from "next/link";
import { Locked } from "@/components/Locked";
import { TickerLink } from "@/components/StockDrawer";
import { useAuth } from "@/lib/auth";
import { useEmailPrefs } from "@/lib/useEmailPrefs";
import { useSubscription } from "@/lib/useSubscription";
import { useWatchlist } from "@/lib/useWatchlist";

/**
 * Pivot alerts, in one place.
 *
 * The switch has always lived on the settings page, under the emails. A
 * reader looking for "alerts" looked for a page called that, so this is the
 * same switch with what it watches beside it: the names on the watchlist.
 * An email when a starred stock reaches its pivot, and one on a night
 * something worth knowing is filed about it. Nothing here is a
 * second setting; it reads and writes the one the settings page does.
 */
export function AlertsPanel() {
  const { configured, ready: authReady, signedIn } = useAuth();
  const prefs = useEmailPrefs();
  const subscription = useSubscription();
  const watchlist = useWatchlist();
  const symbols = watchlist.symbols ?? [];

  if (!authReady || !subscription.ready || (signedIn && !prefs.ready)) {
    return <p className="caption dim" style={{ margin: 0 }}>Checking your account…</p>;
  }
  if (!configured || !signedIn || (!subscription.active && !prefs.watchlistAlerts)) {
    return (
      <Locked what="An email when a stock you starred reaches its pivot, or has something filed about it worth knowing,">
        <p className="caption dim" style={{ margin: 0 }}>
          The alert names the pivot and the filing, which for most stocks are part of the subscriber lists.
        </p>
      </Locked>
    );
  }

  return (
    <div className="stack" style={{ gap: "var(--pad-lg)" }}>
      <section className="ruled stack" style={{ gap: "var(--gap-md)", paddingTop: "var(--pad-md)" }}>
        <div className="ruled-head">
          <h2>{prefs.watchlistAlerts ? "Email alerts are on" : "Email alerts are off"}</h2>
          <span className="kicker">Sent by email</span>
        </div>
        <div className="row wrap" style={{ gap: "var(--gap-sm)" }}>
          <button type="button" className={prefs.watchlistAlerts ? "control" : "control primary"}
                  disabled={prefs.saving} onClick={() => prefs.setWatchlistAlerts(!prefs.watchlistAlerts)}>
            {prefs.saving ? "Saving…" : prefs.watchlistAlerts ? "Turn email alerts off" : "Turn email alerts on"}
          </button>
          <Link href="/settings" className="control">Other emails</Link>
        </div>
        {prefs.error && <p className="caption" style={{ margin: 0, color: "var(--warn)" }}>{prefs.error}</p>}
        <p className="footnote muted" style={{ margin: 0, maxWidth: "64ch" }}>
          Two kinds. During the session, when a starred stock reaches its pivot. And once a night,
          when something worth knowing has been filed about one: a red flag, a chief executive leaving,
          the company selling stock or announcing a buyback, a holder who may push for change, a deal,
          a large notice of sale by an insider, an index change, a lock-up about to end, or a buyback
          window about to open. One email
          a night for those, and none on a night with nothing.
        </p>
      </section>

      <section className="ruled stack" style={{ gap: "var(--gap-md)", paddingTop: "var(--pad-md)" }}>
        <div className="ruled-head">
          <h2>What it watches</h2>
          <Link href="/watchlist" className="more-link">Your watchlist →</Link>
        </div>
        {symbols.length === 0 ? (
          <p className="footnote muted" style={{ margin: 0 }}>
            Nothing yet. Star a stock on its page and it is watched from that night on.
          </p>
        ) : (
          <div className="row wrap" style={{ gap: "var(--gap-xs)" }}>
            {symbols.map((symbol) => (
              <TickerLink key={symbol} symbol={symbol} className="badge mono">{symbol}</TickerLink>
            ))}
          </div>
        )}
        <p className="caption dim" style={{ margin: 0 }}>
          {symbols.length} of your starred stocks. A stock with no base forming has no pivot to reach,
          and is watched for filings all the same.
        </p>
      </section>
    </div>
  );
}
