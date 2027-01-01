"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { CopyTextButton } from "./CopyTextButton";
import {
  canPrompt, onInstallable, promptInstall, standalone, thisDevice, type Device,
} from "@/lib/install";
import { APP_QR, APP_QR_SIZE, APP_URL } from "@/lib/appQr";

/**
 * How to put the site on a home screen, for the device reading the page.
 *
 * The reader's own device is opened first and the others are one tap away,
 * since somebody may be reading this on a laptop about their phone. The
 * pictures are drawn rather than photographed: Apple and Google move these
 * buttons about, and a drawing of the one button to look for outlasts a
 * screenshot of a whole screen.
 */

type Tab = "iphone" | "android" | "computer";
const TABS: { key: Tab; label: string }[] = [
  { key: "iphone", label: "iPhone & iPad" },
  { key: "android", label: "Android" },
  { key: "computer", label: "Computer" },
];

function tabFor(device: Device): Tab {
  if (device.startsWith("ios")) return "iphone";
  return device.startsWith("android") ? "android" : "computer";
}

/* ---- the drawings -------------------------------------------------------- */

const line = { fill: "none", stroke: "currentColor", strokeWidth: 1.8, strokeLinecap: "round", strokeLinejoin: "round" } as const;

function ShareIcon({ size = 22 }: { size?: number }) {
  return (
    <svg viewBox="0 0 24 24" width={size} height={size} aria-hidden {...line}>
      <path d="M8 9.5 H6 V20.5 H18 V9.5 H16" /><path d="M12 15 V3.5" /><path d="M8.5 7 L12 3.5 L15.5 7" />
    </svg>
  );
}
function PlusIcon() {
  return (
    <svg viewBox="0 0 24 24" width={20} height={20} aria-hidden {...line}>
      <rect x="4" y="4" width="16" height="16" rx="4" /><path d="M12 8.5 V15.5 M8.5 12 H15.5" />
    </svg>
  );
}
function Dots({ upright = false }: { upright?: boolean }) {
  return (
    <svg viewBox="0 0 24 24" width={22} height={22} aria-hidden fill="currentColor"
         style={upright ? { transform: "rotate(90deg)" } : undefined}>
      <circle cx="5.5" cy="12" r="1.9" /><circle cx="12" cy="12" r="1.9" /><circle cx="18.5" cy="12" r="1.9" />
    </svg>
  );
}
function AppIcon({ size = 44 }: { size?: number }) {
  // eslint-disable-next-line @next/next/no-img-element
  return <img src="/icon-192.png?v=3" alt="" width={size} height={size} style={{ borderRadius: size * 0.22, display: "block" }} />;
}

/** The button to look for, ringed. */
function Key({ children }: { children: React.ReactNode }) {
  return <span className="ig-key">{children}</span>;
}

function Step({ n, title, children, picture }: {
  n: number; title: string; children?: React.ReactNode; picture: React.ReactNode;
}) {
  return (
    <li className="ig-step">
      <div className="ig-picture" aria-hidden>{picture}</div>
      <div>
        <h3><span className="mono">{n}</span> {title}</h3>
        {children}
      </div>
    </li>
  );
}

/* ---- each device --------------------------------------------------------- */

function OpenInBrowser({ browser, how }: { browser: string; how: string }) {
  return (
    <div className="card stack ig-note" style={{ gap: "var(--gap-sm)" }}>
      <strong>First, open this page in {browser}</strong>
      <p className="footnote" style={{ margin: 0 }}>
        You are looking at it inside another app, and most of those cannot add anything to a home
        screen. {how} Or copy the address and paste it into {browser}.
      </p>
      <div><CopyTextButton text={APP_URL} label="Copy the address" /></div>
    </div>
  );
}

