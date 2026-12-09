-- Share buybacks. See data/buybacks.py.
--
-- buyback_facts is what each company's own filings say it spent buying its
-- stock back and the programme it has stated, read in the same request as its
-- fundamentals. 'null' for a company with neither.
CREATE TABLE IF NOT EXISTS buyback_facts (
    symbol      TEXT PRIMARY KEY,
    fetched_at  TEXT NOT NULL,
    payload     TEXT NOT NULL DEFAULT 'null'
);

-- buyback_checked is when each company's list of recent filings was last
-- asked for: once a day at most, the longest-unasked first.
CREATE TABLE IF NOT EXISTS buyback_checked (
    symbol      TEXT PRIMARY KEY,
    checked_at  TEXT NOT NULL
);

-- Every 8-K opened, whatever it said, so none is opened twice. A filing SEC
-- did not hand over is not recorded and is asked for again.
CREATE TABLE IF NOT EXISTS buyback_filings (
    accession  TEXT PRIMARY KEY,
    symbol     TEXT NOT NULL,
    filed      TEXT NOT NULL,
    accepted   TEXT,
    items      TEXT,
    mention    INTEGER NOT NULL DEFAULT 0,
    read_at    TEXT NOT NULL
);

-- The ones that announced a programme: new, enlarged, accelerated or a tender.
-- amount is what this announcement added, in dollars; total is the programme
-- after it, where the filing says. posted_at is when the room was told.
CREATE TABLE IF NOT EXISTS buyback_events (
    accession  TEXT PRIMARY KEY,
    symbol     TEXT NOT NULL,
    filed      TEXT NOT NULL,
    accepted   TEXT,
    kind       TEXT NOT NULL,
    amount     REAL,
    total      REAL,
    shares     REAL,
    expires    TEXT,
    quote      TEXT,
    url        TEXT,
    read_by    TEXT,
    posted_at  TEXT
);
CREATE INDEX IF NOT EXISTS buyback_events_symbol ON buyback_events (symbol, filed);
