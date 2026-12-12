"use client";

import { useEffect, useRef, useState } from "react";

/**
 * TradingView's ticker tape: a moving line of prices under the sections.
 *
 * The one part of the site whose numbers are not ours. TradingView serves
 * the prices and holds the licence to show them, which is what makes it
 * free to put on a paid site; the cost is its script in the reader's
 * browser and its mark on the strip. Everything else about a stock is
 * still the nightly's, and the site's own strip below keeps its breadth
 * and the edition's figures.
 *
 * Loaded after the page, so it never holds up the first paint, and drawn
 * again in the night colours when the reader switches.
 */
const SYMBOLS = [
  { proName: "AMEX:SPY", title: "S&P 500 (SPY)" },
  { proName: "NASDAQ:QQQ", title: "Nasdaq 100 (QQQ)" },
  { proName: "AMEX:IWM", title: "Russell 2000 (IWM)" },
  { proName: "AMEX:DIA", title: "Dow (DIA)" },
  { proName: "NASDAQ:SMH", title: "Semis (SMH)" },
  { proName: "AMEX:XLF", title: "Financials (XLF)" },
  { proName: "AMEX:XLE", title: "Energy (XLE)" },
  { proName: "NASDAQ:TLT", title: "Long bonds (TLT)" },
  { proName: "AMEX:GLD", title: "Gold (GLD)" },
];

function currentTheme(): "light" | "dark" {
  return document.documentElement.dataset.theme === "dark" ? "dark" : "light";
}

export function MarketTape() {
  const box = useRef<HTMLDivElement>(null);
  const [theme, setTheme] = useState<"light" | "dark" | null>(null);

  useEffect(() => {
    setTheme(currentTheme());
    // Watched on the page itself, so whatever switches it, the tape follows.
    const watch = new MutationObserver(() => setTheme(currentTheme()));
    watch.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    return () => watch.disconnect();
  }, []);

  useEffect(() => {
    const host = box.current;
    if (!host || !theme) return;
    host.innerHTML = "";
    const widget = document.createElement("div");
    widget.className = "tradingview-widget-container__widget";
    host.appendChild(widget);
    const script = document.createElement("script");
    script.src = "https://s3.tradingview.com/external-embedding/embed-widget-ticker-tape.js";
    script.async = true;
    script.text = JSON.stringify({
      symbols: SYMBOLS,
      showSymbolLogo: false,
      isTransparent: true,
      // One line on a phone. The adaptive and compact layouts both stack
      // three lines a symbol there (85px against 59px for this one).
      displayMode: window.innerWidth < 640 ? "regular" : "adaptive",
      colorTheme: theme,
      locale: "en",
    });
    host.appendChild(script);
    return () => { host.innerHTML = ""; };
  }, [theme]);

  return (
    <div className="market-tape" aria-label="Market prices from TradingView">
      {/* TradingView's own mark, at the right end of the strip, is the credit. */}
      <div className="tradingview-widget-container" ref={box} />
    </div>
  );
}
