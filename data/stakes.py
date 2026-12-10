"""Large stakes: someone reporting more than 5% of a company.

A reader of the filing log (data/filings.py). A holder who crosses 5% of a
company's stock has to say so, on one of two schedules:

- **Schedule 13D**, when the holder may seek to influence the company. This
  is the form an activist files, and the one worth an alert. Its amendments
  (13D/A) say the stake or the plan has changed.
- **Schedule 13G**, when the holder is passive: an index fund crossing 5%,
  mostly. Kept on the page, not sent to the room.

Since late 2024 both are filed as structured data, so the holder, the stake
and the event date are read from the filing's own fields and no model is
asked. The same filing is listed under the holder as well as the company it
is about, so when the holder is itself a company this site follows (an asset
manager, say), the filing's issuer is compared with the company it was logged
under and anything that is not about that company is dropped.

The sandbox this was written in cannot fetch a filing from SEC, so the field
names below are matched loosely and were not seen against a real file. If
they miss, nothing is kept and the nightly's line says so.
"""
from __future__ import annotations

import datetime as dt
import html
import re
import sqlite3
import time

import requests

from data import edgar, filings

#: form as logged -> what the page calls it. Activist forms first: they are
#: read first when the clock is short.
FORMS = {
    "SCHEDULE 13D": "13D", "SC 13D": "13D",
    "SCHEDULE 13D/A": "13D/A", "SC 13D/A": "13D/A",
    "SCHEDULE 13G": "13G", "SC 13G": "13G",
}
READ_BUDGET_SECONDS = 180
MAX_HOLDERS = 4


def _values(xml: str, name: str) -> list[str]:
    """The text of every element whose tag name matches `name` (a regex),
    whatever its namespace prefix or attributes."""
    found = re.findall(rf"<(?:\w+:)?(?:{name})(?:\s[^>]*)?>([^<]*)</", xml or "", re.IGNORECASE)
    return [" ".join(html.unescape(value).split()) for value in found if value.strip()]


def _numbers(values: list[str]) -> list[float]:
    out = []
    for value in values:
        try:
            out.append(float(value.replace(",", "").replace("%", "")))
        except ValueError:
            continue
    return out


def _date(value: str) -> str | None:
    for shape in ("%Y-%m-%d", "%m/%d/%Y", "%m-%d-%Y"):
        try:
            return dt.datetime.strptime(value.strip(), shape).date().isoformat()
        except ValueError:
            continue
    return None


def parse(xml: str) -> dict:
    """What a structured Schedule 13D or 13G says: who, how much, about whom.

    Returns {"holders", "percent", "shares", "event_date", "issuer_cik",
    "issuer_name"}; any of them empty or None when the file does not carry it
    under a name this recognises.
    """
    holders: list[str] = []
    for name in _values(xml, r"reportingPersonName|reportingPersonsName|nameOfReportingPerson"):
        if name.lower() not in (h.lower() for h in holders):
            holders.append(name[:80])
    percents = [p for p in _numbers(_values(xml, r"percentOfClass|classPercent|percentOfClassRepresented\w*"))
                if 0 < p <= 100]
    shares = [s for s in _numbers(_values(
        xml, r"aggregateAmountOwned|aggregateAmountBeneficiallyOwned"
             r"|reportingPersonBeneficiallyOwnedAggregateNumberOfShares")) if s > 0]
    dates = [d for d in (_date(v) for v in _values(
        xml, r"dateOfEvent|eventDateRequiresFilingThisStatement|dateOfEventWhichRequiresFiling\w*")) if d]
    ciks = _values(xml, r"issuerCik")
    names = _values(xml, r"issuerName")
    return {
        "holders": holders[:MAX_HOLDERS],
        "more_holders": max(0, len(holders) - MAX_HOLDERS),
        # A group reports the same combined stake once per member: the
        # largest figure is the group's.
        "percent": max(percents) if percents else None,
        "shares": max(shares) if shares else None,
        "event_date": dates[0] if dates else None,
        "issuer_cik": ciks[0] if ciks else None,
        "issuer_name": names[0] if names else None,
    }


def about(found: dict, cik: str) -> bool:
    """Whether the filing is about the company it was logged under, and not
    one that company filed as a holder of somebody else. Only a matching
    issuer number counts: when the file does not give one, it is not kept."""
    try:
        return int(str(found.get("issuer_cik") or "")) == int(str(cik).upper().replace("CIK", ""))
    except ValueError:
        return False


def xml_address(filing: dict) -> str | None:
    """The filing's data file. The log's primary document is the styled view
    ("xslSCHEDULE_13D_X01/primary_doc.xml"); the data is the same name at the
    top of the folder. None for a filing made as a plain document."""
    primary = str(filing.get("primary_doc") or filing.get("primary") or "")
    if not primary.lower().endswith(".xml"):
        return None
    return f"{filings.folder_of(filing['cik'], filing['accession'])}/{primary.rsplit('/', 1)[-1]}"


def read_new(conn: sqlite3.Connection, today: dt.date, *,
             budget_seconds: float = READ_BUDGET_SECONDS, notice=None,
             sleep=time.sleep, clock=time.monotonic,
             session: requests.Session | None = None) -> dict:
    """Open the logged Schedule 13D and 13G filings not yet read.

    Never raises. Returns {"filings", "opened", "events", "elsewhere",
    "status"}; "elsewhere" counts filings that were about another company.
    """
    out = {"filings": 0, "opened": 0, "events": 0, "elsewhere": 0, "status": "ok"}
    try:
        session = session or requests.Session()
        agent = edgar._user_agent()
        started = clock()
        waiting = filings.unread(conn, "stakes", FORMS, today)
        order = list(dict.fromkeys(FORMS.values()))
        waiting.sort(key=lambda f: order.index(FORMS[f["form"]]))
        for filing in waiting:
            address = xml_address(filing)
            if address is None:
                filings.mark_read(conn, "stakes", filing["accession"])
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
            ours = about(found, filing["cik"])
            if not ours and found["issuer_cik"] is None:
                # The file did not name its issuer in a field this knows: ask
                # SEC's header for the filing who it is about instead.
                header = session.get(
                    f"{filings.folder_of(filing['cik'], filing['accession'])}"
                    f"/{filing['accession']}-index-headers.html",
                    headers={"User-Agent": agent}, timeout=30)
                sleep(edgar.REQUEST_PAUSE)
                if header.status_code != 200:
                    continue                           # opened again tomorrow
                parties = filings.header_parties(header.text)
                ours = parties["subject"] is not None and filings.is_subject(parties, filing["cik"])
                out["by_header"] = out.get("by_header", 0) + 1
            if not ours:
                out["elsewhere"] += 1
            else:
                detail = {"form": FORMS[filing["form"]], "holders": found["holders"],
                          "more_holders": found["more_holders"], "percent": found["percent"],
                          "shares": found["shares"], "event_date": found["event_date"]}
                if filings._store_event(conn, filing, "stake", detail, "", "fields"):
                    out["events"] += 1
                    if notice and detail["form"] == "13D":
                        notice(f"stakes: {filing['symbol']} 13D "
                               f"{(found['holders'] or ['a holder'])[0]}")
            filings.mark_read(conn, "stakes", filing["accession"])
            conn.commit()
        conn.commit()
        return out
    except Exception as exc:                          # noqa: BLE001 - never the nightly
        conn.rollback()
        out["status"] = "down"
        if notice:
            notice(f"stakes: {type(exc).__name__}: {str(exc)[:160]}; stopped there.")
        return out
