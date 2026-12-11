"""Recent filings, as the site shows them: Stocks › Flows › Filings and a
block on each stock's own page.

Five lists, because they answer five different questions:

- **Red flags**: the filings a holder would want to know about tonight. A
  company saying its past statements cannot be relied on, changing its
  auditor, being told it is failing a listing rule, a bankruptcy, a debt
  called in, a write-down. Taken from the 8-K's item number, which is the
  company's own label for what it is filing.
- **Executive changes**: a chief executive, chief financial officer, chief
  operating officer, president or chair leaving or arriving, read from the
  filing itself.
- **Restructuring**: closures and layoffs the company expects to cost it.
- **Offerings**: the company selling stock (a priced sale, a programme to
  sell into the market over time, a private sale), or its holders
  registering theirs for sale. Read from the prospectus cover
  (data/offerings.py), with the size against the company's market value.
- **Large holders**: someone reporting more than 5% of the company, and
  whether they filed as a holder who may push for change (13D) or a passive
  one (13G). Read from the filing's own fields (data/stakes.py).

A flag is a fact that a filing exists, not a verdict. An auditor change is
often routine and a write-down is often overdue; the page says what was
filed and links it. Free is the first few rows of each list; the lists in
full and each stock's own block are the subscriber's (publish/gated.py).
"""
from __future__ import annotations

import datetime as dt
from typing import Any

from data import filings as source

LIST_ROWS = 60
DAYS = 120

LISTS = {"lined_up": "Lined up", "setups": "On a screen", "flags": "Red flags",
         "executives": "Executive changes",
         "restructuring": "Restructuring", "offerings": "Offerings", "stakes": "Large holders",
         "deals": "Deals", "planned": "Planned sales", "dividends": "Dividends",
         "contracts": "Gov contracts", "ipos": "IPOs", "lockups": "Lock-ups",
         "index": "Index changes"}
#: How long a priced or newly filed IPO stays on its list.
IPO_DAYS = 30

#: A standard lock-up: insiders and early investors may not sell for this
#: many days after an IPO. The usual term, not a fact about any one company.
LOCKUP_DAYS = 180
#: Shown from this many days before the estimated end to this many after.
LOCKUP_AHEAD, LOCKUP_BEHIND = 60, 14
#: The longest lock-up an offering's filing is read for, in days: how far
#: back an offering can still have one running.
LOCKUP_MAX_TERM = 380
#: How far back two things count as happening together.
CROSS_DAYS = 30
#: A stock's own block keeps this many planned-sale notices; a large company
#: has dozens a quarter.
BLOCK_PLANNED = 5
#: How far back the loaders reach for a stock's own history, and how many
#: rows of it a stock's page carries. The lists are the last DAYS; a
#: company's page keeps what was filed, because a buyback announced two
#: years ago is still the programme it is buying under.
HISTORY_DAYS = 3650
BLOCK_ROWS = 60

ROLE = {"CEO": "chief executive", "CFO": "chief financial officer",
        "COO": "chief operating officer", "President": "president", "Chair": "chair"}
REASON = {"resigned": "resigned", "retired": "retiring", "terminated": "removed",
          "died": "died", "interim": "interim", "promoted": "from inside the company"}

COPY = {
    "header": ("What the companies this site follows told the SEC in the last few days, where "
               "it is the kind of thing a holder would want to hear tonight."),
    "footer": ("From 8-K filings, prospectus supplements and Schedules 13D and 13G. A red flag "
               "is taken from the item number the company filed under and says that the filing "
               "exists, not what to make of it: an auditor change is often routine and a "
               "write-down often overdue. Executive changes and offerings are read from the "
               "filing's own text; the sentence quoted is the company's. An at-the-market "
               "programme is permission to sell up to an amount, not a sale. A large holder's "
               "stake is as of the event date it reports, which can be days before it files. "
               "Found the evening a filing is made, not the minute. Not a signal."),
}


def dollars(amount: float | None) -> str:
    if not amount:
        return ""
    if amount >= 1e9:
        return f"${amount / 1e9:.1f}B"
    return f"${amount / 1e6:.0f}M" if amount >= 1e7 else f"${amount / 1e6:.1f}M"


def _count(shares: float | None) -> str:
    if not shares:
        return ""
    if shares >= 1e9:
        return f"{shares / 1e9:.1f}B"
    return f"{shares / 1e6:.1f}M" if shares >= 1e6 else f"{shares:,.0f}"


