import Link from "next/link";
import { CarriedOver, sourcesShort } from "@/components/CarriedOver";
import { DataBanner, NoData } from "@/components/DataBanner";
import { HomeNews } from "@/components/HomeNews";
import { IndexStrip } from "@/components/IndexStrip";
import { AskStrip } from "@/components/AskBox";
import { LeadRead } from "@/components/LeadRead";
import { Movers, type Mover } from "@/components/Movers";
import { ShareRead } from "@/components/ShareRead";
import { StopPress, type PivotCandidate } from "@/components/StopPress";
import { HomeWatchlist } from "@/components/HomeWatchlist";
import { TickerLink } from "@/components/StockDrawer";
import type { WatchRow } from "@/components/WatchlistPanel";
import {
  getAllScreens, getBarcode, getBreadth, getBreakoutDates, getBreakouts, getEtfBoard, getMarketContext, getDiff, getIndexes, getMeta,
  getNews, getRadar, getReleases,
  getSearchIndex, getSectors, getUpcoming, hasData,
} from "@/lib/data";
import { shortDate } from "@/lib/format";
import { readMarket } from "@/lib/marketRead";
import { MarketContext } from "@/components/MarketContext";
import { RecordLine } from "@/components/ScreenRecord";
import { getBuybacks, getFilings, getScreenRecord } from "@/lib/data";
import { buybackDollars } from "@/lib/buybackFormat";
import { ScreensScale } from "@/components/ScreensScale";
import { WeekAhead } from "@/components/WeekAhead";
import { SITE_NAME } from "@/lib/copy";
import { SCREENS } from "@/lib/nav";
import { SectorSeries } from "@/components/SectorSeries";
import { listSectors } from "@/lib/sectors";
import { cardMetadata } from "@/lib/cards/metadata";

/**
 * Home.
 *
 * This used to redirect to the VCP screen, which answered a question nobody
 * arriving had yet. The question a daily reader actually has is "should I be
 * doing anything today, and what?", so the page is ordered by how directly
 * each part answers it: the market's condition, where strength sits, what is
 * dated, then the screens.
 *
 * Every number here is read from files the nightly run already writes. Nothing
 * on this page asked the pipeline for anything new.
 */

// A pasted link to the front page shows the site's banner. It showed
// tonight's read card until 2026-12-08; the owner wants the front page to
// look the same wherever it is shared. The nightly card is still drawn at
// /share/read.png and still goes out with the Discord edition.
export function generateMetadata() {
  return cardMetadata({
    title: `${SITE_NAME} — today`,
    description:
      "Whether the tape is paying for breakouts, what cleared a pivot, and what is dated in the week ahead.",
    card: "/banner-pink-sheet.png",
  });
}

/**
 * Today: the session on one page, for someone who trades.
 *
 * Top to bottom it answers, in the order a trader asks — is the market paying
 * for breakouts (the lead), what is dated this week, where the indexes closed,
 * what moved most, what cleared a pivot, which groups lead, what is being
 * written. Then the reader's own names, and the screens on one scale.
 *
 * It was longer. The leadership layers, the strength matrix and the strongest
 * three each have a page under Markets › Sectors & themes and each said here
 * what that page says better; the home page folded them away on a phone
 * because there were too many of them. They are links now.
 */
const MOVERS = 6;

