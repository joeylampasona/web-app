"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import {
  QUIET_DAYS, canPrompt, notePage, onInstallable, promptInstall, quietFor, standalone, thisDevice,
} from "@/lib/install";

/**
 * One line above the phone's tab bar: The Tape can go on your home screen.
 *
 * Shown to everyone on a phone, signed in or not, from a second visit or a
 * third page on, and never in the app itself. Answering it, by the button or
 * the cross, puts it away for QUIET_DAYS. On Android the button opens the
 * phone's own prompt when the browser has offered one; everywhere else it
 * goes to /app, which has the steps.
 */

/** Pages where somebody is in the middle of something, or already there. */
const NOT_HERE = /^\/(app|signin|auth|settings|unsubscribe|legal|ask)(\/|$)/;

export function InstallBanner() {
  const pathname = usePathname();
  const [show, setShow] = useState(false);
  const [native, setNative] = useState(false);
  const counted = useRef<string | null>(null);

  useEffect(() => {
    // Once an address, so a re-run of the effect is not a second page.
    if (counted.current === pathname) return;
    counted.current = pathname;
    if (standalone() || thisDevice() === "desktop") return;
    const may = notePage();
    setShow(may && !NOT_HERE.test(pathname));
  }, [pathname]);

  useEffect(() => {
    const sync = () => setNative(canPrompt());
    sync();
    return onInstallable(sync);
  }, []);

  if (!show) return null;
  const away = () => { quietFor(QUIET_DAYS); setShow(false); };

  return (
    <aside className="install-banner" aria-label="Add The Tape to your home screen">
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src="/icon-192.png?v=3" alt="" width={38} height={38} />
      <p>
        <strong>Get The Tape on your home screen</strong>
        <span>Opens like an app. Free.</span>
      </p>
      {native ? (
        <button type="button" className="install-go" onClick={() => { away(); void promptInstall(); }}>Add it</button>
      ) : (
        <Link href="/app" className="install-go" onClick={away}>Show me how</Link>
      )}
      <button type="button" className="install-close" onClick={away} aria-label="Close">×</button>
    </aside>
  );
}
