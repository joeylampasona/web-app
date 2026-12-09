"""The IPO calendar: companies about to list, just listed, and newly filed.

From Nasdaq's public IPO calendar, which covers listings on every US
exchange. One request for this month and one for next each night; the first
night also reads the last seven months, because a company that priced in
June is the one whose lock-up ends in December.

Two uses. The Filings page lists what is coming and what has just priced.
And the lock-up list (publish/filings.py) takes its dates from here: a
stock's first day of trading does not say whether it came by IPO, a spin-off
or a move from another exchange, and only an IPO has a lock-up. A deal priced
on this calendar is an IPO.

Blank-check companies are kept out. They list at ten dollars holding cash
and nothing else, there are a great many of them, and none is what a reader
means by an IPO.

It is a convenience copy, not a filing: a date here is the exchange's
expectation and moves. Never raises; a night it cannot be read uses what is
kept.
"""
from __future__ import annotations

import datetime as dt
import json
import logging
import re
import time

import requests

from data import settings, store

log = logging.getLogger(__name__)

URL = "https://api.nasdaq.com/api/ipo/calendar"
KV_KEY = "ipos.calendar"
AGENT = "tape-research"
TIMEOUT = 30
#: Months read on the first night, to reach every lock-up still running.
BACKFILL_MONTHS = 7
#: A deal older than this is dropped from what is kept.
KEEP_DAYS = 260

_BLANK = re.compile(
    r"\bacquisition\b|spac|blank[- ]check|\bopportunit(?:y|ies)\s+corp|\balliance\s+corp"
    r"|\bcorp(?:oration)?\.?\s+[ivxl]+$", re.IGNORECASE)
#: How far along a deal is. A later stage replaces an earlier one, never the
#: other way: the calendar lists a priced deal under "filed" as well.
_STAGE = {"filed": 0, "upcoming": 1, "withdrawn": 2, "priced": 3}


def blank_check(name: str, symbol: str | None, price: float | None) -> bool:
    """Whether a deal is a blank-check company: by its name, or a unit (a
    longer symbol ending in U) sold at ten dollars or not yet priced."""
    if _BLANK.search((name or "").strip()):
        return True
    symbol = str(symbol or "").upper()
    return len(symbol) >= 4 and symbol.endswith("U") and price in (None, 10.0)


def _number(text) -> float | None:
    try:
        return float(str(text).replace("$", "").replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def _day(text) -> str | None:
    try:
        return dt.datetime.strptime(str(text).strip(), "%m/%d/%Y").date().isoformat()
    except (TypeError, ValueError):
        return None


def _price(text) -> tuple[float | None, float | None]:
    """A price, or the two ends of an expected range ("16.00-18.00")."""
    parts = [p for p in (_number(p) for p in re.split(r"\s*-\s*", str(text or ""))) if p]
    if not parts:
        return None, None
    return min(parts), max(parts)


def parse(payload: dict) -> list[dict]:
    """The deals in one month's calendar, one a row, each with its status:
    priced, upcoming, filed or withdrawn."""
    data = (payload or {}).get("data") or {}
    out = []
    sections = {
        "priced": ((data.get("priced") or {}).get("rows"), "pricedDate"),
        "upcoming": (((data.get("upcoming") or {}).get("upcomingTable") or {}).get("rows"),
                     "expectedPriceDate"),
        "filed": ((data.get("filed") or {}).get("rows"), "filedDate"),
        "withdrawn": ((data.get("withdrawn") or {}).get("rows"), "withdrawDate"),
    }
    for status, (rows, date_key) in sections.items():
        for row in rows or []:
            deal = str(row.get("dealID") or "").strip()
            day = _day(row.get(date_key))
            if not deal or not day:
                continue
            low, high = _price(row.get("proposedSharePrice"))
            symbol = (row.get("proposedTickerSymbol") or "").strip().upper() or None
            name = " ".join(str(row.get("companyName") or "").split())
            out.append({
                "id": deal, "status": status, "date": day, "symbol": symbol, "name": name,
                "exchange": row.get("proposedExchange") or None,
                "price_low": low, "price_high": high,
                "shares": _number(row.get("sharesOffered")),
                "amount": _number(row.get("dollarValueOfSharesOffered")),
                "blank_check": blank_check(name, symbol, low if low == high else None),
            })
    return out


def _kept(conn) -> dict:
    try:
        kept = json.loads(store.get_kv(conn, KV_KEY, "") or "{}")
        return kept if isinstance(kept.get("deals"), dict) else {}
    except (TypeError, ValueError):
        return {}


def months(today: dt.date, back: int) -> list[str]:
    """This month, next month and `back` months before, as YYYY-MM."""
    out = []
    for offset in range(-back, 2):
        index = today.year * 12 + today.month - 1 + offset
        out.append(f"{index // 12}-{index % 12 + 1:02d}")
    return out


def refresh(conn, today: dt.date, notice=None, sleep=time.sleep, get=None) -> dict:
    """Read the calendar and fold it into what is kept. Never raises.
    Returns {"status", "deals", "asked"}."""
    if settings.get("data.provider") == "synthetic":
        return {"status": "skipped", "deals": 0, "asked": 0}
    kept = _kept(conn)
    deals: dict[str, dict] = dict(kept.get("deals") or {})
    if kept.get("fetched_on") == today.isoformat():
        return {"status": "fresh", "deals": len(deals), "asked": 0}
    get = get or requests.get
    asked = failed = 0
    for month in months(today, 0 if deals else BACKFILL_MONTHS):
        asked += 1
        try:
            reply = get(URL, params={"date": month}, timeout=TIMEOUT,
                        headers={"User-Agent": AGENT, "Accept": "application/json"})
            if reply.status_code != 200:
                raise ValueError(f"HTTP {reply.status_code}")
            for deal in parse(reply.json()):
                held = deals.get(deal["id"])
                if held is None or _STAGE[deal["status"]] >= _STAGE.get(held["status"], 0):
                    deals[deal["id"]] = deal
        except (requests.RequestException, ValueError) as exc:
            failed += 1
            log.warning("IPO calendar %s not read: %s", month, exc)
        sleep(0.5)
    if failed == asked:
        if notice:
            notice("IPO calendar not read tonight; using what is kept.")
        return {"status": "kept", "deals": len(deals), "asked": asked}
    floor = (today - dt.timedelta(days=KEEP_DAYS)).isoformat()
    deals = {key: deal for key, deal in deals.items() if deal["date"] >= floor}
    store.set_kv(conn, KV_KEY, json.dumps({"fetched_on": today.isoformat(), "deals": deals},
                                          separators=(",", ":")))
    conn.commit()
    if notice:
        real = [d for d in deals.values() if not d["blank_check"]]
        notice(f"IPO calendar: {len(real)} deals kept "
               f"({sum(1 for d in real if d['status'] == 'upcoming')} upcoming, "
               f"{sum(1 for d in real if d['status'] == 'priced')} priced), "
               f"{len(deals) - len(real)} blank-check left out.")
    return {"status": "refreshed", "deals": len(deals), "asked": asked}


def load(conn) -> list[dict]:
    """The deals kept, blank-check companies left out."""
    return [deal for deal in (_kept(conn).get("deals") or {}).values() if not deal.get("blank_check")]
