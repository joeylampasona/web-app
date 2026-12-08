"""The indexes themselves: S&P 500, Nasdaq, Dow, Russell 2000 and the VIX.

They do not trade, so they are not in the stored bars, which come from the
stocks market. Yahoo publishes their daily closes; this reads a year of them
once a night, from the nightly's machine, after the close.

A night Yahoo does not answer, or answers with a last close older than the
session being published, gives that index `available: false` and no figure.
An old level printed beside tonight's funds would read as tonight's, and the
VIX is exactly the number someone would act on.

`fetch` takes the download function as an argument so the tests can hand it
a fixed frame and never reach the network.
"""
from __future__ import annotations

import datetime as dt
import logging
from typing import Any, Callable

from data import settings

log = logging.getLogger(__name__)

WINDOWS = {"d1": 1, "w1": 5, "m1": 21, "m3": 63}
SPARK = 63


def configured() -> list[tuple[str, str, str | None]]:
    """[(yahoo symbol, label, fund that tracks it)] from config/etfs.yaml."""
    rows = []
    for row in settings.etfs().get("indexes", []) or []:
        rows.append((str(row[0]), str(row[1]), str(row[2]) if len(row) > 2 and row[2] else None))
    return rows


def _pct(a: float, b: float | None) -> float | None:
    return round((a / b - 1) * 100, 2) if b else None


def reading(symbol: str, label: str, tracks: str | None,
            series: list[tuple[dt.date, float]], as_of: dt.date) -> dict[str, Any]:
    """One index's row from its dated closes, oldest first."""
    row: dict[str, Any] = {"symbol": symbol, "name": label, "tracks": tracks}
    closes = [(d, c) for d, c in series if c and c > 0]
    if not closes:
        return {**row, "available": False, "why": "no closes came back"}
    last_date, last = closes[-1]
    if last_date < as_of:
        return {**row, "available": False,
                "why": f"Yahoo's latest close is {last_date.isoformat()}, not {as_of.isoformat()}"}
    # A close dated after the session being published belongs to the next one.
    closes = [(d, c) for d, c in closes if d <= as_of]
    last_date, last = closes[-1]
    values = [c for _, c in closes]
    row.update({"available": True, "as_of": last_date.isoformat(), "close": round(last, 2)})
    for key, n in WINDOWS.items():
        row[key] = _pct(last, values[-1 - n]) if len(values) > n else None
    year = values[-252:]
    row["high_52w"] = round(max(year), 2)
    row["from_high"] = _pct(last, max(year))
    tail = values[-SPARK:]
    lo, hi = min(tail), max(tail)
    row["spark"] = [round((c - lo) / (hi - lo) * 100) for c in tail] if hi > lo else None
    return row


def _yahoo_download(symbols: list[str]) -> dict[str, list[tuple[dt.date, float]]]:
    import yfinance  # noqa: PLC0415 - optional dependency, imported lazily
    out: dict[str, list[tuple[dt.date, float]]] = {}
    frame = yfinance.download(symbols, period="13mo", interval="1d", auto_adjust=False,
                              progress=False, group_by="ticker", threads=False)
    for symbol in symbols:
        try:
            closes = frame[symbol]["Close"].dropna()
        except (KeyError, TypeError):
            continue
        out[symbol] = [(ts.date(), float(v)) for ts, v in closes.items()]
    return out


def fetch(as_of: dt.date,
          download: Callable[[list[str]], dict[str, list[tuple[dt.date, float]]]] | None = None,
          ) -> dict[str, Any]:
    """{"as_of", "rows": [...]}, one row per configured index, never raising."""
    wanted = configured()
    got: dict[str, list[tuple[dt.date, float]]] = {}
    error = None
    try:
        got = (download or _yahoo_download)([s for s, _, _ in wanted])
    except Exception as exc:                       # noqa: BLE001 - a source, not the run
        error = f"{type(exc).__name__}: {exc}"[:200]
        log.warning("index levels unavailable: %s", error)
    rows = [reading(s, label, tracks, got.get(s) or [], as_of) for s, label, tracks in wanted]
    if error:
        for r in rows:
            if not r.get("available"):
                r["why"] = "Yahoo did not answer tonight"
    return {"as_of": as_of.isoformat(), "rows": rows,
            "available": sum(1 for r in rows if r.get("available"))}
