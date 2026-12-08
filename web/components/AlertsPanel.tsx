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
 * One email per stock, when it closes above its pivot. Nothing here is a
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
      <Locked what="An email when a stock you starred closes above its pivot">
        <p className="caption dim" style={{ margin: 0 }}>
          The alert names the pivot, which for most stocks is part of the subscriber lists.
        </p>
      </Locked>
    );
  }

  return (
    <div className="stack" style={{ gap: "var(--pad-lg)" }}>
      <section className="ruled stack" style={{ gap: "var(--gap-md)", paddingTop: "var(--pad-md)" }}>
        <div className="ruled-head">
          <h2>{prefs.watchlistAlerts ? "Alerts are on" : "Alerts are off"}</h2>
          <span className="kicker">Sent by email, after the close</span>
        </div>
        <div className="row wrap" style={{ gap: "var(--gap-sm)" }}>
          <button type="button" className={prefs.watchlistAlerts ? "control" : "control primary"}
                  disabled={prefs.saving} onClick={() => prefs.setWatchlistAlerts(!prefs.watchlistAlerts)}>
            {prefs.saving ? "Saving…" : prefs.watchlistAlerts ? "Turn alerts off" : "Turn alerts on"}
          </button>
          <Link href="/settings" className="control">Other emails</Link>
        </div>
        {prefs.error && <p className="caption" style={{ margin: 0, color: "var(--warn)" }}>{prefs.error}</p>}
        <p className="footnote muted" style={{ margin: 0, maxWidth: "64ch" }}>
          One email for each stock, on the night it closes above its pivot. Not a price alert during
          the session: the site reads the close.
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
          and is watched until it builds one.
        </p>
      </section>
    </div>
  );
}