def _offering(detail: dict) -> str:
    """A sale of stock in a line: who is selling, how, and how much."""
    size, shares, price = dollars(detail.get("amount")), _count(detail.get("shares")), detail.get("price")
    stock = "convertible notes" if detail.get("security") == "convertible" else "stock"
    if detail.get("how") == "resale" or detail.get("seller") == "holders":
        return (f"Holders are selling {shares} shares" if shares else "Holders are selling shares") \
            + (f", about {size}" if size else "") + "; the company gets none of the money"
    if detail.get("how") == "atm":
        return (f"Can sell up to {size} of stock into the market over time" if size
                else "Set up a programme to sell stock into the market over time")
    if detail.get("preliminary"):
        return f"Launching a sale of {stock}" + (f", {shares} shares" if shares and stock == "stock" else "") \
            + (f", about {size}" if size else "") + "; not yet priced"
    if stock == "stock" and shares and price:
        return f"Selling {shares} shares at ${price:,.2f}" + (f", {size}" if size else "")
    return f"Selling {size} of {stock}" if size else f"Selling {stock}"


def _stake(detail: dict) -> str:
    """A holder over 5% in a line."""
    holders = [h for h in detail.get("holders") or [] if h]
    who = holders[0] if holders else "A holder"
    if holders and (len(holders) > 1 or detail.get("more_holders")):
        who += " and others"
    percent = detail.get("percent")
    stake = f"{percent:.1f}%" if percent else "more than 5%"
    form = detail.get("form")
    if form == "13D/A":
        return f"{who} updated their stake: {stake}" if percent else f"{who} updated their filing as a large holder"
    if form == "13D":
        return f"{who} reported {stake} and may seek to influence the company"
    return f"{who} reported a passive stake of {stake}"


def _planned(detail: dict) -> str:
    """A notice of intent to sell, in a line."""
    who = detail.get("person") or "An insider"
    role = (detail.get("relationship") or "").strip().lower()
    shares, value = _count(detail.get("shares")), dollars(detail.get("value"))
    line = f"{who}" + (f" ({role})" if role else "") + " gave notice of selling"
    line += f" {shares} shares" if shares else " shares"
    line += f", about {value}" if value else ""
    if detail.get("plan_date"):
        line += ", under a plan set in advance"
    return line


def _by_form(detail: dict) -> str | None:
    """The line for an event taken from the form it was filed on."""
    found = source.FORM_EVENTS.get(detail.get("form") or "")
    if not found:
        return None
    line = found[1]
    if found[0] == "tender" and detail.get("by"):
        line = f"{detail['by']} has made a tender offer for its shares"
    elif found[0] == "proxy_fight" and detail.get("by"):
        line += f", filed by {detail['by']}"
    return line


_EVERY = {1: "a year", 2: "every six months", 4: "a quarter", 12: "a month"}


def _cash(value: float) -> str:
    """A payout per share: cents at least, more places only when it has them."""
    text = f"{value:,.4f}".rstrip("0")
    whole, _, cents = text.partition(".")
    return f"${whole}.{cents.ljust(2, '0')}"


def _dividend(kind: str, detail: dict) -> str:
    """A dividend raised, cut or begun, in a line."""
    to, was, pct = detail.get("to"), detail.get("from"), detail.get("pct")
    every = _EVERY.get(detail.get("frequency"), "a payment")
    amount = _cash(to) if to else ""
    if kind == "dividend_start":
        return f"Declared a first regular dividend on record, {amount} {every}" if amount else "Declared a first regular dividend"
    verb = "Raised" if kind == "dividend_raise" else "Cut"
    line = f"{verb} its dividend" + (f" {abs(pct):.0f}%" if pct is not None else "")
    if amount and was:
        line += f", to {amount} {every} from {_cash(was)}"
    return line


def ipo_rows(deals: list[dict], universe: set[str], as_of: dt.date) -> list[dict]:
    """The IPO calendar as rows: what is expected to price, soonest first;
    then what priced in the last thirty days; then what has newly filed.
    Most of these companies are not ones the site follows yet, and the row
    says so with `followed`."""
    floor = (as_of - dt.timedelta(days=IPO_DAYS)).isoformat()
    today = as_of.isoformat()
    out = []
    for deal in deals:
        status, day = deal.get("status"), deal.get("date") or ""
        if status == "upcoming" and day < today:
            continue
        if status in ("priced", "filed") and not floor <= day <= today:
            continue
        if status not in ("upcoming", "priced", "filed"):
            continue
        low, high = deal.get("price_low"), deal.get("price_high")
        price = (f"${low:,.2f}" if low and low == high else f"${low:,.2f} to ${high:,.2f}" if low and high else "")
        shares, size = _count(deal.get("shares")), dollars(deal.get("amount"))
        if status == "upcoming":
            what = "Expected to price" + (f" at {price}" if price else "")
        elif status == "priced":
            what = "Priced its IPO" + (f" at {price}" if price else "")
        else:
            what = "Filed to go public"
        what += (f", {shares} shares" if shares and status != "filed" else "") + (f", {size}" if size else "")
        if deal.get("exchange"):
            what += f", on {deal['exchange']}"
        symbol = deal.get("symbol") or ""
        out.append({"symbol": symbol, "name": deal.get("name") or symbol, "filed": day,
                    "kind": f"ipo_{status}", "what": what, "amount": deal.get("amount"),
                    "effective": None,
                    "followed": bool(symbol) and symbol in universe,
                    "role": None, "person": None, "reason": None, "quote": "", "url": ""})
    order = {"ipo_upcoming": 0, "ipo_priced": 1, "ipo_filed": 2}
    out.sort(key=lambda row: row["filed"], reverse=True)
    upcoming = sorted((r for r in out if r["kind"] == "ipo_upcoming"), key=lambda row: row["filed"])
    return upcoming + sorted((r for r in out if r["kind"] != "ipo_upcoming"), key=lambda row: order[row["kind"]])


