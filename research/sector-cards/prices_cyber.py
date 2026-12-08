# Cyber prices live in cyber_cards.py (Mon Dec 7 close); shared here for the series file.
import re as _re, os as _os
_src = open(_os.path.join(_os.path.dirname(__file__), "cyber_cards.py")).read()
P = {m.group(1): tuple(float(x) for x in m.group(2).split(",")) for m in _re.finditer(r'"([A-Z]+)":\(([^)]*)\)', _src)}
