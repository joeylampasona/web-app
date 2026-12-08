"""Names on the sector maps that crossed their 50-day average tonight.

The maps show where every name sits against its 50-day; what a reader wants
from Discord is the change: which ones went over or under it today. One line a
name, its series and layer beside it, from the published tree alone, so the
message can never disagree with the site.

A cross is the close moving from one side of the 50-day average to the other
between the last two sessions, each day measured against its own average.
"""
from __future__ import annotations

import json
import pathlib

LIST_CAP = 12
BUDGET = 1850                     # Discord allows 2,000 characters


def _closes(stock: dict) -> list[float]:
    fmt = stock.get("bars_format") or ["time", "open", "high", "low", "close", "volume"]
    i = fmt.index("close")
    return [float(b[i]) for b in stock.get("bars") or [] if isinstance(b, (list, tuple)) and b[i] is not None]


def sector_names(sectors_dir: pathlib.Path) -> dict[str, tuple[str, str, str]]:
    """Symbol to (series title, series slug, layer name), first listing wins."""
    index = json.loads((sectors_dir / "index.json").read_text())
    out: dict[str, tuple[str, str, str]] = {}
    for row in index:
        path = sectors_dir / f"{row['slug']}.json"
        if not path.exists():
            continue
        doc = json.loads(path.read_text())
        for layer in doc.get("layers", []):
            for n in layer.get("solid", []) + layer.get("speculative", []):
                sym = n.get("symbol", "")
                if sym.isupper() and " " not in sym and sym not in out:
                    out[sym] = (doc["title"], doc["slug"], layer["name"])
    return out


def crosses(out_dir: pathlib.Path, sectors_dir: pathlib.Path) -> dict:
    names = sector_names(sectors_dir)
    up, down = [], []
    for sym, (series, slug, layer) in names.items():
        path = out_dir / "stocks" / f"{sym}.json"
        if not path.exists():
            continue
        closes = _closes(json.loads(path.read_text()))
        if len(closes) < 51:
            continue
        now, prev = closes[-1], closes[-2]
        sma_now = sum(closes[-50:]) / 50
        sma_prev = sum(closes[-51:-1]) / 50
        row = {"symbol": sym, "series": series, "slug": slug, "layer": layer,
               "vs50": (now / sma_now - 1) * 100, "change": (now / prev - 1) * 100}
        if prev <= sma_prev and now > sma_now:
            up.append(row)
        elif prev >= sma_prev and now < sma_now:
            down.append(row)
    up.sort(key=lambda r: -r["change"])
    down.sort(key=lambda r: r["change"])
    return {"up": up, "down": down, "tracked": len(names)}


def message(found: dict, session: str, site: str) -> str | None:
    """The Discord post, or None on a night with no crosses."""
    if not found["up"] and not found["down"]:
        return None

    def line(r: dict) -> str:
        return (f"**{r['symbol']}** {r['change']:+.1f}% · {r['series']} · {r['layer']}")

    parts = [f"**Sector maps · 50-day crosses · {session}**"]
    for label, rows in (("Back over the 50-day", found["up"]), ("Fell under the 50-day", found["down"])):
        if not rows:
            continue
        parts.append(f"\n{label} ({len(rows)})")
        parts += [line(r) for r in rows[:LIST_CAP]]
        if len(rows) > LIST_CAP:
            parts.append(f"…and {len(rows) - LIST_CAP} more")
    footer = f"\nEvery map: {site}/sectors · Not financial advice."
    while len("\n".join(parts)) + len(footer) > BUDGET and len(parts) > 2:
        parts.pop(-2 if parts[-1].startswith("…") else -1)
    return "\n".join(parts) + footer