def _week_counts(rows: list, week: str) -> dict[str, int]:
    out: dict[str, int] = {}
    for row, group in rows:
        if group in ("lined_up", "lockups", "setups", "ipos") or row["filed"] < week:
            continue
        out[group] = out.get(group, 0) + 1
    return out


def describe(event: dict) -> str:
    """One event in a line of plain words."""
    kind, detail = event["kind"], event.get("detail") or {}
    if kind.startswith("dividend_"):
        return _dividend(kind, detail)
    if kind == "contract":
        agency = str(detail.get("agency") or "the government").replace("Department of ", "")
        agency = {"National Aeronautics and Space Administration": "NASA",
                  "General Services Administration": "the GSA"}.get(agency, agency)
        line = f"Awarded a contract by {agency}, {dollars(detail.get('amount'))} obligated"
        return line + (f": {detail['what']}" if detail.get("what") else "")
    if kind == "offering":
        return _offering(detail)
    if kind == "to_be_acquired":
        from data import takeovers                    # noqa: PLC0415
        return takeovers.describe(detail)
    if kind == "stake":
        return _stake(detail)
    if kind == "planned_sale":
        return _planned(detail)
    if kind in ("index_add", "index_remove"):
        index = detail.get("index") or "S&P 500"
        return f"Added to the {index}" if kind == "index_add" else f"Removed from the {index}"
    by_form = _by_form(detail)
    if by_form:
        return by_form
    if kind in source.LABELS:
        return source.LABELS[kind]
    role = ROLE.get(detail.get("role"), "senior officer")
    person = detail.get("person") or ""
    reason = REASON.get(detail.get("reason"))
    if kind == "departure":
        line = f"{person or 'Its ' + role} is leaving" + (f" as {role}" if person else "")
        return line + (f" ({reason})" if reason and reason not in ("interim", "from inside the company") else "")
    line = f"{person or 'A new ' + role} named" + (f" {role}" if person else "")
    return line + (f" ({reason})" if reason in ("interim", "from inside the company") else "")


def _row(event: dict, names: dict[str, str], caps: dict[str, float | None]) -> dict:
    detail = event.get("detail") or {}
    row = {"symbol": event["symbol"], "name": names.get(event["symbol"], event["symbol"]),
           "filed": event["filed"], "kind": event["kind"], "what": describe(event),
           "role": detail.get("role"), "person": detail.get("person") or None,
           "effective": detail.get("effective"), "reason": detail.get("reason"),
           "quote": event.get("quote") or "", "url": event.get("url") or ""}
    if event["kind"] == "offering":
        amount, cap = detail.get("amount"), caps.get(event["symbol"])
        share = 100 * amount / cap if amount and cap else None
        row.update({"form": detail.get("form"), "how": detail.get("how"), "amount": amount,
                    # Past the company's own value is a misreading, not a deal.
                    "pct_cap": round(share, 1) if share is not None and share <= 100 else None})
        ends = _offering_lockup_ends(event)
        if ends:
            # How long the sellers agreed not to sell more, from the filing.
            row.update({"lockup_days": detail["lockup_days"], "lockup_ends": ends.isoformat()})
    elif event["kind"] == "stake":
        row.update({"form": detail.get("form"), "percent": detail.get("percent"),
                    "effective": detail.get("event_date")})
    elif event["kind"] == "planned_sale":
        row.update({"form": "144", "amount": detail.get("value"),
                    "effective": detail.get("sale_date"), "planned": bool(detail.get("plan_date"))})
    elif event["kind"].startswith("dividend_"):
        row["effective"] = detail.get("declared")
    elif event["kind"] == "contract":
        row.update({"amount": detail.get("amount"), "form": "Award",
                    "agency": detail.get("agency")})
    elif event["kind"] == "to_be_acquired":
        row.update({"form": "8-K", "buyer": detail.get("buyer") or None,
                    "price": detail.get("price_per_share"), "amount": detail.get("value_usd")})
    elif detail.get("form"):
        row["form"] = detail["form"]
    return row


