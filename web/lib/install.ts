/**
 * Putting the site on a phone's home screen: what this browser can do about
 * it, and when it is polite to mention it.
 *
 * Apple gives a website no way to start the install, so an iPhone gets steps.
 * Chrome on Android hands the page an event it can keep and replay, so there a
 * button opens the phone's own prompt. A page opened inside another app
 * (Discord, X, Instagram) usually can do neither and has to be opened in the
 * browser first.
 */

/** ios: Safari on an iPhone or iPad. ios-other: Chrome, Firefox or Edge there,
 *  whose Share button sits somewhere else. The two in-app kinds are a page
 *  opened inside another app. */
export type Device = "ios" | "ios-other" | "ios-in-app" | "android" | "android-in-app" | "desktop";

const IN_APP = /FBAN|FBAV|Instagram|Twitter|Discord|LinkedInApp|Snapchat|TikTok|musical_ly|BytedanceWebview|Pinterest|Reddit|\bLine\//i;

/** An iPad asks for desktop pages and calls itself a Mac; no Mac has a touch
 *  screen, so `touches` tells them apart. */
export function deviceOf(ua: string, touches: number): Device {
  const ios = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && touches > 1);
  if (ios) {
    // Every real browser on iOS says "Safari/" somewhere; a bare web view does not.
    if (IN_APP.test(ua) || !/Safari\//.test(ua)) return "ios-in-app";
    return /CriOS|FxiOS|EdgiOS|OPT\/|DuckDuckGo|GSA\//.test(ua) ? "ios-other" : "ios";
  }
  if (/Android/.test(ua)) return IN_APP.test(ua) || /; wv\)/.test(ua) ? "android-in-app" : "android";
  return "desktop";
}

export function thisDevice(): Device {
  return deviceOf(window.navigator.userAgent, window.navigator.maxTouchPoints ?? 0);
}

/** Whether this is the home-screen app itself rather than a browser tab. */
export function standalone(): boolean {
  try {
    return window.matchMedia("(display-mode: standalone)").matches
      || (window.navigator as Navigator & { standalone?: boolean }).standalone === true;
  } catch {
    return false;
  }
}

/* ---- the browser's own prompt ------------------------------------------- */

interface InstallPrompt extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
}

let held: InstallPrompt | null = null;
const CHANGED = "tape:installable";

// Kept from the moment this file loads: the browser offers the event once,
// possibly before anything on the page is listening for it.
if (typeof window !== "undefined") {
  window.addEventListener("beforeinstallprompt", (event) => {
    event.preventDefault();
    held = event as InstallPrompt;
    window.dispatchEvent(new Event(CHANGED));
  });
  window.addEventListener("appinstalled", () => {
    held = null;
    quietFor(Infinity);
    window.dispatchEvent(new Event(CHANGED));
  });
}

export function canPrompt(): boolean { return held !== null; }

export function onInstallable(listener: () => void): () => void {
  window.addEventListener(CHANGED, listener);
  return () => window.removeEventListener(CHANGED, listener);
}

/** Opens the browser's install prompt. It can be used once, so it is let go
 *  whatever the answer; the browser sends another if it is willing to ask again. */
export async function promptInstall(): Promise<boolean> {
  const event = held;
  if (!event) return false;
  held = null;
  try {
    await event.prompt();
    const { outcome } = await event.userChoice;
    return outcome === "accepted";
  } catch {
    return false;
  } finally {
    window.dispatchEvent(new Event(CHANGED));
  }
}

/* ---- when to mention it -------------------------------------------------- */

const KEY = "tape:install";
const DAY = 24 * 60 * 60 * 1000;
/** How long the banner stays away once it has been answered either way. */
export const QUIET_DAYS = 60;
/** A gap this long makes the next page a new visit. */
const VISIT_GAP_MS = 30 * 60 * 1000;
const VISITS = 2;
const PAGES = 3;

export interface Seen { visits: number; pages: number; last: number; until: number }
const NEW: Seen = { visits: 0, pages: 0, last: 0, until: 0 };

export function countPage(seen: Seen, now: number): Seen {
  return { ...seen, visits: seen.visits + (now - seen.last > VISIT_GAP_MS ? 1 : 0), pages: seen.pages + 1, last: now };
}

/** A second visit, or a third page: somebody who knows what the site is. */
export function due(seen: Seen, now: number): boolean {
  return now >= seen.until && (seen.visits >= VISITS || seen.pages >= PAGES);
}

function read(): Seen {
  const kept = JSON.parse(window.localStorage.getItem(KEY) ?? "null") as Partial<Seen> | null;
  return { ...NEW, ...(kept ?? {}) };
}

/** Counts this page and says whether the banner may show. Where nothing can be
 *  stored the answer is no: a banner that cannot remember being closed would
 *  come back on every page. */
export function notePage(): boolean {
  try {
    const now = Date.now();
    const seen = countPage(read(), now);
    window.localStorage.setItem(KEY, JSON.stringify(seen));
    return due(seen, now);
  } catch {
    return false;
  }
}

export function quietFor(days: number): void {
  try {
    // Far enough ahead to mean never, and still a number JSON can hold.
    const until = Number.isFinite(days) ? Date.now() + days * DAY : Number.MAX_SAFE_INTEGER;
    window.localStorage.setItem(KEY, JSON.stringify({ ...read(), until }));
  } catch { /* nothing kept; the banner will not show here anyway */ }
}
