"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { useAuth } from "@/lib/auth";
import { copy } from "@/lib/copy";
import { downloadCsv, toCsv } from "@/lib/exportCsv";
import { compactMoney, isRanked, price, ratio, rsText, signed } from "@/lib/format";
import type { Bar, LeadershipLayer, ScreenFile, Setup } from "@/lib/types";
import { EarningsBadge, NightsBadge, SignalBadges, STAGE_COLOURS, StageBadge } from "./Badges";
import { LAYER_HELP } from "./Leadership";
import { StockCard } from "./StockCard";
import { PriceChange } from "./PriceChange";

type SortKey = "rs_rating" | "now_vs_pivot_pct" | "base_weeks" | "from_52w_high_pct"
  | "market_cap" | "symbol";

const SORTS: { key: SortKey; label: string }[] = [
  { key: "rs_rating", label: "RS rating" },
  { key: "market_cap", label: "Market cap" },
  { key: "now_vs_pivot_pct", label: "Now vs pivot" },
  { key: "base_weeks", label: "Base length" },
  { key: "from_52w_high_pct", label: "From 52-week high" },
  { key: "symbol", label: "Ticker" },
];

const STAGE_ORDER = ["forming", "fresh_breakout", "climbing", "played_out"];

const LAYERS: { key: LeadershipLayer; label: string }[] = [
  { key: "front", label: "Front line" },
  { key: "specific", label: "Stock-specific strength" },
  { key: "developing", label: "Developing" },
  { key: "weak_in_strong", label: "Strong industry, weak stock" },
  { key: "turning", label: "Turning" },
  { key: "caution", label: "Caution" },
  { key: "unconfirmed", label: "Unconfirmed" },
];

