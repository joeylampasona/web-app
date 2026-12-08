"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState } from "react";
import { Drawer } from "vaul";
import { LEGAL, SITE_NAME, TAGLINE } from "@/lib/copy";
import { AccountButton } from "./AccountButton";
import { NavIcon, type NavIconName } from "./NavIcon";
import { OPEN_SEARCH, SearchPalette, type PaletteDestination } from "./SearchPalette";
import { DirectionArrow, ScreenGlyph } from "./ScreenGlyph";
import { Tape } from "./Tape";
import { ThemeToggle } from "./ThemeToggle";
import type { TapeData } from "@/lib/tape";
import sectorIndex from "@/content/sectors/index.json";

interface Destination {
  href: string;
  title: string;
  blurb: string;
  /** A heading drawn above this destination, opening a group that runs to the
   *  next one. Seventeen links in one column was a list to read top to
   *  bottom; three headed groups is one to glance at. */
  group?: string;
}

const TABS: {
  key: string; label: string; glyph: NavIconName; match: string;
  /** Other path prefixes that belong to this tab: a fund page is part of Market. */
  also?: string[];
  href?: string; destinations?: Destination[];
}[] = [
  { key: "home", label: "Today", glyph: "home", match: "/", href: "/" },
  {
    key: "screens", label: "Screens", glyph: "screens", match: "/screens",
    destinations: [
      { href: "/screens/screener", title: "Screener", blurb: "Every stock, filtered your way, with Market Desk's presets." },
      { href: "/screens/early-leaders", title: "Early leaders", blurb: "Stocks and themes showing the signs that came before big runs." },
      { href: "/screens/forming", title: "Forming (all)", blurb: "Every base forming, across every screen, in one list." },
      { group: "Bases", href: "/screens/vcp", title: "VCP", blurb: "A leader pauses and the swings tighten." },
      { href: "/screens/blue_sky", title: "Blue sky", blurb: "Resting at the highest price it has ever traded." },
      { href: "/screens/multi_year", title: "Multi-year / deep comeback", blurb: "A lid that has held for a year or more." },
      { href: "/screens/ipo", title: "IPO base", blurb: "A recent listing building its first real base." },
      { href: "/screens/flat_base", title: "Flat base", blurb: "A shallow, level shelf near the highs." },
      { href: "/screens/cup_and_handle", title: "Cup and handle", blurb: "A rounded bottom, then a small pause below the lid." },
      { group: "Trendline shapes", href: "/screens/bull_flag", title: "Bull flag", blurb: "A sharp advance, then an orderly pause in it." },
      { href: "/screens/falling_wedge", title: "Falling wedge", blurb: "Both lines falling, the upper one faster." },
      { href: "/screens/rising_wedge", title: "Rising wedge", blurb: "Both lines rising, the lower one faster." },
      { href: "/screens/triangle", title: "Triangle", blurb: "Falling highs against rising or level lows." },
      { href: "/screens/descending_triangle", title: "Descending triangle", blurb: "Falling highs against a level floor." },
      { href: "/screens/squeeze", title: "Squeeze", blurb: "Its quietest range in months." },
      { group: "Levels", href: "/screens/reclaim", title: "Reclaim", blurb: "Under last week's low, and back above it by the close." },
      { group: "Your own", href: "/screens/combine", title: "Combine screens", blurb: "Tick several and see the union." },
      { href: "/screens/custom", title: "Create your own", blurb: "Move every dial yourself." },
    ],
  },
  { key: "search", label: "Search", glyph: "search", match: "/search", href: "/search" },
  {
    key: "market", label: "Market", glyph: "market", match: "/market",
    destinations: [
      { group: "The day", href: "/market/breakouts", title: "All breakouts today", blurb: "Every name that cleared its pivot." },
      { href: "/market/news", title: "In the news", blurb: "Headlines for the names this site follows." },
      { href: "/market/calendar", title: "The calendar", blurb: "Earnings, ex-dividends and splits, day by day." },
      { href: "/market/earnings", title: "Earnings", blurb: "Priced against realised, and every recent quarter read." },
      { href: "/market/followthrough", title: "Did it work?", blurb: "What happened to the breakouts we showed." },
      { href: "/market/record", title: "The record", blurb: "Each screen's breakouts counted, and which screens are on watch." },
      { href: "/market/research", title: "What we tested", blurb: "Every question put to real data, with the failures kept." },
      { href: "/market/editions", title: "Back issues", blurb: "Each night's read, kept as it was published." },
      { group: "The structure", href: "/market/breadth", title: "Breadth", blurb: "How much of the market is participating." },
      { href: "/market/rotation", title: "Rotation", blurb: "Strength now against momentum since last month." },
      { href: "/market/sectors", title: "Sector strength", blurb: "Strongest and weakest, heating and cooling." },
      { href: "/market/radar", title: "Strength radar", blurb: "Growth, small caps, equal weight and every group against the market." },
      { href: "/market/leadership", title: "Leadership layers", blurb: "Every stock against its own industry." },
      { href: "/market/map", title: "The map", blurb: "Every industry sized by market value." },
      { group: "Options and flows", href: "/market/high-iv", title: "High IV", blurb: "Rich options pricing around a dated event." },
      { href: "/market/gamma", title: "Gamma concentration", blurb: "Where the option book anchors the most gamma." },
      { href: "/market/options-volume", title: "Options volume", blurb: "Where the day's option trading was large against what was open." },
      { href: "/market/volume", title: "Relative volume", blurb: "Who traded unusually heavily today." },
      { href: "/market/gap-fade", title: "Gap fade watch", blurb: "Liquid names that gapped with no news behind the move." },
      { href: "/market/insiders", title: "Insider activity", blurb: "What officers and directors actually bought and sold." },
      { href: "/market/seasonals", title: "Seasonals", blurb: "What each month did, year by year." },
      { href: "/market/positioning", title: "Positioning", blurb: "How hedge funds are positioned in futures, and where stocks are sold short." },
    ],
  },
  {
    key: "sectors", label: "Sectors", glyph: "sectors", match: "/sectors", also: ["/etfs/"],
    destinations: [
      { href: "/sectors/etfs", title: "Indexes & ETFs", blurb: "The indexes and about a hundred funds on one heat map." },
      { href: "/sectors", title: "All sectors", blurb: "Every theme, layer by layer, with tonight's moves." },
      { href: "/sectors/rotation", title: "Sector rotation", blurb: "Every series ranked by its month, against a week ago." },
      { href: "/sectors/earnings", title: "Earnings ahead", blurb: "Series names reporting in the next six weeks." },
      { href: "/sectors/new-listings", title: "New listings", blurb: "IPOs and spin-offs from the last nine months." },
      ...(sectorIndex as { slug: string; title: string; part: string | null; layers: number }[]).map((s) => ({
        href: `/sectors/${s.slug}`,
        title: s.part ? `${s.title} (${s.part})` : s.title,
        blurb: `${s.layers} layers, established and speculative names in each.`,
      })),
    ],
  },
  {
    key: "watchlist", label: "Watchlist", glyph: "watchlist", match: "/watchlist",
    destinations: [
      { href: "/watchlist", title: "Your watchlist", blurb: "Up to 50 tickers, bucketed by stage." },
    ],
  },
];

