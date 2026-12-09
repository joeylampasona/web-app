/**
 * A tiny diagram of the shape each screen looks for.
 *
 * Drawn rather than lettered, and drawn to be the actual structure rather than
 * a generic chart squiggle: the VCP glyph really does have a decaying
 * amplitude, the cup really is a rounded bottom with a shallower handle after
 * it, the flat base really is level before it lifts. Someone who has not read
 * the blurb should be able to guess which is which, and someone who has should
 * find the picture agrees with it.
 *
 * Stroke is currentColor so the glyph takes the colour of whatever text it sits
 * beside, which keeps it muted next to a description and legible on both
 * themes without a second set of values.
 */
const SIZE = 24;

function Frame({ children, label, size = SIZE }: {
  children: React.ReactNode; label: string; size?: number;
}) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      // Drawn large at the head of a screen's page, the same 24-unit art
      // needs a finer line or it reads as a blot.
      strokeWidth={size > 48 ? 0.9 : 1.4}
      strokeLinecap="round"
      strokeLinejoin="round"
      role="img"
      aria-label={label}
      style={{ flexShrink: 0, opacity: 0.85 }}
    >
      {children}
    </svg>
  );
}

const GLYPHS: Record<string, { label: string; art: React.ReactNode }> = {
  "/stocks/setups/vcp": {
    label: "Contractions getting smaller",
    // Each swing half the last. That decay is the pattern.
    art: (
      <>
        <path d="M2 6 L5 18 L8 8 L11 15 L14 10 L16 13.5 L18 11.5 L19.5 12.6" />
        <path d="M19.5 12.6 L22 7" strokeDasharray="2 1.6" />
      </>
    ),
  },
  "/stocks/setups/blue_sky": {
    // No overhead supply: the lid is behind it, not above it.
    label: "Above every prior price",
    art: (
      <>
        <path d="M2 17 L7 14 L11 15 L15 9 L19 5" />
        <path d="M2 8.5 L11 8.5" strokeDasharray="2 1.6" opacity={0.55} />
        <circle cx="19" cy="5" r="1.6" fill="currentColor" stroke="none" />
      </>
    ),
  },
  "/stocks/setups/multi_year": {
    // A lid that has held for years, approached again from far below. Drawn
    // angular on purpose: a smooth bowl here is the cup-and-handle glyph, and
    // at 24px the two were indistinguishable. The decline is a sharp break, the
    // trough is long and flat, the return is one straight climb.
    label: "A long lid, approached again",
    art: (
      <>
        <path d="M1.5 5.5 L22.5 5.5" strokeDasharray="2.5 2" />
        <path d="M2 7.5 L7 20 L13.5 19.5 L22 8" />
      </>
    ),
  },
  "/stocks/setups/ipo": {
    // Short history: nothing to the left of the listing.
    art: (
      <>
        <path d="M8 3 L8 21" strokeDasharray="2 1.8" opacity={0.6} />
        <path d="M9.5 15 L12 9 L14.5 13 L17 11.5 L19 12.5 L21.5 7" />
      </>
    ),
    label: "A recent listing's first base",
  },
  "/stocks/setups/flat_base": {
    // Level, then it lifts. The blurb's own description.
    art: (
      <>
        <path d="M2 14 L14 14" strokeDasharray="2.5 2" />
        <path d="M14 14 L21 7" />
        <path d="M16.5 7 L21 7 L21 11.5" />
      </>
    ),
    label: "A level shelf, then a lift",
  },
  "/stocks/setups/cup_and_handle": {
    // Rounded bottom, then a shallower pause under the same lid.
    art: (
      <>
        <path d="M3 5 C3 16, 13 16, 13 5" />
        <path d="M13 5 L13 9 C13 13, 18 13, 18 9 L18 6" />
        <path d="M18 6 L21.5 3.5" />
      </>
    ),
    label: "A rounded bottom, then a small pause",
  },
  "/stocks/setups/bull_flag": {
    label: "A sharp rise, then a short drift down",
    // The pole does the talking: steep, then a small tilted pause.
    art: (
      <>
        <path d="M3 20 L10 5" />
        <path d="M10 6.5 L17 9 L17 14.5 L10 12 Z" />
        <path d="M17 11.5 L21.5 9.5" strokeDasharray="2 1.6" />
      </>
    ),
  },
  "/stocks/setups/falling_wedge": {
    label: "Both lines falling, the upper one faster",
    art: (
      <>
        <path d="M2.5 4 L21 15" />
        <path d="M2.5 13 L21 17" />
      </>
    ),
  },
  "/stocks/setups/rising_wedge": {
    label: "Both lines rising, the lower one faster",
    art: (
      <>
        <path d="M2.5 20 L21 9" />
        <path d="M2.5 11 L21 7" />
      </>
    ),
  },
  "/stocks/setups/triangle": {
    label: "Falling highs against rising or level lows",
    art: (
      <>
        <path d="M2.5 5 L21 12" />
        <path d="M2.5 19 L21 12" />
      </>
    ),
  },
  "/stocks/setups/descending_triangle": {
    label: "Falling highs against a level floor",
    art: (
      <>
        <path d="M2.5 5 L21 17" />
        <path d="M2.5 17.5 L21 17.5" />
      </>
    ),
  },
  "/stocks/setups/squeeze": {
    label: "The range at its quietest in months",
    // Wide, then pinched: the compression is the whole idea.
    art: (
      <>
        <path d="M2.5 3.5 L10 9 L21 11" />
        <path d="M2.5 20.5 L10 15 L21 13" />
      </>
    ),
  },
  "/stocks/setups/reclaim": {
    label: "Under last week's low, then back above it",
    // A floor, a dip through it, and the close back over: the V is the idea.
    art: (
      <>
        <path d="M2.5 13 L21 13" strokeDasharray="2.5 2" />
        <path d="M3.5 6 L8 10.5 L12 18.5 L16 11 L20.5 6.5" />
      </>
    ),
  },
  // ---- market pages. Same rule as the screens above: draw the idea, not a
  // generic chart squiggle, and keep each one distinguishable from its
  // neighbours at 24px.
  "/stocks/setups": {
    label: "Price clearing a level",
    art: (
      <>
        <path d="M2 15 L21 15" strokeDasharray="2.5 2" />
        <path d="M5 20 L10 16 L14 11 L20 5" />
        <path d="M15 5 L20 5 L20 10" />
      </>
    ),
  },
  "/news": {
    label: "Headlines",
    art: (
      <>
        <path d="M3.5 5 L20.5 5 L20.5 19 L3.5 19 Z" />
        <path d="M6.5 9 L13 9" />
        <path d="M6.5 12.5 L17.5 12.5" opacity={0.7} />
        <path d="M6.5 15.5 L15 15.5" opacity={0.7} />
      </>
    ),
  },
  "/markets/calendar": {
    label: "Dated events",
    art: (
      <>
        <path d="M3.5 6 L20.5 6 L20.5 20 L3.5 20 Z" />
        <path d="M3.5 10 L20.5 10" />
        <path d="M8 3.5 L8 6.5" />
        <path d="M16 3.5 L16 6.5" />
        <circle cx="12" cy="15" r="1.7" fill="currentColor" stroke="none" />
      </>
    ),
  },
  "/research/record/followthrough": {
    label: "What happened afterwards",
    // One path forked: the same breakout, two outcomes.
    art: (
      <>
        <path d="M2.5 13 L10 13" />
        <path d="M10 13 L21 6" />
        <path d="M10 13 L21 19" strokeDasharray="2.5 2" opacity={0.65} />
        <circle cx="10" cy="13" r="1.6" fill="currentColor" stroke="none" />
      </>
    ),
  },
  "/research/record": {
    label: "The record",
    // A tally: four strokes and the one that crosses them.
    art: (
      <>
        <path d="M5 5.5 L5 18.5" />
        <path d="M9.5 5.5 L9.5 18.5" />
        <path d="M14 5.5 L14 18.5" />
        <path d="M18.5 5.5 L18.5 18.5" />
        <path d="M2.5 16 L21 8" opacity={0.7} />
      </>
    ),
  },
  "/research/record/tested": {
    label: "What we tested",
    // A ledger page: entries, one struck through.
    art: (
      <>
        <path d="M4.5 3.5 L19.5 3.5 L19.5 20.5 L4.5 20.5 Z" />
        <path d="M8 3.5 L8 20.5" opacity={0.6} />
        <path d="M10.5 8.5 L17 8.5" />
        <path d="M10.5 12.5 L17 12.5" strokeDasharray="2.5 2" opacity={0.7} />
        <path d="M10.5 16.5 L15 16.5" />
      </>
    ),
  },
  "/research/record/editions": {
    label: "Earlier editions",
    // A stack of pages, the top one ruled.
    art: (
      <>
        <path d="M7 3.5 L20.5 3.5 L20.5 17" opacity={0.6} />
        <path d="M3.5 7 L17 7 L17 20.5 L3.5 20.5 Z" />
        <path d="M6.5 11 L14 11" />
        <path d="M6.5 14.5 L12 14.5" opacity={0.7} />
      </>
    ),
  },
  "/markets/breadth": {
    label: "How much is participating",
    art: (
      <>
        <path d="M4 20 L4 12" />
        <path d="M8.7 20 L8.7 7" />
        <path d="M13.3 20 L13.3 14" />
        <path d="M18 20 L18 9.5" />
        <path d="M2 20 L21.5 20" opacity={0.6} />
      </>
    ),
  },
  "/markets/sectors/rotation": {
    label: "Strength against momentum",
    art: (
      <>
        <path d="M12 3 L12 21" opacity={0.45} />
        <path d="M3 12 L21 12" opacity={0.45} />
        <path d="M6 17 C10 16, 14 13, 18 7" />
        <circle cx="18" cy="7" r="1.7" fill="currentColor" stroke="none" />
      </>
    ),
  },
  "/stocks/earnings": {
    label: "A quarter against the one before",
    art: (
      <>
        <path d="M3 20 L21 20" opacity={0.6} />
        <path d="M6 20 L6 14" />
        <path d="M10 20 L10 11" />
        <path d="M14 20 L14 12" />
        <path d="M18 20 L18 7" />
        <path d="M15.5 4.5 L18 3 L20.5 4.5" opacity={0.6} />
      </>
    ),
  },
  "/stocks/screener": {
    label: "A table being filtered",
    // A funnel over rows: everything in, a few out.
    art: (
      <>
        <path d="M3.5 4.5 H20.5 L14 12 V19.5 L10 17.5 V12 Z" />
      </>
    ),
  },
  "/stocks/early": {
    label: "A line turning up early",
    // A long flat line, then a turn, with the point marked where it began.
    art: (
      <>
        <path d="M3 17 C7 17 9 18 12 16 C15 14 17 9 21 5" />
        <circle cx="12" cy="16" r="1.8" fill="currentColor" stroke="none" />
        <path d="M3 20.5 H21" opacity={0.4} />
      </>
    ),
  },
  // ---- Sectors tab ------------------------------------------------------
  "/markets/etfs": {
    label: "Funds on a heat map",
    art: (
      <>
        <rect x="3.5" y="3.5" width="7" height="7" />
        <rect x="13.5" y="3.5" width="7" height="7" opacity={0.5} />
        <rect x="3.5" y="13.5" width="7" height="7" opacity={0.5} />
        <rect x="13.5" y="13.5" width="7" height="7" fill="currentColor" stroke="none" opacity={0.85} />
      </>
    ),
  },
  "/sectors": {
    label: "A theme in layers",
    art: (
      <>
        <path d="M12 3.5 L20.5 8 L12 12.5 L3.5 8 Z" />
        <path d="M3.5 12 L12 16.5 L20.5 12" opacity={0.7} />
        <path d="M3.5 16 L12 20.5 L20.5 16" opacity={0.45} />
      </>
    ),
  },
  "/sectors/cybersecurity": {
    label: "A shield",
    art: (
      <>
        <path d="M12 3 L19.5 6 V11.5 C19.5 16 16.2 19.3 12 21 C7.8 19.3 4.5 16 4.5 11.5 V6 Z" />
        <circle cx="12" cy="11" r="1.8" />
        <path d="M12 12.8 V15.5" />
      </>
    ),
  },
  "/sectors/nuclear-energy": {
    label: "An atom",
    art: (
      <>
        <circle cx="12" cy="12" r="1.6" fill="currentColor" stroke="none" />
        <ellipse cx="12" cy="12" rx="9" ry="3.6" />
        <ellipse cx="12" cy="12" rx="9" ry="3.6" transform="rotate(60 12 12)" opacity={0.7} />
        <ellipse cx="12" cy="12" rx="9" ry="3.6" transform="rotate(-60 12 12)" opacity={0.7} />
      </>
    ),
  },
  "/sectors/biotech": {
    label: "A double helix",
    art: (
      <>
        <path d="M7 3 C7 8 17 8 17 12 C17 16 7 16 7 21" />
        <path d="M17 3 C17 8 7 8 7 12 C7 16 17 16 17 21" opacity={0.6} />
        <path d="M8.5 5.5 H15.5 M8.5 18.5 H15.5" opacity={0.6} />
      </>
    ),
  },
  "/sectors/ai-silicon": {
    label: "A chip",
    art: (
      <>
        <rect x="6.5" y="6.5" width="11" height="11" />
        <rect x="9.5" y="9.5" width="5" height="5" opacity={0.6} />
        <path d="M9.5 3 V6.5 M14.5 3 V6.5 M9.5 17.5 V21 M14.5 17.5 V21 M3 9.5 H6.5 M3 14.5 H6.5 M17.5 9.5 H21 M17.5 14.5 H21" />
      </>
    ),
  },
  "/sectors/ai-connectivity": {
    label: "Light through a fibre",
    art: (
      <>
        <circle cx="4.5" cy="12" r="2" />
        <circle cx="19.5" cy="12" r="2" />
        <path d="M6.5 12 C9 7 10.5 17 12 12 C13.5 7 15 17 17.5 12" />
      </>
    ),
  },
  "/sectors/ai-data-centers": {
    label: "A server rack",
    art: (
      <>
        <rect x="5" y="3.5" width="14" height="5" />
        <rect x="5" y="9.5" width="14" height="5" />
        <rect x="5" y="15.5" width="14" height="5" />
        <path d="M8 6 H8.01 M8 12 H8.01 M8 18 H8.01" strokeWidth={2.4} />
        <path d="M12 6 H16 M12 12 H16 M12 18 H16" opacity={0.6} />
      </>
    ),
  },
  "/sectors/ai-platforms": {
    label: "A robot",
    art: (
      <>
        <rect x="5" y="8" width="14" height="10" rx="2" />
        <circle cx="9.5" cy="13" r="1.3" />
        <circle cx="14.5" cy="13" r="1.3" />
        <path d="M12 8 V4.5 M3 12 V14.5 M21 12 V14.5" />
        <circle cx="12" cy="4" r="0.9" fill="currentColor" stroke="none" />
      </>
    ),
  },
  "/sectors/defense-space": {
    label: "A rocket",
    art: (
      <>
        <path d="M12 2.5 C15.5 5.5 16.5 10 15.5 15 H8.5 C7.5 10 8.5 5.5 12 2.5 Z" />
        <circle cx="12" cy="9" r="1.6" />
        <path d="M8.5 15 L5.5 18.5 L8.5 18 M15.5 15 L18.5 18.5 L15.5 18" />
        <path d="M10.5 18 L12 21.5 L13.5 18" opacity={0.6} />
      </>
    ),
  },
  "/sectors/quantum": {
    label: "A qubit's sphere",
    art: (
      <>
        <circle cx="12" cy="12" r="8.5" />
        <ellipse cx="12" cy="12" rx="8.5" ry="3" opacity={0.55} />
        <path d="M12 12 L16.5 5.5" />
        <circle cx="16.5" cy="5.5" r="1.2" fill="currentColor" stroke="none" />
      </>
    ),
  },
  "/sectors/crypto": {
    label: "A coin",
    art: (
      <>
        <circle cx="12" cy="12" r="8.5" />
        <path d="M10 7.5 V16.5 M10 7.5 H13.2 C15.5 7.5 15.5 11.6 13.2 11.6 H10 M10 11.6 H13.8 C16.3 11.6 16.3 16.5 13.8 16.5 H10" />
        <path d="M11.2 6 V7.5 M11.2 16.5 V18" opacity={0.7} />
      </>
    ),
  },
  "/sectors/critical-minerals": {
    label: "A crystal",
    art: (
      <>
        <path d="M7 4 H17 L21 9.5 L12 20.5 L3 9.5 Z" />
        <path d="M3 9.5 H21 M9 4 L7.5 9.5 L12 20.5 L16.5 9.5 L15 4" opacity={0.55} />
      </>
    ),
  },
  "/sectors/medtech": {
    label: "A heartbeat",
    art: (
      <>
        <path d="M3 12.5 H7.5 L9.5 8 L12.5 17 L14.5 12.5 H21" />
        <rect x="3.5" y="4" width="17" height="16" rx="2" opacity={0.45} />
      </>
    ),
  },
  "/sectors/industrials": {
    label: "A factory",
    art: (
      <>
        <path d="M3 20.5 V11 L8 14 V11 L13 14 V11 L18 14 V5 H21 V20.5 Z" />
        <path d="M6 17.5 H8 M10.5 17.5 H12.5 M15 17.5 H17" opacity={0.6} />
      </>
    ),
  },
  "/sectors/housing": {
    label: "A house",
    art: (
      <>
        <path d="M3.5 11 L12 4 L20.5 11" />
        <path d="M5.5 9.5 V20 H18.5 V9.5" />
        <path d="M10 20 V14.5 H14 V20" opacity={0.7} />
      </>
    ),
  },
  "/sectors/fintech-banks": {
    label: "A bank",
    art: (
      <>
        <path d="M3 9 L12 4 L21 9 Z" />
        <path d="M5.5 11 V17 M10 11 V17 M14 11 V17 M18.5 11 V17" />
        <path d="M3.5 20 H20.5" />
      </>
    ),
  },
  "/sectors/oil-gas": {
    label: "A drop of oil",
    art: (
      <>
        <path d="M12 3 C12 3 5.5 10.5 5.5 14.5 A6.5 6.5 0 0 0 18.5 14.5 C18.5 10.5 12 3 12 3 Z" />
        <path d="M9 15 A3 3 0 0 0 12 18" opacity={0.6} />
      </>
    ),
  },
  "/sectors/dividend-stocks": {
    label: "A stack of coins",
    art: (
      <>
        <ellipse cx="12" cy="6" rx="7" ry="2.5" />
        <path d="M5 6 V10 C5 11.4 8.1 12.5 12 12.5 C15.9 12.5 19 11.4 19 10 V6" opacity={0.75} />
        <path d="M5 10 V14 C5 15.4 8.1 16.5 12 16.5 C15.9 16.5 19 15.4 19 14 V10" opacity={0.6} />
        <path d="M5 14 V18 C5 19.4 8.1 20.5 12 20.5 C15.9 20.5 19 19.4 19 18 V14" opacity={0.45} />
      </>
    ),
  },
  "/sectors/software": {
    label: "A code window",
    art: (
      <>
        <rect x="3.5" y="5" width="17" height="14" rx="1.5" />
        <path d="M3.5 8.5 H20.5" opacity={0.6} />
        <path d="M9.5 12 L7 14.25 L9.5 16.5 M14.5 12 L17 14.25 L14.5 16.5" />
      </>
    ),
  },
  "/sectors/consumer-internet": {
    label: "A shopping cart",
    art: (
      <>
        <path d="M3 4.5 H5.5 L8 15.5 H18 L20 8 H6.5" />
        <circle cx="9" cy="19" r="1.4" />
        <circle cx="17" cy="19" r="1.4" />
      </>
    ),
  },
  "/sectors/travel-leisure": {
    label: "A plane",
    art: (
      <>
        <path d="M3 13.5 L21 6.5 L17.5 17.5 L12.5 14 Z" />
        <path d="M12.5 14 L11 19 L9.5 15" opacity={0.6} />
      </>
    ),
  },
  "/sectors/media-gaming": {
    label: "A play button",
    art: (
      <>
        <rect x="3.5" y="5.5" width="17" height="13" rx="2" />
        <path d="M10 9.5 L15 12 L10 14.5 Z" />
      </>
    ),
  },
  "/sectors/autos-evs": {
    label: "A car",
    art: (
      <>
        <path d="M4 15.5 V12.5 L6.5 8 H17.5 L20 12.5 V15.5 Z" />
        <path d="M4 12.5 H20" opacity={0.6} />
        <circle cx="8" cy="16.5" r="1.6" />
        <circle cx="16" cy="16.5" r="1.6" />
      </>
    ),
  },
  "/sectors/brands-restaurants": {
    label: "A shopping bag",
    art: (
      <>
        <path d="M5.5 8 H18.5 L17.5 20 H6.5 Z" />
        <path d="M9 10 V6.5 A3 3 0 0 1 15 6.5 V10" opacity={0.7} />
      </>
    ),
  },
  "/sectors/obesity-glp1": {
    label: "A pen injector",
    art: (
      <>
        <rect x="9.5" y="3.5" width="5" height="13" rx="1.2" />
        <path d="M12 16.5 V20.5" />
        <path d="M9.5 8 H14.5" opacity={0.6} />
      </>
    ),
  },
  "/sectors/china-em-adrs": {
    label: "A globe",
    art: (
      <>
        <circle cx="12" cy="12" r="8.5" />
        <path d="M3.5 12 H20.5" opacity={0.6} />
        <path d="M12 3.5 C9 6.5 9 17.5 12 20.5 C15 17.5 15 6.5 12 3.5 Z" opacity={0.6} />
      </>
    ),
  },
  "/sectors/agriculture-food": {
    label: "A stalk of wheat",
    art: (
      <>
        <path d="M12 21 V5" />
        <path d="M12 8 C9.5 7.5 8.5 5.5 8.5 4 C10.5 4.5 12 6 12 8 Z M12 8 C14.5 7.5 15.5 5.5 15.5 4 C13.5 4.5 12 6 12 8 Z" opacity={0.75} />
        <path d="M12 12.5 C9.5 12 8.5 10 8.5 8.5 C10.5 9 12 10.5 12 12.5 Z M12 12.5 C14.5 12 15.5 10 15.5 8.5 C13.5 9 12 10.5 12 12.5 Z" opacity={0.6} />
      </>
    ),
  },
  "/sectors/rotation": {
    label: "Arrows going round",
    art: (
      <>
        <path d="M5 11 A7 7 0 0 1 18 8" />
        <path d="M18 4 V8 H14" />
        <path d="M19 13 A7 7 0 0 1 6 16" />
        <path d="M6 20 V16 H10" />
      </>
    ),
  },
  "/sectors/earnings": {
    label: "A calendar page",
    art: (
      <>
        <rect x="4" y="5.5" width="16" height="15" rx="1.5" />
        <path d="M4 9.5 H20 M8.5 3.5 V7 M15.5 3.5 V7" opacity={0.7} />
        <path d="M8 13.5 H11 M8 17 H14" opacity={0.6} />
      </>
    ),
  },
  "/sectors/new-listings": {
    label: "A bell",
    art: (
      <>
        <path d="M6 16.5 V11 A6 6 0 0 1 18 11 V16.5 L19.5 18 H4.5 Z" />
        <path d="M10 20.5 H14" opacity={0.7} />
      </>
    ),
  },
  "/sectors/healthcare-services": {
    label: "A medical cross",
    art: (
      <>
        <path d="M9.5 4 H14.5 V9.5 H20 V14.5 H14.5 V20 H9.5 V14.5 H4 V9.5 H9.5 Z" />
      </>
    ),
  },
  "/sectors/transportation": {
    label: "A truck",
    art: (
      <>
        <path d="M3 6.5 H14 V16 H3 Z" />
        <path d="M14 9.5 H18 L21 12.5 V16 H14" opacity={0.7} />
        <circle cx="7" cy="17.5" r="1.6" />
        <circle cx="17.5" cy="17.5" r="1.6" />
      </>
    ),
  },
  "/sectors/small-cap-leaders": {
    label: "A sprout",
    art: (
      <>
        <path d="M12 20.5 V11" />
        <path d="M12 12 C12 8 9 6 5 6 C5 10 8 12 12 12 Z" opacity={0.75} />
        <path d="M12 10 C12 6.5 14.5 4 19 4 C19 8 16.5 10 12 10 Z" />
      </>
    ),
  },
  "/sectors/reits": {
    label: "A building",
    art: (
      <>
        <path d="M5 20.5 V5.5 H14 V20.5 M14 10 H19 V20.5" />
        <path d="M8 9 H11 M8 12.5 H11 M8 16 H11 M16 13.5 H17 M16 17 H17" opacity={0.6} />
      </>
    ),
  },
  "/sectors/semicap-equipment": {
    label: "A wafer",
    art: (
      <>
        <circle cx="12" cy="12" r="8.5" />
        <path d="M7.5 9 H16.5 M6.5 12 H17.5 M7.5 15 H16.5 M9 6.5 V17.5 M12 4 V20 M15 6.5 V17.5" opacity={0.5} />
      </>
    ),
  },
  "/sectors/gold-silver-miners": {
    label: "Gold bars",
    art: (
      <>
        <path d="M3.5 19.5 L5.5 14 H11 L13 19.5 Z" />
        <path d="M11 19.5 L13 14 H18.5 L20.5 19.5 Z" opacity={0.75} />
        <path d="M7.5 13.5 L9.5 8 H15 L17 13.5" opacity={0.6} />
      </>
    ),
  },
  "/markets/sectors/radar": {
    label: "Ratios against the market",
    art: (
      <>
        <circle cx="12" cy="12" r="8.5" opacity={0.45} />
        <circle cx="12" cy="12" r="4.5" opacity={0.45} />
        <path d="M12 12 L18 6" />
        <circle cx="16" cy="8" r="1.5" fill="currentColor" stroke="none" />
      </>
    ),
  },
  "/markets/sectors/layers": {
    label: "Stock against its industry",
    art: (
      <>
        <path d="M3 20 L21 20" opacity={0.6} />
        <path d="M6 20 L6 13" />
        <path d="M12 20 L12 8" />
        <path d="M18 20 L18 15" />
        <path d="M9.5 6 L12 3.5 L14.5 6" />
      </>
    ),
  },
  "/markets/sectors": {
    label: "Strongest and weakest groups",
    art: (
      <>
        <path d="M3 7.5 L17 7.5" />
        <path d="M3 12 L20.5 12" />
        <path d="M3 16.5 L10 16.5" />
      </>
    ),
  },
  "/markets/sectors/map": {
    label: "Every industry by size",
    art: (
      <>
        <path d="M3 4.5 L13 4.5 L13 13 L3 13 Z" />
        <path d="M13 4.5 L21 4.5 L21 9.5 L13 9.5 Z" opacity={0.75} />
        <path d="M13 9.5 L21 9.5 L21 19.5 L13 19.5 Z" opacity={0.6} />
        <path d="M3 13 L13 13 L13 19.5 L3 19.5 Z" opacity={0.75} />
      </>
    ),
  },
  "/stocks/options": {
    label: "Rich options pricing",
    // A cone opening around a dated event: uncertainty priced in.
    art: (
      <>
        <path d="M3 12 L11 12" />
        <path d="M11 12 L21 4.5" />
        <path d="M11 12 L21 19.5" />
        <path d="M11 3 L11 21" strokeDasharray="2 1.8" opacity={0.6} />
      </>
    ),
  },
  "/stocks/options/gamma": {
    label: "Gamma by strike",
    // Bars peaking at the money.
    art: (
      <>
        <path d="M4 20 L4 16" />
        <path d="M8 20 L8 11" />
        <path d="M12 20 L12 4.5" />
        <path d="M16 20 L16 10" />
        <path d="M20 20 L20 15" />
      </>
    ),
  },
  "/stocks/options/volume": {
    label: "Option volume against open interest",
    // The day's trading standing over the line of what was already open:
    // two bars under it, one through it.
    art: (
      <>
        <path d="M3 10 L21 10" strokeDasharray="2 1.8" opacity={0.6} />
        <path d="M6 20 L6 14" />
        <path d="M12 20 L12 4.5" />
        <path d="M18 20 L18 13" />
      </>
    ),
  },
  "/stocks/levels": {
    label: "A price that has been tested",
    // A level, and a price coming down to it three times.
    art: (
      <>
        <path d="M3 17 L21 17" strokeDasharray="2 1.8" opacity={0.6} />
        <path d="M3 7 L7 17 L10 9 L13 17 L16 10 L19 16 L21 12" />
      </>
    ),
  },
  "/stocks/flows/analysts": {
    label: "A rating raised",
    // Two rungs and an arrow from the lower to the upper.
    art: (
      <>
        <path d="M4 17 L11 17" />
        <path d="M13 8 L20 8" />
        <path d="M8 15 L16 10" />
        <path d="M13 9.6 L16 10 L15.2 13" />
      </>
    ),
  },
  "/stocks/flows/gap-fade": {
    label: "A gap that gives some back",
    // A close, a gap up to a higher open, and a line drifting back toward it.
    art: (
      <>
        <path d="M3 16 L9 16" />
        <path d="M9 16 L9 6" strokeDasharray="2 1.8" opacity={0.6} />
        <path d="M11 6 L15 9 L21 12" />
      </>
    ),
  },
  "/stocks/flows/volume": {
    label: "Unusual activity",
    art: (
      <>
        <path d="M3 20 L3 15" opacity={0.6} />
        <path d="M7 20 L7 16.5" opacity={0.6} />
        <path d="M11 20 L11 4" />
        <path d="M15 20 L15 15.5" opacity={0.6} />
        <path d="M19 20 L19 17" opacity={0.6} />
      </>
    ),
  },
  "/stocks/flows": {
    label: "Who bought and sold",
    art: (
      <>
        <circle cx="12" cy="8" r="3.4" />
        <path d="M5.5 20 C5.5 15.2, 18.5 15.2, 18.5 20" />
      </>
    ),
  },
  "/markets/macro/positioning": {
    label: "Who is crowded",
    art: (
      <>
        <path d="M3.5 12 L20.5 12" opacity={0.7} />
        <path d="M6 12 L6 7" />
        <path d="M10 12 L10 15.5" />
        <path d="M14 12 L14 5" />
        <path d="M18 12 L18 18.5" />
      </>
    ),
  },
  "/markets/macro/seasonals": {
    label: "Month by month",
    art: (
      <>
        <path d="M3.5 5.5 L20.5 5.5 L20.5 19.5 L3.5 19.5 Z" />
        <path d="M3.5 10.5 L20.5 10.5" opacity={0.7} />
        <path d="M3.5 15 L20.5 15" opacity={0.7} />
        <path d="M9.5 5.5 L9.5 19.5" opacity={0.7} />
        <path d="M15 5.5 L15 19.5" opacity={0.7} />
      </>
    ),
  },
  "/stocks/setups/combine": {
    label: "Several screens at once",
    art: (
      <>
        <circle cx="9.5" cy="12" r="6" opacity={0.8} />
        <circle cx="15.5" cy="12" r="6" opacity={0.8} />
      </>
    ),
  },
  "/stocks/setups/custom": {
    label: "Move every dial yourself",
    art: (
      <>
        <path d="M3 7 L21 7" opacity={0.6} />
        <path d="M3 12 L21 12" opacity={0.6} />
        <path d="M3 17 L21 17" opacity={0.6} />
        <circle cx="8" cy="7" r="2.1" fill="var(--surface-2)" />
        <circle cx="16" cy="12" r="2.1" fill="var(--surface-2)" />
        <circle cx="11" cy="17" r="2.1" fill="var(--surface-2)" />
      </>
    ),
  },
};