export function ScreenBrowser({
  file, bars, lockedStages = [], lockedPanel = null, describe = true,
}: {
  file: ScreenFile;
  bars: Record<string, Bar[]>;
  /** Stages a reader is not entitled to see at all. Their tab still shows the
   *  real count — the point is to say what is being withheld — and selecting
   *  it shows the offer rather than an empty-list message, which would read as
   *  "there is nothing here" when there are a hundred and forty-four. */
  lockedStages?: string[];
  lockedPanel?: React.ReactNode;
  /** Off where the page's own header already carries the description. */
  describe?: boolean;
}) {
  const { signedIn, requireSignUp } = useAuth();
  const [stage, setStage] = useState<string | null>(null);
  const [sort, setSort] = useState<SortKey>("rs_rating");
  const [descending, setDescending] = useState(true);
  const [view, setView] = useState<"grid" | "list">("grid");
  const [query, setQuery] = useState("");
  const [layer, setLayer] = useState<LeadershipLayer | "">("");
  const [members, setMembers] = useState(false);
  // Files written before the layers existed have none; no filter then.
  const hasLayers = useMemo(
    () => STAGE_ORDER.some((s) => (file.setups[s] ?? []).some((row) => row.layer)),
    [file.setups]);
  // The flag is written only once the nightly holds the constituents list,
  // so a tree without it has no control to offer. A filter that silently
  // emptied every screen would read as "no large company is setting up".
  const hasMembers = useMemo(
    () => STAGE_ORDER.some((s) => (file.setups[s] ?? [])
      .some((row) => typeof row.sp500 === "boolean")),
    [file.setups]);
  const membersOnly = members && hasMembers;

  const locked = stage !== null && lockedStages.includes(stage);

  const setups = useMemo(() => {
    const all: Setup[] = stage
      ? file.setups[stage] ?? []
      : STAGE_ORDER.flatMap((s) => file.setups[s] ?? []);
    // Ticker, company or industry. A ticker typed in full ranks first, so
    // "AMD" does not have to be found among every name containing the letters.
    const q = query.trim().toLowerCase();
    const matched = q
      ? all.filter((s) => s.symbol.toLowerCase().includes(q)
          || (s.name ?? "").toLowerCase().includes(q)
          || (s.industry ?? "").toLowerCase().includes(q))
      : all;
    const layered = layer ? matched.filter((s) => s.layer === layer) : matched;
    const rows = membersOnly ? layered.filter((s) => s.sp500 === true) : layered;
    const value = (setup: Setup): number | string => {
      if (sort === "symbol") return setup.symbol;
      if (sort === "rs_rating") return isRanked(setup.rs_rating) ? setup.rs_rating : -1;
      // Unknown size sorts below every known one, whichever way the list runs.
      if (sort === "market_cap") return setup.market_cap ?? (descending ? -Infinity : Infinity);
      return (setup[sort] as number | null) ?? -Infinity;
    };
    return [...rows].sort((a, b) => {
      const left = value(a);
      const right = value(b);
      const cmp = typeof left === "string"
        ? String(left).localeCompare(String(right))
        : Number(left) - Number(right);
      return descending ? -cmp : cmp;
    });
  }, [descending, file.setups, layer, membersOnly, query, sort, stage]);

  return (
    <>
      <div className="stage-picker" style={{ marginBottom: "var(--gap-lg)" }}>
        {STAGE_ORDER.map((key) => {
          const count = file.stage_counts[key] ?? 0;
          const selected = stage === key;
          return (
            <button
              key={key}
              type="button"
              aria-pressed={selected}
              onClick={() => setStage(selected ? null : key)}
              className="stage-cell"
              style={{ borderTopColor: STAGE_COLOURS[key] }}
            >
              <span className="num stage-count">{count}</span>
              <span className="label-caps" style={{ color: STAGE_COLOURS[key] }}>
                {file.stage_labels[key]}
                {lockedStages.includes(key) && (
                  <span className="caption dim" title="Part of a subscription"
                        style={{ textTransform: "none", letterSpacing: 0, fontWeight: 400 }}>
                    {" "}·&nbsp;subscribers
                  </span>
                )}
              </span>
              <span className="caption dim">{file.stage_help[key]}</span>
            </button>
          );
        })}
      </div>

      <div className="row wrap" style={{ gap: "var(--gap-sm)", marginBottom: "var(--gap-lg)" }}>
        <input
          type="search"
          className="control"
          aria-label="Search this screen"
          placeholder="Search ticker, company, industry"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          style={{ flex: "1 1 180px", maxWidth: 280, background: "var(--surface-2)",
                   minHeight: "var(--h-control)" }}
        />
        <div className="row" style={{ gap: 0 }}>
          <button type="button" className="control" aria-pressed={view === "grid"}
                  style={{ borderRadius: "var(--radius) 0 0 var(--radius)" }}
                  onClick={() => setView("grid")}>
            Cards
          </button>
          <button type="button" className="control" aria-pressed={view === "list"}
                  style={{ borderRadius: "0 var(--radius) var(--radius) 0", marginLeft: -1 }}
                  onClick={() => setView("list")}>
            List
          </button>
        </div>

        {hasLayers && (
          <label className="row footnote dim" style={{ gap: "var(--gap-xs)" }}>
            <span className="visually-hidden">Leadership layer</span>
            <select
              className="control"
              value={layer}
              onChange={(event) => setLayer(event.target.value as LeadershipLayer | "")}
              title={layer ? LAYER_HELP[layer] : "Each stock against its own industry; see Market, Leadership layers."}
              style={{ background: "var(--surface-2)", minHeight: "var(--h-control)" }}
            >
              <option value="">Any leadership layer</option>
              {LAYERS.map((option) => (
                <option key={option.key} value={option.key}>{option.label}</option>
              ))}
            </select>
          </label>
        )}
        {hasMembers && (
          <button
            type="button"
            className="control"
            aria-pressed={members}
            onClick={() => setMembers((on) => !on)}
            title="Show only the companies in the S&P 500. The stage counts above still count every name."
          >
            S&amp;P 500 only
          </button>
        )}
        <label className="row footnote dim" style={{ gap: "var(--gap-xs)" }}>
          <span className="visually-hidden">Sort by</span>
          <select
            className="control"
            value={sort}
            onChange={(event) => setSort(event.target.value as SortKey)}
            style={{ background: "var(--surface-2)", minHeight: "var(--h-control)" }}
          >
            {SORTS.map((option) => (
              <option key={option.key} value={option.key}>{option.label}</option>
            ))}
          </select>
        </label>
        <button
          type="button"
          className="control"
          onClick={() => setDescending((v) => !v)}
          aria-label={descending ? "Sort ascending" : "Sort descending"}
          title={copy("screens.sort")}
        >
          {descending ? "↓" : "↑"}
        </button>
        <button
          type="button"
          className="control"
          onClick={() => {
            if (!signedIn) {
              requireSignUp("Export this screen");
              return;
            }
            const scope = stage ? `${file.screen}-${stage}` : file.screen;
            downloadCsv(`${scope}-${file.as_of}.csv`, toCsv(setups));
          }}
          title={copy("screens.export")}
        >
          Export
        </button>
      </div>

      {describe && <p className="muted footnote">{file.description}</p>}

      {locked ? lockedPanel : setups.length === 0 && (
        <div className="card muted footnote">
          {membersOnly && !query.trim() && !layer
            ? <>No name on this list is in the S&amp;P 500 tonight.
                {lockedStages.length > 0 && " The sample shown here is a part of the list; subscribers filter all of it."}</>
            : layer && !query.trim()
            ? <>No name on this list is in that leadership layer tonight.</>
            : query.trim()
            ? <>Nothing on this list matches “{query.trim()}”.
                {lockedStages.length > 0 && " Subscribers search the whole list, every stage."}</>
            : <>Nothing is on this screen right now. That is a normal reading, not a fault —
                the filters are deliberately narrow.</>}
        </div>
      )}

      {locked ? null : view === "grid" ? (
        <div className="grid-auto">
          {setups.map((setup) => (
            <StockCard key={`${setup.screen}-${setup.symbol}`} setup={setup}
                       bars={bars[setup.symbol]} />
          ))}
        </div>
      ) : (
        <div className="scroll-x scroll-tall card" style={{ padding: 0 }}>
          <table className="data">
            <thead>
              <tr>
                <th>Ticker</th><th>RS</th><th>Mkt cap</th><th>Close</th><th>vs pivot</th>
                <th>Base</th><th>Tighten</th><th>Dry-up</th><th>Stage</th>
              </tr>
            </thead>
            <tbody>
              {setups.map((setup) => (
                <tr key={`${setup.screen}-${setup.symbol}`}>
                  <td className="text">
                    <Link href={`/stocks/${setup.symbol}`}>
                      <span className="mono" style={{ color: "var(--link)" }}>{setup.symbol}</span>{" "}
                      <span className="dim caption">{setup.name}</span>
                    </Link>
                    {/* The cards carried this and the list did not, so switching
                        views quietly dropped the one warning that changes how a
                        breakout should be traded. */}
                    {setup.catalysts?.earnings_within_7d &&
                      setup.catalysts.days_until_earnings !== null && (
                        <>
                          {" "}
                          <EarningsBadge days={setup.catalysts.days_until_earnings} />
                        </>
                    )}
                    {setup.nights && setup.nights.window >= 2 && (
                      <> <NightsBadge nights={setup.nights} /></>
                    )}
                    {setup.direction !== "short" && setup.signals?.length ? <> <SignalBadges signals={setup.signals} /></> : null}
                  </td>
                  <td>{rsText(setup.rs_rating)}</td>
                  <td>{setup.market_cap ? compactMoney(setup.market_cap) : "—"}</td>
                  <td>{price(setup.close)}</td>
                  <td><PriceChange value={setup.now_vs_pivot_pct} /></td>
                  <td>{setup.base_weeks?.toFixed(1) ?? "—"}w</td>
                  <td>{ratio(setup.tightening_atr_ratio)}</td>
                  <td>{ratio(setup.volume_dryup_ratio)}</td>
                  <td className="text"><StageBadge stage={setup.stage} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
