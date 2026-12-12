"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { AskLauncher, openAsk } from "@/components/AskBox";
import { useEffect, useRef } from "react";
import { LEGAL, SITE_NAME, STRAPLINE } from "@/lib/copy";
import { TABS, locate, searchDestinations } from "@/lib/nav";
import { AccountButton } from "./AccountButton";
import { NavIcon } from "./NavIcon";
import { OPEN_SEARCH, SearchPalette } from "./SearchPalette";
import { MarketTape } from "./MarketTape";
import { Tape } from "./Tape";
import { ThemeToggle } from "./ThemeToggle";
import type { TapeData } from "@/lib/tape";

const PAGES = searchDestinations();

/** "Dec 8, 2026", for the line under the Ask box. */
function shortSession(asOf: string): string {
  return new Date(`${asOf}T12:00:00Z`).toLocaleDateString("en-US", {
    month: "short", day: "numeric", year: "numeric", timeZone: "UTC",
  });
}

function dateline(tape: TapeData | null): string | null {
  if (!tape?.asOf) return null;
  return new Date(`${tape.asOf}T12:00:00Z`).toLocaleDateString("en-US", {
    weekday: "long", month: "long", day: "numeric", year: "numeric", timeZone: "UTC",
  });
}

/**
 * The frame every page sits in: a newspaper's front matter.
 *
 * Top to bottom — a dateline strip with the edition switch, the masthead with
 * the search field, the five section tabs, the current section's pages, and
 * the running tape. The two rows of navigation stay at the top of the window
 * while the page scrolls; the masthead above them scrolls away, so a reader
 * half-way down a table has the map and not the wordmark.
 *
 * It replaced a sidebar on wide screens and five sheets on a phone
 * (2026-12). Both showed a section's whole list of links before any page;
 * with a section down to five or six pages the list fits in a row, and
 * a tab can simply go to its first page.
 */
const LAUNCHED = "tape-launched";
/** Where a reader is in the middle of something a restart would lose. */
const MID_TASK = /^\/(auth|settings|api)(\/|$)/;

/**
 * From the home screen, The Tape opens on Today.
 *
 * A phone starts a home-screen app at the address it was installed with and
 * brings it back wherever it was left, so it would open on whichever page was
 * read last, or on the address an older install was given. This sends every
 * start and every return to it, however short the absence, to Today. The one
 * exception is a reader part-way through signing in or paying, who comes back
 * to where that left off. Nothing here runs in a browser tab.
 */
function useStartOnToday() {
  const router = useRouter();
  useEffect(() => {
    const standalone = window.matchMedia("(display-mode: standalone)").matches
      || (window.navigator as Navigator & { standalone?: boolean }).standalone === true;
    if (!standalone) return;
    const today = () => {
      const here = window.location.pathname;
      if (here === "/" || MID_TASK.test(here)) return;
      router.replace("/");
      window.scrollTo(0, 0);
    };
    try {
      if (!window.sessionStorage.getItem(LAUNCHED)) {
        window.sessionStorage.setItem(LAUNCHED, "1");
        today();
      }
    } catch { /* storage refused: the return rule below still applies */ }
    let left = false;
    const seen = () => {
      if (document.visibilityState === "hidden") { left = true; return; }
      if (left) today();
      left = false;
    };
    document.addEventListener("visibilitychange", seen);
    return () => document.removeEventListener("visibilitychange", seen);
  }, [router]);
}