def lockup_dates(listed: dict[str, dt.date], ipos: list[dict] | None) -> tuple[dict[str, dt.date], bool]:
    """(when each stock's lock-up clock started, whether those are IPO
    pricing dates). With the IPO calendar on file the dates are its priced
    deals and only those: a first day of trading does not say whether a
    company came by IPO, a spin-off or a move from another exchange, and
    only an IPO has a lock-up. Without it, the first day of trading is all
    there is, and the rows say so."""
    priced = {}
    for deal in ipos or []:
        if deal.get("status") == "priced" and deal.get("symbol"):
            try:
                priced[deal["symbol"]] = dt.date.fromisoformat(deal["date"])
            except (TypeError, ValueError):
                continue
    return (priced, True) if priced else (dict(listed or {}), False)


def _offering_lockup_ends(event: dict) -> dt.date | None:
    """The day the lock-up that came with an offering ends: the stated days
    after the day it was filed, which is the prospectus's date or the day
    after."""
    days = (event.get("detail") or {}).get("lockup_days")
    try:
        return dt.date.fromisoformat(event["filed"]) + dt.timedelta(days=int(days))
    except (TypeError, ValueError, KeyError):
        return None


def offering_lockups(events: list[dict], names: dict[str, str], universe: set[str],
                     as_of: dt.date, ahead: int | None = None) -> list[dict]:
    """The lock-ups that came with offerings read from filings, in the
    lock-up list's rows. Unlike an IPO's, the term is the filing's own. A
    sale is often filed twice, a day or two apart, so end dates within a
    week of each other at one company are one lock-up, the later filing's."""
    ahead = LOCKUP_AHEAD if ahead is None else ahead
    out: list[dict] = []
    seen: dict[str, list[dt.date]] = {}
    for event in sorted(events, key=lambda e: e.get("filed") or "", reverse=True):
        if event.get("kind") != "offering" or event["symbol"] not in universe:
            continue
        ends = _offering_lockup_ends(event)
        if not ends or not -LOCKUP_BEHIND <= (ends - as_of).days <= ahead:
            continue
        if any(abs((ends - other).days) <= 7 for other in seen.get(event["symbol"], [])):
            continue
        seen.setdefault(event["symbol"], []).append(ends)
        days = event["detail"]["lockup_days"]
        filed = dt.date.fromisoformat(event["filed"])
        out.append({
            "symbol": event["symbol"], "name": names.get(event["symbol"], event["symbol"]),
            "filed": event["filed"], "kind": "lockup",
            "what": (f"The lock-up from its {filed:%b} {filed.day} offering "
                     f"{'ended' if ends <= as_of else 'ends'} about {ends:%b} {ends.day}, "
                     f"{days} days after it, by the filing's own terms"),
            "priced": False, "after": "offering",
            "effective": ends.isoformat(), "days_left": (ends - as_of).days,
            "role": None, "person": None, "reason": None,
            "quote": (event.get("detail") or {}).get("lockup_quote") or "",
            "url": event.get("url") or ""})
    return out


def lockup_rows(events: list[dict], listed: dict[str, dt.date], ipos: list[dict] | None,
                names: dict[str, str], universe: set[str], as_of: dt.date) -> list[dict]:
    """Every lock-up near its end, an IPO's and an offering's together:
    still ahead first, soonest first; then the ones just past, newest first."""
    started, from_ipo = lockup_dates(listed or {}, ipos)
    rows = (lockups(started, names, universe, as_of, priced=from_ipo)
            + offering_lockups(events, names, universe, as_of))
    ahead = sorted((r for r in rows if r["days_left"] >= 0), key=lambda row: row["effective"])
    past = sorted((r for r in rows if r["days_left"] < 0), key=lambda row: row["effective"], reverse=True)
    return ahead + past