/** A sector series added after these were drawn still gets an icon: the
 *  layers glyph of the Sectors tab itself. */
function glyphFor(href: string) {
  return GLYPHS[href] ?? (href.startsWith("/sectors/") ? GLYPHS["/sectors"] : undefined);
}

export function ScreenGlyph({ href, size }: { href: string; size?: number }) {
  const glyph = glyphFor(href);
  if (!glyph) return null;
  return <Frame label={glyph.label} size={size}>{glyph.art}</Frame>;
}

/** The bare drawing, without its frame, for a renderer that sets its own:
 *  the share card draws on a server, where there is no text colour to
 *  inherit and no stylesheet to resolve a variable against. */
export function glyphArt(href: string): React.ReactNode | null {
  return glyphFor(href)?.art ?? null;
}

/** What a destination's glyph depicts, in words, for a caption under it. */
export function glyphLabel(href: string): string | null {
  return glyphFor(href)?.label ?? null;
}

/** Whether a destination has a glyph, so callers can keep alignment consistent. */
export function hasGlyph(href: string): boolean {
  return glyphFor(href) !== undefined;
}

/** Which way a shape screen reads its own level.
 *
 * Mirrors SCREEN_DIRECTION in patterns/detectors.py. Held here as well rather
 * than read from the screen file because the menu is rendered before any
 * screen file is loaded — and the two lists are checked against each other by
 * the pipeline, so they cannot drift silently.
 */
