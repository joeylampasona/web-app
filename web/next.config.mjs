/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // The pipeline writes the JSON tree; nothing in the web layer queries a
  // database. On Vercel the build script drops it at web/out, which is inside
  // the project root and therefore part of the deployment. Locally it lives at
  // the repository root. Both are traced so the server functions can read it.
  // The share cards are drawn on the server from the stylesheet's colours
  // and from font files beside the code, read by path at request time, so
  // both are named here rather than left to be noticed.
  // The five-tab layout (2026-12): every address the old six-tab site used
  // still answers, with a permanent redirect to where its page now lives.
  // Order matters — the first match wins, so the named pages under /screens
  // sit above the rule that sends any other /screens/x to its screen page.
  async redirects() {
    const moved = [
      ["/market/etfs", "/markets/etfs"], ["/sectors/etfs", "/markets/etfs"],
      ["/market/sectors", "/markets/sectors"], ["/market/rotation", "/markets/sectors/rotation"],
      ["/market/radar", "/markets/sectors/radar"], ["/market/leadership", "/markets/sectors/layers"],
      ["/market/map", "/markets/sectors/map"], ["/market/breadth", "/markets/breadth"],
      ["/market/positioning", "/markets/macro/positioning"], ["/market/seasonals", "/markets/macro/seasonals"],
      ["/market/calendar", "/markets/calendar"], ["/market/news", "/news"],
      ["/market/breakouts", "/stocks/setups"], ["/market/earnings", "/stocks/earnings"],
      ["/market/high-iv", "/stocks/options"], ["/market/gamma", "/stocks/options/gamma"],
      ["/market/options-volume", "/stocks/options/volume"], ["/market/insiders", "/stocks/flows"],
      ["/market/volume", "/stocks/flows/volume"], ["/market/gap-fade", "/stocks/flows/gap-fade"],
      ["/market/record", "/research/record"], ["/market/followthrough", "/research/record/followthrough"],
      ["/market/research", "/research/record/tested"], ["/market/editions", "/research/record/editions"],
      ["/market/editions/:date", "/research/record/editions/:date"],
      ["/screens/screener", "/stocks/screener"], ["/screens/early-leaders", "/stocks/early"],
      ["/screens/forming", "/stocks/setups/forming"], ["/screens/combine", "/stocks/setups/combine"],
      ["/screens/custom", "/stocks/setups/custom"], ["/screens/:screen", "/stocks/setups/:screen"],
      ["/screens", "/stocks/setups"], ["/market", "/markets/etfs"],
      ["/principles", "/research/made"], ["/colophon", "/research/made/edition"], ["/mcp", "/research/made/ai"],
      // A tab's own address opens its first page.
      ["/markets", "/markets/etfs"], ["/stocks", "/stocks/screener"], ["/research", "/sectors"],
      ["/markets/macro", "/markets/macro/positioning"], ["/you", "/watchlist"],
    ];
    return moved.map(([source, destination]) => ({ source, destination, permanent: true }));
  },
  outputFileTracingIncludes: {
    "/**": ["./out/**", "../out/**"],
    "/share/**": ["./assets/fonts/**", "./styles/tokens.css"],
  },
};

export default nextConfig;
