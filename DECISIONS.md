# Decisions, gaps and deviations

The brief lists a set of things it deliberately left open, and says to stop and
ask rather than invent them. This build was asked for in one go, so rather than
stop with nothing delivered, each gap below was filled with the most defensible
option and recorded here. **Every one of these is yours to overrule** — they are
all small, localised changes.

---

## Gaps from section 3, and what was built instead

| Gap | What was built | Where |
|---|---|---|
| **Grid vs list view on Screens** | The toggle is real. Cards is the default; List is a dense table — ticker, RS, close, vs pivot, base length, tightening, dry-up, stage. Compact cards were the other candidate and would be a small change. | `web/components/ScreenBrowser.tsx` |
| **Share button output** | Web Share API with a one-line summary and a link to the stock page, falling back to the clipboard. A rendered PNG of the chart plus metrics is the likelier answer and needs a decision. | `web/components/ShareButton.tsx` |
| **Industry and theme detail page** | One layout serves both: the group's RS, average member RS, leaders, fresh breakouts, the three RS-change windows, and the member table. Needed because the treemap and the rotation scatter both drill into it. | `web/components/GroupDetail.tsx` |
| **Guide and case study article layout** | Index only, as specced. Each card is marked "not written yet" rather than linking to a page that does not exist. Five honest article stubs seeded. | `web/content/reading.ts` |
| **Rotation "drag to trace a path"** | Skipped for v1, as instructed. | — |
| **"Ask a question" on the rotation map** | Skipped for v1, as instructed. | — |
| **Auth provider (Clerk vs Supabase)** | **Not chosen.** `lib/auth.tsx` is the seam: it reports signed-out and raises the sign-up sheet. Swap `signedIn`/`user` for the real client and all four gates start working without touching a component. The gates themselves are built and in place: watchlist, saved custom screens, export, X-ray. | `web/lib/auth.tsx` |
| **Subgroups** | Themes replace them, as the brief intends. | `config/themes.yaml` |

---

## Two deviations from the brief, both deliberate

**1. The legend on the VCP Learn schematic.** The brief specifies the wording
"up days (buying) / down days (selling)", and separately requires that the
words buy and sell never appear in the UI except the Learn page's step-1 label.
Those two lines conflict. The hard legal constraint wins: the legend reads
"up days (demand) / down days (supply)". Same for the backtest setting the
brief calls "Sell winners by", which reads "Exit winners by". Change either in
one line if your review disagrees.

**2. `SyntheticAdapter`.** Not in the brief. It exists because every
verification command and the entire web app need bars on disk, and no
credentials exist in this environment. It is a fixture, not a data source: a
fixed seed, invented tickers and company names — so no fabricated price series
is ever published under a real company's name — and a `synthetic_demo` stamp in
`meta.json` that the web app banners on every page. Point `data.provider` at
`polygon` and it disappears entirely.

---

## Judgement calls inside the specced scope

**Market-wide breakout counts.** Breadth's "broke out today" and "tested the
pivot and failed" use a screen-independent definition — a close above the
highest high of the prior 50 sessions — so the number means the same thing
whichever screen you are looking at. Screen-level breakout counts come from the
scan and are counted separately.