function IPhone({ device }: { device: Device | null }) {
  const chrome = device === "ios-other";
  return (
    <div className="stack" style={{ gap: "var(--pad-lg)" }}>
      {device === "ios-in-app" && (
        <OpenInBrowser browser="Safari" how="Look for a compass, or a menu with “Open in Safari” or “Open in browser”." />
      )}
      <ol className="ig-steps">
        <Step n={1} title="Tap Share" picture={chrome ? (
          <span className="ig-bar"><span className="ig-address">thetape.cc</span><Key><ShareIcon /></Key></span>
        ) : (
          <span className="stack" style={{ gap: 10, width: "100%" }}>
            <span className="ig-bar"><span className="ig-address">thetape.cc</span><Key><Dots /></Key></span>
            <span className="ig-row"><span>Share</span><Key><ShareIcon /></Key></span>
          </span>
        )}>
          {chrome
            ? <p>The square with an arrow pointing up, beside the address.</p>
            : <p>
                The square with an arrow pointing up, at the bottom of Safari. Don&rsquo;t see it? Tap
                the three dots beside the address, then <strong>Share</strong>.
              </p>}
        </Step>
        <Step n={2} title="Tap Add to Home Screen" picture={
          <span className="stack" style={{ gap: 0, width: "100%" }}>
            <span className="ig-row ig-faint"><span>Add Bookmark</span></span>
            <span className="ig-row ig-lit"><span>Add to Home Screen</span><PlusIcon /></span>
            <span className="ig-row ig-faint"><span>Find on Page</span></span>
          </span>
        }>
          <p>Scroll down the list to find it. If it isn&rsquo;t there, tap <strong>View More</strong> or <strong>More</strong>.</p>
        </Step>
        <Step n={3} title="Tap Add" picture={
          <span className="stack" style={{ gap: 10, width: "100%" }}>
            <span className="between"><span className="row" style={{ gap: 10 }}><AppIcon size={34} /><strong>The Tape</strong></span><Key>Add</Key></span>
            <span className="ig-row"><span>Open as Web App</span><span className="ig-switch" /></span>
          </span>
        }>
          <p>In the top corner. If you see <strong>Open as Web App</strong>, leave it on.</p>
        </Step>
        <Step n={4} title="Open it, and sign in once" picture={
          <span className="stack" style={{ gap: 6, alignItems: "center" }}><AppIcon size={56} /><span className="caption">The Tape</span></span>
        }>
          <p>
            An iPhone keeps the app&rsquo;s sign-in apart from Safari&rsquo;s, so if you have an account
            you sign in one more time. We email you a code; type it into the app and it stays signed in.
            Then <Link href="/alerts" style={{ textDecoration: "underline" }}>turn on notifications</Link> for
            the stocks you starred.
          </p>
        </Step>
      </ol>
      {device !== "ios-in-app" && (
        <p className="footnote muted" style={{ margin: 0 }}>
          No <strong>Add to Home Screen</strong> in the list? You may have opened this from Discord, X or
          another app. Open <span className="mono">thetape.cc/app</span> in Safari itself and try again.
        </p>
      )}
    </div>
  );
}

function Android({ device, native, onAdd }: { device: Device | null; native: boolean; onAdd: () => void }) {
  const ready = native && device === "android";
  return (
    <div className="stack" style={{ gap: "var(--pad-lg)" }}>
      {device === "android-in-app" && (
        <OpenInBrowser browser="Chrome" how="Look for three dots, then “Open in Chrome” or “Open in browser”." />
      )}
      {ready && (
        <div className="card stack" style={{ gap: "var(--gap-sm)", alignItems: "flex-start" }}>
          <p style={{ margin: 0 }}>Your phone can do this in one tap.</p>
          <button type="button" className="control primary" onClick={onAdd}>Add the app</button>
        </div>
      )}
      <ol className="ig-steps">
        <Step n={1} title="Tap the three dots" picture={
          <span className="ig-bar"><span className="ig-address">thetape.cc</span><Key><Dots upright /></Key></span>
        }>
          <p>In Chrome, at the top right beside the address.</p>
        </Step>
        <Step n={2} title="Tap Add to Home screen" picture={
          <span className="stack" style={{ gap: 0, width: "100%" }}>
            <span className="ig-row ig-faint"><span>Find in page</span></span>
            <span className="ig-row ig-lit"><span>Add to Home screen</span><PlusIcon /></span>
            <span className="ig-row ig-faint"><span>Desktop site</span></span>
          </span>
        }>
          <p>Some phones call it <strong>Install app</strong>.</p>
        </Step>
        <Step n={3} title="Tap Install" picture={
          <span className="between" style={{ width: "100%" }}><span className="row" style={{ gap: 10 }}><AppIcon size={34} /><strong>The Tape</strong></span><Key>Install</Key></span>
        }>
          <p>The Tape appears with your other apps.</p>
        </Step>
      </ol>
    </div>
  );
}

