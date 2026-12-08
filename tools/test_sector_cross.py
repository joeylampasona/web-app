"""Offline: a sector-map name crossing its 50-day is found and posted short.

    python tools/test_sector_cross.py
"""
from __future__ import annotations

import json
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from publish import sector_cross   # noqa: E402

FAILED: list[str] = []


def check(label, got, want):
    ok = got == want
    print(f"  {'ok ' if ok else 'FAIL'} {label:<52} {got!r}" + ("" if ok else f"   want {want!r}"))
    if not ok:
        FAILED.append(label)


with tempfile.TemporaryDirectory() as tmp:
    root = pathlib.Path(tmp)
    (root / "stocks").mkdir()
    sec = root / "sectors"
    sec.mkdir()
    (sec / "index.json").write_text(json.dumps([{"slug": "demo", "title": "Demo"}]))
    (sec / "demo.json").write_text(json.dumps({"slug": "demo", "title": "Demo", "layers": [
        {"name": "Layer A", "solid": [{"symbol": "UPP"}, {"symbol": "FLAT"}], "speculative": [{"symbol": "DWN"}, {"symbol": "Platforms"}]}]}))
    base = [100.0] * 60
    series = {"UPP": base[:-1] + [110.0], "DWN": base[:-1] + [90.0], "FLAT": base[:-1] + [100.0]}
    for sym, closes in series.items():
        bars = [[f"d{i}", c, c, c, c, 1] for i, c in enumerate(closes)]
        (root / "stocks" / f"{sym}.json").write_text(json.dumps({"bars_format": ["time", "open", "high", "low", "close", "volume"], "bars": bars}))
    found = sector_cross.crosses(root, sec)
    check("crossed up", [r["symbol"] for r in found["up"]], ["UPP"])
    check("crossed down", [r["symbol"] for r in found["down"]], ["DWN"])
    check("placeholders skipped", found["tracked"], 3)
    text = sector_cross.message(found, "2026-12-08", "https://thetape.cc")
    check("names the series and layer", "· Demo · Layer A" in text, True)
    check("no buy/sell wording", any(w in text.lower() for w in ("buy", "sell")), False)
    big = {"up": [{"symbol": f"S{i}", "change": 1.0, "series": "A long series name here", "layer": "A long layer name too"} for i in range(40)],
           "down": [{"symbol": f"D{i}", "change": -1.0, "series": "A long series name here", "layer": "A long layer name too"} for i in range(40)], "tracked": 80}
    msg = sector_cross.message(big, "2026-12-08", "https://thetape.cc")
    check("fits one Discord message", len(msg) <= 1900, True)
    check("footer survives trimming", msg.endswith("Not financial advice."), True)
    check("quiet night posts nothing", sector_cross.message({"up": [], "down": [], "tracked": 3}, "x", "y"), None)
sys.exit(1 if FAILED else 0)