**Which gates a played-out name has to pass.** A setup that already broke out
is not asked to prove it is still near its pivot or still a leader. It is on
the screen so its outcome can be shown. The structural gates (base length,
depth, and the screen's own shape test) still apply to every stage.

**The custom-screen dial panel.** Every dial is generated from the detector
param schema. Five of them — the lookback window, the swing threshold, the
fresh-breakout window, the all-time-high tolerance and the listing-age limit —
decide *where the base is* before any published metric exists, so they cannot
be applied to an already published setup. They are shown, disabled, with the
reason stated, rather than quietly dropped from a panel that claims to be
generated from the schema. Making them live means a re-scan API route.

**Historical earnings dates in the backtest.** We only hold forward earnings
dates. When "skip earnings within 7 days" is on, historical ones are projected
backwards on a quarterly cadence from the next known date. That is an
approximation, it is stated in the run's notes, and it flags the affected
metrics provisional.

**Index additions and deletions.** The event type exists and stays empty. There
is no free automatic feed we are willing to depend on, and the alternative is
the hand-maintained events database the brief rules out.

**Read-through tags.** `supplier` is in the vocabulary and is never emitted.
We have no free supply-chain source, and asserting a supplier relationship we
cannot evidence would be inventing data. Peers in the same theme and the same
industry are tagged `competitor`; the rest are tagged `industry`. Only the
largest name in a theme emits read-throughs.

---

## Decided since

**Where `out/` lives in production: committed to a `data` branch, repository
public.** The tree was 54MB extrapolated, almost all of it bars stored as JSON
objects; as rows, and only for stocks actually on a screen, it is roughly 11MB.
The nightly job force-pushes it as a single commit so the branch carries no
history. A public repository means the Vercel build fetches it with no
credentials at all, which also ends the recurring git authentication problem.
Cloudflare R2 remains the escape hatch if the tree ever outgrows this.

**Custom backtest runs do not work on Vercel.** The route shells out to the
Python engine and Vercel's Node runtime has no Python. It returns a clear
message; the precomputed default per screen is served from JSON and works. A
separate worker would fix it if the feature turns out to matter.

## Answered: does free Basic serve grouped daily aggregates?

**Yes, with a roughly two-year history limit.** A recent session returns twelve
thousand tickers; a date beyond the window returns 403 on that date, not on the
endpoint. The backfill bisects for the oldest session the plan will serve and
starts there.

The cost of that limit is the multi-year screen. It looks for lids that have held
52+ weeks inside a 104-week window, and two years of history leaves no room for a
breakout to have happened after a year-long base — the first live run returned 42
setups, every one of them `forming`, zero breakouts. Either shorten that screen's
lookback to about 78 weeks, or get deeper history from Stooq, whose adapter is
already stubbed for the purpose.

## Answered: the auth provider

**Supabase, magic link.** Chosen by the owner over Clerk. It carries identity and
storage on one free account, and all four gated features need storage, so a
provider that only did identity would have meant standing up a database beside it
anyway. A magic link means no password for this app to store, forget or leak.

`@supabase/supabase-js` is the one dependency this added, and it was added on an
explicit choice rather than a judgement call, which is why it is here and not on
the stop list.

The two environment variables are absent in the repository, and that is a
supported state rather than a broken one: with no project configured the client
is null, the four features stay gated, and the sign-up sheet says accounts are
not switched on instead of collecting an address it cannot mail. A build must not
depend on a private project.

Row-level security carries the whole privacy model (`supabase/schema.sql`). Every
policy is `auth.uid() = user_id`, so the public anon key compiled into the pages
reads and writes one person's rows and nobody else's. The 50-ticker and 20-screen
limits are database triggers as well as UI, because a limit that only exists in
the client is not a limit. No service-role key is needed anywhere in this project.

## Answered: the share payload

**A PNG, composed in the browser.** A link renders on a phone as a grey rectangle
with a domain in it, which hides the only thing worth sharing. The image carries
the header line, a screenshot of the chart already on screen, the metric rows and
the disclaimer, and it falls back to a download, then a link, then the clipboard.

No new dependency: it is canvas plus `lightweight-charts`' own `takeScreenshot()`.
Building it now rather than later was cheaper than it looked, because the chart
component had to expose that handle either way.

## Answered: the multi-year screen

**Shortened, and that fixed it.** The lookback moved 104 → 78 weeks, which is as
far as it can go while still meaning "multi-year".

Measured on live data, before and after:

| | 104 weeks | 78 weeks |
|---|---|---|
| Total | 42 | 101 |
| forming | 42 | 28 |
| fresh_breakout | 0 | 2 |
| climbing | 0 | 13 |
| played_out | 0 | 58 |

At 104 the window and the available history were nearly the same length, so
there was one valid position and nowhere for a breakout to sit after a year-long
base — every setup was `forming` because the screen could not see past the base
it had just found. The detector was right; the window was wrong for the history.

This does not remove the two-year limit, it just stops that limit from consuming
the whole screen. Raise the window back toward 104 once the nightly has
accumulated enough days that it is meaningfully shorter than the history.

## Still open, and worth deciding before launch

1. **Legal review of the copy.** Especially the two deviations above. Every page
   carries the disclaimer and no page uses banned language, but that is care, not
   a lawyer's sign-off.
2. **Custom backtest runs on the live site.** The API route shells out to the
   Python engine, and Vercel's Node runtime has no Python, so a visitor can read
   the precomputed default for each screen but cannot move a dial and re-run.
   The route now declines with an accurate message rather than a guess. Fixing it
   means a small worker somewhere that does have Python — worth doing only if the
   feature turns out to matter to anyone.
3. **`postcss` is pinned through an `overrides` entry**, past GHSA-qx2v-qp2m-jg93
   and three siblings. It arrives under Next.js, and npm's only other route to a
   fix is Next 16, whose Turbopack rejects this project's `../out/**` tracing
   glob. The override should come out when Next ships a version that carries a
   patched postcss itself.


## Noted, not fixed: fractional share volume

Polygon returns fractional volume for recent sessions — 140 of the 180 bars
published per stock, starting at exactly 2026-02-23, identically across every
ticker. Older bars are whole numbers. We do not touch the value: the adapter
takes `v` from the grouped daily response and stores it.

A shared boundary date rules out split adjustment, which would fall on a
different date for each ticker. Beyond that the cause is unknown, and cannot be
established without querying Polygon directly for a single date and comparing.

Left alone because the effect on everything computed from it is about two parts
in a billion: the 20-day average dollar volume that drives the liquidity filter
differs by 0.0000002%, and the volume dry-up ratio the VCP detector uses is a
ratio, so the fractions very nearly cancel. Fractional share trading is real and
does reach the consolidated tape, so this may simply be what the data is.


## Ported from Market Desk, with two changes (2026-11-08)

The strength radar, leadership layers, quarterly earnings read and nights on
the screen all come from Market Desk's first weeks of November.

- **Layers are read against the stock's own industry, not an ETF.** Market
  Desk benchmarks each name against a theme or sector fund, which leaves most
  of a 2,700-name universe against SPY with no group. Here each industry with
  ten or more members gets an equal-weighted index of its members, read
  against SPY the way the radar reads its funds, so nearly every stock has a
  group. Smaller industries fall back to SPY, as Market Desk's ungrouped names
  do.
- **The earnings read now carries Market Desk's verdict (2026-11-09).** It
  first shipped without the takeaway sentence and "growth REAL / proof
  PENDING", on the grounds that every other number here is a measurement.
  The owner asked for the desk's card as it is, on its own Earnings tab, so
  both are in, on that tab and on the stock pages. They are rule outputs on
  the filed numbers and the card says so. Two departures from the desk: a
  backlog under a tenth of a year's revenue is not printed (it read "0.0×"),
  and a quarter with profit and cash in place but carried by deferred revenue
  or stock pay asks whether the cash flow holds without them, rather than the
  desk's fall-through "what turns the cash flow positive?".
- **The radar is not logged.** Market Desk writes every reading to a table so
  a week can be rebuilt. Every bar is already in this database, so the week
  ago is read again at an offset of five sessions instead.


## The printed market page (2026-11-10)

The site was redesigned away from "Ink & Amber" (cream cards, a dark hero
slab, Inter) because it read as a generic dashboard. The owner picked the
direction from a concept: a printed market page.

- **Rules, not boxes.** Square corners everywhere, sections divided by an ink
  rule, cards kept only where a thing is genuinely a card.
- **IBM Plex in three widths.** Sans for reading, Condensed for headlines and
  labels, Mono for every figure. Loaded from a `<link>` in the layout: the
  old `@import` sat after the token rules, where browsers ignore it, so Inter
  and JetBrains Mono had never loaded and the site had been in system fonts.
- **The lime is a highlighter.** It marks the phrase that carries the read,
  the active nav item, fresh breakouts and fully aligned groups. In light mode
  the brand "ink" is now ink itself, not gold.
- **A tape strip under the masthead** on every page: the indexes (delayed
  quote when there is one) and the day's counts.
- **Home page instruments** replace prose and uniform cards: the read as a
  headline with a four-cell meter, key ratios as bars from a centre line,
  the leadership layers as one proportional bar, the strength matrix, the
  week ahead as a bar per day, and the screens on one shared scale.
- **Light and dark both.** Dark is the same page in negative; the tape band
  becomes a raised strip with a lime edge.
- **Screen pages open with the pattern drawn**, beside the description, and
  the four stages are a ruled row of counts rather than buttons. On a phone
  the drawing leads the page as a band.
- **The breadth barcode**: every ranked stock as one tick, strongest on the
  left, coloured by which of its 50- and 200-day lines it is above. The
  figures under it are the share above both lines in each tenth of the
  ranking. It repeats nothing a screen or rating uses.
- **A signed-in reader's watchlist rides the tape**, first fourteen names,
  between the indexes and the market's counts. Prices come from the search
  index (last close) with the delayed quote laid over when there is one.

## Stored bars are adjusted for splits (2026-11-10)

Bars were fetched once and kept, so a split after the fetch left a false
cliff in the history: ITA read 64% behind the market after its 3-for-1 on
2026-11-04. `data/splits.py` now runs after each night's backfill. It asks
for the splits since its last check and, for each, compares the stored
closes either side of the execution date: a step near the split's ratio
means the earlier bars were never adjusted, and they are. Ratios under
3-for-2 are left alone, since a step that small cannot be told from an
ordinary day. A dry run on 2026-11-10 found 62 symbols to adjust, none of
them in the ranked universe (funds and sub-$3 reverse splits). The radar's
own guard, which sets a fund aside after a one-session move over 35%, stays.

The first night it ran (2026-11-11) it adjusted those 62 and missed ITA. The
provider lists ITA's split for 11-05, but the stored bars step between 11-03
and 11-04: a night's bar is fetched after midnight, by which time a split
executing that morning has already been applied, so the last session before
a split is stored at the new price. The check now also looks one session
before the listed date, and judges again every split the first rule called
already right. A dry run found 92 more that way, ITA, SOXX, MTUM and QUAL
among them, none in the ranked universe.

## The rest of the site set as the printed page (2026-11-11)

The home page, stock passport and screen pages had the new look and the
Market section did not. What changed, and why each is drawn the way it is:

- **The calendar is a week.** Five columns, a chip per name, strongest by RS
  first with the reader's watchlist ahead of them. Lime marks a name on a
  screen tonight; a dashed chip is an estimated date. A peer's report is its
  own short group under the names actually reporting.
- **The rotation map names its dots.** The furthest from the centre are
  labelled, each tail starts at the strength the group had a month ago, and
  each quarter has a faint wash. Tails and names are drawn only for maps of
  80 points or fewer: on the stocks tab they would be a hairball.
- **News is a ruled list** with the time in the left column. A day's law-firm
  notices fold into one line that says how many and against which names.
- **One chart on a stock's page.** Base and pivot, averages and levels are
  layers switched on one chart, where there were three charts of the same
  140 sessions. The six readings under it are a ruled strip.
- **Menus are grouped** under small headings, in the sidebar and the phone
  sheet alike.
- **Search opens from any page** on "/" or Ctrl/Cmd K. It asks `/api/search`
  for the best twelve rather than shipping the index to every page, and also
  finds the site's own pages by name. Search rows now carry the leadership
  layer.
- **Breadth figures each draw their history**, coloured by whether the week
  moved the constructive way (for the lows card, down).
- **Back issues.** The published tree is rebuilt whole each night, so an
  edition (the read, its four checks, where strength sat, the layers, the
  breadth strip in ten cells, screen counts) is stored in the `editions`
  table and the archive is written out from it every night. On its first
  night it also rebuilds the read and its checks for the sessions the breadth
  file still holds, and marks those editions as rebuilt. Nothing gated goes
  in an edition.
- **The digest email is the same page**: paper and ink, the headline under
  the highlighter, the meter as four cells, ratio bars from a centre line and
  the breadth strip in ten cells. Light only, since mail clients do not
  reliably honour a dark scheme.
- **Share tonight's read** draws the headline, meter and barcode as one
  1200 by 675 image, from the tokens of whichever theme the reader is in.

## Intraday quotes ask two sources (2026-11-21)

From the evening of 2026-11-19 Cboe's delayed-quote host refused every
request the pipeline made, 221 of 221 a run. A probe from the runner showed
why: the host now answers only requests that look like a browser arriving
from cboe.com (a browser's name with that page as Referer and Origin gets
200; every name the pipeline gives itself, and a browser's name alone, gets
403). That is a door Cboe closed on purpose, and the pipeline does not dress
up as their website to get through it.

- **Yahoo is the first source**, through the yfinance library the nightly
  already uses. Its quote endpoint answers two hundred names a request: the
  probe got 400 of 400 in under half a second, where one request a name took
  six minutes. The library's batch download stands behind the endpoint, since
  the endpoint is reached through the library's internals.
- **Cboe stays as the second source**, asked honestly and only for the names
  Yahoo left. It is abandoned for the sweep after twelve refusals with
  nothing answered, so a closed door costs seconds rather than eight minutes.
- **The sweep covers every name on a screen** now, not the nearest four
  hundred, because the cost is per request and not per name.
- **A sweep older than the published close is ignored by the site.** The last
  file from Thursday stayed up through Friday night and was overriding
  Friday's closes with Thursday's prices.
- **Headlines no longer wait on prices.** The quotes job stopped at the failed
  price step, so the session with no prices was also a session with no new
  headlines. Both later steps run regardless now, and the job still ends red.
- **Not fixed here:** the nightly's option chains come from the same host and
  have been falling back to Yahoo's shorter book since the same night, with
  nothing in the log saying so. The index figures the site reads live from
  Cboe at request time are refused too and fall back to the sweep.

## Every source says how its night went (2026-11-21)

Two sources failed in one week and neither said anything: the quote host
refused a whole session, the option-chain host did the same and the nightly
fell back to a shorter book, and the Market Desk stopped publishing while the
site carried on with its last file. Each showed only as a line missing from a
thousand-line log.

- **One row a source, in `meta.json` under `sources`.** Prices, option
  chains, earnings dates, forecasts, filings, the Market Desk and headlines:
  each with a status (`ok`, `partial`, `behind`, `down`), a sentence, and the
  date it covers. Stages record their own row as they run (`publish/health.py`
  keeps them in the key-value table, since stages are separate processes);
  publish judges prices and the desk itself, from the stored bars and the date
  of the desk's newest run.
- **Three readers of the one list**: the nightly log, the Discord summary
  (which now names any source not at full strength) and the colophon page.
- **Gamma says which book it was built from.** A chain carries its source, and
  a profile built from the shorter one is published with `book: "partial"`.
  The page marks those rows and says once at the top what that means:
  concentrations are understated and the peak strike can differ. Rows stored
  before this change carry no label until they are fetched again.
- **Cboe is left alone after twelve refusals in a row.** The nightly was being
  told no about twelve hundred times a night, twice each, with a pause
  between. Now it stops asking for the rest of the run and says so.
- **Cboe is given a plain client name.** It had been sent the contact string
  SEC requires, which carries an address and belongs with SEC only.
- **Quote rows carry volume** where the source has it (shares so far and an
  ordinary day's), so a move through a pivot can be read against its volume.

## Discord has three rooms, and cards have addresses (2026-11-21)

One webhook was carrying the nightly counts, the draft for X and every
failure notice. The server is private, which is also the only reason names
beyond the free sample may be posted there.

- **Three rooms, each a webhook of its own**: `DISCORD_WEBHOOK_EDITION`,
  `DISCORD_WEBHOOK_STOP_PRESS` and `DISCORD_WEBHOOK_OPS`. Each falls back to
  the original `DISCORD_WEBHOOK_URL` until it is set, so nothing changes on
  the day and a room starts working the moment its secret exists.
- **The edition is a picture.** The nightly posts the read as a card (headline,
  checks, a link to the back issue) with the screen counts under it. The card
  is drawn by the site, so the command waits up to seven minutes for the site
  to carry the session and posts without the picture rather than with last
  night's. Anything amiss goes to operations, with the draft for X.
- **Stop press** is posted from the intraday quotes job: a forming long setup
  now through its pivot, on a quote stamped today, with volume at least one and
  a half times an ordinary day's pace. Each name once a day, six a run at most.
  What has been posted rides on the quotes branch as `stop_press.json`, the
  job's only memory between runs. It uses the alert sweep's own detection, so
  a crossing in Discord and one in a subscriber's email are the same judgement.
- **A wrap on Saturday** (`wrap.yml`): the read each night, the market's
  breakouts against failed tests, and the week's base breakouts with how many
  still sit above their pivot. It reads the published tree only.
- **Cards are drawn by the server** so a link pasted anywhere unfurls into its
  card, and the same image serves the Discord post.

## Four more things said in Discord (2026-11-21)

- **A fourth room for earnings** (`DISCORD_WEBHOOK_EARNINGS`). After the
  nightly, the read on each company that reported in the last few days, as a
  card: the takeaway, the figures, the verdict and the question. Six a night
  at most, names on a screen first, each company once: what has been posted
  is kept in the database, which the nightly carries from night to night.
- **New on a screen** follows the edition: the names that started forming a
  base last night, by screen, from the nightly's own diff. Silent on a night
  with none.
- **The morning line** follows it too, posted by the nightly so it is there
  before anybody is awake and does not depend on a morning schedule firing:
  who on a screen reports next session, how many others do, and the notable
  data due. Silent when there is neither. It does not know market holidays.
- **Stop press, settled.** The first quotes run at least twenty minutes after
  the bell holds each of the day's stop press names up to the level it was
  posted against: held above, or fell back under. Once a day. The stop press
  note on the quotes branch now keeps that level beside each name. The hourly
  backstop for the quotes job gained a 4:41pm New York firing for it.

## Earnings in two parts: the reaction on the day, the read when it is filed (2026-11-21)

- **A read waits for its filing.** The read of a quarter is built from the
  10-Q, which is filed days after the print. Until then the read on file is of
  the quarter before, and the first cards sent to the earnings room included
  three of those under the date of the new report. Only a read that covers the
  reported quarter is posted now, within a fortnight of the report, and each
  card says which quarter its figures are from.
- **The reaction is posted on the day** (`earnings.yml`, `cli reporters`):
  about 9:20 in New York for the companies set to report before the bell, with
  the price before the bell, and about 18:00 for the rest, with the price after
  it. The figure against the estimate is given when Yahoo has it and said to
  be missing when it does not. Names on a screen first, then the largest;
  thirty looked up a run; each company once a day, kept on a `reporters`
  branch. The command picks its run from the New York clock and says nothing
  outside its two windows, so a schedule delivered late posts nothing.
- **A read is posted when its filing arrives, not at night.** Half the 10-Qs
  for a day's reports are in within a day and most within three, at no
  particular hour. Each of the day's two reporters runs asks SEC about the
  recent reporters still waiting on one, on the nightly's database restored
  read-only, and posts the read of any that has arrived. What those runs post
  is kept in their note on the `reporters` branch; the nightly reads that note
  and the runs read the nightly's own, so a card is sent once.
- **The move is set beside what the options priced.** Where the earnings file
  has an implied move for a report, the reaction line says it: six per cent is
  a shrug against twelve and a shock against three. Most companies have no
  figure, and their lines say nothing about options.
- **The week's earnings on Sunday evening** (`weekahead.yml`): for each day of
  the week to come, the names on a screen that report, with the priced move
  where known, and how many others in the universe report that day. One
  scheduled time so it posts once. It does not know market holidays.

## Option chains come from the clearing house and Yahoo (2026-11-25)

- **What broke.** Cboe has refused the nightly since 19 November. The
  fallback was Yahoo alone, read at two in the morning, and the first night
  on it gamma covered 225 companies holding 163,000 contracts, against 461
  and 13.7 million three nights earlier.
- **What was measured** (`probe.yml`, `only: chains`, 22:39 New York, sixty
  names). OCC's public series file answered for every company that has
  options, in about half a second each, and says "No data exists" for one
  that has none. Yahoo's own open interest was nearly as full as OCC's,
  16.5 million contracts against 17.6 million, and the same again at 02:30,
  so the hour is not what starved it on the 24th. What did is not known. 76% of Yahoo's contracts
  carried an implied volatility worth believing, 14% a quote too wide to be
  one, and most of the rest a figure drawn from an old trade.
- **The chain is joined** (`catalysts/chains.py`). Open interest is OCC's,
  the cleared figure, for every series on the expiries asked about. Implied
  volatility is Yahoo's, for expiries inside 95 days, believed only where
  the contract has a two-sided quote no wider than half its mid or traded
  on the latest session. Any other contract takes the nearest strike's on
  the same expiry. The High IV reading is
  built only from volatilities Yahoo quoted. Market Desk made the same join
  the same evening (`scanners/chains.py` there); the two were written
  separately and should be kept telling the same story.
- **Order of asking**: Cboe, which stands down after twelve refusals and
  would be the full book again if it reopened; then the join; and Yahoo's
  own open interest only when OCC does not answer, which is the one case a
  gamma row is still marked partial. A company OCC holds nothing for is not
  put to Yahoo at all.
- **Cboe's block is not worked around.** A browser's headers get past it.
  It was put up on purpose, in front of something Cboe sells.
- **The first night on it** (session of the 25th, read about 02:00): 415
  full books from the join, none from Yahoo alone, 27 companies with no
  chain; the gamma board at 502 names. OCC's file was exactly as full at
  02:30 as at 22:39, so the chains stay in the nightly and no evening run
  was built. OCC answers three to four times slower at that hour, 1.7
  seconds a company against half a second, and the options stage took 37
  minutes against 12.

## What Market Desk sends is read whole, and dated (2026-11-25)

- **Its options reads are judged by their own date.** The desk's stage list
  does not cover its options stages. The week its chain source went dark
  every stage said ok, and the move "priced" into Deere's report on the 25th
  had been read on the 18th. The source report now has a second row for the
  desk, dated by its newest chain read, and it is behind when that trails
  the desk's own run by more than two sessions.
- **A priced move carries the night it was read.** A read more than two
  weekdays older than it should be is marked stale in the earnings file, on
  the calendar's events and on the stock page, and the site says "read Nov
  18" beside it. Discord leaves a stale read out: a line that sets a move
  beside what options priced has no room to explain the date.
- **Four blocks that were dropped at the door are kept** (`desk_runs.extras`):
  dealer gamma for the index and the sector funds, the squeeze read for the
  names the desk ranked, FINRA short interest for the names it flagged, and
  the macro releases inside a five-session hold. Published as
  `market/dealer_gamma.json`, `market/squeeze.json`, two fields on a stock's
  page and one on the market context. All free: market level, or public
  FINRA figures. A stock with no short interest shown is one the desk did
  not flag that night, not one nobody is short.
- **Dealer gamma is the desk's reading, not ours.** The Tape's own gamma
  page reports concentration and labels the signed figure as resting on an
  assumption. The desk's index and sector table is that assumption applied,
  and the page says so.

## The day's earnings figures come from Finnhub when there is a key (2026-11-25)

- **Why.** Yahoo's earnings table fills in a reported figure hours after the
  release, a request a company, and has no revenue. Finnhub's calendar is
  one request for the day with earnings and revenue against their estimates
  soon after the print. The desk has used it for months.
- **How** (`catalysts/finnhub.py`, in `cli reporters`). With
  `FINNHUB_API_KEY` set, the morning and evening runs read the day's
  calendar first. A company it has a time and a figure for is not put to
  Yahoo at all. Where it has no figure yet, Yahoo's is used with Yahoo's own
  estimate, so a surprise is never one source's result against the other's
  expectation. Revenue is Finnhub's alone. Without the key the run is as it
  was.
- The key travels in a header, never in the address.

## What was added after the cross-check (2026-11-26)

- **Quotes have a working second source.** Yahoo, then Finnhub for the names
  Yahoo does not answer for, then Cboe. Finnhub is a request a company at
  the plan's sixty a minute, so it is a backstop for the names nearest their
  pivot, not a replacement.
- **The evening reporters run is its own scheduled task at 18:00 New York**,
  the morning one at 09:20. One schedule cannot say both.
- **A reaction settles.** The evening run says how the reactions already
  posted held up over a full session: a before-the-bell report in that day's
  session, an after-the-bell one in the next day's, close to close, beside
  the quote first given and whether the priced move held. Yahoo's session
  figure counts only when it is today's session, so a holiday waits.
- **The Earnings page shows the day's reporters** from the note on the
  `reporters` branch, through a route of its own, between nightly builds.
  The rows it reads carry no screen membership. Which screen a name is on is
  the paid half of the site and those rows are public.
- **The week's sources go to the ops room after the Saturday wrap**: a line
  a source, ok all week or which nights it was not and why. The nightly
  keeps three weeks of statuses and publishes them in `meta.json`, so the
  wrap still needs no database.
- **S&P 500 membership** is the public constituents list at
  github.com/datasets, fetched weekly. A convenience copy, not S&P's own
  publication. Null until fetched once, and a list of the wrong size is not
  believed.
- **The desk's options read and short volume per name** arrive with its
  schema 1.8, which was added to the desk for this. Kept for the site's own
  names; dated; never shown as zero for a name the desk did not read. The
  desk spells class shares without their dot, so those are absent.
- **A first read from the press release, by a model**
  (`data/press_release.py`, off without `ANTHROPIC_API_KEY`). The one part
  of the site that is not arithmetic over filed numbers, and labelled so
  wherever it appears. The release is treated as a stranger's document: the
  model is told it is data, the answer is held to a schema, its sentences
  are stripped of links and mentions, and revenue that disagrees with
  Finnhub's by more than half or double is withheld; one that differs by
  less is shown beside Finnhub's, since that is two counts of revenue and
  not a misreading. Eight a run. Read by the small model: on six real
  releases it and the next one up gave the same figures throughout, at a
  fifth of a cent a read against three cents. The run's last line says what
  it spent, and `PRESS_RELEASE_MODEL` changes the model without a change
  of code.
- **No Discord post can ping anybody** (`allowed_mentions` is empty on every
  message), since some of what is posted is now read out of documents the
  site did not write.

## Trades by members of the House, from the Clerk's own filings (2026-11-26)

- **The source is the Clerk of the House, and only the House.** A member
  who trades a security files a periodic transaction report. The Clerk
  publishes the year's reports as an index and each one as a PDF, and
  `data/congress.py` reads both. The other candidates were asked from the
  nightly's runner the same day: Finnhub's endpoint is a paid one, and the
  two community feeds that republished both chambers as JSON answered 403.
  The Senate publishes its reports behind a click-through session with no
  file to fetch, so senators are not covered and the page says so.
- **What was measured** (`probe.yml`, `only: congress`, the sixty newest
  reports): 54 had text and 6 were paper filings scanned as images, which
  are counted and not read. 440 transactions, 387 of them stocks, 386 with a
  ticker. The form's cells come out of the PDF run together, the two dates
  and the amount with nothing between them, and one row in the sixty had
  its transaction cells in the middle of its asset's name. Both are read.
- **Three things a reader has to know, and the page says each.** A member
  has 45 days to report and some take longer, so the filed date is shown
  beside the traded one with the gap. The amount is a band the form offers,
  never a figure. And whose account it was is given only when the report's
  owner column can be read off reliably; after a description long enough
  to have run on to a second line it is left unstated, because a guess
  would put a spouse's trade in a member's name.
- **An amended report restates the trade it corrects.** The two are told
  from two trades only by being the same in every published field, and
  then the newer filing stands.
- **A night reads at most 200 new reports inside 110 seconds** (sixty took
  32), newest first, so the first three nights fill in the year and after
  that a night has a handful. A report that does not answer is asked for
  again; a scanned or missing one is written off once. It stands down after
  four failures in a row, and it will not run at all without its PDF
  reader, because without one every report would look scanned and be
  written off for good.
- **Free to every reader, never behind the paywall, and whether to carry it
  at all is the owner's decision.** The statute that makes these reports
  public, 5 U.S.C. 13107, makes it unlawful to obtain or use one for any
  commercial purpose other than by news and communications media for
  dissemination to the general public. Every site that republishes these
  reports rests on that exception. This one sells subscriptions, so the
  section is published in the public tree, shown to everyone, kept out of
  the gated store and out of anything a subscriber gets that a visitor does
  not. That is the careful reading, not a legal opinion, and the owner may
  prefer not to carry it.

## The record, the on-watch rule, and the research ledger (2026-11-26)

The follow-through page lists every breakout a screen showed. Nothing counted
them into a verdict, and nothing happened to a screen whose breakouts stopped
paying. Now both.

- **The record** is `market/record.json`, built by `publish/record.py` from
  the follow-through payload the nightly already computes. Nothing is found
  or measured a second time, so the scoreboard cannot disagree with the list.
  For each screen and each horizon (5, 20 and 60 sessions) it gives how many
  breakouts reached the horizon, how many were up, how many closed at or
  above the pivot they cleared, the average and median move, and the
  benchmark's move over the same sessions. It is counts and rates only, never
  a name, and it is public. What is gated did not change.
- **The rule**, applied by code and printed on the page in these numbers:
  a screen is judged at 20 sessions after each breakout, over the same 180
  days follow-through covers. It takes 12 breakouts that have run their 20
  sessions to judge one; fewer is "too few to judge", which is not a
  verdict. A judged screen is **on watch** when fewer than 50% of those
  breakouts were up at 20 sessions **and** the median breakout trailed the
  benchmark over the same sessions. Both, not either: a screen that beat a
  falling market is doing its job, and so is one that lags a roaring market
  while most of its breakouts rise. Otherwise it is holding.
- **On watch is a label and nothing else.** The screen is not hidden, not
  reordered and loses no name. The label and the numbers behind it show on
  the record page, on the screen's own page and in one line on the front
  page. It comes off by the same rule on the first night the numbers no
  longer meet it. There is no memory.
- **The only baseline is the benchmark** over the same sessions. There is no
  control group of stocks that did not break out, and the page says so. The
  price history carries no delisted companies, so the figures are flattered;
  the rule is applied to them as they are. With no benchmark figure on file a
  screen cannot be put on watch.
- **The shape screens have no record.** Follow-through cannot rebuild a flag,
  wedge, triangle or squeeze from history, so those six are "too few to
  judge" with nothing counted, and the page says that is not the same as
  holding. A new screen is counted from whatever follow-through holds for it
  and is "too few to judge" until twelve of its breakouts have run.
- **The research ledger** is `research/ledger.yaml`, validated by
  `publish/ledger.py` and published as `research/ledger.json`. One entry a
  question the project put to real data: what was measured, the result, a
  verdict from held, refuted, refused, adopted or open, and where in the
  repository the measurement is written down. Failures stay. An entry may
  only state what the repository already records; an open one says what it
  is waiting for. History before November was squashed, so the earliest
  entries carry the date their result entered the repository.

## An MCP endpoint, public pages only (2026-11-26)

*Closed on 2026-12-09: see "Ask on the site; the public door closed" at the end.*

- **`/api/mcp` lets a reader's own AI ask the site.** It speaks the Model
  Context Protocol over HTTP: a client POSTs JSON-RPC and gets JSON back.
  Seven read-only tools: the edition, the list of screens, one screen, one
  company, earnings, the market's state, and a company search. `/mcp` is the
  page that explains it and carries the one-line connect command.
- **Hand-rolled, not the SDK.** The SDK's HTTP transport is written around a
  Node request and response and a table of sessions. A Next route handler on
  a serverless platform has neither. What this server needs of the protocol
  is five methods, and they are in `web/lib/mcp/protocol.ts` with no
  dependency.
- **Stateless.** No session id is issued, no stream is held open, GET and
  DELETE answer 405. Revisions 2025-06-18, 2025-03-26 and 2024-11-05 are
  accepted and a client asking for anything else is offered the newest.
  Batches are answered, up to twenty messages: 2025-03-26 has them,
  2025-06-18 removed them, and a server that keeps nothing between requests
  cannot know which a client negotiated, so it takes the lenient reading.
- **Public only, for now.** Every tool reads through the loaders the public
  pages use, from the published tree, which never holds the paid half. A
  screen answers with the same free rows its page shows and the true count
  at each stage, and says how many are withheld. A test compares
  `get_screen` with the published `screens/<key>.json` on every screen. The
  reason is that there is nobody to check: a browser session does not travel
  with an AI client, so the endpoint cannot tell a subscriber from anyone
  else, and it is left open with no key.
- **What keeps an open door safe**: nothing behind it writes; a request is
  at most 64 KB; an answer is at most 14,000 characters, and a longer one is
  replaced by a short message saying how to ask for less, never cut in the
  middle; symbols and screen keys are checked against a pattern and against
  the published list before anything is read; one address gets 120 requests
  a minute per server instance, which is a brake on a runaway loop and not a
  quota; answers are never cached. Any origin may call, because there are no
  credentials for an origin to borrow.
- **A subscriber's version is not built, and is the owner's to approve.** It
  would need a token a subscriber copies from their settings and sends as a
  bearer header, a table in Supabase to hold it (hashed, per subscriber,
  revocable, with a last-used time), a check of that subscriber's standing
  on each request, and the tools reading the paid tree for a valid token.
  That is a change to the Supabase schema and to who can reach paid data,
  so nothing here touches either.

## Price levels, a reclaim screen, and when the indexes disagree (2026-11-26)

- **Anchored VWAP** (`patterns/avwap.py`): the average price paid since the
  last report, since a live setup cleared its level, and since the year's
  first session. Computed from daily bars, each session's typical price
  weighted by its volume, and labelled "from daily bars" wherever it is
  shown, since a true VWAP needs every trade. The report's session is the
  heavier of the report day and the day after, because the source gives
  the day and not the hour. Drawn on the stock chart.
- **Prior-week high and low** sit with a stock's levels, with its normal
  day's range beside them.
- **Reclaim** (`patterns/reclaim.py`, dials in `patterns/params.py`): the
  daily version of a sweep. A session trades under the previous calendar
  week's low and a close comes back above it. Nothing is fitted, so its
  whole history replays from bars and its record starts measured rather
  than empty; the replay uses the same rule on each past day's own bars.
- **Index divergence** (`rankings/indexes.py`): one sentence on the breadth
  page when one of the indexes closes at a 20-session extreme and the
  others do not. Nothing when they agree.

## Options volume, a volatility line, and the morning's movers (2026-11-26)

- **Options volume** (`catalysts/optvol.py`): read off the chains the
  nightly already downloads, in the same pass as gamma, so no request is
  added. Only volume from the chain's latest session counts, since Yahoo
  shows a contract's last day traded. A contract is unusual at twice its
  open interest and at least 500 contracts; the board lists names with
  2,000 or more. Gated as the gamma board is: a few rows free, the rest
  for subscribers.
- **VIX against VIX3M** (`catalysts/volatility.py`), one line beside the
  regime. Calm under 15 and a ratio under 0.90; uneasy from 20 or 0.95;
  stressed from 30 or a ratio of 1, when near-term fear is priced above
  the three-month.
- **Before the bell**: the morning earnings run posts the names on a screen
  moving 3% or more before the open, up to eight each way, to the edition
  room once a day. Discord only, since which screen a name is on is the
  paid half, and the post says these are quotes in thin trading.

## Two things taken from Market Desk's own fixes (2026-11-27)

- **CPI and the jobs report are kept from the BLS schedule** as well as read
  from FRED (`catalysts/releases.py`, `BLS_SCHEDULE`). FRED lists a release
  only a few weeks ahead, so the calendar and the week ahead never showed
  more than the next print. The BLS had all of 2027 out. FRED still wins on
  any date it lists, since it hears first when a release is moved; the kept
  dates fill what it does not list yet. The nightly warns 45 days before
  they run out.
- **The chain stage has a clock** (`catalysts/chains.py`): forty-five minutes
  for the whole sweep, the largest companies asked first, so a night when a
  source answers slowly costs the smallest names their chain and not the
  whole run. Once Yahoo stands down OCC is not asked either, since its book
  has nothing to join to, and OCC itself stands down after three silences
  in a row, not eight.

## The desk's sentence per name, and its gap fade watch (2026-11-27)

Market Desk's export went to schema 1.9 with two additive blocks, and both are
now read.

- **`stories`**: the one sentence the desk's brief leads each ranked name
  with. It is shown at the top of a stock page's "Flagged by the market sweep"
  section, marked as the desk's brief and dated by the run it came in, and
  flagged when that run is old. It is cut to the site's own names, and cut at
  280 characters if it ever runs past the one line the contract promises. A
  name without one has none: the desk's brief only ranks a few dozen names a
  night. Stories are about one night, so a later run without them clears them.
- **`gap_fade`**: liquid names that gapped with no filing and no results
  behind the move, eight a side, with the desk's own 90-day record for each
  side. It has its own page, `/market/gap-fade`, public. Names the site does
  not follow are kept, without a link, because the list is the desk's. The
  record line says "too few readings" while the desk marks a slice thin, and
  never calls the list trades: the desk itself never scores it.

## Market holidays are known, not inferred (2026-11-27)

The night after Thanksgiving the nightly's gate took the holiday for a session
nobody had published. Its only guard for holidays was "the data branch was
written in the last four hours", and by 1:42am Friday it had been a day. So it
rebuilt Wednesday's edition for forty minutes and posted it to Discord a
second time, with the briefing and six earnings cards, under a "1 day behind"
warning.

The NYSE's full closures for 2026 and 2027 are now in
`data/market_calendar.py`, and the gate keeps the same list in bash because it
runs before the checkout. `tools/test_calendar.py` fails if the two differ and
runs the gate's own lines against the clock of that night. The pre-publish
staleness check and the morning line use the calendar too, so the line written
on a Wednesday before Thanksgiving is for Friday. The nightly log warns 45 days
before the list runs out. The four-hour guard stays for a closure nobody listed.

## An expiry's volatility reading stays near the money (2026-11-28)

The first full night on OCC's books put Marten Transport top of the High IV
page at 494%, with GRNT, NTST and FCPT near 400%. Each was a thin chain: its
six nearest strikes a side reached deep in the money, where a wide two-sided
quote (7.90 by 11.50 on a 7.50 call, stock at 11.77) passes the "believed"
test and implies a volatility near the 500% ceiling. A strike now has to be
within 25% of the price to count towards an expiry's reading. Those four
expiries have no reading inside that band, so the names drop off the page
rather than show a wrong number. The same morning, with and without the band:
no expiry of AAPL, NVDA, TSLA, SPY, SMCI, GME, MSTR or F changed. Gamma is
untouched; it reads every contract.

## The weekly wrap goes out once a week, by two routes (2026-11-29)

GitHub never delivered the wrap's Saturday slot: not on 11/21 and not on 11/28.
A scheduled task now starts it by hand each Saturday as a backstop, as the
nightly, quotes and earnings jobs already have. With two starters, either can
arrive after the other, so the wrap keeps a note on a `wrap` branch of the
session it last covered and stands down for one that has had a wrap. It also
stands down until the published tree holds the week's last session by the
market calendar, so an early start cannot wrap Thursday and then Friday.
`force` overrides both.

## Class shares are asked of Yahoo in Yahoo's spelling everywhere (2026-11-29)

The nightly log showed "No earnings dates found" for BRK.B, BF.B, LEN.B,
HEI.A, MOG.A, GEF.B, UHAL.B, BH.A and PBR.A every night. Quotes and option
chains already asked Yahoo for BRK-B; the earnings-date lookup, the analyst
forecast and the old single-source chain still asked for BRK.B, a symbol Yahoo
does not know. All three now use `yahoo_symbol`. Asked again the same evening,
BRK.B, BF.B and LEN.B came back with their dates.

## The week ahead goes out once a week, by two routes (2026-11-29)

The same as the wrap. GitHub delivered the Sunday 7pm ET slot four hours late
on 11/22 and had not started it by 6:10pm ET on 11/29. A scheduled task starts
it each Sunday at 7:21pm ET as a backstop. The post notes the Monday of the
week it covered on a `weekahead` branch, so whichever start comes second, the
same evening or after midnight, stands down. `force` overrides.

## The nightly stands down when the session's prices are not out yet (2026-12-02)

On 12/1 GitHub's own slot started the nightly at 7:05pm ET. The gate rightly
said Tuesday had closed and was unpublished, but the data plan did not have
Tuesday's bars yet. The run went on anyway, rebuilt Monday's edition for
forty minutes and posted it to Discord a second time under a "1 day behind"
warning. A step after the price fetch now compares the newest bars with the
session the gate expects. If they stop short and the data branch already
holds the session they stop at, nothing new can be published, so every later
step stands down and the next start (1:41am ET) picks the session up. A run
that would publish an older session the branch does not have still goes
ahead, and so does a start by hand with `force`.

## Four taken from Market Desk's week (2026-12-02)

- **Share counts across a split.** Filed share counts are as filed, so a
  4-for-1 read as +300% dilution and a reverse split as a 95% buyback. When
  the count moves by half or more, a split on record (the nightly's own
  `splits_applied`) between the two quarters, or up to 150 days after the
  latest, puts the year-ago count on today's basis, and only if that at least
  halves the change in log terms. A reverse split with real issuance beside it
  still reads as the issuance. A count twenty times another is a units slip in
  the filing and is not shown (PURR read +236,349,449%).
- **A chain must agree with itself.** An expiry's reading has to sit within
  0.4 to 2.5 times what its at-the-money straddle implies. A chain where most
  checkable expiries disagree, where three or more expiries read exactly the
  same (Yahoo's fill when quotes are missing), or where a big chain is quoted
  two-sided on under 2% of it, is set aside: no volatility readings, open
  interest and gamma stand. When ten or more chains and 30% of those checked
  are set aside, the night's quotes are judged broken and no High IV reading
  is kept. This is Market Desk's rule from the night of 12/1, when AAPL read
  114% beside a straddle pricing 0.63%.
- **The EPS record.** The nightly already fetches each company's earnings
  table for its dates; it now keeps the reported figure and the estimate too
  (migration 018), so each company gets "beat the estimate N of the last 4"
  with the latest quoted, at no extra request. No surprise percentage: near a
  zero estimate it means nothing.
- **Where the open interest sits.** The six strikes with the most open
  interest within 20% of the price, and the chance the options give of
  closing beyond each, and touching it, by the next monthly expiry a week or
  more away. Carried in the gamma profile, so it is free or paid exactly as
  the company's gamma is. Not computed for a chain that was set aside.

## The options cone, and volume pace on the stock page (2026-12-02)

Two ideas from Market Desk's private pages, built from data The Tape already
has.

- **The cone.** Each gamma profile now keeps the move each expiry's
  volatility prices, one standard deviation, volatility x sqrt(days/365),
  from the readings that passed the chain's own straddle check. It is
  published on every stock page as `implied_cone`, public, because it is
  volatility, which the High IV page already publishes in full, not the
  option book. The chart draws it as two dotted lines from the last close
  out to the furthest expiry inside two months, a point a weekday, with the
  variance interpolated between expiries so the cone widens with the square
  root of time and bends at a priced event. Switchable with the chart's
  other layers. About two closes in three should land inside it if the
  options are right about size; it says nothing about direction.
- **Volume pace.** The quotes already carried the day's volume and a usual
  day's, and the stop-press list already worked out a pace, assuming volume
  arrives evenly through the session. It does not: the open and the close
  carry most of it, so a straight line called every morning busy (1.6 times
  too high at 10:00). The pace now divides by a typical intraday curve, and
  the stock page shows it under a delayed quote from today's session:
  "Volume 2.3x its usual pace". Not shown in the first twenty minutes.

## The Market Desk token says when it is about to lapse (2026-12-06)

The fine-grained token The Tape reads the desk with expires, and on the night
it does the desk's signals simply stop arriving. GitHub sends the token's
expiry back on every answer, so the nightly now keeps it and, from 14 days
out, says so twice: a "MARKET DESK TOKEN NEEDS ATTENTION" line in the log,
and the desk row in the source report marked partial with the date, which
puts it in the edition's "not at full strength" note and the weekly #ops
post. It needs no setting: a regenerated token brings its new date with it.
The probe's `desk` section prints the same date on demand.

## Sectors, reworked to lead with the market (2026-12-08)

The Sectors tab arrived as boxes of prose with a 50-day badge on every name,
and read like a template. It now leads with what the prices did and keeps the
writing as the second layer:

- **A switch for the window.** Day, week, month, three months. Everything on
  the sector page answers for the window chosen: the heat map, the leaders
  and laggards, and the table.
- **The heat map.** One block per layer, one tile per name, shaded by its
  return and always printing the figure, so the colour is never the only
  carrier. Speculative names have a dashed outline; clinical-stage names a
  star; names outside the universe are hatched and say n/a. Each block shows
  its middle name's return, not its average, so one outlier does not set the
  tone of a layer.
- **The basket line.** Each theme is drawn as an equal-weight basket of its
  tracked names, indexed to 100 six months back. Equal weight on purpose: a
  cap-weighted chip basket is mostly Nvidia.
- **The table** sorts by any column, filters to solid, speculative or names
  with an event inside the window, shows a three-month shape, a bar for the
  distance from the 50-day, and the RS rating. It opens at 15 rows.
- **Event flags** on a layer appear only when its nearest dated event is two
  weeks out or less. With the two-month window most layers had one, and a
  flag on most is a flag on none.
- The 50-day standings stay, as one stacked bar. Dated events run down the
  page as dates; estimates with no date yet are listed apart from them.
- The hero uses the ticker tape's dark band, so the section reads as part of
  The Tape rather than a separate site.

## 8-K filings named item by item (2026-12-08)

The desk writes one row per 8-K: `reason` is `8K_` plus the highest item
number, and `detail` lists every notable item. The stock page labelled the
row from `reason` alone, and the highest number is not the most important
one: an earnings release filed with an executive change read only "A
director or officer changed", and on the 2026-12-04 data 45 filings were
labelled that way. A restatement notice (4.02) filed beside an executive
change would have been hidden the same way.

The page now reads the items from `detail` (lib/eightK.ts), names each, and
puts the two serious ones first in the warning colour: 4.02, past results
can no longer be relied on, and 4.01, an auditor change. Since 2026-12-05
the desk keeps the item row for those two even when the filing also tripped
a red-flag keyword, which it used to replace with a bare "red flag".

## A share banner drawn in the site's own style (2026-12-08)

Every page without a card of its own (the Sectors tab, stock lists, the
legal pages) shared one fixed banner, `og.jpg`: a generated picture of
glowing chart panels whose small lettering was gibberish ("TIMPLIF CHART")
and which carried a generator's watermark in its corner. It is replaced by
`share-banner.png`, set in the site's faces and colours: the lime square and
wordmark, the tagline, the sections by name, a base that tightens under a
dashed pivot and breaks out on a volume spike, and a heat strip. It carries
no figures, so it cannot go stale. A new file name rather than a new picture
under the old one, because sites that show link previews keep a picture by
its address. The front page still shares the nightly read card.

## Indexes and ETFs, on a map of their own (2026-12-08)

A page under Market (`/market/etfs`) and a page per fund (`/etfs/<SYMBOL>`).

- **Hand-picked, about a hundred.** `config/etfs.yaml`: broad market, style
  and factor, the 11 sectors, tech and growth themes, health, cyclicals,
  energy and materials, abroad, bonds, and commodities, currencies and crypto.
  No leveraged or inverse funds: they reset daily, so their week and month are
  not the index's.
- **No new requests.** Their bars already arrive with the grouped-daily call
  that stores the whole market. `data/market.load` puts them in `series`
  beside the universe and never in `universe`, so no fund reaches a screen, a
  breadth count, a stock's RS or the stock search index. Checked end to end on
  the offline fixture: none of the 94 is among the stock pages, the search
  index or any screen.
- **The reading** (`rankings/etfs.py`): returns over a day, week, month, three
  months, year to date and a year; distance from the 50- and 200-day lines and
  from the 52-week high; a three-month shape; and an RS ranked 1 to 99 among
  these funds only, with the stocks' windows and weights. The page says it is
  not comparable to a stock's RS. A fund whose recent bars hold a one-day move
  no fund makes (the radar's own test) shows no figures.
- **The indexes themselves** (S&P 500, Nasdaq Composite, Dow, Russell 2000,
  VIX) do not trade, so they come from Yahoo once a night
  (`data/index_levels.py`). A night Yahoo does not answer, or answers with an
  older close, marks the index missing and says why; an old level beside
  tonight's funds would read as tonight's. The VIX is coloured by what it
  means for stocks: up is red.
- **The Sectors pages' funds** (78 named, 43 of them not on the map) are read
  the same way and get pages, so those ETF cards show a price and link to the
  fund. They stay off the heat map and out of the fund RS ranking.
- Funds appear in the search box, marked ETF, and open their own page.

## Levels and screens for the funds (2026-12-08)

Each fund page now carries what a stock page does where a fund has it:

- **Levels.** Support and resistance (prices turned at three or more times in
  120 sessions), last week's high and low, the average daily range, and VWAPs
  anchored to the breakout and to the first session of the year. The same
  functions the stocks use, on the fund's bars. No earnings anchor: a fund
  does not report.
- **Screens.** The stock screens' detectors and default dials run on the
  funds, every screen but the IPO base (a fund's launch is a new wrapper, not
  a new company). Published apart from the stock lists: on the fund's page
  (every screen it is on, the first drawn on the chart with its base and
  pivot, and the nine checks) and as a "Fund setups" table on Indexes & ETFs
  listing what is building or just broke out. A screen's RS floor reads the
  fund's RS among funds, and the pages say so.
- Checked on the offline fixture end to end: no fund on a stock page or in a
  stock screen. On real prices for the 2026-12-07 close, 64 of the 94 funds
  were on at least one screen and 21 were building or fresh (CIBR a fresh
  blue-sky breakout, XLU a fresh triangle).

Moved the same day to the Sectors tab, first in its menu, at `/sectors/etfs`;
fund pages light the Sectors tab. `/market/etfs` redirects, so links already
shared still work.

## The Screener, Early leaders and emerging themes (2026-12-08)

- **Screener** (`/screens/screener`, `publish/screener.py`). Market Desk's EQS
  screen carried over with the same arithmetic, so a preset finds the same
  names on both: returns over 1, 5, 21 and 63 sessions, distance from the
  52-week high and low, volume against the prior 30 sessions, median dollar
  volume, which of the 20/50/200-day averages the close is above, the 8-day
  EMA against the 21-day, and the desk's breakout and retest flags. The
  desk's four presets (Finviz upside, Finviz downside, Upside with trend,
  Leaders) keep their thresholds. The Tape adds its RS and three-month RS
  change, industry, S&P 500 membership, desk signals, days to the next report
  and the Early leaders signs. One compact file for the whole universe,
  fetched by the page and filtered in the browser.
- **No screen membership in it.** The table covers every stock, so a screen
  column would hand back every Forming list at once. It carries none, and
  `tools/check_public_data.py` now fails a tree whose screener has one.
- **Early leaders** (`/screens/early-leaders`, `rankings/early.py`). Five
  yes-or-no signs, never a score: RS waking up (80+ from 60 or below three
  months ago), a new uptrend starting (above a rising 200-day after months
  mostly under a flat or falling one), sales growth higher in each of the
  last three filed quarters, the industry's RS up over one and three months,
  and more tracked funds adding than selling. A stock is an early leader
  when it has both price signs; the other three are evidence beside it, and
  a sign that cannot be measured shows as unknown, not failed.
- **Emerging themes.** A theme is flagged when its members' median RS is up
  10 or more over three months, its share above the 200-day is up 20 points
  or more, and at least half of it is above now.
- **The test.** `research/early_study.py` asks the two price signs at past
  dates, a month apart, using only the bars up to each, and compares the
  flagged stocks' next three months with the whole universe's. It runs on
  the nightly's database through `.github/workflows/study.yml`, which
  restores that database read-only and publishes nothing. The page says the
  result is pending until it is in the ledger.

## First answer: do the early-leader signs beat picking at random? (2026-12-08)

`research/early_study.py`, on the nightly's database (study run 48166778025,
database from nightly run 48119520743, universe 2,611). Six test dates a month
apart from 2026-04-08 to 2026-09-08, each asking the two price signs with only
the bars up to that date, then measuring the next 63 sessions.

| Date | Flagged | Flagged mean | Universe mean | Top-tenth finish |
|---|---|---|---|---|
| 2026-04-08 | 45 | +7.72% | +13.97% | 13.3% |
| 2026-05-07 | 27 | +5.13% | +10.50% | 11.1% |
| 2026-06-08 | 35 | +1.94% | +8.63% | 8.6% |
| 2026-07-09 | 41 | +4.78% | −2.01% | 14.6% |
| 2026-08-07 | 47 | −1.25% | −5.97% | 12.8% |
| 2026-09-08 | 46 | +10.26% | −3.93% | 26.1% |

Pooled, 241 flags: mean +4.83% against the universe's +3.46%; 53.9% beat the
universe median (a coin flip is 50%); 14.9% finished in the top tenth (random
is 10%).

What that is and is not. The flagged stocks lagged the universe on the three
dates when the whole market was rallying hard and beat it on the three when
the market fell, so the lean is toward holding up better, not toward catching
the fastest risers. 53.9% against 50% is inside what chance gives on this
many flags. The top-tenth rate is the more interesting figure, but the same
stocks are flagged on neighbouring dates and the windows overlap, so 241 flags
are far fewer than 241 independent tests. Six dates in one year is one market,
not a verdict, and the universe is tonight's, so anything delisted since is
missing. Recorded as open, with the page saying so.

## The pink sheet: a new look, five tabs, and the site as one front page (2026-12-08)

The site started as screens and charts and grew a market tab, sectors, funds,
options, earnings and research around them. Six tabs and a sidebar carried
eighty-three links, twenty-four pages answered seven questions between them,
and the look — cool paper, lime highlighter, a condensed grotesque — read to
its owner as generic. This is the redesign that followed, approved from a
clickable mockup before any of it was built.

**The look.** A financial paper: salmon newsprint by day, the same paper under
a lamp by night, claret as the one accent, Playfair Display for headlines,
Newsreader for sentences, Hanken Grotesk for labels and JetBrains Mono for
every figure. `web/styles/tokens.css` is day-first now and night is the
override; the tape strip is ink by day and stays paper at night. Three looks
were mocked (a colour-blocked floor, a terminal, this); this one was chosen.
The share cards, the weekly email, the app icon and the link banner take the
same palette and faces. Claret sits nearer to loss red than the lime did, so
the rule that gain and loss always carry a glyph and a sign matters more.

**The map.** Five tabs: Today, Markets, Stocks, Research, You. Each opens on a
page with a short row of pages under it, and that row stays at the top of the
window. A page that answered one question from several angles — which groups
lead, what options say, whether any of it works — is one entry, and its angles
are a view switch on the page (`web/lib/nav.ts`, `ViewSwitch`). The views keep
their own addresses, so they can be linked to and prerendered. Every address
the six-tab site used redirects permanently (`web/next.config.mjs`); stock,
fund, industry, theme and sector-series addresses did not move.

**Today** leads with the market read as a claret splash and the count of
checks in gear, then the week ahead, the index box, the session's movers, what
cleared a pivot, the leading groups and the news. The leadership layers, the
strength matrix and the strongest three left it for their own pages.

**The stock page** keeps price, strength and the chart on top and puts the
twenty sections that ran under them into six tabs: Overview, Chart & levels,
Earnings, Options, Ownership, News. The open tab follows the address.

**New.** Compare (two to five stocks or funds from the same start). Macro,
with Treasury yields as a new nightly source (`data/treasury.py`): the curve
against a month ago, the 2-year and 10-year over a year, beside the VIX term
structure and put/call the site already had. Four long-term screener presets
on the business — Value, Growth, Quality, Dividend — from the filings the
stock pages read. Emerging themes and Alerts as pages of their own.

Not done, and said so: a sentiment survey for Macro (no clean source yet), and
letting a reader pin and hide the blocks of Today (after launch, once it is
clear which blocks people use).

## A tighter free tier (2026-12-08)

The owner's judgement was that the free site gave too much away: the three
most recent additions (the screener, early leaders, the fund pages' levels)
had shipped entirely free. The rule adopted: **free shows what the market did;
paid shows which stocks to act on, and the tools.**

What moved behind the wall, each as a sample with its true count beside it:
screens from ten names a stage to five; the day's breakouts to the strongest
five by RS; the screener to each preset's first five rows, with the table, its
filters and the long-term presets paid; early leaders to the signs, the test
result and three names; a stock page's Levels and Options tabs, and a fund
page's levels, on all but a handful of sample pages; fund setups to three;
each sector series to its first layer and the outline of the rest; Compare to
two names.

What stays free: the daily read, the indexes, the heat maps, sector rankings,
breadth, the calendar, movers, news, the track record and the research ledger,
Congress trades, and a watchlist with a free account.

As everywhere else on the site, locked means absent, not hidden: the public
data branch does not carry what is withheld (`publish/gated.py` splits each
file; `tools/check_public_data.py` fails the nightly if one is published
whole). The sector series are the exception in kind, written down in the
README: gated on the site, readable in the repository.

Two things this costs. The stock pages are what search and shared links land
on, so only two tabs are locked and the chart with its base, pivot and
averages stays free on every stock. And the data changes at the first nightly
after the switch, not at the deploy: until then the new pages read the old,
whole files and show them whole.

## Ask on the site; the public door closed (2026-12-09)

- **`/api/mcp` is gone, and so is its page.** It let anybody's AI query the
  site with no sign-in. It only served what a signed-out visitor could read,
  but it served it structured and in bulk, which made it the easiest way to
  take the site's data wholesale. The owner's priority is that the site is not
  copied; a door built for machines works against that. `/mcp` and
  `/research/made/ai` redirect to `/ask`.
- **`/ask` replaces it, for subscribers.** The same lookups (now eight, in
  `web/lib/ask/tools.ts`), asked on the site in the reader's own words. The
  answer is short, says which close it is for, and links the pages it came
  from: it is a way into the site, not a substitute for it.
- **Who may ask is decided in the database.** `ask_spend` in
  `supabase/ask.sql` checks `is_subscriber()` and counts the day's questions
  in one step, called with the asker's own token. The route cannot overrule
  it, and if the count cannot be taken the question is not asked. This is the
  one route that spends money per request, so the cap fails closed.
- **25 questions a New York day**, changed with `ASK_DAILY_LIMIT` on the host.
  What is stored is who asked and when. Not the question, not the answer.
- **The small model.** The work is choosing a lookup and reading a screenful
  of JSON back in plain words. It answers from the lookups only: no web, no
  figures from memory, no advice, nothing off the subject of markets and this
  site.
- **A subscriber's lookups read the subscriber's copy.** A screen's lookup
  asks for the whole list through the asker's token and falls back to the
  public sample when the database says no. Nothing in the lookups decides
  entitlement.
- **The answer is not trusted as markup.** It is rendered as paragraphs,
  bullets, bold and links, and a link is only a link when it is a path on this
  site.
- **Hidden until it is on.** With no `ANTHROPIC_API_KEY` on the host, the
  masthead button, the row on Today, the entry under You and the row in search
  are all absent, and `/ask` says it is not switched on yet.
- **Not verified against the real model.** The route was tested end to end
  against stand-ins for the database and the model. The first real question,
  with a real key, is the test of the model's own behaviour.

## Buybacks: announced, spent, and the window (2026-12-09)

- **Three facts, kept apart.** What a company announced (permission), what it
  spent (action) and when it can buy (timing) are different things known to
  different degrees, and the page shows them as three lists rather than one
  score. A programme is not a purchase, and many are never completed.
- **Spent and authorised come from XBRL, in the fundamentals pass.** The same
  companyfacts document, the same request: cash paid to repurchase stock by
  quarter, and the programme and what is left of it where the company tags
  them. Stored in `buyback_facts`, apart from the fundamentals row, because a
  bank has no revenue line that module reads and buys back all the same.
- **Every figure carries its date.** A programme is often stated once and not
  restated for years (Micron's $10B is tagged as of 2018; Apple's last tagged
  total is from 2021). Shown with "last stated", never as if current. What is
  left is dropped once it is older than about eighteen months.
- **A new programme is found by opening 8-Ks.** A buyback has no item number.
  Each company's recent filings are listed from data.sec.gov (one request a
  company a night, the longest-unasked first, stopped by the clock), and each
  8-K under items 1.01, 2.02, 7.01 or 8.01 not seen before is opened. Only the
  passages that mention a repurchase are read.
- **Read by the small model, checked against the text.** The model says
  whether it is a new or enlarged programme and how large. Its quote must be
  in the passages and its dollar figure must be one the passages contain, or
  the reading is dropped. Without a key a deliberately narrow rule reads them
  instead: a missed announcement costs a day, a false one is an alert about
  nothing.
- **"We bought 2 million shares last quarter" is not news.** Every results
  release says it. Only a decision of the board counts.
- **The window is an estimate and says so.** No filing states it. By common
  practice a company stops buying about two weeks before a quarter ends and
  starts again two trading days after it reports; that is worked out from the
  company's own reporting dates and labelled "likely" and "about" wherever it
  appears, with what the date rests on. A 10b5-1 plan is not bound by it.
- **Paid, with a sample.** The first five rows of each list are public. The
  lists in full and each stock's own block are the subscriber's
  (`STOCK_PAID_KEYS`, `split_buybacks`).
- **The room is told once.** One Discord message a night for programmes not
  yet posted, largest first, with the size against the company's market
  value. Same evening, not same minute: this is not a news wire.
- **Not verified against live filings from here.** The figures were checked
  against real companyfacts for six companies. The 8-K reader was tested on
  written examples, because this sandbox cannot reach the archive the filings
  are served from. The first nightly is the test.


## Filings worth knowing: red flags, senior changes, restructuring (2026-12-09)

- **One sweep, several readers.** Each company's recent filings are listed
  once a night from data.sec.gov into `filing_log` (`data/filings.py`), and
  everything that reads filings reads from that log: the flags, the senior
  changes, and the buyback reader, which used to keep its own list. The next
  trackers (offerings, large stakes) are more readers of the same log, not
  more requests.
- **A red flag is the company's own item number.** An 8-K under 4.02 is a
  company saying its filed statements cannot be relied on; 4.01 an auditor
  change; 3.01 a listing notice; 1.03 bankruptcy; 2.04 a debt called in; 2.06
  a write-down; 2.05 a restructuring. No document is opened and nothing is
  interpreted. The page says the filing exists and links it.
- **Senior changes are read, and quoted.** Item 5.02 covers everything from a
  chief executive resigning to a director joining a committee, so those
  filings are opened. The small model says who, which office, leaving or
  arriving, and when; the office must be one of five (chief executive, chief
  financial officer, chief operating officer, president, chair), the quote
  must be in the filing, and a name the filing does not contain is dropped.
  Without a key a narrow rule reads them and gives no name.
- **Three lists, not a score.** Red flags, executive changes, restructuring.
  An auditor change is often routine and a write-down often overdue; ranking
  them against each other would be an opinion.
- **The room hears the serious ones.** Restatements, listing notices,
  bankruptcies, debts called in, auditor changes, and a chief executive or
  chief financial officer leaving or arriving. Write-downs, restructurings and
  the other offices are on the page only.
- **Paid, with a sample**, on the same terms as buybacks: five rows of each
  list are public, the lists in full and each stock's own are the
  subscriber's (`split_filings`, `STOCK_PAID_KEYS`).
- **Same caveat as buybacks.** The item-number flags need only the listing,
  which was checked against real data. The reader of 5.02 filings was tested
  on written examples and meets real filings on its first nightly.

## Offerings and large holders, as two more lists of Filings (2026-12-09)

- **Same page, same log.** Offerings and large holders are two more readers
  of `filing_log` and two more lists on Stocks › Flows › Filings, not pages
  of their own: the same paywall split, stock block, Today section and
  Discord message.
- **An offering is read from the prospectus cover.** Forms 424B5, 424B4 and
  424B7 (`data/offerings.py`). The same forms are used for bonds, far more
  often, so the cover is read and anything that is not common equity or
  convertible into it is dropped. The quote must be on the cover and each
  figure must be one the cover states. The size is shown against the
  company's market value.
- **Launch and pricing are two filings and two rows.** A deal is usually
  filed once "subject to completion" and again priced. The first is the one
  that moves the stock, so it is not held back to merge with the second.
- **An at-the-market programme is permission, not a sale**, and the page
  says "can sell up to". Holders reselling is supply, not dilution, and says
  the company gets none of the money.
- **A private sale is 8-K item 3.02**, taken by item number, unopened.
- **A large holder is read from the filing's own fields.** Schedules 13D and
  13G have been structured data since late 2024 (`data/stakes.py`); no model
  is asked. A group's members each repeat the combined stake, so the largest
  figure is the group's.
- **A filing is kept only when it is about the company it was logged under.**
  A Schedule 13G is listed under the holder as well as the issuer. An asset
  manager this site follows files hundreds about other companies; those are
  dropped by comparing the filing's issuer number with the company's. No
  issuer number, no row.
- **13G amendments are not logged.** An index fund's quarterly update of a
  passive stake is not news. A new 13G, a 13D and a 13D's amendments are.
- **The room hears** the company selling stock or convertibles and a new
  13D. Holders reselling, private sales and passive stakes are on the page.
- **Not seen against real filings.** SEC's archive refuses this sandbox, so
  the cover reader was built on written covers and the 13D/13G field names
  are matched loosely from the published schema. If the field names miss,
  nothing is kept and the nightly's line shows every schedule as "about
  another company"; that line is the first thing to read after a run.

## Filings, widened and cross-referenced (2026-12-09)

- **Late reports and deals are taken from the form.** NT 10-K and NT 10-Q
  (a report that will be late) join the red flags. Tender offers, merger
  votes, proxy fights, a change of control and a completed acquisition are a
  Deals list. No document is read: the form, or the 8-K item, is the fact.
- **A form somebody else can file is checked against SEC's header.** A tender
  offer is filed by the buyer about the target and is listed under both. The
  filing's header names its subject company; the event is kept only for
  that company. One small request, and only for those forms.
- **Planned insider sales are Form 144, $1M and up.** The notice comes before
  the Form 4 the Insiders view reads. It is a notice of intent, not a sale,
  and the page says so, and says when the sale was arranged under a plan set
  in advance. There are hundreds a night; a floor keeps the list readable.
- **A lock-up date is an estimate and is called one.** 180 days from the
  first day of trading. The company's own terms are not read, early-release
  clauses are not known, and a company that listed without an IPO has no
  lock-up; the row says "a standard lock-up would end about".
- **Index changes are dated the night they are seen**, in a public copy of
  the constituents asked for nightly. That is on or after the effective day
  and well after the announcement, when most of the forced buying happens.
  S&P does not publish announcements in a form a job can read.
- **"Lined up" is the cross-reference.** Every signal belongs to a family
  (insiders selling, the company selling stock, a buyback announced, a red
  flag, a senior departure, a 13D holder, a deal, a lock-up ending, an index
  change), and a company is listed when two or more families are present in
  the same thirty days. A family is what is happening, not which form said
  so: a notice of sale and the sale are one thing. Open-market insider
  trades come from the Form 4 data the site already has, with a floor
  ($2M sold, $100K bought) so routine selling is not a signal. Known pairs
  get a plain sentence ("The company is buying its stock while its insiders
  sell theirs"); the rest say how many things. A coincidence in time, set
  out with dates. Not a score and not a call.
- **Every row says what else is going on at the company** ("Also at MU:
  Buyback announced · Insiders selling"), from the same signals.
- **Watchlist alerts now cover filings.** One email a night to a subscriber
  with alerts on, when a starred stock has a flag, a senior change, a sale of
  stock, a buyback, a 13D, a deal, a large notice of sale, an index change or
  a lock-up within a week. Same switch as the pivot alerts, same subscribers-
  only rule. Sent once: the mark is on the event in the nightly's database,
  not on the person, so no address or account id is kept there. Not sent on
  a rerun.
- **Ask can read all of it**: `get_filings` and `get_buybacks`, on the same
  terms as the pages (the sample for a reader, the whole for a subscriber).
- **Not seen against real filings**, as before: the Form 144 field names and
  SEC's header layout are from memory of the published formats. Each reader's
  line in the nightly log counts what it opened, kept and dropped.

## The screens meet the filings (2026-12-09)

- **A setup row carries what has been filed about the company.** The same
  thirty-day signals the cross-reference uses, as small badges on every
  screen row, card and Forming row: green for what leans with a long setup
  (insiders buying, a buyback announced, a 13D holder, joining the index),
  amber for what leans against it (a red flag, a senior departure, the
  company or its insiders selling, a lock-up ending). A deal and a
  restructuring are left untoned. Not shown on the screens that read
  downward, where the tones would be backwards.
- **A badge is a filing beside a shape.** It has a date and links to the
  stock's filings. It does not change a rating, a stage or a screen.
- **"On a screen" on the Filings page has no public sample.** It names
  stocks that are forming or freshly broken out, which is the subscriber's.
  The public file carries its count and no rows, and the leak check fails
  the build if it ever carries one.
- **Buyback windows join the alert emails**: once, when a starred stock's
  window is estimated to open within five days, and called an estimate.
- **From the first night of real filings**: a senior change a filing calls
  "previously announced" is not listed, and an "offering" with no size, no
  share count and no stated way of selling (a registration for some later
  exchange) is not one.

## Share count, the event record, dividends and IPOs (2026-12-09)

- **Whether a buyback shrinks the company is a separate fact from what it
  cost.** The weighted-average diluted share count for the latest quarter or
  year filed, against the same period a year before. Both figures come from
  the most recent filing that states each period, so the year-ago count is
  the one restated for any split since; checked against six companies' real
  filings, one of them through a four-for-one split. A change past 40% is a
  merger or an unrestated split and is left out. Kept for every company that
  files a count, buyer or not: "Share count falling" and "Share count
  rising" are lists on the Buybacks page, and a company that spends on
  buybacks while its count rises is told so in a sentence on its card.
- **What happened next is a record, not a forecast.** For each kind of event
  the median move from the close before the filing to the close five and
  twenty sessions after, against SPY over the same days. The clock starts at
  the close before because SEC's timestamp cannot be trusted to say whether a
  filing landed before, during or after the session. A kind shows no figure
  until ten of its events have settled; the trackers began in December 2026,
  so for the first weeks the table mostly says how many it is waiting for.
  Counts and medians, no names: public in full.
- **Dividend changes come from the history already fetched.** The latest
  regular payment against the one before it at the same frequency, when it
  was declared in the last 45 days. A move from quarterly to monthly is not
  a cut, and a special is not the regular dividend. Found when the company's
  dividend is next looked up, which is within a fortnight, and dated the
  night it was seen. A cut is a warning beside a setup, goes to the room and
  has a row in the record; a raise is on the page.
- **The IPO calendar is Nasdaq's public one**, for every US exchange: two
  requests a night, seven months on the first. Blank-check companies are
  left out by name and by the ten-dollar unit; there are more of them than
  of everything else. A later stage replaces an earlier one and never the
  reverse, because the calendar lists a priced deal under "filed" as well.
- **A lock-up now runs from the day the IPO priced.** With the calendar on
  file the lock-up list is its priced deals and only those. A first day of
  trading cannot tell an IPO from a spin-off or a move between exchanges,
  and only an IPO has a lock-up. Without the calendar the list falls back to
  first days of trading and says so.

## Two shapes of fiscal year that left a hole (2026-12-09)

- **A quarter can be sixteen weeks.** A company on a 52-week year with a
  sixteen-week first quarter (Kroger) files one quarter of 111 days and three
  of 84. Quarters were taken as 80 to 100 days, so the first was dropped, the
  year had a hole, and with a hole there is no trailing four quarters: no
  buyback spend and no fundamentals either. A quarter is now 77 to 120 days.
  Kroger's spend comes to $3.77B and its revenue to $149B, as filed.
- **A year with nothing bought has no fourth quarter to subtract.** The
  fourth quarter is the year less the three before it, and a company that
  bought nothing has no repurchase line in its annual report. When it starts
  buying, the next 10-Qs show last year's three quarters as zeros and the
  fourth is simply absent (CrowdStrike). Where the company has reported the
  full year, its three filed quarters are all zero and the fourth is missing,
  the fourth is zero. A year with any spend and a missing quarter stays a
  gap: that is a missing filing, not a quiet quarter.

## The chart, the watchlist, a stock's calendar, and contracts (2026-12-09)

- **Events are drawn on the price.** A letter at the bar it happened on:
  earnings, insider and Congress trades for everyone; filings and buybacks
  for a subscriber, because those are theirs elsewhere too. An event is put
  on the first session on or after its day, things of one kind on one day
  are one mark, and buying sits below the bar with selling and warnings
  above it. The latest few are spelled out under the chart, since a letter
  is not a sentence.
- **A watchlist row says what the site knows.** One subscriber document,
  `market/watch.json`, carries each stock's setups and distance to pivot,
  next report, thirty-day signals, lock-up and buyback window, so a list of
  forty stocks is one request. Rows with something dated inside a week or a
  warning beside them come first. Subscribers only and whole: it names who
  is on a screen.
- **Three years of months is a grid, not a season.** The bars go back to
  mid 2023. Each month's change is shown for each year, with how many of
  them were up, and no average is called a pattern. The run into earnings
  has a dozen reports and gets a count and a median. Both are the
  subscriber's, with the dated earnings moves they sit beside.
- **Government contracts come from USAspending**, matched by the
  recipient's name or its parent's, strictly: a recipient that cannot be
  placed with certainty is left out. The Defense Department holds its
  procurement data back about ninety days, so every award is dated the day
  it was signed and never the day it was seen; a Pentagon award sorts a
  season back and is not sent to anyone as news. The figure is what has
  been obligated, which the page says, not the contract's ceiling.

## Levels, the RS line, a calculator, analysts, and the Sunday letter (2026-12-09)

- **A gap is what is left of it.** A session whose range sits clear of the
  one before, by 1% and half an ordinary day's range; the part later lows
  (or highs) have not reached is the gap, and one that has been reached to
  the far side is gone. An open gap up is always under the price and a gap
  down over it, so they are drawn on the levels switch as bands. Inside the
  `levels` block, so they are the subscriber's with the levels.
- **Volume by price is an approximation and says so.** One bar a session is
  all the site holds, so each day's volume is spread evenly over that day's
  range. The bands where a stock traded heavily for weeks stand out either
  way; the detail of a true profile does not, and the page and the chart
  key both say which this is. A shelf is a peak and at most two bins beside
  it: a band half the chart wide tells a reader nothing.
- **"At a level tonight" is not a screen.** Five lists read off each
  stock's own chart: on support, testing resistance, into a gap, RS line
  leading, earnings gaps holding. One reading a stock; a close through a
  level is neither kind, and yesterday's close has to be on the same side.
  No base, pivot or stage, and the page says none of it is a setup.
  Sampled in the public tree like the other list pages.
- **The RS line is the stock over the S&P 500, drawn under the candles**,
  on by default, with one dot: the line's latest year-high, and only while
  that is tonight's reading. A dot on every past high buried the line.
  "Leading" is a line at a year's high inside three sessions with the price
  at least 1% short of its own.
- **An earnings gap is listed while it holds.** 4% at the open, a true gap,
  one and a half times usual volume, the latest report only and within 40
  sessions; held means no close under the low of that day.
- **The position size box does a sum and offers no opinion.** Risk, entry
  and stop are the reader's. The prices under each box are ones the page
  already prints (pivot, last close, support, base low, a normal day under
  the close); the stop starts empty. The site still publishes no trade
  plan: it divides two of the reader's numbers.
- **Analyst rating changes are somebody else's opinion, dated.** From
  Yahoo, company by company, because there is no free feed of the whole
  market: the 600 largest every night, the rest when their forecast is
  refreshed, about weekly. Each row carries the day the firm acted and the
  page says a small company's can be a week old when it appears. Grades
  are printed as the firm wrote them; firms do not share a scale. Gated as
  the price targets already were. Unproven until a real nightly: Yahoo
  cannot be reached from the build machine.
- **The Sunday letter was rebuilt around the week.** It now lays the coming
  week out a day at a time (releases, who reports and the move priced,
  lock-ups ending, IPOs expected, buyback windows reopening), then what is
  set up, what companies filed in the week as counts with a few rows, and
  where prices stood against their charts. Counts and first rows only: it
  reads the public tree, since it goes to people who do not subscribe.
  Tiles are two to a row and nothing is set four across; most of it is read
  on a phone and a mail client cannot be asked its width. The Sunday
  Discord post lists the same other dates under the week's earnings.

## Earnings dates from Finnhub's calendar first (2026-12-10)

- **Why.** Yahoo gives a company's report dates one request a company and
  stops answering before two thousand are through. Finnhub's calendar gives
  everyone reporting in a week in one request, on the free key already held,
  so a quarter ahead is about a dozen requests.
- **Precedence.** Finnhub goes first and what it dates is marked fresh, so
  Yahoo is asked only about companies Finnhub did not cover. A date ahead
  from Finnhub replaces another unreported date within 45 days of it: the
  same report by a different guess, which the page would otherwise show
  twice. A row with a reported figure is never removed or downgraded.
- **What Yahoo still does.** A company's past quarters, which the earnings
  moves, the anchored VWAP and the EPS record are measured from, once for
  each company that has none on file, capped at 120 a night. And the
  forecasts and rating changes, which Finnhub's free plan does not carry.
- **A date ahead is "tentative"** whichever source gave it. Only a day that
  has come with a figure in the row is a report.
- Without the key, or on a refusal, the night falls back to Yahoo as before.

## A filing's history is kept, and a catch-up run fills it (2026-12-10)

- **Nothing read is ever dropped.** The 120 days was only how far back the
  lists show. A company's own page now carries everything on file about
  it, newest first, up to sixty rows: a buyback announced two years ago is
  still the programme the company is buying under, and a reader looking at
  the stock should see it. The lists, the counts, the cross-reference and
  the alerts keep their own short windows.
- **A catch-up run reads further back, once.** The readers look five days
  back each night, so on the day a reader is written the lists start empty.
  A run started by hand with `backfill_days` set lists and reads filings
  that far back (400 days at most). Each reader marks what it has read, so
  a catch-up that runs out of time is finished by the next and nothing is
  read twice. It has a deadline well inside the job's limit, because a job
  killed at its limit saves nothing.
- **A catch-up tells nobody.** Posting and emailing look at the last five
  days by the day a filing was made, whatever the run read, and a catch-up
  is run with posting off as well.

## Share-supply dates on the calendar (2026-12-10)

- **Three kinds of date, as far ahead as they go.** A lock-up ending (180
  days after an IPO), a buying company's window opening and shutting for
  about the next two quarters, and a buyback programme's own end date.
  They sit on the Calendar with earnings and on each stock's roadmap.
- **Worked out each night, not remembered.** They come from what is kept:
  listing dates, the IPO calendar, reported quarters, and announcements read
  from 8-Ks, which are no longer dropped. A date a year off is here when it
  comes without anything having to carry it.
- **Each says what it rests on.** A lock-up is the usual term and not the
  company's own; a window is common practice from reporting dates; only a
  programme's end is the company's words, and only that one is drawn as
  confirmed.
- **Sampled like the lists they come from.** The public calendar carries
  the counts and a first few; the rest is the subscriber's, on the calendar
  and on the stock's page.
- The heads-up already existed and is unchanged: a starred stock's holder
  is emailed a week before a lock-up ends and five days before a window
  opens, and the Sunday letter and Discord post carry the week's.

## The lock-up that comes with an offering (2026-12-10)

- **Read from the filing, by rule.** When a company or its holders sell
  through underwriters, the sellers agree not to sell more for a stated
  number of days after the prospectus. The sentence has a settled shape and
  is in the body of the document the offerings reader already opens, so no
  model is asked. It is taken only when the sentence is plainly about a
  restriction on selling: the same phrase also describes the underwriters'
  option to buy more shares, which is not a lock-up and is excluded by name.
- **The longest term stated**, 30 to 365 days. A company and its insiders
  are sometimes held for different lengths, and the last shares to come
  free are the ones a holder is waiting on.
- **Not for a programme that sells over time, and not for a launch**, whose
  clock has not started. A sale filed twice a few days apart is one lock-up.
- **It goes where the IPO lock-ups go**: the Lock-ups list, the calendar and
  a stock's roadmap, the cross-reference, the Sunday letter and the email a
  week before. Unlike an IPO's it is the filing's own term, so it is drawn
  as a date and not an estimate, with a note that underwriters can release
  holders early.
- Offerings kept before this was looked for are reopened once for it.
- Unproven on real filings until a nightly: SEC documents cannot be fetched
  from the build machine, so the rule was written against the usual wordings.

## What the first full night got wrong (2026-12-10)

- **A filing that recounts a change since reversed is not that change.**
  Nvidia's pay filing says its chief executive resigned in November and was
  then reinstated. The reader quoted it correctly and the site said he was
  leaving. A filing is now set aside whole, for its officer changes, when
  it speaks of a reinstatement or has one person both leaving and arriving.
  The page, the room and the watchlist email all use the same rule.
- **A pinned stock is not at a level.** A stock being bought out trades in a
  band a few cents wide and led the list with a level "tested 27 times".
  Under 1% a day of ordinary range, it is left off the board.
- **Yahoo's record of rating changes was four weeks behind** for the largest
  companies on the first night, so the fortnight's lists were empty with
  6,581 actions on file. The page now says how new the newest action is.
  The reader works; the source is late, and a list of the day's changes
  needs a source that is not.
- **The offering lock-up rule found one term in nine.** It logs the sentence
  it could not read, so the wording can be learnt from real filings, and
  the mark it leaves is numbered so those are looked at again when it has.
- **One date a report, whoever gave it.** The first night with Finnhub's
  calendar beside Yahoo's showed 1,778 companies reporting on two days a
  day apart. The table now records whose each date is, and the calendar
  takes one date for dates within 45 days of each other at a company: a
  reported one, then Finnhub's, then the last fetched, then the earlier
  day. The choice is made when the dates are read, so nothing is deleted
  for it and a wrong preference can be changed without losing a date. The
  night's log now counts the reports Finnhub itself carried twice and the
  guesses it replaced, because which of those caused it is not yet known.
- **The lock-up rule reads around the term, not the sentence.** Real
  prospectuses broke the first rule on all six offerings it was shown: the
  sentence that carries the term also names the underwriters ("Goldman
  Sachs & Co. LLC"), and a full stop inside a name ended the sentence
  before the words that said what was promised. The text either side of
  the term is read instead, and the term belongs to whichever is nearer
  before it, a restriction or the underwriters' option. A lock-up period
  named outright ("the 90-day lock-up period") counts on its own. Offerings
  kept without a term are reopened as far back as one could still be
  running, on any night, not only on a catch-up.
- **The headlines are a second witness, for operations only.** The filing
  readers work by rule, and a rule that is wrong is silent: the night
  Micron announced a buyback and nothing appeared, nothing said so. The
  headline feed is already fetched with tickers on it, so each night the
  headlines that plainly state something a reader looks for (a buyback, a
  stock offering, a chief executive or finance chief changing, a company
  agreeing to be bought, a dividend cut, a red flag, a move into the S&P
  500) are set against what the readers have for that company. One with
  nothing beside it goes to the operations room once, with what the
  filings log had around then, which says where it was lost: no filing, or
  a filing opened and read as nothing. Two rules keep it honest. A
  headline counts for a company only when it names that company before
  the thing it says, because an article is tagged with the underwriter,
  the buyer and three peers as well. And it waits two days, so a filing
  that is merely not in yet is not called missed. Nothing from it is
  published or sent to a subscriber: a headline is somebody else's
  sentence and the reader that found nothing may be right. It is marked
  as told only when the message has gone, so a rerun that posts nothing
  uses nothing up. `python -m cli newscheck` shows the whole list by hand.
- **At a level means arrived at it today.** The first night on real prices
  listed 819 of 2,608 stocks as on support or testing resistance: a stock
  has five three-touch levels on average, so most are near one most
  nights. The reading now needs a real touch (within a tenth of an
  ordinary day's range, not a quarter), a close within half a day's range
  (not three quarters), a close at least a day's range clear of the level
  within the last five sessions, and no touch of it yesterday. On the same
  night that lists 157. A stock sitting on a level all week is at it every
  night and news on none of them.
- **Planned insider sales are shown from $5M.** At $1M, 120 days of Form
  144 notices came to 2,026, most of them an executive selling a routine
  lot. The reader still keeps every notice from $1M; the floor is applied
  when the events are read for a page, a message or the record, so it can
  be moved without rereading a filing.
- **First night of the headline check: eight listed, one of them wrongly.**
  It read 3,244 headlines, found 13 stating something a reader looks for,
  5 on file. Of the 8 listed, one (Heritage's buyback) had been read a
  month earlier, from the filing itself; the columnist wrote later. An
  event now answers a headline when it was filed up to 60 days before it,
  not 21. The note about the filings log now names the 8-K the buyback
  reader opened rather than the newest, which for that company was about
  a director. The same night the provider answered the first page of
  headlines with a 502 and a night of them was lost; a server error is
  now asked about three more times before the fetch gives up.
- **A company agreeing to be bought is read from its own merger
  agreement.** The headline check's first night found Ashland agreeing to
  be bought by Clariant with no row anywhere: the deal readers took a
  merger vote, a tender offer and a closing from the form, but not the day
  the deal was struck. Each 8-K filed under item 1.01 is now opened, and
  where it carries a merger agreement the passages are read for which
  party is being bought. The buyer files the same agreement under the same
  item with the same defined terms, and in a buyer's filing "the Company"
  is often the business being bought, so it is decided by the filing
  company's own name, not the term: the model is told who filed it, and
  the rule without a key needs the party the agreement merges into to be
  defined under the filer's name. Kept with the buyer, the price a share
  and in what, and a sentence that is in the filing; a price or buyer the
  filing does not contain is dropped. It is a deal on the Filings page,
  goes to the room and to holders who starred the stock, and has its own
  row in the record ("Agreed to be bought").
- **Buybacks announced only by press release are taken from the headlines,
  and say so.** Koppers' $100M programme and Mastercard's $16B were in the
  headlines with no 8-K near either. A headline counts when it states a
  programme, names the company before saying so, and gives a size in
  dollars; it waits two days so a same-day 8-K is read first, and is not
  kept when a filing has a programme for the company within 60 days either
  side. Each is shown as "Reported by <publisher>; no SEC filing for it",
  linking the article, on the page, in the room and in alerts. If a filing
  turns up later, the filing is the record and the report is dropped.
- **A stock's page reads its own price when opened.** The pages are built
  nightly and the intraday prices came from a GitHub job that GitHub runs
  about once an hour. The stock page now asks for its own price on opening
  and every minute while a price can still move (4am to 9pm New York,
  weekdays), through a route that only answers for stocks the site has a
  page for, cached a minute so one request a minute per stock reaches the
  source. Cboe first; Cboe has refused automated requests with a 403 since
  at least December 10 (the nightly's option chains log it too), so
  Finnhub's free quote is asked when Cboe refuses, and only when
  FINNHUB_API_KEY is set on the site (LIVE_QUOTES_FINNHUB=off stands it
  down). The header's SPY and QQQ use the same order. Each price says what
  it is and when: "Delayed quote, 11:16 AM ET" for Cboe, "Quote, 11:31 AM
  ET" for Finnhub, "Last close" when neither answers. Finnhub's free plan
  is meant for personal use; whether to show it on a paid site is the
  owner's call, which is why it is off until the key is added.
- **The takeover reader's first night.** It opened 45 item 1.01 filings,
  found 4 merger agreements and one company agreeing to be bought, which
  was right (Modexus, $267.35 a share in cash), but named the buyer by the
  tail of its description ("Co., Ltd., a corporation formed and existing
  under the laws of the Republic of K"), and that line went to the room.
  Two causes. Every model call was refused: the schema put a null inside
  an enum, which the API does not accept, so the rule read all four. And
  the rule took a party's name as the ninety characters before its defined
  term. The schema now uses "not_stated"; a name is cut from its
  description, a date and the words joining the parties; a buyer that
  starts with "Co." or "Ltd." is dropped rather than shown. The reader is
  numbered again so those filings are read once more, and a new reading
  replaces the old one while keeping that the room was already told.
- **A TradingView ticker tape under the sections.** Free, and TradingView
  holds the licence to show its prices, which no free feed of our own does
  for a paid site. Nine funds (SPY, QQQ, IWM, DIA, SMH, XLF, XLE, TLT,
  GLD), above the site's own strip, which keeps the edition's breadth.
  Its script loads after the page, it is drawn again in the night colours
  when the reader switches, and on a phone it uses the one-line layout.
  The first script from another company to run in a reader's browser here;
  its mark at the right end of the strip is the credit.
- **The 30-day takeover catch-up found ten, one of them backwards.** It
  opened 243 item 1.01 filings, found 26 merger agreements and ten
  companies agreeing to be bought (Ashland by Clariant at $74.00, Insmed by
  Sanofi at $175.00, Kinetik by Targa, Zscaler by CrowdStrike, Bill by its
  private-equity buyers, among them). One was the buyer: Texas Pacific Land
  read as agreeing to be bought from its own 8-K on the agreement that has
  it buying EagleRock. Each night the rows are now checked against each
  other, and a company that another row names as its buyer within 60 days
  is set aside; the target's row, which names the buyer, is the one kept.
- **Ask reads the research series, and Sector strength shows them.** Asked
  for the top uranium stocks, Ask found one (UEC), because its group lookup
  searches the SEC's industry codes and the twelve nightly themes, and
  uranium miners sit under "Mining & Quarrying of Nonmetallic Minerals".
  The site's 32 research series name 977 companies layer by layer
  (Nuclear + Energy: producers, developers, enrichment, reactors...), and
  Ask could not see them. A new lookup, get_series, lists the series
  ranked by their month, or for a topic returns the matching layers (or the
  whole series when the topic names it) with each name's role, rating,
  close, day, month and distance from its 50-day. Ask is told to use it for
  any theme or niche. The Sector strength page gains the same 32 series,
  ranked by month with each one's median rating. Also fixed: a bold run in
  an answer that held a link printed the brackets and path as text.
  Not changed: series names under $5, under $300M or thinly traded are
  outside the nightly universe, so they carry no rating (Denison, Ur-Energy
  and several drone and quantum names among them).
- **Ask reads everything the site carries.** Ask had twelve lookups and
  could not see hedge funds, Congress, insiders, the options boards, the
  calendar, rates, positioning, seasonality, group rotation and layers,
  early leaders, the ETFs, the screens' record or the headlines; and for a
  single stock it told the subscriber that analyst targets, the funds
  holding it, its levels and earnings moves were "on its page", although
  the subscriber is paying for exactly those. Ten lookups are added
  (get_hedge_funds, get_congress, get_insiders, get_options_activity,
  get_calendar, get_macro, get_groups, get_etfs, get_track_record,
  get_news), each reading the subscriber's own documents where the page is
  theirs; get_stock now reads the stock's paid documents (levels, gaps and
  anchored VWAPs, analyst targets and estimates, rating changes, hedge
  funds, earnings moves, base history, gamma, option volume, buyback,
  filings, supply dates) and names a section as withheld only when the
  asker's document did not come back. Ask is given a map of which lookup
  holds what and told to check the angles that bear on a question rather
  than stop at the first, and may take eight rounds of lookups, not six.
- **Every company a research series names is in the nightly universe.** Of
  the 974 tickers the 32 series name, 71 had no rating or page: under the
  $5, $300M or $5M-a-day floors (Denison, Ur-Energy, several drone and
  quantum names) or without a share count (Marathon Digital, NIO, Plug,
  Lucid and SoundHound among them). Those floors are the screens', not the
  site's. A series name now needs only a price over $0.50 and $250K a day
  of trading, and one with no share count is kept with no market cap, as
  the most-traded names already are. The names that are in only because a
  series lists them are remembered (universe.series_only) and the screens
  pass over them, so nothing under the floors appears as a setup; they are
  rated, ranked, given pages and read by Ask. Names on foreign or
  over-the-counter markets only (Physical uranium's SRUUF and YCA, for
  example) have no US price and stay out.
- **Ask keeps a reader's questions.** Leaving the page lost the thread. The
  answered questions are now kept in the reader's own browser, per
  signed-in reader, the newest forty, and come back on return with the time
  each was asked (an answer is about the close it was asked after). A
  follow-up carries earlier exchanges only from the last six hours, so an
  answer about last Tuesday is not context for tonight. The page and the
  drop-down panel share the thread, and "Clear history" removes it. Kept in
  the browser, not the database: it does not follow the reader to another
  device, and nothing new about them is stored on the server.
- **What changed on a watchlist, on the page and by email.** The watchlist
  showed where each starred stock stood, and the nightly watchlist email
  said only what was filed. A new reader of the edition
  (digest/watch_changes.py) lists what is new about each stock: insiders'
  purchases (and sales over $1M), House members' trades filed lately, an
  analyst's upgrade, downgrade or new coverage, a report within five days
  with what options price, the stock coming to support or resistance or
  into a gap, its RS line leading its price, a screen it started forming on
  or broke out of, and the quarter's hedge-fund moves. The watchlist page
  shows the last five sessions of it for the reader's stocks ("What changed
  lately"); the nightly email, now titled "What changed on your watchlist",
  carries each item once, remembered by a key for the stocks somebody
  watches. Who gets the email is unchanged: watchlist alerts on, a live
  subscription.
- **Ask knows the reader's watchlist,** read with their own token, and a
  stock or series page has an "Ask about this" button that opens Ask with a
  starting question.
- **Earnings: a card for each company reporting in the next ten days,** on
  a new "Coming up" tab: the move options price in against its usual move,
  its record against estimates, analysts' split, insiders and funds; a
  subscriber opens it for the targets, each past reaction and the latest
  rating changes, and can ask about the report.
- **Screener: "Under 2x sales".** A long-term preset beside Value, Growth,
  Quality and Dividend: market value at most twice the last four quarters'
  revenue, $2B and up, cheapest first. A company with no revenue on file
  is left out, not read as zero. The screener gains a Max P/S filter and a
  P/S column for any screen on the business. Like the other long-term
  presets it is the subscriber's: the public file counts what it finds and
  shows none. On the Dec 11 data it finds about 550 companies; the
  cheapest on sales are distributors and brokers, whose revenue is large
  against thin margins, so it reads best beside the margin column.
- **"Under 2.5x sales", and "Fallen and cheap on sales".** The owner's
  example was Intel in 2024: about 1.5 to 2 times sales near $20, before it
  ran several times over. The sales preset moves to 2.5 times. On its own
  it finds about 660 companies, most of them distributors that are always
  cheap on sales; what set Intel apart was being cheap and far below its
  high. A second preset adds 40% or more below the 52-week high, largest
  first: 87 names on the Dec 11 data (Dell, HPE, Nike, Flex, Jabil,
  SanDisk, Lululemon, FIS among them). The screener gains an "Off its high"
  filter (20, 40 or 60% below) and 2.5x on Max P/S. A description of
  where a company sits, not a forecast that it turns.
- **Nine more presets, and "The next Intel".** The fallen-and-cheap preset
  is renamed "The next Intel". Added: Turning from the bottom (the next
  Intel back above its 50-day with RS up 15+ points in three months), Growth
  at a reasonable price, Rule of 40, Cash machines, Earnings run-up,
  Insiders buying the dip, Buying back while beaten down, Hedge funds piling
  in, and Squeeze setup. The last four read five new screener columns, all
  data the nightly already holds: insiders' open-market purchases over six
  months, a year's buybacks as a share of market value, the share count's
  change on a year, tracked funds opening or adding last quarter, and short
  interest in days to cover (only for the names the Market Desk reads it
  on, so the squeeze list is short by design). A missing reading is null,
  never zero, and a stock without it is left out of a screen on it. Every
  preset but the run-up reads the business or who is buying and is the
  subscriber's; the page hides the four who-is-buying presets until the
  nightly has published their columns.
- **Gold stars, and the screener's picks kept night by night.** A stock that
  passes long-term presets built on three or more different ideas gets a
  gold star. The three cheap-on-sales presets (Under 2.5x sales, The next
  Intel, Turning from the bottom) are one idea narrowed twice, so they count
  once; without that a turning stock would be gold on one idea. The
  nightly works the stars out from the presets themselves (publish/gated.py)
  and adds two columns to the subscriber's table, `stars` and `passes`; the
  public file carries both empty and counts the gold stars without naming
  them, and the public-data check fails a tree whose free rows carry
  either. Every preset's picks, and the gold stars, are now recorded as runs
  with the close on the night each began (data/preset_picks.py, migration
  025). Nothing reads the record yet beyond "gold since" on the page; it is
  what a later trophy for picks that went on to win will be measured from,
  and it cannot be built backwards. Ask reads the presets and the stars
  through get_screener.
- **The home-screen app keeps your place for 30 minutes.** It used to go to
  Today on every return (2026-12-09), which lost a reader's page, tab and
  spot each time they answered a text. Now a return within 30 minutes,
  whether the phone kept the app or closed it, comes back to the same
  address (tabs ride in it) and scroll; a longer absence, or a start with
  nothing recent kept, opens on Today as before, and a reader part-way
  through signing in or paying stays put. Both rules live in
  web/components/ResumePlace.tsx; Shell's old start-on-Today hook is gone,
  so the two cannot undo each other. The screener also keeps its preset,
  dials and sort for the same 30 minutes. A browser tab is left alone.
- **Ask screens the screener.** get_screener takes the presets plus its own
  filters (P/S, P/E, growth, margin, FCF yield, RS and its change, distance
  from the high, market value, trend, industry, S&P 500, insider buys,
  buybacks, funds adding, days to cover, gold only) and a sort, over the
  whole universe, so "best stocks under 2.5x sales" is the preset ranked by
  RS. Tool arguments may now be decimals ("number"), checked like the rest.
- **Free accounts get three Ask questions a day.** Anyone signed in (every
  account is made by email; the site's only sign-in is an emailed link) may
  ask 3 a day; a subscriber 25. `ask_take` in supabase/ask.sql decides which
  and counts, in the database, as ask_spend did; the website passes both
  limits (ASK_FREE_LIMIT, 0 to switch free questions off; ASK_DAILY_LIMIT)
  and falls back to ask_spend, subscribers only, on a database that has not
  been given ask_take. A free account's lookups read with its own token, so
  the paid documents stay shut to it; Ask is told the reader has a free
  account and says where the full list comes with a subscription. A
  visitor who is not signed in sees an offer to create a free account.

## The Sunday letter: your watchlist, and sector rotation (2026-12-20)

**Your watchlist.** Each reader's letter now carries their own starred stocks,
straight after the read: close, the week's move, RS, distance from the 52-week
high, and whether the company reports in the coming week. Biggest moves first,
twelve at most, the rest a tap away. It reads only the public stock pages, so a
free reader is told nothing the site would not show them. The stars are read
once, before the first send, so a database failure stops the run rather than
sending letters without the section. Each reader's rows are built from their
own user id inside the send loop. The log is public (Actions), so it gives a
count per recipient number and never a symbol; the public dry-run preview uses
a made-up list (AAPL, MSFT, NVDA, JPM, XOM), never anybody's.

**Sector rotation.** One department, the same for everyone, from public files
only:
- the eleven SPDR sectors, strongest first, each with its month, its week, and
  a quadrant from the site's own rule (rating 50 or better is strong; rising is
  the month ahead of the S&P 500's);
- every theme with its best and weakest stock by RS;
- the three strongest industries with their top names, the three weakest with
  their weakest, and which industries are heating up and cooling off;
- the research series ranked by the one-month return of each series'
  equal-weight line, top five and bottom five, each beside its rank a week ago,
  plus the fastest climbers and fallers. This is a port of `rotationBoard` in
  `web/lib/sectors.ts`, checked row for row against the live board on Dec 18.
  If the two ever disagree, the letter is the one that is wrong.

Nothing from a screen's forming stage and no gold stars go in: the letter
reaches free readers.

**Size.** Gmail clips a message whose HTML passes about 102 KB, and the stop
link goes with the clipped part. The rotation is written as lean tables (about
25 KB), so a full letter with twelve starred stocks runs about 85 KB. If one
reader's letter still comes out over 96 KB, that letter goes without the
rotation, and the log says so by recipient number.

**The ten cells** now carry a sentence saying what they mean ("3 of the ten
groups have half or more of their stocks in an uptrend … a narrow market"),
because the cells alone did not explain themselves.

## The watchlist, made more of (2026-12-20)

The watchlist page is now built by one route, `/api/watch`, from the reader's
own rows (`web/lib/watchBoard.ts`). Everything is asked of the database with
the reader's own token, never the service key: their stars, their alerts,
whether they subscribe, and the subscriber documents, which row-level
security returns only to a subscriber. The route cannot show one person's
list to another or a paid figure to a free account; the worst a bug can do is
leave out something the reader was entitled to.

**What each stock shows.** Its move since the reader starred it (from the
star's own session's close; a star older than the published bars is measured
from the first bar and says so), uptrend (over its 50- and 200-day), distance
from the high, next report, its industry and themes with their rotation
quadrant, and the research series that list it. Then its flows:
- free, from the public stock page: insiders (180 days, buys and sales and
  the last decision), Congress (trades in 90 days, the latest), how many
  tracked funds hold it and what they did, short interest when days to cover
  is 3 or more;
- paid, from the subscriber's watch document (`publish/writer.py`
  `_watch_rows`, extended): the buyback (a year's spending, its share of the
  company's value, the latest announcement), which funds opened, added to or
  sold it, and the latest analyst action. Plus gold stars, setups, filings,
  lock-ups and buyback windows as before.

Research series membership is told to a free reader only for a series' first
layer, the part of a series that is free.

**The list at a glance**: how many are in an uptrend, average RS, the week,
the average move since starring, best and worst, what share of the list one
industry or theme is, and any stock sitting in a group that is falling back.

**Sorting and grouping** (kept per browser), and **an earnings calendar** of
the reader's own reports over 45 days.

**Stocks like yours**: the strongest names (RS 80+) in the same industries,
themes and visible series as the reader's stocks, not already on the list,
three at most per group so one broad theme does not fill it. Gold stars shown
to subscribers. Strength so far, not a forecast, and the page says so.

**Notes**: a `note` column on `watchlist`, 280 characters, private like the
rest of the row.

**Price alerts**: table `price_alerts` (rises to, falls to, up or down a
percentage from the price when set). Three waiting at a time on a free
account, fifty for a subscriber, enforced by a database trigger. Checked by
the intraday quotes job beside the pivot alerts (`digest/price_alerts.py`),
inside the regular session only, on the same delayed prices. Alert symbols
are added to the quote sweep even when no screen lists them, into the gated
quotes file. Each alert fires once: it is claimed (fired_at set only where it
is empty) before the email goes, and handed back if the send fails. A reader
unsubscribed from all email is not sent one. The public log counts, never
names a stock or an address.

Both need `supabase/watchlist_plus.sql` run once. Until then the page carries
on without notes and alerts and says they are being switched on.

**The Sunday letter** now carries, per reader: the list at a glance, each
stock's move since starring, its public flows (insiders, Congress, funds) and
the reader's note. A live subscriber's letter adds the buyback, the latest
analyst action, funds that opened it, and what changed on each stock this
week, read once from the watch document with the service key. Who subscribes
is read from `subscriptions` by the database's own rule; if it cannot be read
nobody gets the paid lines. A full paid letter with twelve stocks measured
92 KB, under the clip guard.

**Fixed in passing**: the letter's research-series best and worst names came
from every layer of a series, and the layers past the first are paid. They
now come from the first layer only.

## Screener: "Small caps insiders are buying" (2026-12-30)

The owner asked for small caps under 2x sales with a decent balance sheet and
insider buying. The preset: $300M (the universe's floor) to $2B, at most twice
the last four quarters' revenue, and insiders' open-market purchases of $100K or
more in six months, the same bar as Insiders buying the dip. Most bought first.

**"Decent balance sheet"** is two tests, each a new column in the subscriber's
table. Net debt no more than half of shareholders' equity (`nde`, negative for
net cash), and not using up its cash inside two years at the last year's free
cash flow (`burn`). Both are read from the latest quarter's own figures.

**A missing debt line is not no debt.** Many small companies file their
borrowing under names the filings reader does not know (a revolver, convertible
notes). With no debt line, a company whose interest over four quarters is above
1% of equity has an unknown balance sheet and is left out. One with no interest
either is taken as debt-free. Negative equity, or no cash on file, is unknown
too. A company whose debt and interest are both filed under unread names can
still slip through.

On the Dec 29 data 40 small caps under 2x sales had the insider buying, and
15 to 24 of them pass the balance sheet as well (the interest test needs
figures only the nightly holds). Like the other long-term presets it is the
subscriber's, and counted in public. It counts toward a gold star as the same
idea as Insiders buying the dip. The page hides it until the nightly has
published the new columns. The screener also gains Max cap, Net debt and "Not
running through its cash" dials, and Ask can filter on market value from above
and on net debt.

## Add the app (2026-12-31)

The site could already be put on a home screen and nothing said so. `/app` now
shows the steps for the reader's own device, a banner points phones at it, and
the You tab, the footer and the Sunday letter link to it.

- **Steps on an iPhone, a button on Android.** Apple gives a site no way to
  start the install. Chrome does (`beforeinstallprompt`), so there the banner
  and the page open the phone's own prompt, with the steps beneath for when
  the browser has not offered it. A computer gets a QR code.
- **Both of Safari's layouts.** iOS 26 moved Share behind three dots beside the
  address; older versions have it at the foot of the screen. The step names
  both. The pictures are drawings of the one button to look for, so they
  outlast the next redesign better than screenshots.
- **Opened inside another app.** A link tapped in Discord or X often opens in
  that app's own browser, which cannot add to a home screen. Where it says so
  in its name the page asks for Safari or Chrome first. Some are
  indistinguishable from Safari, so the iPhone steps carry the same advice at
  their foot.
- **When the banner shows.** To everyone on a phone, signed in or not, from a
  second visit or a third page, and never in the app. Either button puts it
  away for 60 days, and an install on Android for good; an iPhone does not
  tell Safari that the app was added. A browser that cannot store the answer
  is not shown it. It is a line above the tab bar, never a full-screen pop-up.
- **Signing in again.** An iPhone keeps the app's sign-in apart from Safari's.
  The last step says so, since otherwise it reads as a fault.

## Phone notifications (2027-01-01)

Asked for as "just watchlisted stocks to users who signed up". The switch is on
`/alerts`; the checks are the ones the quotes job already made for email.

- **Who gets what.** Anyone with an account gets their own price alerts.
  Pivots stay with subscribers, as in the email: the level is paid for, and a
  lock screen is one more place the paywall cannot reach. Nothing is sent about
  a stock no longer on the list, and nothing that is not about one.
- **No new secret to copy.** The signing key is made by the quotes job on its
  first run after `supabase/push.sql` and kept in a table only the service-role
  key can read. On its own it opens nothing: sending also needs the phones'
  addresses, which are in the same database.
- **Phone and inbox are counted apart** for pivots (`push_log`), so having one
  does not use up the other. A price alert fires once, and reaching either
  counts as told.
- **The price has to be today's.** The jobs knew the weekday and the clock but
  not a market holiday, so on New Year's Day they would have alerted on the
  last close. Each quote carries its trade time and a price from another day is
  now left out, for the emails as well.
- **The service worker caches nothing.** It shows a notification and opens a
  page. A site whose point is tonight's numbers should never be able to show
  last night's out of a cache.
- **Signing out turns it off on that device.** Filings found at night stay in
  the email: that job runs when people are asleep.
