import Link from "next/link";

const TABS = [
  { href: "/sectors", label: "The series" },
  { href: "/sectors/rotation", label: "Rotation" },
  { href: "/sectors/earnings", label: "Earnings ahead" },
  { href: "/sectors/new-listings", label: "New listings" },
];

/** The four views of sector research, side by side. */
export function SectorsNav({ active }: { active: string }) {
  return (
    <nav className="sx-tabs" aria-label="Sector research views">
      {TABS.map((t) => (
        <Link key={t.href} href={t.href} className={`sx-tab${t.href === active ? " is-on" : ""}`} aria-current={t.href === active ? "page" : undefined}>
          {t.label}
        </Link>
      ))}
    </nav>
  );
}