function Computer({ device, native, onAdd }: { device: Device | null; native: boolean; onAdd: () => void }) {
  return (
    <div className="ig-computer">
      <svg viewBox={`-3 -3 ${APP_QR_SIZE + 6} ${APP_QR_SIZE + 6}`} width={208} height={208} role="img"
           aria-label={`A code to scan with your phone, which opens ${APP_URL}`}
           style={{ background: "#FFFFFF", flex: "none" }}>
        <path d={APP_QR} fill="#000000" />
      </svg>
      <div className="stack" style={{ gap: "var(--gap-md)" }}>
        <h3 style={{ margin: 0 }}>Point your phone&rsquo;s camera at this</h3>
        <p style={{ margin: 0 }}>
          It opens this page on your phone, with the steps for that phone. Or type{" "}
          <span className="mono">thetape.cc/app</span> into its browser.
        </p>
        {native && device === "desktop" && (
          <div className="stack" style={{ gap: "var(--gap-sm)", alignItems: "flex-start" }}>
            <p className="footnote muted" style={{ margin: 0 }}>This browser can also keep The Tape in a window of its own.</p>
            <button type="button" className="control" onClick={onAdd}>Add it to this computer</button>
          </div>
        )}
      </div>
    </div>
  );
}

export function InstallGuide() {
  // The server cannot know the device. An iPhone's steps stand until the
  // browser answers, since that is the phone with no button of its own.
  const [device, setDevice] = useState<Device | null>(null);
  const [tab, setTab] = useState<Tab>("iphone");
  const [native, setNative] = useState(false);
  const [inApp, setInApp] = useState(false);
  const [added, setAdded] = useState(false);

  useEffect(() => {
    const here = thisDevice();
    setDevice(here);
    setTab(tabFor(here));
    setInApp(standalone());
    const sync = () => setNative(canPrompt());
    sync();
    return onInstallable(sync);
  }, []);

  const add = () => { void promptInstall().then((yes) => { if (yes) setAdded(true); }); };

  if (inApp) {
    return (
      <div className="card">
        <p style={{ margin: 0 }}>
          <strong>You&rsquo;re already in the app.</strong> To share it, send{" "}
          <span className="mono">thetape.cc/app</span>, which shows anyone the steps for their phone.
          For news of the stocks you starred, <Link href="/alerts" style={{ textDecoration: "underline" }}>turn on notifications</Link>.
        </p>
      </div>
    );
  }

  return (
    <div className="stack" style={{ gap: "var(--pad-lg)" }}>
      <div className="sx-filters" role="group" aria-label="Your device">
        {TABS.map((t) => (
          <button key={t.key} type="button" aria-pressed={tab === t.key} onClick={() => setTab(t.key)}>{t.label}</button>
        ))}
      </div>
      {added && <p role="status" style={{ margin: 0 }}><strong>Added.</strong> Look for The Tape with your other apps.</p>}
      {tab === "iphone" && <IPhone device={device} />}
      {tab === "android" && <Android device={device} native={native} onAdd={add} />}
      {tab === "computer" && <Computer device={device} native={native} onAdd={add} />}
    </div>
  );
}
