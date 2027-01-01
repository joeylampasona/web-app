import type { NavIconName } from "@/components/NavIcon";
import sectorIndex from "@/content/sectors/index.json";

/**
 * The site's map: five tabs, and under each a short row of pages.
 *
 * It replaced six tabs and a sidebar of eighty-three links (2026-12). A page
 * that answers one question from several angles — which groups are leading,
 * what are options saying — is one entry here, and its angles are a view
 * switch on the page itself (components/ViewSwitch), not more entries.
 *
 * `also` lists other address prefixes that belong to an entry: a fund page is
 * part of Indexes & ETFs, an industry page part of Sectors & themes. The
 * longest matching prefix wins, so /stocks/setups/forming belongs to Setups
 * while /stocks/NVDA lights the Stocks tab and no page under it.
 */
export interface NavPage {
  href: string;
  label: string;
  blurb: string;
  /** The prefix this entry owns, when it is wider than its own address. */
  match?: string;
  also?: string[];
  /** Other pages reached from this one's view switch, for the search index. */
  views?: { href: string; label: string; blurb: string }[];
  isNew?: boolean;
}
export interface NavTab {
  key: string;
  label: string;
  glyph: NavIconName;
  /** Where the tab itself goes: its first page. */
  href: string;
  /** Prefixes that light the tab when no page under it claims the address. */
  match: string[];
  pages: NavPage[];
}

export const TABS: NavTab[] = [
  { key: "today", label: "Today", glyph: "home", href: "/", match: ["/news"], pages: [] },
  {
    key: "markets", label: "Markets", glyph: "market", href: "/markets/etfs", match: ["/markets"],
    pages: [
      { href: "/markets/etfs", label: "Indexes & ETFs", also: ["/etfs/"],
        blurb: "The indexes and about a hundred funds on one heat map." },
      { href: "/markets/sectors", label: "Sectors & themes", also: ["/industries/", "/themes/"],
        blurb: "Which groups are leading: strongest and weakest, heating and cooling.",
        views: [
          { href: "/markets/sectors/rotation", label: "Rotation", blurb: "Strength now against momentum since last month." },
          { href: "/markets/sectors/radar", label: "Strength radar", blurb: "Growth, small caps, equal weight and every group against the market." },
          { href: "/markets/sectors/layers", label: "Leadership layers", blurb: "Every stock against its own industry." },
          { href: "/markets/sectors/map", label: "The map", blurb: "Every industry sized by market value." },
        ] },
      { href: "/markets/breadth", label: "Breadth", blurb: "How much of the market is participating." },
      { href: "/markets/macro", label: "Macro", isNew: true,
        blurb: "Treasury yields and the curve, the VIX, put/call, and the releases ahead.",
        views: [
          { href: "/markets/macro/positioning", label: "Positioning", blurb: "How hedge funds are positioned in futures, and where stocks are sold short." },
          { href: "/markets/macro/seasonals", label: "Seasonals", blurb: "What each month did, year by year." },
        ] },
      { href: "/markets/calendar", label: "Calendar", blurb: "Earnings, ex-dividends and splits, day by day." },
    ],
  },
  {
    key: "stocks", label: "Stocks", glyph: "screens", href: "/stocks/screener", match: ["/stocks"],
    pages: [
      { href: "/stocks/screener", label: "Screener", blurb: "Every stock, filtered your way, with Market Desk's presets." },
      { href: "/stocks/setups", label: "Setups",
        blurb: "Today's breakouts, the thirteen screens and their stages.",
        views: [
          { href: "/stocks/setups/forming", label: "Forming (all)", blurb: "Every base forming, across every screen, in one list." },
          { href: "/stocks/setups/combine", label: "Combine screens", blurb: "Tick several and see the union." },
          { href: "/stocks/setups/custom", label: "Create your own", blurb: "Move every dial yourself." },
        ] },
      { href: "/stocks/levels", label: "Levels", isNew: true,
        blurb: "Which stocks closed on support, against resistance or inside an open gap, whose RS line leads the price, and which earnings gaps are holding." },
      { href: "/stocks/early", label: "Early leaders",
        blurb: "Stocks and themes showing the signs that came before big runs." },
      { href: "/stocks/earnings", label: "Earnings", blurb: "Priced against realised, and every recent quarter read." },
      { href: "/stocks/options", label: "Options",
        blurb: "Rich options pricing around a dated event.",
        views: [
          { href: "/stocks/options/gamma", label: "Gamma concentration", blurb: "Where the option book anchors the most gamma." },
          { href: "/stocks/options/volume", label: "Options volume", blurb: "Where the day's option trading was large against what was open." },
        ] },
      { href: "/stocks/flows", label: "Flows",
        blurb: "Who is buying and selling: insiders, Congress, hedge funds, the company itself, what it has just filed, and what analysts changed.",
        views: [
          { href: "/stocks/flows/congress", label: "Congress trades", blurb: "Stock trades reported by members of the House." },
          { href: "/stocks/flows/funds", label: "Hedge funds", blurb: "What the tracked funds held, opened and sold last quarter." },
          { href: "/stocks/flows/buybacks", label: "Buybacks", blurb: "Programmes announced, what companies actually spent on their own stock, and when their window to buy opens." },
          { href: "/stocks/flows/filings", label: "Filings worth knowing", blurb: "Red flags, executive changes, offerings, deals, large holders and planned insider sales from SEC filings, and where they line up." },
          { href: "/stocks/flows/analysts", label: "Analyst rating changes", blurb: "Upgrades, downgrades, new coverage and price targets moved, by firm and day." },
          { href: "/stocks/flows/volume", label: "Relative volume", blurb: "Who traded unusually heavily today." },
          { href: "/stocks/flows/gap-fade", label: "Gap fade watch", blurb: "Liquid names that gapped with no news behind the move." },
        ] },
      { href: "/stocks/compare", label: "Compare", isNew: true,
        blurb: "Two to five stocks or funds on one chart, numbers side by side." },
    ],
  },
  {
    key: "research", label: "Research", glyph: "sectors", href: "/sectors", match: ["/research", "/sectors"],
    pages: [
      { href: "/sectors", label: "Sector series",
        blurb: "Every theme, layer by layer, with tonight's moves.",
        views: [
          { href: "/sectors/rotation", label: "Series rotation", blurb: "Every series ranked by its month, against a week ago." },
          { href: "/sectors/earnings", label: "Earnings ahead", blurb: "Series names reporting in the next six weeks." },
          { href: "/sectors/new-listings", label: "New listings", blurb: "IPOs and spin-offs from the last nine months." },
        ] },
      { href: "/research/themes", label: "Emerging themes",
        blurb: "Themes whose stocks are turning up together." },
      { href: "/research/record", label: "Track record",
        blurb: "Each screen's breakouts counted, and which screens are on watch.",
        views: [
          { href: "/research/record/followthrough", label: "Did it work?", blurb: "What happened to the breakouts we showed." },
          { href: "/research/record/tested", label: "What we tested", blurb: "Every question put to real data, with the failures kept." },
          { href: "/research/record/editions", label: "Back issues", blurb: "Each night's read, kept as it was published." },
        ] },
      { href: "/research/made", label: "How it's made",
        blurb: "The rules the site holds itself to, and where each one shows.",
        views: [
          { href: "/research/made/edition", label: "This edition", blurb: "What each source gave tonight, and what is carried over." },
        ] },
    ],
  },
  {
    key: "you", label: "You", glyph: "watchlist", href: "/watchlist", match: ["/watchlist", "/alerts", "/settings", "/signin", "/ask", "/app"],
    pages: [
      { href: "/watchlist", label: "Watchlist", blurb: "Up to 50 tickers, bucketed by stage." },
      { href: "/alerts", label: "Alerts", blurb: "An email when a starred stock closes above its pivot." },
      { href: "/ask", label: "Ask", isNew: true,
        blurb: "Ask a question in your own words and have it answered from tonight's pages." },
      { href: "/settings", label: "Settings", also: ["/signin"], blurb: "Your account, emails and the edition you read in." },
      { href: "/app", label: "Add the app", isNew: true,
        blurb: "Put The Tape on your phone's home screen: the steps for iPhone and Android." },
    ],
  },
];

