-- Which stocks each screener preset found, night by night, kept as runs: a
-- stock that stays in a preset extends its run (last_on, last_close); one
-- that leaves for more than a week and comes back starts a new run. The
-- entry price is the close on the first night, so what a pick did after the
-- screener flagged it can be measured later. See data/preset_picks.py.
CREATE TABLE IF NOT EXISTS preset_picks (
    preset      TEXT NOT NULL,
    symbol      TEXT NOT NULL,
    entered_on  TEXT NOT NULL,
    entry_close REAL,
    last_on     TEXT NOT NULL,
    last_close  REAL,
    PRIMARY KEY (preset, symbol, entered_on)
);
CREATE INDEX IF NOT EXISTS preset_picks_open ON preset_picks(preset, symbol, last_on);
