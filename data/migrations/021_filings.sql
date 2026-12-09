-- What companies filed in the last few days. See data/filings.py.
--
-- filings_checked is when each company's list of recent filings was last
-- asked for: once a day at most, the longest-unasked first.
CREATE TABLE IF NOT EXISTS filings_checked (
    symbol      TEXT PRIMARY KEY,
    checked_at  TEXT NOT NULL
);

-- Every recent filing a reader could want, as listed. Nothing is opened to
-- write a row here.
CREATE TABLE IF NOT EXISTS filing_log (
    accession    TEXT PRIMARY KEY,
    symbol       TEXT NOT NULL,
    cik          TEXT NOT NULL,
    form         TEXT NOT NULL,
    filed        TEXT NOT NULL,
    accepted     TEXT,
    items        TEXT,
    primary_doc  TEXT
);
CREATE INDEX IF NOT EXISTS filing_log_filed ON filing_log (filed, form);

-- Which reader has dealt with which filing, so none is opened twice. A
-- filing SEC did not hand over is not recorded and is asked for again.
CREATE TABLE IF NOT EXISTS filing_reads (
    accession  TEXT NOT NULL,
    reader     TEXT NOT NULL,
    read_at    TEXT NOT NULL,
    PRIMARY KEY (accession, reader)
);

-- What was found. kind is the event ("restatement", "auditor", ...), or for
-- a senior change the event and the office ("departure:CEO"): one filing can
-- carry several. detail is a small JSON object. posted_at is when the room
-- was told.
CREATE TABLE IF NOT EXISTS filing_events (
    accession  TEXT NOT NULL,
    kind       TEXT NOT NULL,
    symbol     TEXT NOT NULL,
    filed      TEXT NOT NULL,
    accepted   TEXT,
    detail     TEXT NOT NULL DEFAULT '{}',
    quote      TEXT,
    url        TEXT,
    read_by    TEXT,
    posted_at  TEXT,
    PRIMARY KEY (accession, kind)
);
CREATE INDEX IF NOT EXISTS filing_events_symbol ON filing_events (symbol, filed);