export function Shell({ children, tape, ask }: {
  children: React.ReactNode; tape: TapeData | null;
  /** Whether Ask is switched on. Off, and no part of the frame offers it. */
  ask: boolean;
}) {
  const pathname = usePathname();
  useStartOnToday();
  const { tab: active, page: current } = locate(pathname);
  const date = dateline(tape);
  // On a phone a section's pages run off the edge. The row is moved so the
  // page you are on is in view when you arrive, rather than left where the
  // last page had it with the current one out of sight. Set directly on the
  // row, sideways only, so the page itself is never scrolled by it.
  const pagesRow = useRef<HTMLElement>(null);
  useEffect(() => {
    const row = pagesRow.current;
    const here = row?.querySelector<HTMLElement>('[aria-current="page"]');
    if (!row || !here) return;
    const centre = here.offsetLeft + here.offsetWidth / 2 - row.clientWidth / 2;
    row.scrollLeft = Math.max(0, centre);
  }, [pathname]);

  return (
    <div className="shell">
      <header className="masthead">
        <div className="masthead-date shell-width">
          <span>
            {date ?? STRAPLINE}
            {date && <span className="wide-only"> · After the close · New York</span>}
          </span>
          <ThemeToggle />
        </div>
        <div className="masthead-bar shell-width">
          <Link href="/" className="masthead-mark" aria-label={`${SITE_NAME}, home`}>
            <span aria-hidden className="wordmark-mark"><i /><i /><i /><i /></span>
            <span>
              <span className="wordmark">{SITE_NAME}</span>
              <span className="masthead-strap">{STRAPLINE}</span>
            </span>
          </Link>
          {pathname !== "/search" && (
            <button type="button" className="masthead-search"
                    onClick={() => window.dispatchEvent(new Event(OPEN_SEARCH))}
                    aria-label="Search" title="Search (press /)">
              <NavIcon name="search" size={16} />
              <span>Search a ticker, fund, theme or page</span>
              <kbd className="hide-on-touch">/</kbd>
            </button>
          )}
          {ask && (
            <button type="button" className="masthead-ask" onClick={() => openAsk()}
                    title="Ask a question, answered from tonight's pages" aria-haspopup="dialog">
              <span aria-hidden className="masthead-ask-dot" />Ask
            </button>
          )}
          <AccountButton />
        </div>
      </header>

      <div className="sections">
        <nav className="section-tabs shell-width" aria-label="Sections">
          {TABS.map((tab) => (
            <Link key={tab.key} href={tab.href}
                  aria-current={tab.key === active.key ? "page" : undefined}>
              {tab.label}
            </Link>
          ))}
        </nav>
        {active.pages.length > 0 && (
          <nav className="section-pages" aria-label={active.label} ref={pagesRow}>
            <div className="shell-width">
              {active.pages.filter((page) => ask || page.href !== "/ask").map((page) => (
                <Link key={page.href} href={page.href} title={page.blurb}
                      aria-current={page === current ? "page" : undefined}>
                  {page.label}
                  {page.isNew && <span className="tag-new">new</span>}
                </Link>
              ))}
            </div>
          </nav>
        )}
      </div>

      <MarketTape />
      {tape && <Tape data={tape} />}
      {ask && <AskLauncher session={tape?.asOf ? shortSession(tape.asOf) : null} />}
      <SearchPalette destinations={ask ? PAGES : PAGES.filter((page) => page.href !== "/ask")} ask={ask}
                     disabled={pathname === "/search"} />

      <main>{children}</main>

      <footer className="colophon-foot">
        <div className="shell-width">
          <div className="colophon-foot-head">
            <span className="wordmark">{SITE_NAME}</span>
            <span>Published after every close</span>
            <Link href="/research/made">How it&rsquo;s made</Link>
            <Link href="/research/made/edition">This edition</Link>
            {ask && <Link href="/ask">Ask The Tape</Link>}
            <Link href="/legal">Terms, in full</Link>
          </div>
          {/* The home page carries the disclaimer in full at the foot of its own
              content; every other page gets the short version here. */}
          {pathname !== "/" && <p className="caption dim">{LEGAL}</p>}
        </div>
      </footer>

      <nav aria-label="Sections" className="tabbar">
        {TABS.map((tab) => (
          <Link key={tab.key} href={tab.href}
                aria-current={tab.key === active.key ? "page" : undefined}>
            <NavIcon name={tab.glyph} size={20} />
            <span>{tab.label}</span>
          </Link>
        ))}
      </nav>
    </div>
  );
}
