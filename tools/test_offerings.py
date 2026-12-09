"""Offerings and large stakes: the two readers of the filing log that open
prospectus covers and Schedules 13D/13G.

Run with: python tools/test_offerings.py
"""
from __future__ import annotations

import datetime as dt
import os
import pathlib
import sqlite3
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.pop("ANTHROPIC_API_KEY", None)          # the rule, not the model

from data import filings, offerings, stakes  # noqa: E402
from publish import filings as page  # noqa: E402

FAILED = []
TODAY = dt.date(2026, 12, 9)


def check(name: str, got, want) -> None:
    if got != want:
        FAILED.append(name)
        print(f"FAIL {name}\n   got  {got!r}\n   want {want!r}")
    else:
        print(f"ok   {name}")


# ------------------------------------------------------------ covers, by rule
PRICED = ("Filed Pursuant to Rule 424(b)(5) Registration No. 333-270000\n"
          "PROSPECTUS SUPPLEMENT (To Prospectus dated March 1, 2026)\n"
          "10,000,000 Shares\nCommon Stock\n"
          "We are offering 10,000,000 shares of our common stock. Our common stock is listed on "
          "Nasdaq under the symbol AAA. The public offering price is $12.00 per share.\n"
          "Per Share Total Public offering price $12.00 $120,000,000 Underwriting discounts "
          "$0.72 $7,200,000\nWe have granted the underwriters an option to purchase up to "
          "1,500,000 additional shares.")
LAUNCH = ("SUBJECT TO COMPLETION, DATED DECEMBER 8, 2026\nPRELIMINARY PROSPECTUS SUPPLEMENT\n"
          "$150,000,000\nCommon Stock\nWe are offering $150,000,000 of shares of our common stock. "
          "The public offering price will be determined at pricing.")
ATM = ("PROSPECTUS SUPPLEMENT\nUp to $500,000,000\nCommon Stock\n"
       "We have entered into an At Market Issuance Sales Agreement with the agents relating to "
       "shares of our common stock offered by this prospectus supplement. In accordance with the "
       "terms of the sales agreement, we may offer and sell shares of our common stock having an "
       "aggregate offering price of up to $500,000,000 from time to time through the agents.")
NOTES = ("PROSPECTUS SUPPLEMENT\n$1,750,000,000\n5.800% Senior Notes due 2035\n"
         "We are offering $1,750,000,000 aggregate principal amount of 5.800% Senior Notes due 2035. "
         "The notes will not be convertible into shares of our common stock.")
RESALE = ("PROSPECTUS SUPPLEMENT\n3,250,000 Shares\nCommon Stock\n"
          "This prospectus supplement relates to the resale by the selling stockholders named "
          "herein of up to 3,250,000 shares of our common stock. We will not receive any proceeds "
          "from the sale of shares by the selling stockholders.")

got = offerings.checked(offerings.read_by_pattern(PRICED, "424B5"), PRICED, "424B5")
check("a priced sale: shares, price and the total they make",
      (got["security"], got["seller"], got["shares"], got["price"], got["amount"], got["preliminary"]),
      ("common_equity", "company", 10_000_000.0, 12.0, 120_000_000.0, False))
check("and the sentence that says so", got["quote"].startswith("We are offering 10,000,000 shares"), True)

got = offerings.checked(offerings.read_by_pattern(LAUNCH, "424B5"), LAUNCH, "424B5")
check("a launch has no price", (got["preliminary"], got["price"], got["shares"]), (True, None, None))

got = offerings.checked(offerings.read_by_pattern(ATM, "424B5"), ATM, "424B5")
check("an at-the-market programme and its ceiling", (got["how"], got["amount"]), ("atm", 500_000_000.0))

check("bonds are not an offering of stock",
      offerings.checked(offerings.read_by_pattern(NOTES, "424B5"), NOTES, "424B5"), None)
