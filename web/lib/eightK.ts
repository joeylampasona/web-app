/**
 * 8-K filings from the Market Desk, item by item.
 *
 * The desk writes one row per filing. Its `reason` is `8K_` plus the highest
 * item number the filing carries, and `detail` lists every notable item,
 * comma-joined ("4.02,5.02"). The highest number is not the most important
 * item: a restatement filed beside an executive change reads `8K_5.02`, and a
 * label built from `reason` alone said "A director or officer changed" and
 * hid the restatement. So the items are read from `detail`, and the two that
 * matter most come first.
 *
 * Since 2026-12-05 the desk also keeps the item row for 4.01 and 4.02 when the
 * filing tripped a red-flag keyword, which it used to replace. Before that,
 * those two only ever appeared as a bare "red flag".
 */

const NAMES: Record<string, string> = {
  "4.02": "Said past results can't be relied on",
  "4.01": "Changed its auditor",
  "1.01": "Entered a material agreement",
  "2.02": "Reported results",
  "5.02": "A director or officer changed",
  "8.01": "Other material event",
};

/** An auditor change and a non-reliance notice: the filings a reader most
 *  needs to see, and the ones that get the warning colour. */
export const SERIOUS_ITEMS: ReadonlySet<string> = new Set(["4.02", "4.01"]);

const FIRST = ["4.02", "4.01"];

/** Every item the filing carries, most serious first, then in number order.
 *  Null when the row is not an 8-K item row. */
export function eightKItems(reason: string, detail: string | null | undefined): string[] | null {
  const own = /^8K_(.+)$/.exec(reason);
  if (!own) return null;
  const found = new Set((detail ?? "").match(/\b\d{1,2}\.\d{2}\b/g) ?? []);
  found.add(own[1]);
  return [...found].sort((a, b) => {
    const ra = FIRST.indexOf(a), rb = FIRST.indexOf(b);
    if (ra !== rb) return (ra < 0 ? FIRST.length : ra) - (rb < 0 ? FIRST.length : rb);
    return Number(a) - Number(b);
  });
}

export function eightKName(item: string): string {
  return NAMES[item] ?? `8-K item ${item}`;
}

/** The label for an 8-K row: each item named, most serious first. */
export function eightKLabel(items: string[]): string {
  return items.map(eightKName).join(" · ");
}

export function eightKSerious(items: string[] | null): boolean {
  return !!items && items.some((i) => SERIOUS_ITEMS.has(i));
}