def lockups(listed: dict[str, dt.date], names: dict[str, str], universe: set[str],
            as_of: dt.date, priced: bool = False) -> list[dict]:
    """Recent listings whose standard lock-up ends soon or just has, soonest
    first. The date is the usual 180 days: no filing is read for the
    company's own terms. `priced` says the dates are IPO pricing dates;
    otherwise they are first days of trading, and a company that listed
    without an IPO has no lock-up at all. The row says which."""
    out = []
    for symbol, first in listed.items():
        if symbol not in universe or not first:
            continue
        ends = first + dt.timedelta(days=LOCKUP_DAYS)
        if not -LOCKUP_BEHIND <= (ends - as_of).days <= LOCKUP_AHEAD:
            continue
        passed = ends <= as_of
        out.append({
            "symbol": symbol, "name": names.get(symbol, symbol), "filed": first.isoformat(),
            "kind": "lockup",
            "what": (f"A standard lock-up {'ended' if passed else 'would end'} about "
                     f"{ends:%b} {ends.day}, {LOCKUP_DAYS} days after "
                     + ("its IPO priced" if priced else "it began trading")),
            "priced": priced,
            "effective": ends.isoformat(), "days_left": (ends - as_of).days,
            "role": None, "person": None, "reason": None, "quote": "", "url": ""})
    # Still ahead first, soonest first; then the ones just past, newest first.
    ahead = sorted((r for r in out if r["days_left"] >= 0), key=lambda row: row["effective"])
    past = sorted((r for r in out if r["days_left"] < 0), key=lambda row: row["effective"], reverse=True)
    return ahead + past


# ------------------------------------------------------------ cross-reference
#
# Each list answers one question about a company. This puts the answers side
# by side: a company whose different lists have each had something on them in
# the same thirty days. Every signal belongs to a family, and a stock is
# listed when two or more families are present. A family is what is
# happening, not which form said so: an insider's notice of sale and the sale
# itself are one thing, not two.

FAMILY_LABEL = {
    "flag": "Red flag", "exec_out": "Senior departure", "company_selling": "Company selling stock",
    "holder_supply": "Holders selling", "insider_selling": "Insiders selling",
    "insider_buying": "Insiders buying", "buyback": "Buyback announced",
    "activist": "13D holder", "deal": "Deal", "lockup": "Lock-up ending",
    "index_add": "Joined the index", "index_remove": "Left the index",
    "restructuring": "Restructuring", "dividend_cut": "Dividend cut",
}
#: Which way a signal leans for somebody looking at a long setup. A reading
#: aid for the screens, not a score: insiders buying, the company buying and
#: a holder pushing for change lean with the stock; supply, a flag and a
#: departure lean against it. A deal and a restructuring can go either way.
TONE = {
    "insider_buying": "tailwind", "buyback": "tailwind", "activist": "tailwind", "index_add": "tailwind",
    "flag": "warning", "exec_out": "warning", "company_selling": "warning", "holder_supply": "warning",
    "insider_selling": "warning", "lockup": "warning", "index_remove": "warning",
    "dividend_cut": "warning",
    "deal": "neutral", "restructuring": "neutral",
}
#: The stages of a screen a reader is still deciding about.
SETUP_STAGES = {"forming": "Forming", "fresh_breakout": "Fresh breakout"}
#: (families that must all be present, what that amounts to), first match wins.
READINGS = [
    (("buyback", "insider_selling"), "The company is buying its stock while its insiders sell theirs"),
    (("buyback", "company_selling"), "Announced a buyback and sold stock in the same month"),
    (("buyback", "insider_buying"), "The company and its insiders are both buying"),
    (("company_selling", "insider_selling"), "The company and its insiders are both selling"),
    (("company_selling", "lockup"), "New stock for sale as its lock-up nears its end"),
    (("lockup", "insider_selling"), "Insiders lining up to sell as the lock-up ends"),
    (("activist", "insider_buying"), "A holder who may push for change, and insiders buying"),
    (("activist", "exec_out"), "A holder who may push for change, and a senior departure"),
    (("activist", "deal"), "A holder who may push for change, and a deal on the table"),
    (("flag", "exec_out"), "A red flag and a senior departure in the same month"),
    (("flag", "insider_selling"), "A red flag, with insiders selling"),
    (("flag", "company_selling"), "A red flag, and the company selling stock"),
    (("exec_out", "insider_selling"), "A senior departure, with insiders selling"),
    (("index_add", "insider_selling"), "Joining the index while insiders sell"),
    (("index_add", "company_selling"), "Joining the index and selling stock into it"),
]
#: Open-market insider trades under these totals in the window are not a signal.
INSIDER_SELL_FLOOR = 2_000_000.0
INSIDER_BUY_FLOOR = 100_000.0