/** Every page the menus reach, for the search that opens from any page. */
const PAGES: PaletteDestination[] = [
  ...TABS.flatMap((tab) =>
    (tab.destinations ?? []).map((d) => ({ href: d.href, title: d.title, blurb: d.blurb, section: tab.label }))),
  // Reached from the foot of every page rather than from a menu, so it is
  // listed here by hand or the search would not know it exists.
  { href: "/colophon", title: "How this edition was made",
    blurb: "Colophon: what each source gave tonight, and what is carried over.", section: "About" },
  { href: "/mcp", title: "Ask with your own AI",
    blurb: "Connect Claude, Cursor or any MCP client to these pages with one line.", section: "About" },
  { href: "/principles", title: "How The Tape is made",
    blurb: "The rules the site holds itself to, and where each one shows.", section: "About" },
];

function dateline(tape: TapeData | null): string | null {
  if (!tape?.asOf) return null;
  const day = new Date(`${tape.asOf}T12:00:00Z`);
  const parts = [
    `${day.toLocaleDateString("en-US", { weekday: "long", timeZone: "UTC" })} close`,
    day.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" }),
  ];
  if (tape.universe) parts.push(`${tape.universe.toLocaleString("en-US")} liquid US names`);
  return parts.join(" · ");
}

export function Shell({ children, tape }: { children: React.ReactNode; tape: TapeData | null }) {
  const pathname = usePathname();
  const router = useRouter();
  const [openTab, setOpenTab] = useState<string | null>(null);
  // "/" is a prefix of every path, so the home tab cannot be matched by prefix
  // the way the others are -- it would light up on every page and, being first
  // in the list, would win. It matches exactly and nothing else does.
  const active = pathname === "/"
    ? "home"
    : TABS.find((t) => t.match !== "/" && (pathname.startsWith(t.match)
        || (t.also ?? []).some((p) => pathname.startsWith(p))))?.key ?? "home";

  return (
    <div className="shell">
      <SideNav tabs={TABS} pathname={pathname} active={active} />

      <div style={{ minWidth: 0 }}>
      <header
        style={{
          position: "sticky", top: 0, zIndex: 30,
          background: "var(--surface-0)",
          borderBottom: "3px solid var(--rule)",
          // The viewport is viewportFit: "cover", so the page runs underneath
          // the status bar and the Dynamic Island. Without this the header sits
          // under them and its buttons cannot be tapped at all. The bottom nav
          // has always had the matching inset; the top never did.
          paddingTop: "calc(var(--pad-md) + env(safe-area-inset-top))",
          paddingBottom: "var(--pad-md)",
          paddingLeft: "calc(var(--pad-lg) + env(safe-area-inset-left))",
          paddingRight: "calc(var(--pad-lg) + env(safe-area-inset-right))",
        }}
      >
        <div className="between shell-width">
          {/* The masthead goes home, which is what every reader already expects
              it to do. It pointed at the screens list back when that was the
              landing page. */}
          <Link href="/" className="row" style={{ gap: "var(--gap-sm)" }} aria-label={`${SITE_NAME}, home`}>
            <span aria-hidden className="wordmark-mark" />
            <span className="wordmark">{SITE_NAME.toUpperCase()}</span>
          </Link>
          <div className="dateline masthead-dateline grow" style={{ textAlign: "center" }}>
            {dateline(tape) ?? TAGLINE}
          </div>
          <div className="row" style={{ gap: "var(--gap-sm)" }}>
            {/* A keyboard's way in to search, on the widths that have a
                keyboard. A phone has the search tab under the thumb. */}
            {pathname !== "/search" && (
              <button type="button" className="control footnote masthead-search"
                      onClick={() => window.dispatchEvent(new Event(OPEN_SEARCH))}
                      aria-label="Search" title="Search (press /)">
                <NavIcon name="search" size={15} />
                <span>Search</span>
                <kbd>/</kbd>
              </button>
            )}
            <ThemeToggle />
            {/* Hidden on desktop, where the sidebar footer carries it.
                Drawn rather than typed: U+2699 is emoji-presentation-prone, so
                iOS is free to render it as a colour emoji, a hairline outline
                or nothing at all depending on the font it reaches for. Chromium
                draws it cleanly, which is why testing there did not catch it.
                A path is the same shape on every device. */}
            <Link
              href="/settings"
              className="control footnote settings-gear"
              aria-label="Settings"
              title="Settings"
              // flexShrink: the header is a flex row and the masthead grows,
              // so without this the gear was squeezed to 26px — a target too
              // small to hit reliably, which looks exactly like a button that
              // is not there.
              style={{ minHeight: 36, width: 36, padding: 0, flexShrink: 0 }}
            >
              <NavIcon name="settings" size={17} />
            </Link>
            <AccountButton />
          </div>
        </div>
      </header>
      {tape && <Tape data={tape} />}
      <SearchPalette destinations={PAGES} disabled={pathname === "/search"} />

      <main>{children}</main>

      {/* The home page carries the disclaimer in full, at the bottom of its own
          content. Repeating the short version immediately underneath it stacked
          two disclaimers saying the same thing, so home opts out and every other
          page keeps it. */}
      {pathname !== "/" && (
        <footer
          style={{
            borderTop: "0.5px solid var(--border)",
            padding: "var(--pad-lg)",
            paddingBottom: "var(--page-bottom)",
          }}
        >
          <div className="stack shell-width" style={{ gap: "var(--gap-xs)" }}>
            <p className="caption dim" style={{ margin: 0 }}>{LEGAL}</p>
            <div className="row wrap" style={{ gap: "var(--gap-xs) var(--gap-lg)" }}>
              <Link href="/legal" className="caption dim" style={{ textDecoration: "underline" }}>
                What that means, in full
              </Link>
              <Link href="/principles" className="caption dim" style={{ textDecoration: "underline" }}>
                How The Tape is made
              </Link>
              <Link href="/colophon" className="caption dim" style={{ textDecoration: "underline" }}>
                How this edition was made
              </Link>
              <Link href="/mcp" className="caption dim" style={{ textDecoration: "underline" }}>
                Ask with your own AI
              </Link>
            </div>
          </div>
        </footer>
      )}

      <nav
        aria-label="Primary"
        className="tabbar"
        style={{
          position: "fixed", bottom: 0, left: 0, right: 0, zIndex: 40,
          background: "var(--surface-1)",
          borderTop: "0.5px solid var(--border)",
          // Follows the tab count. It was pinned at 5, so adding a sixth tab
          // silently wrapped it onto a second row.
          display: "grid", gridTemplateColumns: `repeat(${TABS.length}, 1fr)`,
          paddingBottom: "env(safe-area-inset-bottom)",
          paddingLeft: "env(safe-area-inset-left)",
          paddingRight: "env(safe-area-inset-right)",
        }}
      >
        {TABS.map((tab) => {
          // Search gets the raised pill, and sits third of five so the pill is
          // actually on the midpoint. It had drifted to fourth as tabs were
          // added, which left a raised circle sitting off-centre — a shape the
          // eye reads as a mistake rather than as emphasis, because a lifted
          // control in a symmetrical bar is only legible when it is the axis
          // of the symmetry.
          const isRaised = tab.key === "search";
          const isActive = active === tab.key;
          return (
            <button
              key={tab.key}
              type="button"
              aria-current={isActive ? "page" : undefined}
              onClick={() => (tab.href ? router.push(tab.href) : setOpenTab(tab.key))}
              style={{
                minHeight: "var(--h-control)",
                display: "flex", flexDirection: "column", alignItems: "center",
                justifyContent: "center", gap: 2, padding: "var(--gap-sm) 0",
                background: "none", border: "none", cursor: "pointer",
                color: isActive ? "var(--brand-ink)" : "var(--text-muted)",
              }}
            >
              <span
                aria-hidden
                style={
                  isRaised
                    ? {
                        width: 30, height: 30, borderRadius: "var(--radius-pill)",
                        background: "var(--brand)", color: "var(--on-brand)",
                        display: "grid", placeItems: "center", marginTop: -14,
                      }
                    : { display: "grid", placeItems: "center" }
                }
              >
                <NavIcon name={tab.glyph} size={isRaised ? 16 : 19} />
              </span>
              <span className="caption">{tab.label}</span>
            </button>
          );
        })}
      </nav>

      {TABS.filter((t) => t.destinations).map((tab) => (
        <Drawer.Root
          key={tab.key}
          open={openTab === tab.key}
          onOpenChange={(open) => setOpenTab(open ? tab.key : null)}
        >
          <Drawer.Portal>
            <Drawer.Overlay style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.55)" }} />
            {/* Same shape as the stock sheet: a handle that stays put and one
                scrolling pane, so dragging dismisses and scrolling scrolls.
                This list was short enough to get away with it; it is eight
                destinations now and a small phone would have hit the same
                wall. */}
            <Drawer.Content
              style={{
                position: "fixed", bottom: 0, left: 0, right: 0, zIndex: 60,
                background: "var(--surface-2)",
                borderTop: "0.5px solid var(--border-strong)",
                borderRadius: "var(--radius-card) var(--radius-card) 0 0",
                maxHeight: "80vh", overflow: "hidden",
                display: "flex", flexDirection: "column",
              }}
            >
              <div style={{ flexShrink: 0, padding: "var(--pad-lg) var(--pad-lg) 0" }}>
                <div
                  aria-hidden
                  style={{
                    width: 36, height: 4, borderRadius: "var(--radius-pill)",
                    background: "var(--border-stronger)", margin: "0 auto var(--pad-lg)",
                  }}
                />
                <Drawer.Title className="eyebrow">{tab.label}</Drawer.Title>
              </div>
              <div className="stack" style={{
                gap: "var(--gap-sm)", flex: 1, minHeight: 0, overflowY: "auto",
                overscrollBehavior: "contain", WebkitOverflowScrolling: "touch",
                padding: "var(--gap-sm) var(--pad-lg)",
                paddingBottom: "calc(var(--pad-xl) + env(safe-area-inset-bottom))",
              }}>
                {tab.destinations!.flatMap((destination) => [
                  destination.group
                    ? <div key={`g-${destination.group}`} className="nav-group">{destination.group}</div>
                    : null,
                  <Link
                    key={destination.href}
                    href={destination.href}
                    onClick={() => setOpenTab(null)}
                    className="card row"
                    style={{
                      padding: "var(--pad-md) var(--pad-lg)",
                      minHeight: "var(--h-control)", gap: "var(--gap-md)",
                      alignItems: "center",
                    }}
                  >
                    {/* Muted to sit with the blurb rather than compete with
                        the title, which is what the eye should reach first. */}
                    <span style={{ color: "var(--text-muted)", display: "flex" }}>
                      <ScreenGlyph href={destination.href} />
                    </span>
                    <span className="grow">
                      <span className="row" style={{ gap: "var(--gap-xs)",
                                                     alignItems: "center" }}>
                        <span>{destination.title}</span>
                        <DirectionArrow href={destination.href} />
                      </span>
                      <span className="caption dim">{destination.blurb}</span>
                    </span>
                  </Link>,
                ])}
              </div>
            </Drawer.Content>
          </Drawer.Portal>
        </Drawer.Root>
      ))}
      </div>
    </div>
  );
}

