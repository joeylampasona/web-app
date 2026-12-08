import { standingOf, type NameRead, type Returns } from "./sectorShared";
import type { EtfBoard, EtfRow } from "./types";

/**
 * The funds in the shape the sector board draws. A fund has no tier, no
 * clinical stage and no dated event, so those are fixed; everything else is
 * the fund's own reading from market/etfs.json.
 */
export function fundRead(r: EtfRow, groupName: string): NameRead {
  const ret: Returns = r.suspect
    ? { d1: null, w1: null, m1: null, m3: null }
    : { d1: r.d1 ?? null, w1: r.w1 ?? null, m1: r.m1 ?? null, m3: r.m3 ?? null };
  const vs50 = r.suspect ? null : r.vs50 ?? null;
  return {
    symbol: r.symbol, role: r.name, binary: false, tier: "solid",
    layer: groupName, layerSlug: r.group,
    // "untracked" is what the board greys out: a suspect fund shows no figure.
    // A fund too young for a 50-day line still has returns, so it stays live.
    standing: r.suspect ? "untracked" : vs50 == null ? "near" : standingOf(vs50),
    close: r.close, change_pct: ret.d1, sma50: null, vs50,
    event: null, ret, spark: r.suspect ? null : r.spark ?? null,
    rs: r.rs, name: r.name, yield: null,
  };
}

function median(values: (number | null)[]): number | null {
  const v = values.filter((x): x is number => x != null).sort((a, b) => a - b);
  if (!v.length) return null;
  const m = Math.floor(v.length / 2);
  return v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2;
}

export function boardLayers(board: EtfBoard) {
  const layers = board.groups.map((g) => {
    const rows = g.rows.map((r) => fundRead(r, g.name));
    const median_: Returns = {
      d1: median(rows.map((r) => r.ret.d1)), w1: median(rows.map((r) => r.ret.w1)),
      m1: median(rows.map((r) => r.ret.m1)), m3: median(rows.map((r) => r.ret.m3)),
    };
    return { slug: g.slug, name: g.name, style: "", href: `/markets/etfs#${g.slug}`, median: median_, rows };
  });
  const seen = new Set<string>();
  const rows = layers.flatMap((l) => l.rows).filter((r) => (seen.has(r.symbol) ? false : (seen.add(r.symbol), true)));
  return { layers, rows };
}