/** The thirteen screens, in the order the Setups page offers them. */
export const SCREENS: { key: string; title: string; blurb: string; group: string }[] = [
  { group: "Bases", key: "vcp", title: "VCP", blurb: "A leader pauses and the swings tighten." },
  { group: "Bases", key: "blue_sky", title: "Blue sky", blurb: "Resting at the highest price it has ever traded." },
  { group: "Bases", key: "multi_year", title: "Multi-year / deep comeback", blurb: "A lid that has held for a year or more." },
  { group: "Bases", key: "ipo", title: "IPO base", blurb: "A recent listing building its first real base." },
  { group: "Bases", key: "flat_base", title: "Flat base", blurb: "A shallow, level shelf near the highs." },
  { group: "Bases", key: "cup_and_handle", title: "Cup and handle", blurb: "A rounded bottom, then a small pause below the lid." },
  { group: "Trendline shapes", key: "bull_flag", title: "Bull flag", blurb: "A sharp advance, then an orderly pause in it." },
  { group: "Trendline shapes", key: "falling_wedge", title: "Falling wedge", blurb: "Both lines falling, the upper one faster." },
  { group: "Trendline shapes", key: "rising_wedge", title: "Rising wedge", blurb: "Both lines rising, the lower one faster." },
  { group: "Trendline shapes", key: "triangle", title: "Triangle", blurb: "Falling highs against rising or level lows." },
  { group: "Trendline shapes", key: "descending_triangle", title: "Descending triangle", blurb: "Falling highs against a level floor." },
  { group: "Trendline shapes", key: "squeeze", title: "Squeeze", blurb: "Its quietest range in months." },
  { group: "Levels", key: "reclaim", title: "Reclaim", blurb: "Under last week's low, and back above it by the close." },
];