CONVERT = ("PROSPECTUS SUPPLEMENT\n$400,000,000\n2.50% Convertible Senior Notes due 2031\n"
           "We are offering $400,000,000 aggregate principal amount of our 2.50% Convertible Senior "
           "Notes due 2031. The notes will be convertible into cash, shares of our common stock or both.")
got = offerings.checked(offerings.read_by_pattern(CONVERT, "424B5"), CONVERT, "424B5")
check("notes called convertible in their title are kept, unsized by the rule",
      (got["security"], got["amount"]), ("convertible", None))
check("nor is a cover that names no security the rule knows",
      offerings.checked(offerings.read_by_pattern("PROSPECTUS SUPPLEMENT\nWarrants", "424B5"), "x", "424B5"), None)

got = offerings.checked(offerings.read_by_pattern(RESALE, "424B7"), RESALE, "424B7")
check("holders reselling", (got["how"], got["seller"], got["shares"], got["amount"]),
      ("resale", "holders", 3_250_000.0, None))

# -------------------------------------------------- the model's reading, checked
says = {"security": "common_equity", "how": "underwritten", "seller": "company", "preliminary": False,
        "amount_usd": 120_000_000, "shares": 10_000_000, "price": 12.0, "read_by": "model",
        "quote": "We are offering 10,000,000 shares of our common stock."}
kept = offerings.checked(says, PRICED, "424B5")
check("a reading the cover supports is kept whole",
      (kept["how"], kept["amount"], kept["shares"], kept["price"]),
      ("underwritten", 120_000_000.0, 10_000_000.0, 12.0))
check("a total the cover does not state is dropped, the offering kept",
      offerings.checked(dict(says, amount_usd=250_000_000), PRICED, "424B5")["amount"], None)
check("a share count the cover does not state is dropped",
      offerings.checked(dict(says, shares=12_345_678), PRICED, "424B5")["shares"], None)
check("a quote that is not on the cover is no reading",
      offerings.checked(dict(says, quote="We are offering a great many shares."), PRICED, "424B5"), None)
check("the model calling it debt ends it", offerings.checked(dict(says, security="debt"), PRICED, "424B5"), None)

# ----------------------------------------------------------- the reader, whole
conn = sqlite3.connect(":memory:")
conn.row_factory = sqlite3.Row
conn.executescript((ROOT / "data" / "migrations" / "021_filings.sql").read_text())


def log(accession, symbol, cik, form, primary, items=""):
    conn.execute("INSERT INTO filing_log(accession, symbol, cik, form, filed, accepted, items, primary_doc)"
                 " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                 (accession, symbol, cik, form, "2026-12-08", f"2026-12-08T20:00:0{len(accession) % 9}.000Z",
                  items, primary))


class Reply:
    def __init__(self, status, body):
        self.status_code, self._body = status, body
        self.text = body if isinstance(body, str) else ""

    def json(self):
        return self._body


PAGES = {"priced.htm": PRICED, "notes.htm": NOTES, "resale.htm": RESALE}


class Sec:
    def __init__(self):
        self.asked = []

    def get(self, url, headers=None, timeout=None):
        self.asked.append(url)
        name = url.rsplit("/", 1)[1]
        if name == "index.json":
            folder = url.rsplit("/", 2)[1]
            doc = {"0001": "priced.htm", "0002": "notes.htm", "0003": "resale.htm"}[folder[-4:]]
            return Reply(200, {"directory": {"item": [{"name": doc, "size": "9000"}]}})
        if name in PAGES:
            return Reply(200, "<html><body><p>" + PAGES[name].replace("\n", "</p><p>") + "</p></body></html>")
        if name == "primary_doc.xml":
            return Reply(200, XML[url.rsplit("/", 2)[1]])
        return Reply(404, "")


log("0000000011-26-000001", "AAA", "CIK0000000011", "424B5", "priced.htm")
log("0000000022-26-000002", "BBB", "CIK0000000022", "424B5", "notes.htm")
log("0000000033-26-000003", "CCC", "CIK0000000033", "424B7", "resale.htm")
log("0000000011-26-000009", "AAA", "CIK0000000011", "8-K", "k.htm", "3.02,9.01")
sec = Sec()
read = offerings.read_new(conn, {"AAA": "A Co"}, TODAY, session=sec, sleep=lambda s: None)
check("three supplements opened, two sell stock",
      (read["filings"], read["opened"], read["events"], read["status"]), (3, 3, 2, "ok"))
