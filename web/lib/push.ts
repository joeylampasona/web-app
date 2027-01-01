import type { SupabaseClient } from "@supabase/supabase-js";
import { standalone, thisDevice } from "./install";

/**
 * Notifications on this phone or browser.
 *
 * Three things have to agree: the browser's permission, the address the
 * browser was given by Apple, Google or Mozilla, and the row that ties that
 * address to an account (supabase/push.sql). The sending is the quotes job's,
 * in digest/push.py.
 */

/** Why this browser can or cannot do it. An iPhone only allows it from the
 *  home-screen app, which is a step the reader can take, so it is not the
 *  same answer as "no". */
export type Able = "yes" | "add-app" | "blocked" | "no";

export function able(): Able {
  const has = "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;
  if (!has) return thisDevice().startsWith("ios") && !standalone() ? "add-app" : "no";
  return Notification.permission === "denied" ? "blocked" : "yes";
}

async function here(): Promise<PushSubscription | null> {
  if (!("serviceWorker" in navigator) || !("PushManager" in window)) return null;
  const worker = await navigator.serviceWorker.getRegistration("/");
  return (await worker?.pushManager.getSubscription()) ?? null;
}

function bytes(key: string): Uint8Array<ArrayBuffer> {
  const raw = atob(key.replace(/-/g, "+").replace(/_/g, "/"));
  const out = new Uint8Array(new ArrayBuffer(raw.length));
  for (let i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i);
  return out;
}

async function save(supabase: SupabaseClient, sub: PushSubscription): Promise<void> {
  const keys = sub.toJSON().keys ?? {};
  const { error } = await supabase.rpc("push_save", {
    p_endpoint: sub.endpoint, p_p256dh: keys.p256dh, p_auth: keys.auth,
  });
  if (error) throw new Error(error.message);
}

/** The public half of the signing key, or null while the job has not made one
 *  (or the SQL has not been run). */
export async function publicKey(supabase: SupabaseClient): Promise<string | null> {
  const { data, error } = await supabase.rpc("push_public_key");
  return error || typeof data !== "string" || !data ? null : data;
}

/** Whether this browser is on for this account. */
export async function isOn(supabase: SupabaseClient): Promise<boolean> {
  const sub = await here();
  if (!sub || Notification.permission !== "granted") return false;
  const { data } = await supabase.from("push_devices").select("endpoint")
    .eq("endpoint", sub.endpoint).maybeSingle();
  return Boolean(data);
}

/** Call straight from a tap: an iPhone shows the question for nothing less.
 *  False when the reader said no. */
export async function turnOn(supabase: SupabaseClient, key: string): Promise<boolean> {
  if (await Notification.requestPermission() !== "granted") return false;
  await navigator.serviceWorker.register("/sw.js", { scope: "/" });
  const worker = await navigator.serviceWorker.ready;
  // One left from an earlier key would be refused when something is sent to it.
  await (await worker.pushManager.getSubscription())?.unsubscribe();
  const sub = await worker.pushManager.subscribe({
    userVisibleOnly: true, applicationServerKey: bytes(key),
  });
  try {
    await save(supabase, sub);
  } catch (reason) {
    await sub.unsubscribe();
    throw reason;
  }
  await worker.showNotification("Notifications are on", {
    body: "This is what one looks like. The next will be about a stock you starred.",
    icon: "/icon-192.png?v=3", data: { url: "/alerts" },
  }).catch(() => undefined);
  return true;
}

/** Also on the way out of an account, so a shared phone does not go on being
 *  told about somebody else's stocks. Never throws: signing out comes first. */
export async function turnOff(supabase: SupabaseClient): Promise<void> {
  try {
    const sub = await here();
    if (!sub) return;
    await supabase.from("push_devices").delete().eq("endpoint", sub.endpoint);
    await sub.unsubscribe();
  } catch { /* the sender forgets an address once the phone refuses it */ }
}

const KEPT = "tape:push-kept";

/** Once a day for a phone that is on: tell the site its address again. Phones
 *  change theirs without saying so, and a phone that changed hands belongs to
 *  whoever is signed in on it now. */
export async function keepFresh(supabase: SupabaseClient, userId: string): Promise<void> {
  try {
    if (!("Notification" in window) || Notification.permission !== "granted") return;
    const sub = await here();
    if (!sub) return;
    const mark = `${new Date().toISOString().slice(0, 10)} ${userId} ${sub.endpoint}`;
    if (window.localStorage.getItem(KEPT) === mark) return;
    await save(supabase, sub);
    window.localStorage.setItem(KEPT, mark);
  } catch { /* tomorrow, then */ }
}