def family_of(row: dict) -> str | None:
    """The family a page row belongs to, or None when it is not one that is
    cross-referenced (a passive 13G, a private sale, an appointment)."""
    kind = row["kind"]
    if kind in source.URGENT or kind == "impairment":
        return "flag"
    if kind == "departure":
        return "exec_out" if row.get("role") in ("CEO", "CFO") else None
    if kind == "offering":
        return "holder_supply" if row.get("how") == "resale" else "company_selling"
    if kind == "stake":
        return "activist" if row.get("form") in ("13D", "13D/A") else None
    if kind in ("tender", "tender_response", "merger_vote", "proxy_fight", "issuer_tender", "control",
                "to_be_acquired"):
        return "buyback" if kind == "issuer_tender" else "deal"
    if kind == "planned_sale":
        return "insider_selling"
    if kind == "lockup":
        return "lockup"
    if kind in ("index_add", "index_remove", "restructuring", "dividend_cut"):
        return kind
    return None


def cross(rows: list[dict], names: dict[str, str], as_of: dt.date,
          insiders: dict[str, dict] | None = None,
          buybacks: list[dict] | None = None) -> tuple[list[dict], dict[str, list[dict]]]:
    """(the stocks with two or more families present, each stock's signals).

    `rows` are the page's rows of every list; `insiders` is {symbol: {"bought",
    "sold", "last_buy", "last_sell"}} for open-market trades in the window;
    `buybacks` are announced programmes. A signal is {"family", "label",
    "date"}, the newest of its family.
    """
    first = (as_of - dt.timedelta(days=CROSS_DAYS)).isoformat()
    found: dict[str, dict[str, str]] = {}

    def add(symbol: str, family: str | None, day: str | None) -> None:
        if family and day:
            have = found.setdefault(symbol, {})
            have[family] = max(have.get(family, ""), day)
    for row in rows:
        if row["kind"] == "lockup":
            # Counted from a month before it ends to two weeks after.
            if -LOCKUP_BEHIND <= row["days_left"] <= CROSS_DAYS:
                add(row["symbol"], "lockup", row["effective"])
        elif row["filed"] >= first:
            add(row["symbol"], family_of(row), row["filed"])
    for symbol, trades in (insiders or {}).items():
        if (trades.get("sold") or 0) >= INSIDER_SELL_FLOOR:
            add(symbol, "insider_selling", trades.get("last_sell"))
        if (trades.get("bought") or 0) >= INSIDER_BUY_FLOOR:
            add(symbol, "insider_buying", trades.get("last_buy"))
    for event in buybacks or []:
        if event.get("filed", "") >= first:
            add(event["symbol"], "buyback", event["filed"])

    signals = {symbol: sorted(({"family": f, "label": FAMILY_LABEL[f], "date": d,
                                "tone": TONE.get(f, "neutral")}
                               for f, d in have.items()), key=lambda s: s["date"], reverse=True)
               for symbol, have in found.items()}
    lined = []
    for symbol, have in signals.items():
        families = {s["family"] for s in have}
        if len(families) < 2 or families == {"insider_selling", "insider_buying"}:
            # One thing, or insiders on both sides of the market, which is
            # two people disagreeing and not two things lining up.
            continue
        known = next((text for needed, text in READINGS if families.issuperset(needed)), None)
        labels = [s["label"] for s in have]
        # No sentence of its own: named by its parts, as one sentence.
        parts = [labels[0]] + [label[:1].lower() + label[1:] for label in labels[1:]]
        reading = known or (", ".join(parts[:-1]) + " and " + parts[-1] + f", within {CROSS_DAYS} days")
        lined.append({"symbol": symbol, "name": names.get(symbol, symbol),
                      # The newest of them; a lock-up still ahead does not date the row.
                      "filed": max([s["date"] for s in have if s["date"] <= as_of.isoformat()]
                                   or [as_of.isoformat()]),
                      "kind": "lined_up", "what": reading, "signals": have, "paired": bool(known),
                      "role": None, "person": None, "effective": None, "reason": None,
                      "quote": "", "url": ""})
    # The pairs that mean something together first, then the most things at
    # once, the newest first among equals.
    lined.sort(key=lambda row: (row.pop("paired"), len(row["signals"]), row["filed"]), reverse=True)
    return lined, signals


def signals_by_symbol(events: list[dict], names: dict[str, str], universe: set[str], as_of: dt.date,
                      *, listed: dict[str, dt.date] | None = None,
                      insiders: dict[str, dict] | None = None,
                      buybacks: list[dict] | None = None,
                      ipos: list[dict] | None = None) -> dict[str, list[dict]]:
    """Each company's signals from the last thirty days, newest first, for
    the screens to carry beside a setup: {"family", "label", "date", "tone"}.
    The same signals the cross-reference lists, including for a company with
    only one."""
    first = (as_of - dt.timedelta(days=DAYS)).isoformat()
    rows = [_row(e, names, {}) for e in events if e["symbol"] in universe and e["filed"] >= first]
    rows += lockup_rows(events, listed or {}, ipos, names, universe, as_of)
    return cross(rows, names, as_of,
                 {s: t for s, t in (insiders or {}).items() if s in universe},
                 [e for e in buybacks or [] if e["symbol"] in universe])[1]


