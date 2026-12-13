import { PageTabs } from "@/components/PageTabs";
import { DeskBehind } from "@/components/CarriedOver";
import { DataBanner, NoData } from "@/components/DataBanner";
import { EarningsPreview, type PreviewRow } from "@/components/EarningsPreview";
import { EarningsPricedTable } from "@/components/EarningsPricedTable";
import { EarningsReads } from "@/components/EarningsReads";
import { EarningsReported } from "@/components/EarningsReported";
import { MarketCTA } from "@/components/MarketCTA";
import { getEarnings, getMeta, getStock, getUpcoming, hasData } from "@/lib/data";
import { cardMetadata } from "@/lib/cards/metadata";

export function generateMetadata() {
  return cardMetadata({
    title: "Earnings",
    description: "What each reported quarter's numbers say, and what the stock did next.",
    card: "/share/earnings.png",
    version: getMeta()?.as_of,
  });
}

/** Every company the site follows reporting in the next ten days, largest
 *  first, with what its page knows going in. Public figures only: the
 *  subscriber's are read when a card is opened. */
function previews(): PreviewRow[] {
  type Loose = Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any
  const upcoming = (getUpcoming()?.events ?? []) as unknown as Loose[];
  const seen = new Set<string>();
  const rows: PreviewRow[] = [];
  for (const event of upcoming) {
    if (event.type !== "earnings" || event.readthrough || typeof event.days_until !== "number"
        || event.days_until < 0 || event.days_until > 10 || seen.has(event.ticker)) continue;
    const stock = getStock(event.ticker) as unknown as Loose | null;
    if (!stock) continue;
    seen.add(event.ticker);
    const priced = stock.earnings_priced ?? {};
    const moves = stock.earnings_moves ?? {};
    const ratings = stock.forecast?.ratings;
    const ins = stock.insiders;
    const funds = stock.holders;
    const bars = stock.bars ?? [];
    rows.push({
      symbol: stock.symbol, name: stock.name, date: event.date, days: event.days_until,
      confirmed: event.confirmed === "confirmed",
      hour: priced.report_date === event.date ? priced.hour ?? null : null,
      market_cap: stock.market_cap ?? null,
      close: bars.length ? bars[bars.length - 1].close : null,
      rs: stock.rs_rating ?? null,
      setup: stock.primary_setup?.screen ? `${stock.primary_setup.name ?? stock.primary_setup.screen}, ${String(stock.primary_setup.stage ?? "").replace(/_/g, " ")}` : null,
      implied_pct: priced.report_date === event.date && !priced.stale ? priced.implied_pct ?? null
        : (typeof event.priced_move_pct === "number" ? event.priced_move_pct : null),
      moves_count: moves.count ?? null, avg_move_pct: moves.avg_abs_pct ?? null,
      eps: stock.eps_record ? { beats: stock.eps_record.beats ?? 0, misses: stock.eps_record.misses ?? 0,
                                inline: stock.eps_record.inline ?? 0, of: stock.eps_record.of ?? 0 } : null,
      ratings: ratings ? { buy: (ratings.strongBuy ?? 0) + (ratings.buy ?? 0), hold: ratings.hold ?? 0,
                           sell: (ratings.sell ?? 0) + (ratings.strongSell ?? 0) } : null,
      insiders: ins && (ins.buys || ins.sells) ? { buys: ins.buys ?? 0, sells: ins.sells ?? 0, buy_value: ins.buy_value ?? 0,
                                                   sell_value: ins.sell_value ?? 0, window_days: ins.window_days ?? 0 } : null,
      funds: funds && funds.n != null ? { n: funds.n, new: funds.new ?? 0, added: funds.added ?? 0,
                                          trimmed: funds.trimmed ?? 0, sold: funds.sold ?? 0 } : null,
    });
  }
  rows.sort((a, b) => a.days - b.days || (b.market_cap ?? 0) - (a.market_cap ?? 0));
  return rows;
}

export default function EarningsPage() {
  if (!hasData()) return <NoData />;
  const file = getEarnings();
  if (!file) return <NoData />;

  return (
    <div className="page">
      <DataBanner meta={getMeta()} />
      <div className="eyebrow">Stocks · earnings</div>
      <h1>Earnings</h1>
      <DeskBehind meta={getMeta()} />

      {/* Three lists, a tab each. They ran one under another, and the reads
          were a long scroll below the other two. */}
      <PageTabs tabs={[{ key: "coming", label: "Coming up" },
                       { key: "reported", label: "Reported" },
                       { key: "priced", label: "Priced against realised" },
                       { key: "reads", label: "Earnings reads" }]}>
      <section className="stack">
        <div className="section-head">
          <h2>Coming up · what the site has on each going in</h2>
          <p className="footnote muted" style={{ margin: 0 }}>
            Every company the site follows that reports in the next ten days, soonest first and largest
            first within a day: the move options price in beside its usual move after a report, its record
            against estimates, where analysts stand, and what insiders and hedge funds have done.
            Subscribers open a card for the analysts&rsquo; targets, each past reaction and the latest
            rating changes. A description of the record, not a call on the report.
          </p>
        </div>
        <EarningsPreview rows={previews()} />
      </section>

      {/* Read in the browser from the reporters job's note. */}
      <EarningsReported empty={(
        <p className="muted footnote" style={{ margin: 0 }}>
          Nobody on the calendar has reported since the last read. The list fills before the open and
          after the close on a day companies report.
        </p>
      )} />

      <section className="stack">
        <div className="section-head">
          <h2>Priced against realised</h2>
          <p className="footnote muted" style={{ margin: 0 }}>
            For every name reporting this week, the move the options chain
            prices (the at-the-money straddle at the first expiry after the
            report) beside what the name actually did on its last reports. A
            ratio well above one reads rich, well below reads cheap. After the
            report the actual move settles and the tally keeps score of how often
            the priced move held. From Market Desk; an options reading, not a
            call on the stock.
          </p>
        </div>
        {file.priced ? <EarningsPricedTable priced={file.priced} /> : (
          <p className="muted footnote" style={{ margin: 0 }}>
            Market Desk has not sent its priced moves yet.
          </p>
        )}
      </section>

      <section className="stack">
        <div className="section-head">
          <h2>Earnings reads · the quarter as filed</h2>
          <p className="footnote muted" style={{ margin: 0 }}>
            For every company that reported in the last {file.read_days} days,
            the latest quarter from its 10-Q or 10-K beside the quarter before and
            the same quarter a year earlier: revenue and its change, gross margin
            and its move in points, operating and net income, operating and free
            cash flow, the share count against a year ago, cash and debt. Read by
            Market Desk&rsquo;s fixed rules; nothing here reads the press release.
          </p>
        </div>
        {file.reads.length + file.more.length > 0 ? <EarningsReads file={file} /> : (
          <p className="muted footnote" style={{ margin: 0 }}>
            No reads yet. Each company&rsquo;s quarters are fetched from SEC over the
            nights after it reports.
          </p>
        )}
      </section>
      </PageTabs>
      <MarketCTA />
    </div>
  );
}