check("none opened twice", offerings.read_new(conn, {}, TODAY, session=Sec(), sleep=lambda s: None)["filings"], 0)
check("a private sale is taken from the 8-K's item, unopened", filings.flag_new(conn, TODAY)["events"], 1)

# ------------------------------------------------------------------ large stakes
D13 = """<?xml version="1.0"?><edgarSubmission xmlns="http://www.sec.gov/edgar/schedule13D">
<formData><coverPageHeader><securitiesClassTitle>Common Stock</securitiesClassTitle>
<dateOfEvent>12/04/2026</dateOfEvent>
<issuerInfo><issuerCIK>0000000011</issuerCIK><issuerCUSIP>000000101</issuerCUSIP><issuerName>A Co</issuerName></issuerInfo>
</coverPageHeader><reportingPersons>
<reportingPersonInfo><reportingPersonName>Sharp Elbow Capital LP</reportingPersonName>
<aggregateAmountOwned>8,100,000</aggregateAmountOwned><percentOfClass>8.1</percentOfClass></reportingPersonInfo>
<reportingPersonInfo><reportingPersonName>Jane Q. Activist</reportingPersonName>
<aggregateAmountOwned>8100000</aggregateAmountOwned><percentOfClass>8.1</percentOfClass></reportingPersonInfo>
</reportingPersons></formData></edgarSubmission>"""
G13 = """<edgarSubmission><formData><coverPageHeader>
<eventDateRequiresFilingThisStatement>11/30/2026</eventDateRequiresFilingThisStatement>
<issuerInformation><issuerCik>0000000022</issuerCik><issuerName>B &amp; Co</issuerName></issuerInformation>
</coverPageHeader><coverPageHeaderReportingPersonDetails>
<reportingPersonName>Index Giant Inc.</reportingPersonName>
<reportingPersonBeneficiallyOwnedAggregateNumberOfShares>5200000</reportingPersonBeneficiallyOwnedAggregateNumberOfShares>
<classPercent>5.2</classPercent></coverPageHeaderReportingPersonDetails></formData></edgarSubmission>"""

found = stakes.parse(D13)
check("a 13D's holders, stake and event date",
      (found["holders"], found["percent"], found["shares"], found["event_date"], found["issuer_cik"]),
      (["Sharp Elbow Capital LP", "Jane Q. Activist"], 8.1, 8_100_000.0, "2026-12-04", "0000000011"))
found = stakes.parse(G13)
check("a 13G, under its own field names",
      (found["holders"], found["percent"], found["shares"], found["event_date"], found["issuer_name"]),
      (["Index Giant Inc."], 5.2, 5_200_000.0, "2026-11-30", "B & Co"))
check("about the company it was logged under", stakes.about(stakes.parse(D13), "CIK0000000011"), True)
check("not about another", stakes.about(stakes.parse(D13), "CIK0000000022"), False)
check("and unknown is not kept", stakes.about(stakes.parse("<x/>"), "CIK0000000011"), False)
check("the data file, not its styled view",
      stakes.xml_address({"cik": "CIK0000000011", "accession": "0000000099-26-000004",
                          "primary_doc": "xslSCHEDULE_13D_X01/primary_doc.xml"}),
      "https://www.sec.gov/Archives/edgar/data/11/000000009926000004/primary_doc.xml")
check("a filing made as a plain document has none",
      stakes.xml_address({"cik": "CIK0000000011", "accession": "a", "primary_doc": "sc13d.htm"}), None)

