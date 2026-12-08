-- Each company's latest regular cash dividend, for a yield that moves with
-- the price. One row per symbol; a row with no cash records that the company
-- was asked and pays none, so it is not asked again until the row ages out.
CREATE TABLE IF NOT EXISTS dividends (
    symbol     TEXT PRIMARY KEY,
    cash       REAL,
    frequency  INTEGER,
    ex_date    TEXT,
    pay_date   TEXT,
    fetched_at TEXT NOT NULL
);

-- Symbols whose listing date has been asked for, so a name Polygon has no
-- date for is not asked every night.
CREATE TABLE IF NOT EXISTS list_date_checked (
    symbol     TEXT PRIMARY KEY,
    checked_at TEXT NOT NULL
);
