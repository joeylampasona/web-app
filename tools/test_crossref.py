"""Late reports and deals by form, planned insider sales, lock-ups, index
changes, and the cross-reference that sets them beside each other.

Run with: python tools/test_crossref.py
"""
from __future__ import annotations

import datetime as dt
import os
import pathlib
import sqlite3
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.pop("ANTHROPIC_API_KEY", None)

from data import filings, indexes, planned  # noqa: E402
from publish import filings as page  # noqa: E402

FAILED = []
TODAY = dt.date(2026, 12, 9)


def check(name: str, got, want) -> None:
    if got != want:
        FAILED.append(name)
        print(f"FAIL {name}\n   got  {got!r}\n   want {want!r}")
    else:
        print(f"ok   {name}")


conn = sqlite3.connect(":memory:")
conn.row_factory = sqlite3.Row
for name in ("020_buybacks.sql", "021_filings.sql", "022_filing_alerts.sql"):
    conn.executescript((ROOT / "data" / "migrations" / name).read_text())
conn.execute("CREATE TABLE kv (key TEXT PRIMARY KEY, value TEXT)")


def log(accession, symbol, cik, form, primary="doc.htm", items="", filed="2026-12-08"):
    conn.execute("INSERT INTO filing_log(accession, symbol, cik, form, filed, accepted, items, primary_doc)"
                 " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                 (accession, symbol, cik, form, filed, f"{filed}T20:00:00.000Z", items, primary))


class Reply:
    def __init__(self, status, text=""):
        self.status_code, self.text = status, text


# ---------------------------------------------------------------- SEC's header
THIRD = """<SEC-HEADER>ACCESSION NUMBER: 0000000099-26-000010
CONFORMED SUBMISSION TYPE: SC TO-T
SUBJECT COMPANY:
 COMPANY DATA:
  COMPANY CONFORMED NAME: A CO
  CENTRAL INDEX KEY: 0000000011
FILED BY:
 COMPANY DATA:
  COMPANY CONFORMED NAME: BIG BUYER INC
  CENTRAL INDEX KEY: 0000000077
</SEC-HEADER>"""
OWN = """<SEC-HEADER>CONFORMED SUBMISSION TYPE: DEFC14A
FILER:
 COMPANY DATA:
  COMPANY CONFORMED NAME: C CO
  CENTRAL INDEX KEY: 0000000033
</SEC-HEADER>"""
parties = filings.header_parties(THIRD)
check("a filing one party makes about another names both",
      (parties["subject"], parties["filed_by"], parties["filer"]), (11, "BIG BUYER INC", None))
check("it is about its subject", filings.is_subject(parties, "CIK0000000011"), True)
check("and not about the one who filed it", filings.is_subject(parties, "CIK0000000077"), False)
check("a company's own filing is about itself",
      filings.is_subject(filings.header_parties(OWN), "CIK0000000033"), True)
check("a header that says nothing is about nobody", filings.is_subject(filings.header_parties(""), "CIK0000000011"), False)

# ------------------------------------------------------------- flags by form
HEADERS = {"0000000099-26-000010": THIRD, "0000000099-26-000011": THIRD, "0000000099-26-000012": OWN}


class Sec:
    def __init__(self):
        self.asked = []

    def get(self, url, headers=None, timeout=None):
        self.asked.append(url)
        name = url.rsplit("/", 1)[1]
        if name.endswith("-index-headers.html"):
            return Reply(200, HEADERS[name[:-len("-index-headers.html")]])
        if name == "primary_doc.xml":
            return Reply(200, NOTICES[url.rsplit("/", 2)[1]])
        return Reply(404)


log("0000000011-26-000020", "AAA", "CIK0000000011", "NT 10-K")
log("0000000099-26-000010", "AAA", "CIK0000000011", "SC TO-T")
# The same tender offer, as the buyer's own list carries it.
log("0000000099-26-000011", "BUY", "CIK0000000077", "SC TO-T")
log("0000000099-26-000012", "CCC", "CIK0000000033", "DEFC14A")
log("0000000022-26-000021", "BBB", "CIK0000000022", "DEFM14A")
log("0000000022-26-000022", "BBB", "CIK0000000022", "8-K", items="2.01,9.01")
sec = Sec()
formed = filings.flag_forms(conn, TODAY, session=sec, sleep=lambda s: None)
check("four kept, the buyer's copy dropped",
      (formed["events"], formed["elsewhere"], formed["status"]), (4, 1, "ok"))
check("only the forms another party can file cost a request", len(sec.asked), 3)
check("none read twice", filings.flag_forms(conn, TODAY, session=Sec(), sleep=lambda s: None)["events"], 0)
filings.flag_new(conn, TODAY)

# ---------------------------------------------------------- planned sales
N144 = """<edgarSubmission><formData><issuerInfo><issuerCik>0000000011</issuerCik>
<issuerName>A Co</issuerName>
<nameOfPersonForWhoseAccountTheSecuritiesAreToBeSold>Jane Doe</nameOfPersonForWhoseAccountTheSecuritiesAreToBeSold>
<relationshipsToIssuer><relationshipToIssuer>Officer</relationshipToIssuer>
<relationshipToIssuer>Director</relationshipToIssuer></relationshipsToIssuer></issuerInfo>
<securitiesInformation><securitiesClassTitle>Common</securitiesClassTitle>
<noOfUnitsSold>40000</noOfUnitsSold><aggregateMarketValue>4,800,000.00</aggregateMarketValue>
<approxSaleDate>12/09/2026</approxSaleDate></securitiesInformation>
<securitiesInformation><noOfUnitsSold>10000</noOfUnitsSold>
<aggregateMarketValue>1200000</aggregateMarketValue><approxSaleDate>12/10/2026</approxSaleDate>
</securitiesInformation><noticeSignature><planAdoptionDates><planAdoptionDate>08/15/2026</planAdoptionDate>
</planAdoptionDates></noticeSignature></formData></edgarSubmission>"""
found = planned.parse(N144)
check("a notice: who, in what office, how much and when, its lots summed",
      (found["person"], found["relationship"], found["shares"], found["value"], found["sale_date"],
       found["plan_date"]),
      ("Jane Doe", "Officer, Director", 50_000.0, 6_000_000.0, "2026-12-09", "2026-08-15"))
SMALL = N144.replace("4,800,000.00", "48000").replace("1200000", "12000")
NOTICES = {"000000008826000030": N144, "000000008826000031": SMALL, "000000008826000032": N144}
log("0000000088-26-000030", "AAA", "CIK0000000011", "144", "xsl144X01/primary_doc.xml")
log("0000000088-26-000031", "AAA", "CIK0000000011", "144", "xsl144X01/primary_doc.xml")
log("0000000088-26-000032", "BBB", "CIK0000000022", "144", "xsl144X01/primary_doc.xml")
notices = planned.read_new(conn, TODAY, session=Sec(), sleep=lambda s: None)
check("three opened: one kept, one too small, one about another company",
      (notices["opened"], notices["events"], notices["small"], notices["elsewhere"]), (3, 1, 1, 1))

# ----------------------------------------------------------- index changes
indexes._note_changes(conn, TODAY, ["NEW"], ["OLD"])
check("a change in the index is kept as an event each way",
      sorted((r["symbol"], r["kind"]) for r in conn.execute(
          "SELECT symbol, kind FROM filing_events WHERE kind LIKE 'index_%'")),
      [("NEW", "index_add"), ("OLD", "index_remove")])
indexes._note_changes(conn, TODAY, [f"S{i}" for i in range(20)], [])
check("twenty changes in a night is a broken file, not a rebalance",
      conn.execute("SELECT COUNT(*) FROM filing_events WHERE kind = 'index_add'").fetchone()[0], 1)

# -------------------------------------------------------------------- the page
NAMES = {"AAA": "A Co", "BBB": "B Co", "CCC": "C Co", "NEW": "New Co", "IPO": "Fresh Co", "OLD": "Old Co"}
UNIVERSE = set(NAMES)
events = filings.events(conn, UNIVERSE, TODAY)
whole, blocks = page.build(
    events, NAMES, UNIVERSE, TODAY, caps={},
    listed={"IPO": TODAY - dt.timedelta(days=170), "AAA": dt.date(2001, 1, 2),
            "BBB": TODAY - dt.timedelta(days=30)},
    insiders={"AAA": {"bought": 0, "sold": 9_000_000.0, "last_buy": None, "last_sell": "2026-12-01"},
              "CCC": {"bought": 250_000.0, "sold": 50_000.0, "last_buy": "2026-12-03", "last_sell": "2026-12-02"}},
    buybacks=[{"symbol": "AAA", "filed": "2026-12-07", "kind": "new"},
              {"symbol": "BBB", "filed": "2026-06-01", "kind": "new"}])
lists = whole["lists"]
by = {(r["symbol"], r["kind"]): r for key in lists for r in lists[key]["rows"]}
check("a late annual report is a red flag, in words",
      (by[("AAA", "late_filing")]["what"], "late_filing" in filings.URGENT),
      ("Told the SEC it cannot file its annual report on time", True))
check("a tender offer names the buyer", by[("AAA", "tender")]["what"],
      "BIG BUYER INC has made a tender offer for its shares")
check("deals in their list", sorted(r["kind"] for r in lists["deals"]["rows"]),
      ["acquisition", "merger_vote", "proxy_fight", "tender"])
check("a planned sale in words", by[("AAA", "planned_sale")]["what"],
      "Jane Doe (officer, director) gave notice of selling 50,000 shares, about $6.0M, under a plan set in advance")
check("an index change in words", (by[("NEW", "index_add")]["what"], by[("OLD", "index_remove")]["what"]),
      ("Added to the S&P 500", "Removed from the S&P 500"))

row = by[("IPO", "lockup")]
check("a lock-up ten days off, called standard and not the company's own",
      (row["days_left"], row["effective"], row["what"]),
      (10, "2026-12-19", "A standard lock-up would end about Dec 19, 180 days after it began trading"))
check("only listings near the end of one are listed", [r["symbol"] for r in lists["lockups"]["rows"]], ["IPO"])

lined = {r["symbol"]: r for r in lists["lined_up"]["rows"]}
check("the company buying while its insiders sell, with the red flag and the deal beside them",
      (lined["AAA"]["what"], sorted(s["family"] for s in lined["AAA"]["signals"])),
      ("The company is buying its stock while its insiders sell theirs",
       ["buyback", "deal", "flag", "insider_selling"]))
check("a notice of sale and a sale are one thing, not two",
      [s["family"] for s in lined["AAA"]["signals"]].count("insider_selling"), 1)
check("a pair with no sentence of its own is named by its parts",
      lined["CCC"]["what"] in ("Deal and insiders buying, within 30 days", "Insiders buying and deal, within 30 days"), True)
check("insiders on both sides of the market are not two things lining up",
      page.cross([], {}, TODAY, {"ZZZ": {"bought": 5e6, "sold": 5e6, "last_buy": "2026-12-01",
                                          "last_sell": "2026-12-02"}})[0], [])
check("small insider selling is not a signal",
      "insider_selling" in [s["family"] for s in lined["CCC"]["signals"]], False)
check("one thing alone is not lined up", "BBB" in lined or "IPO" in lined or "NEW" in lined, False)
check("a buyback from last summer is not this month's", "BBB" in lined, False)
check("the most things at once come first", lists["lined_up"]["rows"][0]["symbol"], "AAA")
check("each row says what else is going on at the company, not itself",
      sorted(by[("AAA", "late_filing")]["also"]), ["Buyback announced", "Deal", "Insiders selling"])
check("a stock's own block leads with what lines up",
      (blocks["AAA"][0]["group"], blocks["AAA"][0]["what"]),
      ("lined_up", "The company is buying its stock while its insiders sell theirs"))

# ------------------------------------------------ beside a setup on a screen
signals = page.signals_by_symbol(
    events, NAMES, UNIVERSE, TODAY,
    insiders={"CCC": {"bought": 250_000.0, "sold": 0, "last_buy": "2026-12-03", "last_sell": None},
              "BBB": {"bought": 0, "sold": 9e6, "last_buy": None, "last_sell": "2026-12-02"}},
    buybacks=[{"symbol": "NEW", "filed": "2026-12-07", "kind": "new"}])
check("a company with one signal has it, toned for somebody looking at a long setup",
      sorted((s["family"], s["tone"]) for s in signals["BBB"]),
      [("deal", "neutral"), ("insider_selling", "warning")])
check("a deal leans neither way", [s["tone"] for s in signals["CCC"] if s["family"] == "deal"], ["neutral"])
on = page.on_screens(
    {"NEW": [{"screen": "vcp", "name": "VCP", "stage": "forming"},
             {"screen": "flat_base", "name": "Flat base", "stage": "fresh_breakout"}],
     "BBB": [{"screen": "vcp", "name": "VCP", "stage": "forming"}],
     "AAA": [{"screen": "blue_sky", "name": "Blue sky", "stage": "forming"}],
     "OLD": [{"screen": "vcp", "name": "VCP", "stage": "forming"}],
     "ZZZ": [{"screen": "vcp", "name": "VCP", "stage": "forming"}]},
    dict(signals, AAA=[{"family": "buyback", "label": "Buyback announced", "date": "2026-12-07", "tone": "tailwind"},
                       {"family": "flag", "label": "Red flag", "date": "2026-12-08", "tone": "warning"}]),
    NAMES, TODAY)
check("tailwinds first, then mixed, then warnings; a stock with no signal is not listed",
      ([(r["symbol"], r["tone"]) for r in on[:2]], sorted((r["symbol"], r["tone"]) for r in on[2:])),
      ([("NEW", "tailwind"), ("AAA", "mixed")], [("BBB", "warning"), ("OLD", "warning")]))
check("where it is on a screen, in words", on[0]["what"], "Fresh breakout on VCP and Flat base")
whole_s, _ = page.build(events, NAMES, UNIVERSE, TODAY,
                        setups={"AAA": [{"screen": "vcp", "name": "VCP", "stage": "forming"}]},
                        insiders={"AAA": {"bought": 0, "sold": 9e6, "last_buy": None, "last_sell": "2026-12-01"}})
check("the page has the list", [r["symbol"] for r in whole_s["lists"]["setups"]["rows"]], ["AAA"])
from publish import gated as gatedmod  # noqa: E402
check("and the public file has its count and none of its names",
      (gatedmod.split_filings(whole_s)[0]["lists"]["setups"]["rows"],
       gatedmod.split_filings(whole_s)[0]["lists"]["setups"]["total"]), ([], 1))

# ------------------------------------------------- who is told, and how
waiting = [e for e in filings.unposted(conn, TODAY) if page.worth_posting(e)]
check("the room hears the late report, the deals and the index, not a $6M notice",
      sorted({e["kind"] for e in waiting}),
      ["index_add", "index_remove", "late_filing", "merger_vote", "proxy_fight", "tender"])
check("a very large notice of sale is worth a line",
      page.worth_posting({"kind": "planned_sale", "detail": {"value": 40_000_000}}), True)
alerting = [e for e in filings.unalerted(conn, TODAY) if page.worth_alerting(e)]
check("a watcher of the stock hears the notice of sale too",
      "planned_sale" in {e["kind"] for e in alerting}, True)
check("but not a completed acquisition or a passive stake",
      (page.worth_alerting({"kind": "acquisition", "detail": {}}),
       page.worth_alerting({"kind": "stake", "detail": {"form": "13G"}})), (False, False))
filings.mark_alerted(conn, [(e["accession"], e["key"]) for e in alerting])
check("told once", [e for e in filings.unalerted(conn, TODAY) if page.worth_alerting(e)], [])

# ------------------------------------------------------------- dividends
from data import dividends, ipos  # noqa: E402


def paid(ex, cash, declared, freq=4, kind="CD"):
    return {"ex_dividend_date": ex, "cash_amount": cash, "declaration_date": declared,
            "frequency": freq, "dividend_type": kind}


history = [paid("2026-12-15", 0.30, "2026-12-01"), paid("2026-09-15", 0.25, "2026-09-01"),
           paid("2026-06-15", 0.25, "2026-06-01")]
got = dividends.change(history, TODAY)
check("a raise, against the payment before it", (got["kind"], got["pct"], got["from"], got["to"]),
      ("dividend_raise", 20.0, 0.25, 0.30))
check("a cut", dividends.change([paid("2026-12-15", 0.10, "2026-12-01"), paid("2026-09-15", 0.25, "2026-09-01")],
                                TODAY)["kind"], "dividend_cut")
check("the same payment again is no change",
      dividends.change([paid("2026-12-15", 0.25, "2026-12-01"), paid("2026-09-15", 0.25, "2026-09-01")], TODAY), None)
check("one declared in the summer is history, not news",
      dividends.change([paid("2026-08-15", 0.30, "2026-08-01"), paid("2026-05-15", 0.25, "2026-05-01")], TODAY), None)
check("moving from quarterly to monthly is not a cut by two thirds",
      dividends.change([paid("2026-12-15", 0.10, "2026-12-01", 12), paid("2026-09-15", 0.30, "2026-09-01", 4)],
                       TODAY), None)
check("a special is not the regular dividend",
      dividends.change([paid("2026-12-15", 5.0, "2026-12-01", 0, "SC"), paid("2026-12-10", 0.25, "2026-12-01"),
                        paid("2026-09-10", 0.25, "2026-09-01")], TODAY), None)
check("the only regular payment in a whole history is a first one",
      dividends.change([paid("2026-12-15", 0.20, "2026-12-01")], TODAY)["kind"], "dividend_start")
check("and not when the history may have been cut off",
      dividends.change([paid("2026-12-15", 0.20, "2026-12-01")] + [paid("2020-01-01", 9, "2020-01-01", 0, "SC")] * 11,
                       TODAY), None)
dividends._note_change(conn, "BBB", got, TODAY)
div_events = [e for e in filings.events(conn, {"BBB"}, TODAY) if e["kind"] == "dividend_raise"]
check("kept beside the filings, in words",
      (div_events[0]["group"], page.describe(div_events[0])),
      ("dividends", "Raised its dividend 20%, to $0.30 a quarter from $0.25"))
check("a cut in words",
      page.describe({"kind": "dividend_cut", "detail": {"from": 0.5, "to": 0.25, "pct": -50.0, "frequency": 4}}),
      "Cut its dividend 50%, to $0.25 a quarter from $0.50")
check("the room hears a cut, not a raise",
      (page.worth_posting({"kind": "dividend_cut", "detail": {}}),
       page.worth_posting({"kind": "dividend_raise", "detail": {}})), (True, False))

# ---------------------------------------------------------- the IPO calendar
CALENDAR = {"data": {
    "priced": {"rows": [
        {"dealID": "1-1", "proposedTickerSymbol": "IPO", "companyName": "Fresh Co", "proposedExchange": "NYSE",
         "proposedSharePrice": "18.00", "sharesOffered": "10,000,000", "pricedDate": "6/22/2026",
         "dollarValueOfSharesOffered": "$180,000,000"},
        {"dealID": "1-2", "proposedTickerSymbol": "NEWB", "companyName": "Newborn Bio, Inc.",
         "proposedExchange": "NASDAQ Global", "proposedSharePrice": "16.00", "sharesOffered": "9,375,000",
         "pricedDate": "12/04/2026", "dollarValueOfSharesOffered": "$150,000,000"},
        {"dealID": "1-3", "proposedTickerSymbol": "SPCU", "companyName": "Big Acquisition Corp II",
         "proposedExchange": "NASDAQ Global", "proposedSharePrice": "10.00", "sharesOffered": "10,000,000",
         "pricedDate": "12/03/2026", "dollarValueOfSharesOffered": "$100,000,000"}]},
    "upcoming": {"upcomingTable": {"rows": [
        {"dealID": "1-4", "proposedTickerSymbol": "SOON", "companyName": "Soon Corp", "proposedExchange": "NYSE",
         "proposedSharePrice": "16.00-18.00", "sharesOffered": "12,000,000", "expectedPriceDate": "12/11/2026",
         "dollarValueOfSharesOffered": "$216,000,000"}]}},
    "filed": {"rows": [
        {"dealID": "1-2", "proposedTickerSymbol": "NEWB", "companyName": "Newborn Bio, Inc.", "filedDate": "11/10/2026",
         "dollarValueOfSharesOffered": "$150,000,000"},
        {"dealID": "1-5", "proposedTickerSymbol": None, "companyName": "Hopeful Ltd", "filedDate": "12/02/2026",
         "dollarValueOfSharesOffered": "$30,000,000.00"}]},
    "withdrawn": {"rows": []}}}
deals = ipos.parse(CALENDAR)
check("each deal with its stage, and the blank-check company marked",
      sorted((d["id"], d["status"], d["blank_check"]) for d in deals),
      [("1-1", "priced", False), ("1-2", "filed", False), ("1-2", "priced", False), ("1-3", "priced", True),
       ("1-4", "upcoming", False), ("1-5", "filed", False)])
check("an expected range has two ends",
      [(d["price_low"], d["price_high"]) for d in deals if d["id"] == "1-4"], [(16.0, 18.0)])
check("blank-check by name, by numbered shell, and by a ten-dollar unit",
      [ipos.blank_check(n, s, p) for n, s, p in (
          ("Churchill Capital Corp XIV", "CXIVU", None), ("Research Alliance Corp V", "RACV", 10.0),
          ("Football Manager SPAC Inc.", "FBLLU", 10.0), ("Narragansett Bancorp, Inc.", "NARA", 10.0),
          ("Aspen Neuroscience, Inc.", "ASPE", 15.0))],
      [True, True, True, False, False])


class Web:
    def __init__(self, status=200):
        self.asked, self.status = [], status

    def __call__(self, url, params=None, timeout=None, headers=None):
        self.asked.append(params["date"])
        web = self

        class R:
            status_code = web.status

            @staticmethod
            def json():
                return CALENDAR
        return R()


ipos.settings.get = lambda key, default=None: "polygon" if key == "data.provider" else default
web = Web()
got = ipos.refresh(conn, TODAY, sleep=lambda s: None, get=web)
check("the first night reads seven months back, this month and next",
      (got["status"], web.asked[0], web.asked[-1], len(web.asked)), ("refreshed", "2026-05", "2027-01", 9))
kept = {d["id"]: d["status"] for d in ipos.load(conn)}
check("a priced deal is not turned back into a filed one, and the blank-check is left out",
      kept, {"1-1": "priced", "1-2": "priced", "1-4": "upcoming", "1-5": "filed"})
check("not asked twice in a night", ipos.refresh(conn, TODAY, sleep=lambda s: None, get=Web())["asked"], 0)
later = Web()
ipos.refresh(conn, TODAY + dt.timedelta(days=1), sleep=lambda s: None, get=later)
check("after that, this month and next", later.asked, ["2026-12", "2027-01"])
down = ipos.refresh(conn, TODAY + dt.timedelta(days=2), sleep=lambda s: None, get=Web(503))
check("a night it cannot be read keeps what there is", (down["status"], len(ipos.load(conn))), ("kept", 4))

rows_i = page.ipo_rows(ipos.load(conn), {"IPO"}, TODAY)
check("what is coming first, then what priced this month, then what filed; June's is not news",
      [(r["symbol"], r["kind"]) for r in rows_i],
      [("SOON", "ipo_upcoming"), ("NEWB", "ipo_priced"), ("", "ipo_filed")])
check("an expected deal in words", rows_i[0]["what"],
      "Expected to price at $16.00 to $18.00, 12.0M shares, $216M, on NYSE")
check("a company the site does not follow yet says so", [r["followed"] for r in rows_i], [False, False, False])
started, from_ipo = page.lockup_dates({"AAA": dt.date(2026, 6, 20), "IPO": dt.date(2026, 6, 23)}, ipos.load(conn))
check("with the calendar on file the lock-up clock is the pricing date, for IPOs only",
      (from_ipo, sorted(started), started["IPO"]), (True, ["IPO", "NEWB"], dt.date(2026, 6, 22)))
check("and the row says it is an IPO",
      [r["what"] for r in page.lockups(started, NAMES, {"IPO"}, TODAY, priced=True)],
      ["A standard lock-up would end about Dec 19, 180 days after its IPO priced"])
check("without it, the first day of trading is all there is",
      page.lockup_dates({"AAA": dt.date(2026, 6, 20)}, [])[1], False)
whole_i, _ = page.build(events, NAMES, UNIVERSE, TODAY, ipos=ipos.load(conn),
                        listed={"AAA": dt.date(2026, 6, 20)})
check("the page has the IPO list, and its lock-ups are the calendar's",
      ([r["symbol"] for r in whole_i["lists"]["ipos"]["rows"]], [r["symbol"] for r in whole_i["lists"]["lockups"]["rows"]]),
      (["SOON", "NEWB", ""], ["IPO"]))

# ------------------------------------------------- government contracts
from data import contracts  # noqa: E402

check("a name with its suffixes and share class taken off",
      [contracts.normal(n) for n in ("Palantir Technologies Inc. Class A Common Stock", "THE BOEING COMPANY",
                                     "McKesson Corporation", "L3Harris Technologies, Inc.")],
      ["PALANTIR TECHNOLOGIES", "BOEING", "MCKESSON", "L3HARRIS TECHNOLOGIES"])
listed_names = {"PLTR": "Palantir Technologies Inc. Class A Common Stock", "GD": "General Dynamics Corporation",
                "GE": "GE Aerospace", "DUP1": "Twin Holdings Inc", "DUP2": "Twin Corp"}
by_name = contracts.index(listed_names)
check("a name two companies share places nothing", "TWIN" in by_name, False)
check("placed by its own name, by its parent's, or by a known alias; a stranger is left out",
      [contracts.place(r, p, by_name, set(listed_names)) for r, p in (
          ("PALANTIR TECHNOLOGIES INC.", []),
          ("NATIONAL STEEL AND SHIPBUILDING COMPANY", ["GENERAL DYNAMICS CORP", "NATIONAL STEEL AND SHIPBUILDING COMPANY"]),
          ("GENERAL ELECTRIC COMPANY", []), ("HENSEL PHELPS CONSTRUCTION CO", ["HENSEL PHELPS CONSTRUCTION CO"]),
          ("LOCKHEED MARTIN CORPORATION", []))],
      ["PLTR", "GD", "GE", None, None])
check("a description the source shouts, in sentence case",
      contracts.tidy("IGF::CL,CT::IGF PROCUREMENT OF T700-401D ENGINES"), "Procurement of t700-401d engines")
check("a contract in words",
      page.describe({"kind": "contract", "detail": {"amount": 1.609e9, "agency": "Department of Defense",
                                                    "what": "Multiyear tactical tomahawk production"}}),
      "Awarded a contract by Defense, $1.6B obligated: Multiyear tactical tomahawk production")
check("the room hears a large one only",
      (page.worth_posting({"kind": "contract", "detail": {"amount": 6e8}}),
       page.worth_posting({"kind": "contract", "detail": {"amount": 6e7}})), (True, False))

# ------------------------------------------- a stock's own calendar
from types import SimpleNamespace  # noqa: E402

from publish import history  # noqa: E402


def bar(day, close):
    return SimpleNamespace(date=dt.date.fromisoformat(day), close=close)


series = [bar("2026-08-31", 100.0), bar("2026-09-15", 104.0), bar("2026-09-30", 110.0),
          bar("2026-10-30", 99.0), bar("2026-12-01", 99.0), bar("2026-12-08", 101.0)]
check("each month against the last close of the month before; a gap is not a move; this month is partial",
      history.months(series, TODAY),
      [{"year": 2026, "month": 9, "pct": 10.0, "partial": False},
       {"year": 2026, "month": 10, "pct": -10.0, "partial": False}])
daily = [bar((dt.date(2026, 1, 1) + dt.timedelta(days=i)).isoformat(), 100.0 + i) for i in range(60)]
got = history.runs(daily, [dt.date(2026, 2, 10), "2026-02-20", dt.date(2026, 1, 5)])
check("the ten sessions before a report, ending the close before it; a report too early to measure is left out",
      ([r["date"] for r in got["rows"]], got["rows"][0]["pct"], got["up"], got["of"], got["median"]),
      (["2026-02-10", "2026-02-20"], round(100 * (139 / 129 - 1), 1), 2, 2, None))
check("under a year of bars is too little to show", history.block(daily, [], TODAY), None)

# -------------------------------------------------------- what happened next
from data import outcomes  # noqa: E402

closes = [(f"2026-11-{d:02d}", 100.0 + d) for d in range(2, 28)]         # 102 .. 127
check("from the close before the filing to the close five sessions on or after it",
      round(outcomes.move(closes, "2026-11-10", 5), 3), round(100 * (114 / 109 - 1), 3))
check("a filing on a day with no session starts at the next one",
      round(outcomes.move([("2026-11-06", 100.0), ("2026-11-09", 110.0)], "2026-11-07", 1), 6), 10.0)
check("not settled until the session has happened", outcomes.move(closes, "2026-11-25", 5), None)
check("no close before the filing, no move", outcomes.move(closes, "2026-11-01", 5), None)
check("which row an event is counted in",
      [outcomes.record_key(k, d) for k, d in (
          ("restatement", {}), ("departure", {"role": "CEO"}), ("departure", {"role": "COO"}),
          ("offering", {"how": "underwritten"}), ("offering", {"how": "atm"}), ("offering", {"how": "resale"}),
          ("stake", {"form": "13D"}), ("stake", {"form": "13G"}), ("planned_sale", {}), ("private_sale", {}))],
      ["flag", "exec_out", None, "offering", None, "resale", "activist", None, "insider_notice", None])
book = sqlite3.connect(":memory:")
book.row_factory = sqlite3.Row
for name in ("020_buybacks.sql", "021_filings.sql", "022_filing_alerts.sql"):
    book.executescript((ROOT / "data" / "migrations" / name).read_text())
book.execute("CREATE TABLE bars (symbol TEXT, date TEXT, close REAL)")
days = [(dt.date(2026, 10, 1) + dt.timedelta(days=i)).isoformat() for i in range(60)]
for i, day in enumerate(days):
    book.execute("INSERT INTO bars VALUES ('SPY', ?, ?)", (day, 100.0))
    for n in range(12):
        # Each stock gains 1% a session from its own filing day on.
        book.execute("INSERT INTO bars VALUES (?, ?, ?)", (f"T{n}", day, 100.0 * 1.01 ** max(0, i - 9)))
for n in range(12):
    book.execute("INSERT INTO buyback_events(accession, symbol, filed, kind) VALUES (?, ?, ?, 'new')",
                 (f"bb{n}", f"T{n}", days[10]))
for n in range(3):
    filings.note_event(book, f"x{n}", "restatement", f"T{n}", dt.date.fromisoformat(days[10]), {})
rec = outcomes.record(book, {f"T{n}" for n in range(12)}, dt.date.fromisoformat(days[-1]))
rows_by = {r["key"]: r for r in rec["rows"]}
check("twelve settled events give a median and a share that rose, against the market",
      (rows_by["buyback"]["n5"], rows_by["buyback"]["median5"], rows_by["buyback"]["up5"], rec["benchmark"]),
      (12, round(100 * (1.01 ** 5 - 1), 2), 100, "SPY"))
check("three events are counted and not averaged",
      (rows_by["flag"]["events"], rows_by["flag"]["n5"], "median5" in rows_by["flag"]), (3, 3, False))
check("a kind with nothing on file is still a row", rows_by["activist"]["events"], 0)
check("a database with no tables is an empty record, not an error",
      [r["events"] for r in outcomes.record(sqlite3.connect(":memory:"), {"A"}, TODAY)["rows"]],
      [0] * len(outcomes.KINDS))

# ---------------------------------------------------------- the alert email
from digest import filing_alerts  # noqa: E402

conn.execute("UPDATE filing_events SET emailed_at = NULL")
conn.execute("INSERT INTO buyback_events(accession, symbol, filed, accepted, kind, amount, url)"
             " VALUES ('b-1', 'AAA', '2026-12-08', '2026-12-08T21:00:00Z', 'new', 2000000000, 'https://sec/x')")
items = filing_alerts.gather(conn, UNIVERSE, NAMES, {"IPO": TODAY - dt.timedelta(days=175)}, TODAY)
lines = {(i["symbol"], i["line"]) for i in items}
check("gathered: the filing, the buyback and the lock-up five days off",
      {("AAA", "Told the SEC it cannot file its annual report on time"),
       ("AAA", "Announced a buyback: a new programme, $2.0B"),
       ("IPO", "A standard lock-up would end about Dec 14, 180 days after it began trading")} <= lines, True)
check("a completed acquisition is not gathered", any("Completed buying" in line for _, line in lines), False)
opening = [{"symbol": "CCC", "spent_ttm": 4.2e9, "window": {"state": "closed", "until": "2026-12-12"}},
           {"symbol": "BBB", "spent_ttm": 1e9, "window": {"state": "closed", "until": "2027-01-20"}},
           {"symbol": "NEW", "spent_ttm": 1e9, "window": {"state": "open", "until": "2027-02-01"}}]
windowed = filing_alerts.gather(conn, UNIVERSE, NAMES, {}, TODAY, windows=opening)
check("a buyback window three days off is gathered, called an estimate; one weeks off or open is not",
      [(i["symbol"], i["line"]) for i in windowed if "window" in i["line"]],
      [("CCC", "Its buyback window likely opens about Dec 12, an estimate from its reporting dates; "
               "it spent $4.2B on its own stock in the last four quarters filed")])
mine = [i for i in items if i["symbol"] == "AAA"]
check("one stock, several things", filing_alerts.subject(mine).startswith("AAA: "), True)
check("one thing is its own subject line",
      filing_alerts.subject([i for i in items if i["symbol"] == "IPO"]),
      "IPO: a standard lock-up would end about Dec 14, 180 days after it began trading")
check("several stocks are named", filing_alerts.subject(items).startswith("What changed on your watchlist: "), True)
html, text = filing_alerts.render(mine, "https://thetape.cc", "https://thetape.cc/unsubscribe?t=x")
check("the letter links the stock, the filing and the way out",
      ("https://thetape.cc/stocks/AAA#news" in text, "https://sec/x" in text,
       "Unsubscribe from all email: https://thetape.cc/unsubscribe?t=x" in text, "the filing</a>" in html),
      (True, True, True, True))
sent: list = []
filing_alerts.deliver = lambda key, sender, to, subj, html, text, unsub: sent.append((to, subj)) or "id"
filing_alerts.time.sleep = lambda s: None
os.environ["RESEND_API_KEY"] = "test"
watchers = {"u1": {"email": "one@example.com", "token": "t1", "symbols": {"AAA", "ZZZ"}},
            "u2": {"email": "two@example.com", "token": "t2", "symbols": {"QQQ"}}}
said: list[str] = []
filing_alerts.run(conn, items, send=False, notice=said.append, watchers=watchers)
check("a dry run sends nothing and marks nothing",
      (sent, len(filing_alerts.gather(conn, UNIVERSE, NAMES, {}, TODAY)) > 0), ([], True))
filing_alerts.run(conn, items, send=True, notice=said.append, watchers=watchers)
check("only the person who starred it is written to, once", [to for to, _ in sent], ["one@example.com"])
check("no address in the log", any("@" in line for line in said), False)
check("and nothing is gathered again",
      filing_alerts.gather(conn, UNIVERSE, NAMES, {"IPO": TODAY - dt.timedelta(days=175)}, TODAY), [])
filing_alerts.run(conn, windowed, send=True, notice=said.append, watchers=watchers)
check("a window is mentioned once too",
      [i for i in filing_alerts.gather(conn, UNIVERSE, NAMES, {}, TODAY, windows=opening) if "window" in i["line"]], [])

print()
if FAILED:
    print(f"{len(FAILED)} failed: {', '.join(FAILED)}")
    sys.exit(1)
print("all passed")
