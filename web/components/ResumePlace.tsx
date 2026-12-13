"use client";

import { usePathname, useRouter } from "next/navigation";
import { useCallback, useEffect, useRef } from "react";

/**
 * Where the home-screen app opens, and keeping the reader's place in it.
 *
 * A phone that needs the memory closes an app sitting in the background, and
 * a closed web app starts again at its start page; one that was only put
 * away comes back where it was. Two rules, one place (they used to be two
 * pieces of code that could undo each other):
 *
 *   - Back within RESUME_WITHIN_MS (answering a text, a look at Discord):
 *     the same page, the same tab (tabs ride in the address as #anchors) and
 *     the same spot on it, whether the phone kept the app or closed it.
 *   - Away longer, or a start the reader did not leave from: Today, the
 *     night's front page.
 *
 * A reader part-way through signing in or paying stays where that left off.
 * Nothing here runs in a browser tab: a browser reopens its own tabs where
 * they were, and someone who types the front page's address means it.
 */
const KEY = "tape:place";
const LAUNCHED = "tape-launched";
export const RESUME_WITHIN_MS = 30 * 60 * 1000;
/** Where a reader is in the middle of something a restart would lose. */
const MID_TASK = /^\/(auth|settings|api|signin|checkout)(\/|$)/;
/** Pages not worth returning to. */
const SKIP = /^\/(signin|auth|unsubscribe|api|checkout)(\/|$)/;

interface Place { url: string; y: number; at: number }

function standalone(): boolean {
  try {
    return window.matchMedia("(display-mode: standalone)").matches
      || (window.navigator as Navigator & { standalone?: boolean }).standalone === true;
  } catch {
    return false;
  }
}

function read(): Place | null {
  try {
    const saved = JSON.parse(window.localStorage.getItem(KEY) ?? "null");
    return saved && typeof saved.url === "string" && typeof saved.at === "number" ? saved : null;
  } catch {
    return null;
  }
}

function save(): void {
  const { pathname, search, hash } = window.location;
  if (SKIP.test(pathname)) return;
  try {
    window.localStorage.setItem(KEY, JSON.stringify({ url: `${pathname}${search}${hash}`, y: Math.round(window.scrollY), at: Date.now() }));
  } catch { /* storage full or switched off: nothing kept, nothing lost */ }
}

export function ResumePlace() {
  const pathname = usePathname();
  const router = useRouter();
  const started = useRef(false);
  const restoring = useRef(false);

  const today = useCallback(() => {
    const here = window.location.pathname;
    if (here === "/" || MID_TASK.test(here)) return;
    router.replace("/");
    window.scrollTo(0, 0);
  }, [router]);

  const resume = useCallback((place: Place) => {
    restoring.current = true;
    router.replace(place.url, { scroll: false });
    // The page draws its lists after it arrives; keep trying the spot until
    // the page is long enough to reach it, for a few seconds at most.
    let tries = 0;
    const settle = () => {
      tries += 1;
      if (window.location.pathname + window.location.search + window.location.hash === place.url
          && document.documentElement.scrollHeight - window.innerHeight >= place.y - 4) {
        window.scrollTo(0, place.y);
        restoring.current = false;
        return;
      }
      if (tries < 40) window.setTimeout(settle, 100);
      else restoring.current = false;
    };
    window.setTimeout(settle, 150);
  }, [router]);

  // A start: the phone had closed the app, or it is a new day.
  useEffect(() => {
    if (started.current || !standalone()) return;
    started.current = true;
    let fresh = false;
    try {
      fresh = !window.sessionStorage.getItem(LAUNCHED);
      window.sessionStorage.setItem(LAUNCHED, "1");
    } catch { fresh = true; }
    if (!fresh || MID_TASK.test(window.location.pathname)) return;
    const place = read();
    const here = window.location.pathname + window.location.search + window.location.hash;
    if (place && place.url !== "/" && place.url !== here && Date.now() - place.at <= RESUME_WITHIN_MS) resume(place);
    else today();
  }, [resume, today]);

  // A return to an app the phone kept: Today only after a long absence.
  useEffect(() => {
    if (!standalone()) return;
    let leftAt = 0;
    const seen = () => {
      if (document.visibilityState === "hidden") { leftAt = Date.now(); return; }
      if (leftAt && Date.now() - leftAt > RESUME_WITHIN_MS) today();
      leftAt = 0;
    };
    document.addEventListener("visibilitychange", seen);
    return () => document.removeEventListener("visibilitychange", seen);
  }, [today]);

  // As the reader goes: every page, every tab switch, and the scroll.
  useEffect(() => {
    if (!restoring.current) save();
  }, [pathname]);
  useEffect(() => {
    let timer = 0;
    const later = () => {
      if (restoring.current) return;
      window.clearTimeout(timer);
      timer = window.setTimeout(save, 400);
    };
    const now = () => { if (!restoring.current) save(); };
    const hidden = () => { if (document.visibilityState === "hidden") now(); };
    window.addEventListener("scroll", later, { passive: true });
    window.addEventListener("hashchange", now);
    window.addEventListener("pagehide", now);
    document.addEventListener("visibilitychange", hidden);
    return () => {
      window.clearTimeout(timer);
      window.removeEventListener("scroll", later);
      window.removeEventListener("hashchange", now);
      window.removeEventListener("pagehide", now);
      document.removeEventListener("visibilitychange", hidden);
    };
  }, []);

  return null;
}
