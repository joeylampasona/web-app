import { TickerLink } from "./StockDrawer";

export interface Mover { symbol: string; name: string; close: number | null; change_pct: number }

/**
 * The session's biggest moves, each with a bar for its size.
 *
 * The bar is drawn against the largest move in its own list, so the first row
 * is always full and the eye reads the rest as a share of it. Direction is in
 * the sign and the glyph as well as the colour.
 */
export function Movers({ rows }: { rows: Mover[] }) {
  const top = Math.max(...rows.map((r) => Math.abs(r.change_pct)), 1);
  return (
    <div className="movers">
      {rows.map((r) => {
        const up = r.change_pct >= 0;
        return (
          <div key={r.symbol} className="mover">
            <TickerLink symbol={r.symbol} className="mono mover-sym">{r.symbol}</TickerLink>
            <span className="mover-name">{r.name}</span>
            <span className="mono">{r.close != null ? r.close.toFixed(2) : "—"}</span>
            <span className="mover-bar" aria-hidden>
              <i style={{ width: `${Math.round((Math.abs(r.change_pct) / top) * 100)}%`,
                          background: up ? "var(--gain)" : "var(--loss)" }} />
            </span>
            <span className={`mono mover-pct ${up ? "gain" : "loss"}`}>
              {up ? "▲ +" : "▼ −"}{Math.abs(r.change_pct).toFixed(1)}%
            </span>
          </div>
        );
      })}
    </div>
  );
}