function owns(prefix: string, pathname: string): boolean {
  if (prefix.endsWith("/")) return pathname.startsWith(prefix);
  return pathname === prefix || pathname.startsWith(`${prefix}/`);
}

/** Which tab and page an address belongs to. The longest prefix wins. */
export function locate(pathname: string): { tab: NavTab; page: NavPage | null } {
  if (pathname === "/") return { tab: TABS[0], page: null };
  let best: { tab: NavTab; page: NavPage | null; length: number } | null = null;
  for (const tab of TABS) {
    for (const page of tab.pages) {
      for (const prefix of [page.match ?? page.href, ...(page.also ?? [])]) {
        if (owns(prefix, pathname) && (!best || prefix.length > best.length)) {
          best = { tab, page, length: prefix.length };
        }
      }
    }
    for (const prefix of tab.match) {
      // A tab's own prefix only decides when no page has claimed the address:
      // /stocks/NVDA lights Stocks and no page under it.
      if (owns(prefix, pathname) && (!best || prefix.length > best.length)) {
        best = { tab, page: null, length: prefix.length };
      }
    }
  }
  return best ? { tab: best.tab, page: best.page } : { tab: TABS[0], page: null };
}

export interface SearchDestination { href: string; title: string; blurb: string; section: string }

/** Every page the site has by name, for the search that opens from any page. */
export function searchDestinations(): SearchDestination[] {
  const out: SearchDestination[] = [];
  for (const tab of TABS) {
    for (const page of tab.pages) {
      out.push({ href: page.href, title: page.label, blurb: page.blurb, section: tab.label });
      for (const view of page.views ?? []) {
        out.push({ href: view.href, title: view.label, blurb: view.blurb, section: `${tab.label} › ${page.label}` });
      }
    }
  }
  for (const s of SCREENS) {
    out.push({ href: `/stocks/setups/${s.key}`, title: s.title, blurb: s.blurb, section: "Stocks › Setups" });
  }
  out.push({ href: "/news", title: "In the news", blurb: "Headlines for the names this site follows.", section: "Today" });
  for (const s of sectorIndex as { slug: string; title: string; part: string | null; layers: number }[]) {
    out.push({
      href: `/sectors/${s.slug}`,
      title: s.part ? `${s.title} (${s.part})` : s.title,
      blurb: `${s.layers} layers, established and speculative names in each.`,
      section: "Sector series",
    });
  }
  return out;
}

/**
 * The views of each merged page, in the order its switch shows them. The
 * first is the page's own address. `match` widens an entry to a prefix: any
 * single screen's page is the "By screen" view.
 */
export const VIEWS: Record<string, { href: string; label: string; match?: string }[]> = {
  sectors: [
    { href: "/markets/sectors", label: "Leaders" },
    { href: "/markets/sectors/rotation", label: "Rotation" },
    { href: "/markets/sectors/radar", label: "Radar" },
    { href: "/markets/sectors/layers", label: "Layers" },
    { href: "/markets/sectors/map", label: "Map" },
  ],
  macro: [
    { href: "/markets/macro", label: "Rates and risk" },
    { href: "/markets/macro/positioning", label: "Positioning" },
    { href: "/markets/macro/seasonals", label: "Seasonals" },
  ],
  setups: [
    { href: "/stocks/setups", label: "Breakouts today" },
    { href: "/stocks/setups/forming", label: "Forming" },
    { href: "/stocks/setups/vcp", label: "By screen", match: "/stocks/setups/" },
    { href: "/stocks/setups/combine", label: "Combine" },
    { href: "/stocks/setups/custom", label: "Create your own" },
  ],
  options: [
    { href: "/stocks/options", label: "High IV" },
    { href: "/stocks/options/gamma", label: "Gamma" },
    { href: "/stocks/options/volume", label: "Options volume" },
  ],
  flows: [
    { href: "/stocks/flows", label: "Insiders" },
    { href: "/stocks/flows/congress", label: "Congress" },
    { href: "/stocks/flows/funds", label: "Hedge funds" },
    { href: "/stocks/flows/buybacks", label: "Buybacks" },
    { href: "/stocks/flows/filings", label: "Filings" },
    { href: "/stocks/flows/analysts", label: "Analysts" },
    { href: "/stocks/flows/volume", label: "Unusual volume" },
    { href: "/stocks/flows/gap-fade", label: "Gap fades" },
  ],
  record: [
    { href: "/research/record", label: "The record" },
    { href: "/research/record/followthrough", label: "Did it work?" },
    { href: "/research/record/tested", label: "What we tested" },
    { href: "/research/record/editions", label: "Back issues" },
  ],
  made: [
    { href: "/research/made", label: "Principles" },
    { href: "/research/made/edition", label: "This edition" },
  ],
};
