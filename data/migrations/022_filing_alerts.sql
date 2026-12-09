-- Watchlist alerts for filings. See digest/filing_alerts.py.
--
-- posted_at records that the room was told. emailed_at records that the
-- people who starred the stock were: a separate mark, because the two are
-- decided separately (a watcher hears about more than the room does) and
-- sent by separate steps, either of which can fail on a night the other
-- does not.
ALTER TABLE filing_events ADD COLUMN emailed_at TEXT;
ALTER TABLE buyback_events ADD COLUMN emailed_at TEXT;