def on_screens(setups: dict[str, list[dict]], signals: dict[str, list[dict]],
               names: dict[str, str], as_of: dt.date) -> list[dict]:
    """Stocks forming or freshly broken out on a long screen that have a
    tailwind or a warning beside them. `setups` is {symbol: [{"screen",
    "name", "stage"}]}. Tailwinds first, then mixed, then warnings; the most
    signals first among each."""
    order = {"tailwind": 0, "mixed": 1, "warning": 2}
    out = []
    for symbol, found in setups.items():
        mine = [s for s in signals.get(symbol, []) if s["tone"] in ("tailwind", "warning")]
        if not mine or not found:
            continue
        tones = {s["tone"] for s in mine}
        tone = "mixed" if len(tones) > 1 else tones.pop()
        stage = "fresh_breakout" if any(f["stage"] == "fresh_breakout" for f in found) else "forming"
        screens = list(dict.fromkeys(f["name"] for f in found))
        where = screens[0] if len(screens) == 1 else ", ".join(screens[:-1]) + " and " + screens[-1]
        past = [s["date"] for s in mine if s["date"] <= as_of.isoformat()]
        out.append({"symbol": symbol, "name": names.get(symbol, symbol),
                    "filed": max(past or [as_of.isoformat()]), "kind": "setup",
                    "what": f"{SETUP_STAGES[stage]} on {where}", "tone": tone, "signals": mine,
                    "screens": [{"screen": f["screen"], "name": f["name"], "stage": f["stage"]} for f in found],
                    "role": None, "person": None, "effective": None, "reason": None,
                    "quote": "", "url": ""})
    out.sort(key=lambda row: row["filed"], reverse=True)
    out.sort(key=lambda row: (order[row["tone"]], -len(row["signals"])))
    return out


def build(events: list[dict], names: dict[str, str], universe: set[str], as_of: dt.date,
          caps: dict[str, float | None] | None = None, *,
          listed: dict[str, dt.date] | None = None,
          insiders: dict[str, dict] | None = None,
          buybacks: list[dict] | None = None,
          setups: dict[str, list[dict]] | None = None,
          ipos: list[dict] | None = None,
          ) -> tuple[dict[str, Any] | None, dict[str, list[dict]]]:
    """(the page's file, each stock's own recent events). The file is always
    built once the tracker has run, even with empty lists: "nothing was filed"
    is an answer and is different from "not built yet".

    `listed` is each recent listing's first day of trading, for the lock-up
    list; `insiders` and `buybacks` are what the cross-reference sets beside
    the filings (see `cross`).
    """
    first = (as_of - dt.timedelta(days=DAYS)).isoformat()
    rows = [(_row(e, names, caps or {}), e["group"]) for e in events
            if e["symbol"] in universe and e["filed"] >= first]
    rows += [(row, "lockups")
             for row in lockup_rows(events, listed or {}, ipos, names, universe, as_of)]
    lined, signals = cross([row for row, _ in rows], names, as_of,
                           {s: t for s, t in (insiders or {}).items() if s in universe},
                           [e for e in buybacks or [] if e["symbol"] in universe])
    rows = [(row, "lined_up") for row in lined] + rows
    # Stocks on a screen with a tailwind or a warning beside them. Membership
    # of a screen is the subscriber's, so this list has no public sample
    # (publish/gated.py) and is not part of a stock's own block.
    screened = on_screens({s: f for s, f in (setups or {}).items() if s in universe},
                          signals, names, as_of)
    lists: dict[str, list[dict]] = {key: [] for key in LISTS}
    lists["setups"] = screened
    # Companies coming to market. Not events about a followed company, so not
    # part of any stock's block or the cross-reference.
    lists["ipos"] = ipo_rows(ipos or [], universe, as_of)
    by_symbol: dict[str, list[dict]] = {}
    planned_kept: dict[str, int] = {}
    for row, group in rows:
        if group != "lined_up":
            # What else is going on at this company, beside this row.
            mine = family_of(row)
            row["also"] = [s["label"] for s in signals.get(row["symbol"], []) if s["family"] != mine]
        lists[group].append(row)
        if group == "planned":
            planned_kept[row["symbol"]] = planned_kept.get(row["symbol"], 0) + 1
            if planned_kept[row["symbol"]] > BLOCK_PLANNED:
                continue
        by_symbol.setdefault(row["symbol"], []).append(
            {k: v for k, v in row.items() if k not in ("symbol", "name", "also")} | {"group": group})
    # Older than the lists reach, and still the company's history: on its own
    # page, under the recent rows, and on no list.
    for event in events:
        if event["symbol"] not in universe or event["filed"] >= first:
            continue
        held = by_symbol.setdefault(event["symbol"], [])
        if len(held) >= BLOCK_ROWS or (event["group"] == "planned" and sum(
                1 for r in held if r["group"] == "planned") >= BLOCK_PLANNED):
            continue
        row = _row(event, names, caps or {})
        held.append({k: v for k, v in row.items() if k not in ("symbol", "name", "also")}
                    | {"group": event["group"]})
    # Holders who may push for change before the passive ones, each newest
    # first: index funds crossing 5% are many and would bury them.
    lists["stakes"].sort(key=lambda row: row.get("form") == "13G")
    week = (as_of - dt.timedelta(days=7)).isoformat()
    payload = {
        "as_of": as_of.isoformat(),
        "days": DAYS,
        "counts": {key: len(found) for key, found in lists.items() if key != "setups"}
                  | {"week": sum(1 for row, group in rows
                                 if group not in ("lined_up", "lockups") and row["filed"] >= week)},
        # How many of each kind were filed in the last seven days: counts
        # only, for the Sunday letter. Which stocks are on a screen is not
        # among them.
        "week_counts": _week_counts(rows, week),
        "lists": {key: {"total": len(found), "rows": found[:LIST_ROWS]}
                  for key, found in lists.items()},
        "labels": LISTS,
        "copy": COPY,
    }
    return payload, by_symbol


