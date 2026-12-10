-- Which source gave each earnings date. See catalysts/finnhub.py.
--
-- Two sources now date a report, and they often disagree by a day. Without
-- knowing whose a row is, the calendar cannot prefer one, and the first night
-- with both showed most companies reporting on two consecutive days.
-- NULL is a row from before this column: Yahoo's.
ALTER TABLE earnings_dates ADD COLUMN source TEXT;
