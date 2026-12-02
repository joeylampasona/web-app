-- The reported EPS and the estimate beside each past report date.
--
-- The nightly already asks Yahoo for every company's earnings table to keep
-- its dates, and the table carries the figure and the estimate for each
-- quarter reported. They were dropped at the door. Kept, they give each
-- company its record against the estimate, the line Market Desk added to its
-- pick cards on 2026-11-29, at no extra request.
ALTER TABLE earnings_dates ADD COLUMN eps REAL;
ALTER TABLE earnings_dates ADD COLUMN estimate REAL;