export default function Home() {
  if (!hasData()) return <NoData />;

  const meta = getMeta();
  const breadth = getBreadth();
  const indexes = getIndexes();
  const read = readMarket(breadth?.cards, indexes?.regime);
  const diff = getDiff();
  const upcoming = getUpcoming();
  const releases = getReleases();
  const news = getNews();
  const radar = getRadar();
  const context = getMarketContext();
  const board = getEtfBoard();

  const cards = breadth?.cards ?? [];

  // Names that crossed a pivot on this session, across every screen.
  const screenBreakouts = [
    ...new Set(
      Object.values(diff?.screens ?? {}).flatMap((s) => s.broke_out_today),
    ),
  ].sort();
  // The lists name only what the public pages show; this is all of them.
  const brokeOutCount = Object.values(diff?.screens ?? {})
    .reduce((sum, s) => sum + (s.broke_out_today_count ?? s.broke_out_today.length), 0);

  const freshInScreens = (meta?.screens ?? []).reduce(
    (sum, screen) => sum + (screen.stages.fresh_breakout ?? 0), 0,
  );

  // One pass over the screens for two things: each name's stage, for the
  // watchlist, and the names still resting under a pivot, for the stop press.
  const stages = new Map<string, { stage: string; days: number | null }>();
  const resting = new Map<string, PivotCandidate>();
  for (const file of getAllScreens()) {
    for (const setups of Object.values(file.setups)) {
      for (const setup of setups) {
        if (file.direction !== "short" && setup.pivot > 0 && setup.close > 0
            && setup.close <= setup.pivot) {
          const held = resting.get(setup.symbol);
          if (!held || setup.pivot < held.pivot) {
            resting.set(setup.symbol, {
              symbol: setup.symbol, name: setup.name, pivot: setup.pivot,
              close: setup.close, screen: file.screen, screenName: file.name,
            });
          }
        }
        if (!stages.has(setup.symbol)) {
          stages.set(setup.symbol, {
            stage: setup.stage,
            days: setup.catalysts?.days_until_earnings ?? null,
          });
        }
      }
    }
  }
  const sectors = getSectors();
  const searchRows = getSearchIndex();

  const watchRows: WatchRow[] = searchRows.map((row) => ({
    symbol: row.symbol,
    name: row.name,
    rs_rating: row.rs_rating,
    stage: stages.get(row.symbol)?.stage ?? null,
    earnings_within_7d: (stages.get(row.symbol)?.days ?? 99) <= 7,
    days_until_earnings: stages.get(row.symbol)?.days ?? null,
    spark: row.spark ?? null,
    spark_change_pct: row.spark_change_pct ?? null,
  }));

  // The session's largest moves in the liquid universe, each way.
  const moved: Mover[] = searchRows
    .filter((row) => typeof row.change_pct === "number")
    .map((row) => ({ symbol: row.symbol, name: row.name, close: row.close ?? null,
                     change_pct: row.change_pct as number }));
  const gainers = [...moved].sort((a, b) => b.change_pct - a.change_pct).slice(0, MOVERS);
  const losers = [...moved].sort((a, b) => a.change_pct - b.change_pct).slice(0, MOVERS);

  // What cleared a pivot on the session, strongest first.
  const latest = getBreakoutDates()[0];
  const cleared = latest ? getBreakouts(latest) : null;
  const screenTitle = new Map(SCREENS.map((s) => [s.key, s.title]));
  const clearedRows = [...(cleared?.setups ?? [])]
    .sort((a, b) => (Number(b.rs_rating) || 0) - (Number(a.rs_rating) || 0))
    .slice(0, MOVERS);

  const seriesOf = (key: string) =>
    (cards.find((c) => c.key === key)?.series ?? []).map((point) => point.value);
  const series: Record<string, number[]> = {
    breakouts: seriesOf("breakouts"),
    above_50ma: seriesOf("above_50ma"),
    confirmed_uptrend: seriesOf("confirmed_uptrend"),
  };
  const priced = context?.earnings_priced;
  const short = sourcesShort(meta);
  // Programmes announced in the last three days, from the public sample.
  const sinceDay = meta?.as_of
    ? new Date(new Date(`${meta.as_of}T12:00:00Z`).getTime() - 3 * 86_400_000).toISOString().slice(0, 10)
    : "";
  const newBuybacks = (getBuybacks()?.lists.announced.rows ?? [])
    .filter((b) => sinceDay && b.filed >= sinceDay);
  // Red flags and senior changes filed in the same three days, newest first.
  const filed = getFilings();
  const newFilings = filed
    ? [// Where two different kinds of thing line up at one company, first.
       ...(filed.lists.lined_up?.rows ?? []),
       ...filed.lists.flags.rows, ...filed.lists.executives.rows,
       // The company selling stock, and a holder who may push for change.
       ...(filed.lists.offerings?.rows ?? []).filter((f) => f.kind === "offering" && f.how !== "resale"),
       ...(filed.lists.stakes?.rows ?? []).filter((f) => f.form === "13D"),
       ...(filed.lists.deals?.rows ?? []).filter((f) => f.kind !== "acquisition"),
       ...(filed.lists.index?.rows ?? [])]
        .filter((f) => sinceDay && f.filed >= sinceDay)
        .sort((a, b) => (a.filed < b.filed ? 1 : a.filed > b.filed ? -1 : 0))
        .slice(0, 8)
    : [];

  return (
    <div className="page stack" style={{ gap: "var(--pad-xl)" }}>
      <DataBanner meta={meta} />
      {process.env.ANTHROPIC_API_KEY ? <AskStrip /> : null}

      <div className="today-top">
        <LeadRead read={read} session={`${shortDate(meta?.as_of)} close`} series={series}
                  actions={meta?.as_of && read.tests.length > 0 ? (
                    <>
                      <ShareRead card={{
                        asOf: meta.as_of, headline: read.headline, blurb: read.blurb,
                        cells: read.tests.map((t) => ({ label: t.label, value: t.value, score: t.score })),
                        ticks: getBarcode()?.ticks ?? null,
                        strength: radar?.read.label ?? null,
                      }} />
                      <Link href="/research/record/editions" className="footnote"
                            style={{ textDecoration: "underline" }}>
                        Back issues
                      </Link>
                    </>
                  ) : undefined} />
        {upcoming && (
          <section className="ruled stack" style={{ gap: "var(--gap-lg)", paddingTop: "var(--pad-md)" }}>
            <div className="ruled-head">
              <h2>The week ahead</h2>
              <Link href="/markets/calendar" className="more-link">Calendar →</Link>
            </div>
            <WeekAhead
              events={upcoming.events}
              releases={releases?.releases ?? []}
              fomc={releases?.fomc?.meetings ?? []}
              pricedHeld={priced?.n && priced.inside_pct != null
                ? { n: priced.n, inside_pct: priced.inside_pct } : null}
            />
          </section>
        )}
      </div>

      {board?.indexes?.rows?.length ? (
        <div className="stack" style={{ gap: "var(--gap-sm)" }}>
          <IndexStrip rows={board.indexes.rows} />
          <MarketContext file={context} compact />
          {short.length > 0 && (
            <p className="caption home-source-note">
              <CarriedOver>{short.length === 1 ? "One source short" : `${short.length} sources short`}</CarriedOver>{" "}
              {short.map((s) => s.label).join(", ")}{" "}
              {short.length === 1 ? "is" : "are"} short or behind tonight.{" "}
              <Link href="/research/made/edition" style={{ textDecoration: "underline" }}>
                How this edition was made
              </Link>
            </p>
          )}
        </div>
      ) : <MarketContext file={context} compact />}

      {gainers.length > 0 && (
        <div className="today-two">
          <section className="ruled stack" style={{ gap: "var(--gap-sm)", paddingTop: "var(--pad-md)" }}>
            <div className="ruled-head"><h2>Up the most</h2></div>
            <Movers rows={gainers} />
          </section>
          <section className="ruled stack" style={{ gap: "var(--gap-sm)", paddingTop: "var(--pad-md)" }}>
            <div className="ruled-head"><h2>Down the most</h2></div>
            <Movers rows={losers} />
          </section>
        </div>
      )}

      {/* Only on a day a followed company announced one: a programme newly
          authorised or enlarged, read from its 8-K. */}
      {newBuybacks.length > 0 && (
        <section className="ruled stack" style={{ gap: "var(--gap-sm)", paddingTop: "var(--pad-md)" }}>
          <div className="ruled-head">
            <h2>Buybacks announced<span className="tag-new">{newBuybacks.length}</span></h2>
            <Link href="/stocks/flows/buybacks" className="more-link">Buybacks →</Link>
          </div>
          <div className="today-rows">
            {newBuybacks.map((b) => (
              <div key={`${b.symbol}-${b.filed}`} className="today-row">
                <TickerLink symbol={b.symbol} className="mono mover-sym">{b.symbol}</TickerLink>
                <span className="mover-name">{b.name}</span>
                <span className="num">
                  {b.amount != null ? buybackDollars(b.amount) : "size in shares"}
                  {b.pct_cap != null ? <span className="dim"> · {b.pct_cap.toFixed(1)}% of its value</span> : null}
                </span>
                <span className="caption dim">filed {shortDate(b.filed)}</span>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Only when a followed company has just filed one: a restatement, an
          auditor gone, a chief executive leaving. From the public sample. */}
      {newFilings.length > 0 && (
        <section className="ruled stack" style={{ gap: "var(--gap-sm)", paddingTop: "var(--pad-md)" }}>
          <div className="ruled-head">
            <h2>Filings worth knowing<span className="tag-new">{newFilings.length}</span></h2>
            <Link href="/stocks/flows/filings" className="more-link">Filings →</Link>
          </div>
          <div className="today-rows">
            {newFilings.map((f, i) => (
              <div key={`${f.symbol}-${f.filed}-${f.kind}-${i}`} className="today-row today-row--filing">
                <TickerLink symbol={f.symbol} className="mono mover-sym">{f.symbol}</TickerLink>
                <span>
                  {f.kind === "lined_up" ? <strong>{f.what}</strong> : f.what}
                  <span className="caption dim" style={{ display: "block" }}>
                    {f.name}{f.signals?.length ? ` · ${f.signals.map((s) => s.label).join(" · ")}` : ""}
                  </span>
                </span>
                <span className="caption dim">
                  {f.kind === "lined_up" || f.kind.startsWith("index_") ? "" : "filed "}{shortDate(f.filed)}
                </span>
              </div>
            ))}
          </div>
        </section>
      )}

      <div className="today-three">
        <section className="ruled stack" style={{ gap: "var(--gap-sm)", paddingTop: "var(--pad-md)" }}>
          <div className="ruled-head">
            <h2>Cleared a pivot{cleared?.count ? <span className="tag-new">{cleared.count}</span> : null}</h2>
            <Link href="/stocks/setups" className="more-link">Setups →</Link>
          </div>
          {clearedRows.length ? (
            <div className="today-rows">
              {clearedRows.map((s) => (
                <div key={`${s.symbol}-${s.screen}`} className="today-row">
                  <TickerLink symbol={s.symbol} className="mono mover-sym">{s.symbol}</TickerLink>
                  <span className="mover-name">{s.name}</span>
                  <span className="badge">{screenTitle.get(s.screen) ?? s.screen.replace(/_/g, " ")}</span>
                  <span className="mono dim">RS {s.rs_rating ?? "—"}</span>
                </div>
              ))}
            </div>
          ) : (
            <p className="footnote muted" style={{ margin: 0 }}>Nothing cleared a pivot on this session.</p>
          )}
        </section>

        <section className="ruled stack" style={{ gap: "var(--gap-sm)", paddingTop: "var(--pad-md)" }}>
          <div className="ruled-head">
            <h2>Leading groups</h2>
            <Link href="/markets/sectors" className="more-link">Sectors →</Link>
          </div>
          <div className="today-rows">
            {(sectors?.strongest ?? []).slice(0, MOVERS).map((g) => (
              <Link key={g.slug} href={`/industries/${g.slug}`} className="today-row today-row--group">
                <span className="mover-name" style={{ color: "var(--text-primary)" }}>{g.name}</span>
                {g.rs_change_m1 != null && (
                  <span className={`mono caption ${g.rs_change_m1 >= 0 ? "gain" : "loss"}`}>
                    {g.rs_change_m1 >= 0 ? "▲ +" : "▼ −"}{Math.abs(g.rs_change_m1)} 1m
                  </span>
                )}
                <span className="mono">
                  <span className="rs-bar" aria-hidden><i style={{ width: `${g.rs_rating ?? 0}%` }} /></span>
                  {g.rs_rating ?? "—"}
                </span>
              </Link>
            ))}
          </div>
        </section>

        <section className="ruled" style={{ paddingTop: "var(--pad-md)" }}>
          <HomeNews articles={news?.articles ?? []} />
        </section>
      </div>

      <StopPress candidates={[...resting.values()]} />

      <HomeWatchlist rows={watchRows} />

      <section className="home-section stack" style={{ gap: "var(--gap-md)" }}>
        <div className="ruled-head">
          <h2>Leading series <span className="caption muted" style={{ fontWeight: 400 }}>past month</span></h2>
          <Link href="/sectors" className="more-link">All {listSectors().length} series →</Link>
        </div>
        <SectorSeries compact top={4} />
      </section>

      <section className="home-section stack" style={{ gap: "var(--gap-lg)" }}>
        <div className="ruled-head">
          <h2>The screens, on one scale</h2>
          <Link href="/stocks/setups" className="more-link">Every breakout →</Link>
        </div>
        <ScreensScale screens={meta?.screens ?? []} />
        <p className="footnote muted" style={{ margin: 0 }}>
          {freshInScreens} fresh breakouts are still inside the buy window.{" "}
          {brokeOutCount === 0 ? (
            <>Nothing new broke out of the screens on this run.</>
          ) : screenBreakouts.length === 0 ? (
            <>{brokeOutCount} new on this run, named for subscribers.</>
          ) : (
            <>
              New on this run:{" "}
              {screenBreakouts.map((symbol, index) => (
                <span key={symbol}>
                  <TickerLink symbol={symbol} className="mono">{symbol}</TickerLink>
                  {index < screenBreakouts.length - 1 ? ", " : ""}
                </span>
              ))}
            </>
          )}
        </p>
      </section>

      <RecordLine file={getScreenRecord()} />

      <HomeDisclaimer />
    </div>
  );
}

function HomeDisclaimer() {
  return (
    <section
      className="stack home-last"
      style={{
        gap: "var(--gap-sm)",
        marginTop: "var(--gap-lg)",
        paddingTop: "var(--pad-lg)",
        borderTop: "1px solid var(--border)",
      }}
    >
      <div className="eyebrow">Before you act on any of this</div>
      <p className="footnote muted" style={{ margin: 0 }}>
        {SITE_NAME} is a screening tool, not an investment adviser. Nothing here
        is advice, nothing here accounts for your circumstances, and there is no
        order-placing code in it.
      </p>
      <p className="footnote muted" style={{ margin: 0 }}>
        A stock on a screen matches a <em>shape</em>. That is not a prediction
        that the shape resolves upward, or at all. Prices are end-of-day, not
        live, and can be wrong, late or missing — verify anything that matters
        against your broker.
      </p>
      <p className="footnote muted" style={{ margin: 0 }}>
        Trading carries risk, including losing more than you put in. Past
        performance does not indicate future results.{" "}
        <Link href="/legal" style={{ color: "var(--link)", textDecoration: "underline" }}>
          Read the full disclaimer
        </Link>
        {" · "}
        <Link href="/research/made/edition" style={{ color: "var(--link)", textDecoration: "underline" }}>
          How this edition was made
        </Link>
      </p>
    </section>
  );
}
