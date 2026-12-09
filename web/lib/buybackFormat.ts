/** Dollars the way the buyback tables say them: $2.5B, $750M. Shared by a
 *  server page and a client component, so it lives in neither. */
export function buybackDollars(value: number | null | undefined): string {
  if (value == null) return "—";
  const n = Math.abs(value);
  if (n >= 1e9) return `$${(n / 1e9).toFixed(n >= 1e10 ? 0 : 1)}B`;
  if (n >= 1e6) return `$${(n / 1e6).toFixed(0)}M`;
  if (n >= 1e3) return `$${(n / 1e3).toFixed(0)}K`;
  return `$${n.toFixed(0)}`;
}
