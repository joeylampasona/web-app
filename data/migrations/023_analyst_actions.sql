-- Analyst rating changes: an upgrade, a downgrade, new coverage, a price
-- target moved. See catalysts/analysts.py.
--
-- One row for one firm's action on one company on one day. Yahoo sends each
-- company's whole history every time it is asked, so the key is what makes a
-- second asking a no-op. seen_at is when this site first read the action,
-- which can be days after `day`: most companies are asked about weekly.
CREATE TABLE IF NOT EXISTS analyst_actions (
    symbol        TEXT NOT NULL,
    day           TEXT NOT NULL,
    firm          TEXT NOT NULL,
    action        TEXT NOT NULL,     -- up | down | init | main | reit
    from_grade    TEXT,
    to_grade      TEXT,
    target        REAL,
    prior_target  REAL,
    seen_at       TEXT NOT NULL,
    PRIMARY KEY (symbol, day, firm)
);
CREATE INDEX IF NOT EXISTS analyst_actions_day ON analyst_actions(day);

-- When each company was last asked for its rating changes, apart from the
-- weekly forecast refresh: the largest are asked nightly.
CREATE TABLE IF NOT EXISTS analyst_asked (
    symbol    TEXT PRIMARY KEY,
    asked_at  TEXT NOT NULL
);
