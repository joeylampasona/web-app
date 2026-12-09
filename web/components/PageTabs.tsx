"use client";

import { Children, useEffect, useState } from "react";

/**
 * Tabs for a page that is several lists in a row.
 *
 * The Earnings page was three of them — who reported, priced against
 * realised, the quarters as filed — one under another, and reaching the third
 * meant scrolling past the first two. Each is a tab now. The open tab rides
 * in the address as an anchor (#priced), so one can be linked to, and every
 * panel stays in the page so nothing is fetched again on a switch.
 */
export function PageTabs({ tabs, children }: {
  tabs: { key: string; label: string }[];
  children: React.ReactNode;
}) {
  const [open, setOpen] = useState(tabs[0]?.key);
  useEffect(() => {
    const fromHash = () => {
      const key = window.location.hash.slice(1);
      if (tabs.some((t) => t.key === key)) setOpen(key);
    };
    fromHash();
    window.addEventListener("hashchange", fromHash);
    return () => window.removeEventListener("hashchange", fromHash);
  }, [tabs]);
  const choose = (key: string) => {
    setOpen(key);
    window.history.replaceState(null, "", key === tabs[0]?.key ? window.location.pathname : `#${key}`);
  };
  const panels = Children.toArray(children);
  return (
    <>
      <div className="view-row">
        <div className="view-switch" role="tablist">
          {tabs.map((tab) => (
            <a key={tab.key} role="tab" tabIndex={0} aria-selected={open === tab.key}
               aria-current={open === tab.key ? "page" : undefined}
               onClick={() => choose(tab.key)}
               onKeyDown={(event) => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); choose(tab.key); } }}>
              {tab.label}
            </a>
          ))}
        </div>
      </div>
      {tabs.map((tab, index) => (
        <div key={tab.key} role="tabpanel" hidden={open !== tab.key}>{panels[index]}</div>
      ))}
    </>
  );
}
