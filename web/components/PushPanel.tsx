"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useAuth } from "@/lib/auth";
import { able, isOn, publicKey, turnOff, turnOn, type Able } from "@/lib/push";
import { client } from "@/lib/supabase";
import { useSubscription } from "@/lib/useSubscription";

/**
 * Notifications on this phone, for anyone with an account.
 *
 * Above the email alerts and outside their subscriber gate: a price alert is
 * the reader's own number on a public price. Pivots are the paid half, so what
 * a free account will and will not be told is said before the button.
 */
export function PushPanel() {
  const { configured, ready, signedIn, user, requireSignUp } = useAuth();
  const subscription = useSubscription();
  const [can, setCan] = useState<Able | null>(null);
  const [key, setKey] = useState<string | null>(null);
  const [on, setOn] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const userId = user?.id;
  useEffect(() => {
    if (!ready) return;
    const supabase = client();
    let gone = false;
    void (async () => {
      // The key is fetched before the button is drawn: an iPhone only asks
      // the question straight from a tap, not after a wait.
      const [k, already] = signedIn && supabase
        ? await Promise.all([publicKey(supabase), isOn(supabase).catch(() => false)])
        : [null, false];
      if (gone) return;
      setKey(k);
      setOn(already);
      setCan(able());
    })();
    return () => { gone = true; };
  }, [ready, signedIn, userId]);

  if (!configured || can === null) return null;

  const flip = async () => {
    const supabase = client();
    if (!supabase || !key) return;
    setBusy(true);
    setError(null);
    try {
      if (on) {
        await turnOff(supabase);
        setOn(false);
      } else {
        setOn(await turnOn(supabase, key));
        setCan(able());
      }
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Try again in a minute.");
    } finally {
      setBusy(false);
    }
  };

  const note = (words: React.ReactNode) =>
    <p className="footnote muted" style={{ margin: 0, maxWidth: "64ch" }}>{words}</p>;

  return (
    <section className="ruled stack" style={{ gap: "var(--gap-md)", paddingTop: "var(--pad-md)" }}>
      <div className="ruled-head">
        <h2>{on ? "Notifications are on" : "Notifications on your phone"}</h2>
        <span className="kicker">This device</span>
      </div>
      {can === "add-app" ? (
        <>
          {note("An iPhone only allows notifications from the app on your home screen. Add it, open it from there, and come back to this page.")}
          <div><Link href="/app" className="control primary">Add the app</Link></div>
        </>
      ) : can === "no" ? (
        note("This browser cannot show notifications. Chrome, Edge, Firefox and Safari can.")
      ) : !signedIn ? (
        <>
          {note("Be told when a stock on your watchlist reaches a price you set. It takes an account, and a free one will do.")}
          <div>
            <button type="button" className="control primary"
                    onClick={() => requireSignUp("Get notifications about your watchlist")}>Sign up</button>
          </div>
        </>
      ) : can === "blocked" ? (
        note("Notifications from The Tape are blocked on this device. Allow them in its settings, under Notifications, then open this page again.")
      ) : !key ? (
        note("Notifications are being switched on. Check back soon.")
      ) : (
        <>
          <div>
            <button type="button" className={on ? "control" : "control primary"} disabled={busy}
                    onClick={() => void flip()}>
              {busy ? "Saving…" : on ? "Turn off on this device" : "Turn on notifications"}
            </button>
          </div>
          {note(subscription.active
            ? "Only about stocks on your watchlist, during market hours: one reaching a price you set, crossing its pivot, coming within 1.5% of it, or breaking down through its level. Each pivot at most once a day."
            : <>Only about stocks on your watchlist, during market hours: one reaching a price you set.
                Set the price on <Link href="/watchlist" style={{ textDecoration: "underline" }}>your watchlist</Link>.
                With a subscription you are also told when one reaches its pivot.</>)}
          <p className="caption dim" style={{ margin: 0 }}>
            Checked every fifteen minutes or so on delayed prices. Signing out turns them off here.
          </p>
        </>
      )}
      {error && <p className="caption" style={{ margin: 0, color: "var(--warn)" }}>That did not save: {error}</p>}
    </section>
  );
}
