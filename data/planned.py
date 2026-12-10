"""Planned insider sales: Form 144.

A reader of the filing log (data/filings.py). An officer, director or large
holder who means to sell more than a small amount of restricted or control
stock has to file a notice first, saying how many shares, what they are worth
and about when. The sale itself shows up on a Form 4 a few days later, which
the Insiders view already reads. This is the notice that comes before it.

Two things it is not. It is a notice of intent, not a sale: the shares may be
sold over the following ninety days, or not at all. And most are routine:
sales under a plan set months ago, or to cover tax on shares that vested. The
form says which, and the page does.

Filed as structured data, so the fields are read and no model is asked. Only
notices of `MIN_VALUE` or more are kept: there are hundreds a night and a
notice for a few thousand dollars is nobody's news. Of those, the ones
shown are `filings.PLANNED_SHOWN_VALUE` or more; the rest stay on file.

The sandbox this was written in cannot fetch a filing from SEC, so the field
names are matched loosely and were not seen against a real file.
"""
from __future__ import annotations

import datetime as dt
import sqlite3
import time

import requests

from data import edgar, filings
from data.stakes import _date, _numbers, _values, xml_address

FORMS = ("144",)
READ_BUDGET_SECONDS = 180
#: A notice smaller than this is not kept.
MIN_VALUE = 1_000_000.0


def parse(xml: str) -> dict:
    """What a structured Form 144 says: who means to sell, how much and when.

    Returns {"person", "relationship", "shares", "value", "sale_date",
    "plan_date", "issuer_cik"}; any of them None when the file does not
    carry it under a name this recognises. A notice listing several lots
    is summed.
    """
    people = _values(xml, r"nameOfPersonForWhoseAccountTheSecuritiesAreToBeSold|nameOfPerson\w*")
    relations = _values(xml, r"relationshipToIssuer|relationshipsToIssuer")
    shares = [n for n in _numbers(_values(xml, r"noOfUnitsSold|numberOfUnitsToBeSold")) if n > 0]
    values = [n for n in _numbers(_values(xml, r"aggregateMarketValue")) if n > 0]
    dates = [d for d in (_date(v) for v in _values(xml, r"approxSaleDate|approximateDateOfSale")) if d]
    plans = [d for d in (_date(v) for v in _values(xml, r"planAdoptionDate\w*")) if d]
    ciks = _values(xml, r"issuerCik")
    return {
        "person": people[0][:80] if people else None,
        "relationship": ", ".join(dict.fromkeys(r for r in relations if r))[:80] or None,
        "shares": sum(shares) if shares else None,
        "value": sum(values) if values else None,
        "sale_date": min(dates) if dates else None,
        # A 10b5-1 plan: the sale was arranged on this date, not now.
        "plan_date": min(plans) if plans else None,
        "issuer_cik": ciks[0] if ciks else None,
    }


def about(found: dict, cik: str) -> bool:
    try:
        return int(str(found.get("issuer_cik") or "")) == int(str(cik).upper().replace("CIK", ""))
    except ValueError:
        return False


def read_new(conn: sqlite3.Connection, today: dt.date, *,
             budget_seconds: float = READ_BUDGET_SECONDS, notice=None,
             sleep=time.sleep, clock=time.monotonic,
             session: requests.Session | None = None) -> dict:
    """Open the logged Form 144 notices not yet read and keep the large ones.

    Never raises. Returns {"filings", "opened", "events", "small",
    "elsewhere", "status"}.
    """
    out = {"filings": 0, "opened": 0, "events": 0, "small": 0, "elsewhere": 0, "status": "ok"}
    try:
        session = session or requests.Session()
        agent = edgar._user_agent()
        started = clock()
        for filing in filings.unread(conn, "planned", FORMS, today):
            address = xml_address(filing)
            if address is None:
                filings.mark_read(conn, "planned", filing["accession"])
                continue
            if clock() - started > filings.budget(budget_seconds):
                break
            out["filings"] += 1
            reply = session.get(address, headers={"User-Agent": agent}, timeout=30)
            sleep(edgar.REQUEST_PAUSE)
            if reply.status_code != 200:
                continue                               # opened again tomorrow
            out["opened"] += 1
            found = parse(reply.text)
            if not about(found, filing["cik"]):
                out["elsewhere"] += 1
            elif not found["value"] or found["value"] < MIN_VALUE:
                out["small"] += 1
            else:
                detail = {k: found[k] for k in ("person", "relationship", "shares", "value",
                                                "sale_date", "plan_date")}
                detail["form"] = "144"
                if filings._store_event(conn, filing, "planned_sale", detail, "", "fields"):
                    out["events"] += 1
            filings.mark_read(conn, "planned", filing["accession"])
            if out["opened"] % 25 == 0:
                conn.commit()
        conn.commit()
        return out
    except Exception as exc:                          # noqa: BLE001 - never the nightly
        conn.rollback()
        out["status"] = "down"
        if notice:
            notice(f"planned sales: {type(exc).__name__}: {str(exc)[:160]}; stopped there.")
        return out