const SHORT_SCREENS = new Set([
  "/stocks/setups/rising_wedge", "/stocks/setups/descending_triangle",
]);
const LONG_SCREENS = new Set([
  "/stocks/setups/bull_flag", "/stocks/setups/falling_wedge", "/stocks/setups/triangle",
  "/stocks/setups/squeeze", "/stocks/setups/reclaim",
]);

/** A small arrow saying which way the screen is read. Only on the seven shape
 *  screens: the six base screens are all long and an arrow on every one of
 *  them would say nothing. */
export function DirectionArrow({ href }: { href: string }) {
  const short = SHORT_SCREENS.has(href);
  if (!short && !LONG_SCREENS.has(href)) return null;
  return (
    <svg
      width={12} height={12} viewBox="0 0 12 12" fill="none"
      stroke={short ? "var(--loss)" : "var(--gain)"}
      strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round"
      role="img"
      aria-label={short ? "read downward" : "read upward"}
      style={{ flexShrink: 0 }}
    >
      {short ? (
        <>
          <path d="M2 3.5 L10 8.5" />
          <path d="M10 5 L10 8.5 L6.5 8.5" />
        </>
      ) : (
        <>
          <path d="M2 8.5 L10 3.5" />
          <path d="M6.5 3.5 L10 3.5 L10 7" />
        </>
      )}
    </svg>
  );
}
