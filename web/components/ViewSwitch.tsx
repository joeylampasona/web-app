"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { VIEWS } from "@/lib/nav";

/**
 * The row of views on a page that answers one question several ways.
 *
 * Each view is its own address, so a view can be linked to, opened in a new
 * tab and prerendered — the switch is a row of links, not client state. An
 * exact address wins over a prefix: /stocks/setups/forming is "Forming", and
 * only an address no view names outright falls to "By screen".
 */
export function ViewSwitch({ set, children }: { set: keyof typeof VIEWS | string; children?: React.ReactNode }) {
  const pathname = usePathname();
  const views = VIEWS[set] ?? [];
  const exact = views.find((v) => v.href === pathname);
  const current = exact ?? views.find((v) => v.match && pathname.startsWith(v.match))
    ?? views.find((v) => pathname.startsWith(`${v.href}/`));
  return (
    <div className="view-row">
      <nav className="view-switch" aria-label="Views">
        {views.map((v) => (
          <Link key={v.href} href={v.href} aria-current={v === current ? "page" : undefined}>{v.label}</Link>
        ))}
      </nav>
      {children}
    </div>
  );
}
