"""The research series' companies join the nightly universe under the
screens' price, size and trading floors, are rated and given pages, and are
kept off the screens.

Run with: python tools/test_series_universe.py
Needs the offline fixture's database (python -m cli all with the synthetic
provider); skipped when there is none.
"""
from __future__ import annotations

import json
import pathlib
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from data import market as market_mod, settings, store, universe  # noqa: E402
from patterns import scan  # noqa: E402

FAILED = []


def check(name: str, got, want) -> None:
    if got != want:
        FAILED.append(name)
        print(f"FAIL {name}\n   got  {got!r}\n   want {want!r}")
    else:
        print(f"ok   {name}")


# ---------------------------------------------------------- reading the series
folder = pathlib.Path(tempfile.mkdtemp())
(folder / "index.json").write_text("[]")
(folder / "nuclear.json").write_text(json.dumps({"layers": [
    {"solid": [{"symbol": "CCJ"}], "speculative": [{"symbol": "DNN"}, {"symbol": "Fusion"}]},
    {"solid": [{"symbol": "BRK.B"}], "speculative": []}]}))
(folder / "broken.json").write_text("{not json")
check("every ticker the series name, and no placeholder or broken file",
      universe.series_symbols(folder), {"CCJ", "DNN", "BRK.B"})
check("the site's own series are found", len(universe.series_symbols()) > 500, True)

# ---------------------------------------------------------- the build
source = settings.db_path()
if not source.exists():
    print("\nskipped the build checks: no fixture database (run python -m cli all on the synthetic provider)")
else:
    db = pathlib.Path(tempfile.mkdtemp()) / "market.db"
    shutil.copy(source, db)
    conn = store.connect(db)
    as_of = store.last_session(conn)
    closes = {r["symbol"]: r["close"] for r in conn.execute(
        "SELECT symbol, close FROM bars WHERE date = ?", (as_of.isoformat(),))}
    before = set(store.universe_symbols(conn))
    cheap = sorted(s for s, c in closes.items() if 1.0 < c < 4.5 and s not in before)
    if not cheap:
        print("\nskipped: the fixture has no stock between $1 and $4.50 outside the universe")
    else:
        pick = cheap[0]
        kept_series = universe.series_symbols
        universe.series_symbols = lambda directory=None: {pick}
        try:
            universe.build(conn)
        finally:
            universe.series_symbols = kept_series
        after = set(store.universe_symbols(conn))
        check("a cheap series name is let in", pick in after, True)
        check("and nothing else changes", after - before, {pick})
        check("it is remembered as in only for its series",
              json.loads(store.get_kv(conn, universe.SERIES_ONLY_KEY, "[]")), [pick])
        loaded = market_mod.load(conn)
        check("the market knows it", pick in loaded.series_only, True)

        from rankings import rs                          # noqa: PLC0415
        # A detector that would take every name, so only the skip can keep one off.
        kept_detectors = dict(scan.DETECTORS)
        seen = []
        try:
            for key in list(scan.DETECTORS)[:1]:
                def every(series, params, _seen=seen):
                    _seen.append(series)
                    return None
                scan.DETECTORS[key] = every
            scan.run(loaded, rs.Bundle(loaded), screens=list(scan.DETECTORS)[:1])
        finally:
            scan.DETECTORS.clear()
            scan.DETECTORS.update(kept_detectors)
        check("the screens are not shown it, and are shown the rest",
              (len(seen), len(loaded.universe) - 1), (len(loaded.universe) - 1, len(loaded.universe) - 1))
        universe.build(conn)                              # put the fixture's universe back
        check("and building again without it leaves it out", pick in set(store.universe_symbols(conn)), False)

print()
if FAILED:
    print(f"{len(FAILED)} failed: {', '.join(FAILED)}")
    sys.exit(1)
print("all passed")
