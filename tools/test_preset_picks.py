"""The screener's picks kept night by night as runs (data/preset_picks.py)."""
import datetime as dt
import pathlib
import sqlite3
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from data import preset_picks  # noqa: E402

MIGRATION = pathlib.Path(__file__).resolve().parents[1] / "data" / "migrations" / "025_preset_picks.sql"
conn = sqlite3.connect(":memory:")
conn.executescript(MIGRATION.read_text())
D = dt.date


def runs(preset, symbol):
    return conn.execute("SELECT entered_on, entry_close, last_on, last_close FROM preset_picks"
                        " WHERE preset=? AND symbol=? ORDER BY entered_on", (preset, symbol)).fetchall()


assert preset_picks.record(conn, D(2026, 12, 14), {"gold": {"INTC": 20.0}, "fallen": {"INTC": 20.0}}) == \
    {"opened": 2, "extended": 0}
# The same night again changes nothing.
assert preset_picks.record(conn, D(2026, 12, 14), {"gold": {"INTC": 20.0}}) == {"opened": 0, "extended": 1}
# Across a weekend, the run goes on and the entry price stays.
preset_picks.record(conn, D(2026, 12, 18), {"gold": {"INTC": 22.0}})
preset_picks.record(conn, D(2026, 12, 21), {"gold": {"INTC": 25.0}})
assert runs("gold", "INTC") == [("2026-12-14", 20.0, "2026-12-21", 25.0)], runs("gold", "INTC")
assert preset_picks.current(conn, "gold", D(2026, 12, 21)) == {"INTC": ("2026-12-14", 20.0)}
# Out of the preset that night: not current.
assert preset_picks.current(conn, "fallen", D(2026, 12, 21)) == {}
# Gone for more than a week, then back: a new run at the new price.
preset_picks.record(conn, D(2027, 1, 5), {"gold": {"INTC": 30.0}})
assert [r[0] for r in runs("gold", "INTC")] == ["2026-12-14", "2027-01-05"], runs("gold", "INTC")
assert preset_picks.current(conn, "gold", D(2027, 1, 5)) == {"INTC": ("2027-01-05", 30.0)}
print("ok")
