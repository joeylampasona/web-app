import Link from "next/link";
import { Sparkline } from "@/components/Sparkline";
import { pct } from "@/lib/sectorShared";
import { shortDate } from "@/lib/format";
import type { IndexLevel } from "@/lib/types";

/**
 * The indexes themselves, from Yahoo: S&P 500, Nasdaq, Dow, Russell 2000, VIX.
 *
 * A night Yahoo did not answer, or answered with an older close, shows the
 * index as missing and says why. An old level beside tonight's funds would
 * read as tonight's. Each links to the fund that tracks it, which is always
 * here because it is read from the same bars as everything else.
 *
 * The VIX rising is the market falling, so its change is coloured by what it
 * means for stocks rather than by its own sign.
 */
function level(v: number): string {
  return v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

export function IndexStrip({ rows }: { rows: IndexLevel[] }) {
  if (!rows.length) return null;
  return (
    <div className="ix-strip">
      {rows.map((r) => {
        const fear = r.symbol === "^VIX";
        const tone = (v: number | null | undefined) =>
          v == null || v === 0 ? "muted" : (v > 0) !== fear ? "gain" : "loss";
        const body = (
          <>
            <div className="between" style={{ alignItems: "baseline", gap: "var(--gap-sm)" }}>
              <span className="ix-name">{r.name}</span>
              {r.tracks && <span className="caption muted mono">{r.tracks}</span>}
            </div>
            {r.available && r.close != null ? (
              <>
                <div className="between" style={{ alignItems: "flex-end", gap: "var(--gap-sm)" }}>
                  <div>
                    <div className="mono ix-level">{level(r.close)}</div>
                    <div className={`mono ix-change ${tone(r.d1)}`}>{pct(r.d1, 2)}</div>
                  </div>
                  <Sparkline points={r.spark} changePct={fear ? -(r.m3 ?? 0) : r.m3} width={84} height={30}
                             label={`${r.name} over the last three months`} />
                </div>
                <div className="caption muted ix-windows">
                  <span>Wk <span className={`mono ${tone(r.w1)}`}>{pct(r.w1)}</span></span>
                  <span>Mo <span className={`mono ${tone(r.m1)}`}>{pct(r.m1)}</span></span>
                  {!fear && r.from_high != null && (
                    <span>{r.from_high === 0 ? "At its high" : <>From high <span className="mono">{pct(r.from_high)}</span></>}</span>
                  )}
                </div>
              </>
            ) : (
              <div className="caption muted" style={{ marginTop: "var(--gap-xs)" }}>
                No level tonight. {r.why ?? ""}
              </div>
            )}
          </>
        );
        return r.tracks ? (
          <Link key={r.symbol} href={`/etfs/${r.tracks}`} className="ix-card" title={`${r.name}, tracked by ${r.tracks}`}>
            {body}
          </Link>
        ) : (
          <div key={r.symbol} className={`ix-card${fear ? " ix-card--fear" : ""}`}>{body}</div>
        );
      })}
    </div>
  );
}

export function IndexStripNote({ asOf }: { asOf: string | null | undefined }) {
  return (
    <p className="caption muted" style={{ margin: 0 }}>
      Index levels from Yahoo at the {shortDate(asOf)} close. The VIX is coloured by what it means
      for stocks: up is red.
    </p>
  );
}