XML = {"000000009926000004": D13, "000000009926000005": G13, "000000009926000006": D13}
log("0000000099-26-000004", "AAA", "CIK0000000011", "SCHEDULE 13D", "xslSCHEDULE_13D_X01/primary_doc.xml")
log("0000000099-26-000005", "BBB", "CIK0000000022", "SCHEDULE 13G", "xslSCHEDULE_13G_X02/primary_doc.xml")
# The same 13D as the holder's own list carries it: logged under a followed
# company that filed it, not the one it is about.
log("0000000099-26-000006", "HLD", "CIK0000000077", "SCHEDULE 13D", "xslSCHEDULE_13D_X01/primary_doc.xml")
log("0000000099-26-000007", "CCC", "CIK0000000033", "SC 13D", "old13d.htm")
sec = Sec()
held = stakes.read_new(conn, TODAY, session=sec, sleep=lambda s: None)
check("three opened, two kept, one was about somebody else",
      (held["filings"], held["opened"], held["events"], held["elsewhere"], held["status"]), (3, 3, 2, 1, "ok"))
check("the activist forms are read first", sec.asked[0].rsplit("/", 2)[1] in ("000000009926000004", "000000009926000006"), True)
check("none opened twice", stakes.read_new(conn, TODAY, session=Sec(), sleep=lambda s: None)["filings"], 0)

# -------------------------------------------------------------------- the page
events = filings.events(conn, ["AAA", "BBB", "CCC", "HLD"], TODAY)
check("each kind in its list", sorted({(e["kind"], e["group"]) for e in events}),
      [("offering", "offerings"), ("private_sale", "offerings"), ("stake", "stakes")])
whole, blocks = page.build(events, {"AAA": "A Co", "BBB": "B & Co", "CCC": "C Co"},
                           {"AAA", "BBB", "CCC", "HLD"}, TODAY, caps={"AAA": 2_400_000_000.0})
check("counted by list", (whole["counts"]["offerings"], whole["counts"]["stakes"]), (3, 2))
by = {(r["symbol"], r["kind"]): r for key in ("offerings", "stakes") for r in whole["lists"][key]["rows"]}
check("a priced sale in words, with its size against the company",
      (by[("AAA", "offering")]["what"], by[("AAA", "offering")]["pct_cap"]),
      ("Selling 10.0M shares at $12.00, $120M", 5.0))
check("holders reselling in words", by[("CCC", "offering")]["what"],
      "Holders are selling 3.2M shares; the company gets none of the money")
check("a 13D in words", by[("AAA", "stake")]["what"],
      "Sharp Elbow Capital LP and others reported 8.1% and may seek to influence the company")
check("a 13G in words, with the day the stake is as of",
      (by[("BBB", "stake")]["what"], by[("BBB", "stake")]["effective"]),
      ("Index Giant Inc. reported a passive stake of 5.2%", "2026-11-30"))
check("an at-the-market programme in words",
      page.describe({"kind": "offering", "detail": {"how": "atm", "amount": 5e8, "security": "common_equity"}}),
      "Can sell up to $500M of stock into the market over time")
check("a launch in words",
      page.describe({"kind": "offering", "detail": {"preliminary": True, "amount": 1.5e8, "security": "common_equity"}}),
      "Launching a sale of stock, about $150M; not yet priced")
check("an amended 13D in words",
      page.describe({"kind": "stake", "detail": {"form": "13D/A", "holders": ["Sharp Elbow Capital LP"], "percent": 9.9}}),
      "Sharp Elbow Capital LP updated their stake: 9.9%")
check("a stake with no name read still says what was filed",
      page.describe({"kind": "stake", "detail": {"form": "13D", "holders": [], "percent": None}}),
      "A holder reported more than 5% and may seek to influence the company")

waiting = [e for e in filings.unposted(conn, TODAY) if page.worth_posting(e)]
check("the room hears the company selling and the activist, not the resale, the private sale or the index fund",
      sorted((e["symbol"], e["kind"]) for e in waiting), [("AAA", "offering"), ("AAA", "stake")])

print()
if FAILED:
    print(f"{len(FAILED)} failed: {', '.join(FAILED)}")
    sys.exit(1)
print("all passed")
