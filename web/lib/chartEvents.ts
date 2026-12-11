import type { Bar, StockFile } from "./types";

/**
 * What happened at a company, as marks on its own chart.
 *
 * The page already lists a stock's earnings dates, insider trades, Congress
 * trades, filings and buybacks, each in its own tab. This sets them on the
 * price, so a reader can see what the stock did the day the 13D landed
 * without holding two tabs in their head.
 *
 * A mark is a date and a letter. It is put on the first session on or after
 * the day it happened, because a filing can be made on a Saturday and a
 * chart has no Saturday. Things of one kind on one day are one mark, with a
 * count in its label: three insiders selling on a Tuesday is one event on a
 * chart this size.
 */
export type ChartEvent = {
  /** The bar it is drawn on. */
  time: string;
  /** The day it happened, when that is not the bar's own day. */
  date: string;
  key: string;
  /** One or two characters, drawn at the bar. */
  letter: string;
  /** What it is, in words, for the list under the chart. */
  label: string;
  tone: "gain" | "warn" | "loss" | "plain";
  /** Above the bar for supply and warnings, below it for buying. */
  above: boolean;
};

/** What each letter stands for, in the order the key lists them. */
export const EVENT_KEY: [string, string][] = [
  ["E", "earnings"], ["I", "insider trade"], ["C", "Congress trade"], ["B", "buyback"],
  ["F", "red flag"], ["X", "senior change"], ["O", "stock sale"], ["N", "notice of sale"],
  ["H", "large holder"], ["D", "deal"], ["G", "government contract"], ["$", "dividend"], ["±", "index"],
];

const MOST = 70;

function dollars(value: number): string {
  if (value >= 1e9) return `$${(value / 1e9).toFixed(1)}B`;
  if (value >= 1e6) return `$${(value / 1e6).toFixed(1)}M`;
  return value >= 1e3 ? `$${Math.round(value / 1e3)}K` : `$${Math.round(value)}`;
}

/** How a filing is marked, by its kind. Null for the rows that are not a
 *  dated event at the company: a cross-reference, a lock-up still ahead. */
function filingMark(kind: string, form?: string | null):
    Pick<ChartEvent, "letter" | "tone" | "above"> | null {
  switch (kind) {
    case "restatement": case "auditor": case "delisting": case "bankruptcy": case "default":
    case "impairment": case "late_filing":
      return { letter: "F", tone: "loss", above: true };
    case "departure": return { letter: "X", tone: "warn", above: true };
    case "appointment": return { letter: "X", tone: "plain", above: true };
    case "offering": return { letter: "O", tone: "warn", above: true };
    case "planned_sale": return { letter: "N", tone: "warn", above: true };
    case "stake": return { letter: "H", tone: form === "13G" ? "plain" : "gain", above: false };
    case "tender": case "tender_response": case "merger_vote": case "proxy_fight":
    case "issuer_tender": case "control": case "acquisition": case "to_be_acquired":
      return { letter: "D", tone: "plain", above: false };
    case "dividend_cut": return { letter: "$", tone: "loss", above: true };
    case "dividend_raise": case "dividend_start": return { letter: "$", tone: "gain", above: false };
    case "contract": return { letter: "G", tone: "gain", above: false };
    case "index_add": return { letter: "±", tone: "gain", above: false };
    case "index_remove": return { letter: "±", tone: "warn", above: true };
    default: return null;
  }
}

export function stockEvents(stock: StockFile, bars: Bar[]): ChartEvent[] {
  if (!bars.length) return [];
  const first = bars[0].time, last = bars[bars.length - 1].time;
  const times = bars.map((b) => b.time);
  /** The first session on or after a day, or null when the chart has none. */
  const snap = (day: string | null | undefined): string | null => {
    if (!day || day > last || day < first) return null;
    // The bars are in date order and a few hundred long; a scan is plenty.
    return times.find((t) => t >= day) ?? null;
  };
  const out = new Map<string, ChartEvent & { count: number; value: number }>();
  const add = (day: string | null | undefined, key: string,
               mark: Pick<ChartEvent, "letter" | "tone" | "above">,
               label: (count: number, value: number) => string, value = 0) => {
    const time = snap(day);
    if (!time || !day) return;
    const id = `${time}|${key}`;
    const held = out.get(id);
    const count = (held?.count ?? 0) + 1;
    const total = (held?.value ?? 0) + value;
    out.set(id, { time, date: day, key, ...mark, label: label(count, total), count, value: total });
  };

  for (const day of stock.reported ?? []) {
    add(day, "earnings", { letter: "E", tone: "plain", above: false }, () => "Reported earnings");
  }
  for (const trade of stock.insiders?.recent ?? []) {
    if (!trade.decision) continue;
    const buy = trade.direction === "buy";
    add(trade.traded_at, buy ? "insider_buy" : "insider_sell",
        { letter: "I", tone: buy ? "gain" : "warn", above: !buy },
        (count, value) => `${count === 1 ? "An insider" : `${count} insider trades:`} `
          + `${buy ? "bought" : "sold"}${value > 0 ? `, ${dollars(value)}` : ""}`,
        trade.value ?? 0);
  }
  for (const trade of stock.congress ?? []) {
    const buy = trade.type === "buy";
    if (!buy && !trade.type.includes("sale") && trade.type !== "sell") continue;
    add(trade.traded, buy ? "congress_buy" : "congress_sell",
        { letter: "C", tone: buy ? "gain" : "warn", above: !buy },
        (count) => `${count === 1 ? "A member of Congress" : `${count} members of Congress`} ${buy ? "bought" : "sold"}`);
  }
  for (const item of stock.buyback?.announced ?? []) {
    add(item.filed, "buyback", { letter: "B", tone: "gain", above: false },
        () => `Buyback announced${item.amount ? `, ${dollars(item.amount)}` : ""}`);
  }
  for (const event of stock.filings ?? []) {
    const mark = filingMark(event.kind, event.form);
    if (mark) add(event.filed, `filing_${event.kind}`, mark, () => event.what);
  }
  return [...out.values()]
    .sort((a, b) => (a.time < b.time ? -1 : a.time > b.time ? 1 : 0))
    .slice(-MOST)
    .map(({ count: _count, value: _value, ...event }) => event);
}