#: A notice of sale this large is worth a line in the room.
ROOM_PLANNED_VALUE = 25_000_000.0
#: And a contract this large. Only one signed in the last few days reaches the
#: room at all: an award seen late is dated when it was signed.
ROOM_CONTRACT_VALUE = 250_000_000.0


def worth_alerting(event: dict) -> bool:
    """Whether a subscriber who starred the stock is emailed about it. Wider
    than the room: it is their stock, so any flag, any of the five offices,
    any sale of stock, any 13D and its amendments, any deal, a large notice
    of sale and an index change. Not a passive 13G or a private sale."""
    kind, detail = event["kind"], event.get("detail") or {}
    if kind in ("private_sale", "acquisition", "restructuring"):
        return False
    if kind == "stake":
        return detail.get("form") in ("13D", "13D/A")
    return kind in source.GROUPS


def worth_posting(event: dict) -> bool:
    """Whether the room is told. The serious flags, a chief executive or
    chief financial officer leaving or arriving, the company selling stock,
    and a new holder who may push for change. A write-down, a restructuring
    charge, the other offices, a private sale, holders reselling and passive
    stakes are on the page."""
    if event["kind"] in source.URGENT:
        return True
    detail = event.get("detail") or {}
    if event["kind"] == "offering":
        # The company selling stock. Holders reselling is on the page.
        return detail.get("seller") != "holders"
    if event["kind"] == "stake":
        return detail.get("form") == "13D"
    if event["kind"] in ("tender", "merger_vote", "proxy_fight", "issuer_tender",
                         "index_add", "index_remove", "dividend_cut", "to_be_acquired"):
        return True
    if event["kind"] == "planned_sale":
        return (detail.get("value") or 0) >= ROOM_PLANNED_VALUE
    if event["kind"] == "contract":
        return (detail.get("amount") or 0) >= ROOM_CONTRACT_VALUE
    return (event["kind"] in ("departure", "appointment")
            and (event.get("detail") or {}).get("role") in ("CEO", "CFO"))


def message(events: list[dict], names: dict[str, str], site: str) -> str | None:
    """One message: a bullet an event, flags first. None when there is nothing."""
    if not events:
        return None
    ordered = sorted(events, key=lambda e: (0 if e["kind"] in source.URGENT else 1, e["symbol"]))
    lines = [f"- **{e['symbol']}** {names.get(e['symbol'], '')}: {describe(e)} · filed {e['filed']}"
             for e in ordered]
    return "\n".join(["**Filings worth knowing**", *fit(lines), f"<{site}/stocks/flows/filings>"])


def fit(lines: list[str], room: int = 1600) -> list[str]:
    """As many bullets as a Discord message holds with its heading and link,
    and a count of the rest. A busy night is cut at a bullet, not mid-word,
    and never loses the link."""
    kept, used = [], 0
    for line in lines:
        if used + len(line) + 1 > room:
            break
        kept.append(line)
        used += len(line) + 1
    left = len(lines) - len(kept)
    return kept + ([f"- and {left} more on the page"] if left else [])