/**
 * The same destinations as the tab bar, as a column.
 *
 * A row of thumb-reach tap targets along the bottom edge is the one part of a
 * phone layout that does not translate to a monitor — it is the furthest point
 * from where the eye and the pointer already are. So on a wide screen the tabs
 * become a sidebar and the sheets are not needed at all: there is room to show
 * a section's destinations in place, which is one fewer tap and one fewer thing
 * covering the page.
 *
 * Rendered always and hidden by CSS below 1024px, so there is no width probe in
 * JavaScript and nothing to flash or mismatch on hydration.
 */
function SideNav({ tabs, pathname, active }: {
  tabs: typeof TABS; pathname: string; active: string;
}) {
  // The section you are in is open; opening another closes it.
  const [open, setOpen] = useState<string | null>(null);
  const expanded = open ?? active;

  return (
    <aside className="sidenav" aria-label="Primary">
      {tabs.map((tab) => {
        const isActive = active === tab.key;
        const isOpen = expanded === tab.key && Boolean(tab.destinations);
        const row = (
          <span className="row" style={{ gap: "var(--gap-sm)" }}>
            <span aria-hidden style={{ width: 18, display: "inline-flex" }}><NavIcon name={tab.glyph} size={17} /></span>
            <span>{tab.label}</span>
          </span>
        );
        return (
          <div key={tab.key}>
            {tab.href ? (
              <Link href={tab.href} className="sidenav-item"
                    aria-current={isActive ? "page" : undefined}>
                {row}
              </Link>
            ) : (
              <button type="button" className="sidenav-item" data-active={isActive}
                      aria-expanded={isOpen}
                      onClick={() => setOpen(isOpen ? "" : tab.key)}>
                {row}
              </button>
            )}
            {isOpen && tab.destinations!.flatMap((destination) => [
              destination.group
                ? <div key={`g-${destination.group}`} className="nav-group">{destination.group}</div>
                : null,
              <Link
                key={destination.href}
                href={destination.href}
                className="sidenav-link"
                aria-current={pathname === destination.href ? "page" : undefined}
                title={destination.blurb}
                style={{ display: "flex", alignItems: "center", gap: "var(--gap-sm)" }}
              >
                <span style={{ color: "var(--text-muted)", display: "flex" }}>
                  <ScreenGlyph href={destination.href} />
                </span>
                {destination.title}
                <DirectionArrow href={destination.href} />
              </Link>,
            ])}
          </div>
        );
      })}

      {/* Settings sits at the foot of the sidebar rather than in the tab bar.
          The bar is at six and 53px per cell at 320px; a seventh would cost
          the labels. This is something people open twice a year. */}
      <div style={{ marginTop: "auto", paddingTop: "var(--gap-lg)" }}>
        <Link href="/settings" className="sidenav-item"
              aria-current={pathname === "/settings" ? "page" : undefined}>
          <span className="row" style={{ gap: "var(--gap-sm)" }}>
            <span aria-hidden style={{ width: 18, display: "inline-flex" }}><NavIcon name="settings" size={17} /></span>
            <span>Settings</span>
          </span>
        </Link>
      </div>
    </aside>
  );
}
