"""Render a Digest as HTML and as plain text.

Both, always. A text part is not a courtesy: a message with only an HTML body
scores worse with spam filters, and the sign-in codes share this domain, so a
digest that lands in spam eventually takes the auth mail down with it.

Every value that reaches the HTML goes through esc(). None of this is
user-supplied today, but a company name with an ampersand in it is enough to
produce markup a client renders wrong, and the failure would look like a
styling bug rather than an escaping one.

Colours are literal hex. Email clients ignore CSS variables and mostly ignore
<style> blocks, so the design tokens are transcribed here rather than imported;
the comment beside them says which token each one is, so a change to the
palette can be followed through to this file.
"""
from __future__ import annotations

import datetime as dt
from html import escape as esc

from digest.compose import (MAX_GROUPS, MAX_SERIES, MAX_WATCHED, QUADRANT, Digest,
                            tenths_read, watch_summary)

# The site's day edition: the pink sheet. Salmon paper, ink, claret as the
# one accent, square corners, an ink rule over each department.
BG      = "#FFF1E5"   # --surface-0, the paper
CARD    = "#FFF1E5"   # --surface-1
RAISED  = "#FFF9F3"   # --surface-3
INK     = "#1B1614"   # --text-primary, and --rule
MUTED   = "#4A3E36"   # --text-secondary
DIM     = "#6B5C51"   # --text-muted
BORDER  = "#DCC8B5"   # --border
BRAND   = "#990F3D"   # --brand, claret
ONBRAND = "#FFF1E5"   # --on-brand
GAIN    = "#0A7B3E"   # --gain
LOSS    = "#C4122F"   # --loss
WARN    = "#8F5A00"   # --warn
TAPE_MUTED = "#CDBBAA"  # --tape-muted

# The site's faces first, for the clients that have them; each stack falls
# back to something of the same build, so the letter keeps its shape without.
FONT = ("'Hanken Grotesk',-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif")
DISPLAY = ("'Playfair Display',Georgia,'Times New Roman',serif")
MONO = "'JetBrains Mono','SF Mono',Menlo,Consolas,monospace"
PAD = "28px"


def _day(iso: str) -> str:
    try:
        return dt.date.fromisoformat(iso).strftime("%a %-d %b")
    except (ValueError, TypeError):
        return iso or ""


def _short_money(v) -> str:
    if not v:
        return "$0"
    for size, suffix in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(v) >= size:
            return f"${v / size:.1f}{suffix}"
    return f"${v:.0f}"


def _since_bit(r: dict) -> str | None:
    s = r.get("since")
    if not s:
        return None
    if s["from"] == "chart":
        return f"{s['pct']:+.1f}% since {_day(s['date'])}"
    return f"{s['pct']:+.1f}% since you starred it"


def _flow_bits(r: dict) -> list[str]:
    """Insiders, Congress and the funds, and for a subscriber the buyback and
    the latest analyst call: one short phrase each."""
    f, out = r.get("flows") or {}, []
    ins = f.get("insiders")
    if ins:
        if ins.get("buys"):
            out.append(f"insiders bought {_short_money(ins.get('buy_value'))}")
        if ins.get("sells"):
            out.append(f"insiders sold {_short_money(ins.get('sell_value'))}")
    if f.get("congress", {}).get("recent"):
        n = f["congress"]["recent"]
        out.append(f"{n} House trade{'s' if n != 1 else ''} in {f['congress']['days']} days")
    if f.get("funds"):
        h = f["funds"]
        out.append(f"{h['n']} fund{'s' if h['n'] != 1 else ''} hold it"
                   + (f", {h['new']} new" if h.get("new") else ""))
    p = r.get("paid") or {}
    if (p.get("buyback") or {}).get("spent_ttm"):
        b = p["buyback"]
        out.append(f"bought back {_short_money(b['spent_ttm'])} in a year"
                   + (f" ({b['pct_cap']:.1f}% of its value)" if b.get("pct_cap") is not None else ""))
    if p.get("analyst"):
        a = p["analyst"]
        verb = {"up": "upgraded to", "down": "downgraded to", "init": "started at",
                "main": "kept at", "reit": "reiterated"}.get(a.get("action"), "moved target")
        out.append(f"{a.get('firm')} {verb}"
                   + (f" {a['to_grade']}" if a.get("to_grade") and a.get("action") != "target" else "")
                   + (f", ${a['target']:,.0f}" if a.get("target") else ""))
    if (p.get("funds") or {}).get("opened"):
        out.append("opened by " + ", ".join(p["funds"]["opened"]))
    return out


def _watch_bits(r: dict) -> list[str]:
    """What is said of one starred stock beyond its price and week."""
    bits = []
    if _since_bit(r):
        bits.append(_since_bit(r))
    if r.get("rs") is not None:
        bits.append(f"RS {r['rs']}")
    if r.get("off_high") is not None:
        bits.append("at its 52-week high" if r["off_high"] < 0.5 else f"{r['off_high']:.0f}% off its high")
    if r.get("reports"):
        bits.append(f"reports {_day(r['reports'])}")
    return bits


def _rotation_text(rot: dict, site: str) -> list[str]:
    lines = []
    if rot.get("sectors"):
        lines.append("  The eleven sectors, strongest first (month, week):")
        for s in rot["sectors"]:
            lines.append(f"    {s['label']:<24} {_pct(s['m1']):>7} {_pct(s['w1']):>7}"
                         + (f"  {QUADRANT[s['state']]}" if s.get("state") in QUADRANT else ""))
    if rot.get("themes"):
        lines.append("  Themes (RS, best and weakest stock):")
        for t in rot["themes"]:
            ends = ", ".join(f"{w} {n['symbol']} {n['rs']}" for w, side in
                             (("best", t["best"]), ("weakest", t["worst"])) for n in side)
            lines.append(f"    {t['name']}: RS {t['rs']}"
                         + (f", {QUADRANT[t['state']].lower()}" if t.get("state") in QUADRANT else "")
                         + (f"; {ends}" if ends else ""))
    for key, title in (("strong", "Strongest industries"), ("weak", "Weakest industries")):
        for g in rot.get(key) or []:
            names = ", ".join(f"{n['symbol']} {n['rs']}" for n in g["names"])
            lines.append(f"  {title.split()[0]}: {g['name']} (RS {g['rs']}): {names}")
    if rot.get("heating"):
        lines.append("  Heating up: " + " · ".join(r["name"] for r in rot["heating"]))
    if rot.get("cooling"):
        lines.append("  Cooling off: " + " · ".join(r["name"] for r in rot["cooling"]))
    series = rot.get("series") or []
    if series:
        lines.append("  The research series by their month (rank a week ago):")
        top = series[:MAX_SERIES]
        shown = top + [r for r in series[-MAX_SERIES:] if r not in top]
        for i, r in enumerate(shown):
            if i == len(top) and len(shown) > len(top):
                lines.append("    ...")
            lines.append(f"    #{r['rank']:<3}{r['title']:<34} {_pct(r['m1']):>7}"
                         + (f"  (#{r['was']})" if r.get("was") else ""))
    lines.append(f"  {QUADRANT_NOTE}")
    lines.append(f"  {site}/sectors/rotation")
    return lines


def text(d: Digest, site: str, unsubscribe_url: str, mine: list[dict] | None = None) -> str:
    """The plain-text part. Written to be read, not as a fallback nobody sees.

    `mine` is the reader's own watchlist rows (compose.watchlist); None leaves
    the section out, an empty list asks them to star something."""
    lines = ["THE TAPE — the week ahead", f"Measured at the {d.as_of} close.", ""]
    lines += [d.verdict.upper(), d.verdict_blurb, ""]
    for c in d.checks:
        lines.append(f"  - {c}")

    if d.indexes:
        lines.append("")
        for row in d.indexes:
            side = ("above" if row.get("above_200") else "below") \
                if row.get("above_200") is not None else "—"
            lines.append(f"  {row['symbol']}  {row['close']}  ({side} its 200-day)")

    if mine is not None:
        lines += ["", "YOUR WATCHLIST"]
        if not mine:
            lines.append(f"  Star stocks on the site and they show up here every week: {site}/watchlist")
        for line in watch_summary(mine):
            lines.append(f"  {line}")
        for r in mine[:MAX_WATCHED]:
            lines.append(f"  {r['symbol']:<6} {r['close']:>10,.2f}  {_pct(r['week'])} on the week"
                         + (f"  ({', '.join(_watch_bits(r))})" if _watch_bits(r) else ""))
            if _flow_bits(r):
                lines.append(f"         {'; '.join(_flow_bits(r))}")
            if r.get("note"):
                lines.append(f"         Your note: {r['note']}")
            for c in (r.get("paid") or {}).get("changes") or []:
                lines.append(f"         {_day(c['date'])}: {c['line']}")
        if len(mine) > MAX_WATCHED:
            lines.append(f"  And {len(mine) - MAX_WATCHED} more: {site}/watchlist")

    if d.radar:
        lines += ["", "WHERE STRENGTH SITS", f"  {d.radar['label']}: {d.radar['sub']}"]
        for row in _radar_pairs(d.radar):
            lines.append(f"  {row}")
        for row in _radar_groups(d.radar):
            lines.append(f"  {row}")

    if d.rotation:
        lines += ["", "SECTOR ROTATION"]
        lines += _rotation_text(d.rotation, site)

    if d.tenths:
        lines += ["", "THE MARKET IN TEN CELLS",
                  "  Every ranked stock in ten groups by strength, strongest first. Each",
                  "  is the share of that group above both its 50- and 200-day averages:",
                  "  " + "  ".join(f"{v}%" for v in d.tenths)]
        if tenths_read(d.tenths):
            lines.append(f"  {tenths_read(d.tenths)}")

    if d.setups:
        lines += ["", "SET UP"]
        for s in d.setups:
            names = ", ".join(r["symbol"] for r in s["rows"])
            lines.append(f"  {s['screen']} ({s['total']}): {names}")

    dated = any(day["items"] for day in d.week)
    if dated:
        lines += ["", "THE WEEK, DAY BY DAY"]
        for day in d.week:
            lines.append(f"  {_day(day['date']).upper()}")
            if not day["items"]:
                lines.append("    Nothing dated.")
            for item in day["items"]:
                lines.append(f"    {item['kind']}: {item['text']}")
        if any("±" in item["text"] for day in d.week for item in day["items"]):
            lines.append(f"  ± {_priced_note(d.priced_record)}")
    else:
        if d.week_events:
            lines += ["", "DATED THIS WEEK"]
            for e in d.week_events:
                lines.append(f"  {_day(e['date'])}  {e['name']}")
        if d.priced_moves:
            lines += ["", "PRICED FOR THE BIGGEST MOVES ON EARNINGS"]
            for r in d.priced_moves:
                lines.append(f"  {_day(r['date'])}  {r['symbol']}  ±{r['priced']:.1f}%")
            lines.append(f"  {_priced_note(d.priced_record)}")

    if d.filed or d.lined_up or d.buybacks or d.analysts:
        lines += ["", "WHAT COMPANIES FILED"]
        if d.filed:
            lines.append("  " + " · ".join(f"{t['value']} {t['label'].lower()}" for t in d.filed)
                         + ", this week.")
        for row in d.buybacks:
            lines.append(f"  {row['symbol']}: {row['text']}")
        if d.lined_up:
            lines.append("  Where two things landed together:")
            for row in d.lined_up:
                lines.append(f"    {row['symbol']}: {row['text']}")
        if d.analysts:
            lines.append(f"  Analysts, the last {d.analysts['days']} days: "
                         f"{d.analysts['upgrades']} upgrades, {d.analysts['downgrades']} downgrades.")
        lines.append(f"  {site}/stocks/flows/filings")

    if d.levels:
        lines += ["", "AT A LEVEL ON THE CLOSE"]
        for row in d.levels:
            names = f" ({', '.join(row['names'])}" + (" ..." if row["value"] > len(row["names"]) else "") + ")" \
                if row["names"] else ""
            lines.append(f"  {row['label']}: {row['value']}{names}")
        lines.append(f"  {site}/stocks/levels")

    if d.quiet:
        lines += ["", "Nothing is set up and nothing is dated. A quiet week is a",
                  "quiet week — there is no reading hidden in it."]

    lines += ["", "—",
              "A screening and market-analytics tool. Not investment advice.",
              "We are not a registered investment adviser.",
              f"Open the site: {site}",
              f"Put The Tape on your phone's home screen: {site}/app",
              f"Stop these emails: {unsubscribe_url}"]
    return "\n".join(lines)


def _pct(v) -> str:
    return "—" if v is None else f"{v:+.1f}%"


def _radar_pairs(r: dict) -> list[str]:
    """Each key ratio over six months, and where it stood a week before."""
    return [f"{p['label']}: {_pct(p['rs126'])} over six months"
            + (f" (from {_pct(p['start126'])})" if p.get("start126") is not None else "")
            for p in r["pairs"]]


def _radar_groups(r: dict) -> list[str]:
    out = []
    if r.get("leaders"):
        out.append("Leading groups: " + ", ".join(r["leaders"]))
    if r.get("weakest"):
        out.append("Weakest: " + ", ".join(r["weakest"]))
    if r.get("front") is not None:
        line = f"{r['front']} stocks on the front line, ahead of an industry that leads the market"
        if r.get("front_week_ago") is not None:
            line += f" ({r['front_week_ago']} a week ago)"
        out.append(line)
    return out


def _priced_note(record: dict | None) -> str:
    """What the priced move is, and how often it has held."""
    base = ("The at-the-money straddle at the first expiry after the report: "
            "how big a move the options pay for, either way.")
    if not record:
        return base
    return (f"{base} The actual move has stayed inside it on "
            f"{record['inside_pct']}% of the last {record['n']} reports read.")


def _long_day(iso: str) -> str:
    try:
        return dt.date.fromisoformat(iso).strftime("%b %-d, %Y")
    except (ValueError, TypeError):
        return iso or ""


def _caps(text_: str, colour: str = DIM, size: int = 11) -> str:
    return (f'<span style="font-family:{MONO};font-size:{size}px;letter-spacing:0.12em;'
            f'text-transform:uppercase;color:{colour};">{text_}</span>')


def _section(title: str, body: str, aside: str = "") -> str:
    """A department: its name in the display face on an ink rule."""
    return (
        f'<tr><td style="padding:26px {PAD} 0 {PAD};font-family:{FONT};">'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">'
        f'<tr><td style="font-family:{DISPLAY};font-size:22px;font-weight:700;color:{INK};'
        f'padding:0 0 6px 0;border-bottom:1px solid {INK};">{esc(title)}</td>'
        f'<td align="right" style="padding:0 0 6px 0;border-bottom:1px solid {INK};">'
        f'{_caps(esc(aside)) if aside else ""}</td></tr></table>'
        f'{body}</td></tr>'
    )


def _row(left: str, right: str = "") -> str:
    """One ruled line: what it is on the left, the figures on the right."""
    return (
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">'
        f'<tr><td style="padding:9px 12px 9px 0;border-bottom:1px solid {BORDER};font-size:14px;'
        f'line-height:1.45;color:{INK};vertical-align:top;">{left}</td>'
        + (f'<td align="right" style="padding:9px 0;border-bottom:1px solid {BORDER};'
           f'font-size:13px;line-height:1.5;color:{MUTED};vertical-align:top;">{right}</td>'
           if right else "")
        + '</tr></table>'
    )


def _note(text_: str) -> str:
    return (f'<p style="margin:10px 0 0 0;font-size:12px;line-height:1.5;color:{DIM};">'
            f'{text_}</p>')


def _headline(verdict: str) -> str:
    """The verdict with the phrase that carries it under the highlighter, the
    way the home page marks it."""
    mark = (f'background-color:{BRAND};color:{ONBRAND};padding:0 8px;')
    lead = "The tape is "
    if verdict.startswith(lead):
        return f'{esc(lead)}<span style="{mark}">{esc(verdict[len(lead):])}.</span>'
    if "," in verdict:
        head, rest = verdict.split(",", 1)
        return f'<span style="{mark}">{esc(head)}</span>,{esc(rest)}.'
    return f'<span style="{mark}">{esc(verdict)}.</span>'


STATE = {1: "In gear", 0: "Neither", -1: "Against"}


def _meter(cells: list[dict]) -> str:
    """The four checks, a cell each: lit in lime when in gear, edged in red
    when against, and each says which in words."""
    out = []
    for i, c in enumerate(cells):
        lit, against = c["score"] == 1, c["score"] == -1
        out.append(
            f'<td width="50%" style="vertical-align:top;padding:10px 10px 12px 10px;'
            f'background-color:{BRAND if lit else RAISED};'
            f'border-top:6px solid {INK if lit else LOSS if against else BORDER};'
            f'border-bottom:1px solid {INK};'
            + (f'border-left:1px solid {BORDER};' if i % 2 else "")
            + f'font-family:{FONT};">'
            # A lit cell is claret, and ink on claret cannot be read: its
            # three lines are set in the paper colour instead.
            f'<div style="font-family:{MONO};font-size:9px;letter-spacing:0.08em;'
            f'text-transform:uppercase;color:{ONBRAND if lit else MUTED};line-height:1.35;">'
            f'{esc(c["label"])}</div>'
            f'<div style="font-family:{MONO};font-size:22px;font-weight:700;'
            f'color:{ONBRAND if lit else INK};'
            f'padding:6px 0 2px 0;white-space:nowrap;">{esc(c["value"])}</div>'
            f'<div style="font-size:12px;color:{ONBRAND if lit else MUTED};">'
            f'{STATE[c["score"]]}</div></td>')
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
            f'style="margin:18px 0 0 0;border-left:1px solid {INK};border-right:1px solid {INK};">'
            f'{_pairs(out)}</table>')


def _pairs(cells: list[str]) -> str:
    """Table cells two to a row. Four across is a column of clipped figures
    on a phone, where most of this letter is read, and a mail client gives a
    letter no way to ask how wide it is."""
    rows = []
    for i in range(0, len(cells), 2):
        pair = cells[i:i + 2]
        if len(pair) == 1:
            pair.append('<td width="50%" style="font-size:0;line-height:0;">&nbsp;</td>')
        rows.append(f'<tr>{"".join(pair)}</tr>')
    return "".join(rows)


def _tiles(cells: list[dict]) -> str:
    """A count each, set large over what it counts: the same build as the
    meter above without its verdict, because these are tallies and not
    readings."""
    out = []
    for i, c in enumerate(cells):
        out.append(
            f'<td width="50%" style="vertical-align:top;padding:10px 10px 12px 10px;'
            f'background-color:{RAISED};border-top:3px solid {INK};border-bottom:1px solid {BORDER};'
            + (f'border-left:1px solid {BORDER};' if i % 2 else "")
            + f'font-family:{FONT};">'
            f'<div style="font-family:{MONO};font-size:26px;font-weight:700;color:{INK};'
            f'line-height:1.1;white-space:nowrap;">{esc(str(c["value"]))}</div>'
            f'<div style="font-family:{MONO};font-size:9px;letter-spacing:0.08em;'
            f'text-transform:uppercase;color:{MUTED};line-height:1.35;padding-top:5px;">'
            f'{esc(c["label"])}</div></td>')
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
            f'style="margin:14px 0 0 0;border-left:1px solid {BORDER};border-right:1px solid {BORDER};">'
            f'{_pairs(out)}</table>')


#: The tag in front of each dated item, and whether it is set in claret.
KIND_TONE = {"Fed": True, "Macro": True}


def _tag(kind: str) -> str:
    strong = KIND_TONE.get(kind, False)
    return (f'<span style="font-family:{MONO};font-size:9px;letter-spacing:0.08em;'
            f'text-transform:uppercase;padding:1px 5px;white-space:nowrap;'
            + (f'background-color:{BRAND};color:{ONBRAND};' if strong
               else f'border:1px solid {BORDER};color:{MUTED};')
            + f'">{esc(kind)}</span>')


def _week(days: list[dict]) -> str:
    """The coming week, a ruled row a day: the day on the left, what is
    dated on it on the right. An empty day says so; a week is five days
    whether or not anything happens on them."""
    rows = []
    for day in days:
        try:
            date = dt.date.fromisoformat(day["date"])
            name, number = date.strftime("%a").upper(), date.strftime("%-d %b").upper()
        except ValueError:
            name, number = day["date"], ""
        if day["items"]:
            body = "".join(
                f'<div style="padding:0 0 {0 if i == len(day["items"]) - 1 else 6}px 0;'
                f'font-size:14px;line-height:1.45;color:{INK};">{_tag(item["kind"])}'
                f'&nbsp; {esc(item["text"])}</div>'
                for i, item in enumerate(day["items"]))
        else:
            body = f'<div style="font-size:13px;color:{DIM};">Nothing dated.</div>'
        rows.append(
            f'<tr><td width="68" style="vertical-align:top;padding:11px 10px 11px 0;'
            f'border-bottom:1px solid {BORDER};">'
            f'<div style="font-family:{MONO};font-size:13px;font-weight:700;color:{INK};">{esc(name)}</div>'
            f'<div style="font-family:{MONO};font-size:10px;letter-spacing:0.06em;color:{DIM};">'
            f'{esc(number)}</div></td>'
            f'<td style="vertical-align:top;padding:11px 0;border-bottom:1px solid {BORDER};">'
            f'{body}</td></tr>')
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">'
            + "".join(rows) + '</table>')


def _named(rows: list[dict]) -> str:
    """A ticker in the mono face and what is said of it."""
    return "".join(
        _row(f'<span style="font-family:{MONO};font-weight:700;">{esc(r["symbol"])}</span>'
             f' &nbsp;<span style="color:{MUTED};">{esc(r["text"])}</span>')
        for r in rows)


def _sub(title: str) -> str:
    return f'<div style="padding:16px 0 0 0;">{_caps(esc(title))}</div>'


def _more(href: str, label: str) -> str:
    return (f'<p style="margin:10px 0 0 0;font-size:13px;">'
            f'<a href="{esc(href)}" style="color:{BRAND};font-weight:700;text-decoration:none;">'
            f'{esc(label)} &rarr;</a></p>')


RATIO_SCALE = 8.0   # a ratio's bar runs out to this many percent either side


def _ratio(p: dict) -> str:
    """One key ratio as a bar from a centre line: right ahead, left behind."""
    v = p.get("rs126")
    if v is None:
        return ""
    width = round(min(100.0, abs(v) / RATIO_SCALE * 100))
    tone = GAIN if v >= 0 else LOSS
    bar = (f'<table role="presentation" width="{max(width, 2)}%" cellpadding="0" cellspacing="0" '
           f'border="0" align="{"left" if v >= 0 else "right"}"><tr>'
           f'<td height="10" style="background-color:{tone};font-size:0;line-height:0;">&nbsp;</td>'
           f'</tr></table>')
    half = f'width="50%" height="10" style="background-color:#EDDACA;font-size:0;line-height:0;'
    return (
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
        f'style="margin:12px 0 0 0;"><tr>'
        f'<td style="font-size:13px;color:{INK};padding:0 0 4px 0;">{esc(p["label"])}</td>'
        f'<td align="right" style="font-family:{MONO};font-size:13px;font-weight:700;color:{tone};'
        f'padding:0 0 4px 0;">{esc(_pct(v))}</td></tr></table>'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr>'
        f'<td {half}border-right:2px solid {INK};">{bar if v < 0 else "&nbsp;"}</td>'
        f'<td {half}">{bar if v >= 0 else "&nbsp;"}</td></tr></table>')


def _tenths(values: list[int]) -> str:
    """The breadth barcode at ten cells: the share of each tenth of the
    ranking above both its lines, strongest tenth on the left."""
    def cell(v: int) -> str:
        if v >= 50:
            alpha = 0.25 + 0.75 * (v - 50) / 50
            bg, ink = f"rgba(10,123,62,{alpha:.2f})", ("#FFFFFF" if v >= 75 else INK)
        else:
            alpha = 0.25 + 0.75 * (50 - v) / 50
            bg, ink = f"rgba(196,18,47,{alpha:.2f})", ("#FFFFFF" if v <= 25 else INK)
        # A solid colour first, for the clients that drop rgba.
        solid = GAIN if v >= 75 else "#9CC9B0" if v >= 50 else "#E3B1AC" if v > 25 else LOSS
        return (f'<td width="10%" align="center" height="34" bgcolor="{solid}" '
                f'style="background-color:{bg};font-family:{MONO};font-size:11px;'
                f'font-weight:700;color:{ink};">{v}%</td>')
    return (
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
        f'style="margin:12px 0 0 0;border:1px solid {INK};"><tr>'
        + "".join(cell(v) for v in values) + '</tr></table>'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr>'
        f'<td style="padding:4px 0 0 0;">{_caps("Strongest tenth", DIM, 9)}</td>'
        f'<td align="right" style="padding:4px 0 0 0;">{_caps("Weakest tenth", DIM, 9)}</td>'
        f'</tr></table>')


def _watchlist(mine: list[dict], site: str) -> str:
    """The reader's own stocks: ticker and name, then the close and the week."""
    if not mine:
        return (_row(f'<span style="color:{MUTED};">Nothing starred yet. Star a stock on its '
                     f'page and it shows up here every Sunday.</span>')
                + _more(f"{site}/watchlist", "Your watchlist"))
    summary = watch_summary(mine)
    body = (f'<p style="margin:12px 0 4px 0;font-size:14px;line-height:1.5;color:{INK};">'
            + "<br>".join(esc(line) for line in summary) + '</p>') if summary else ""
    for r in mine[:MAX_WATCHED]:
        tone = MUTED if r["week"] is None else (GAIN if r["week"] >= 0 else LOSS)
        bits = _watch_bits(r)
        flows = _flow_bits(r)
        changes = (r.get("paid") or {}).get("changes") or []
        left = (f'<a href="{esc(site)}/stocks/{esc(r["symbol"])}" style="font-family:{MONO};'
                f'font-weight:700;color:{INK};text-decoration:none;">{esc(r["symbol"])}</a>'
                f' &nbsp;<span style="color:{MUTED};">{esc(r["name"])}</span>'
                + (f'<br><span style="font-size:12px;color:{DIM};">{esc(" · ".join(bits))}</span>'
                   if bits else "")
                + (f'<br><span style="font-size:12px;color:{MUTED};">{esc(" · ".join(flows))}</span>'
                   if flows else "")
                + "".join(f'<br><span style="font-size:12px;color:{INK};">{esc(_day(c["date"]))}: '
                          f'{esc(c["line"])}</span>' for c in changes)
                + (f'<br><span style="font-size:12px;color:{INK};font-style:italic;">'
                   f'Your note: {esc(r["note"])}</span>' if r.get("note") else ""))
        right = (f'<span style="font-family:{MONO};color:{INK};">{r["close"]:,.2f}</span><br>'
                 f'<span style="font-family:{MONO};font-weight:700;color:{tone};">{_pct(r["week"])}</span>')
        body += _row(left, right)
    if len(mine) > MAX_WATCHED:
        body += _note(f"And {len(mine) - MAX_WATCHED} more, biggest moves shown first.")
    body += _note("The week is the last five sessions to the close above. RS is the 1&ndash;99 "
                  "rating against every stock the site ranks. An uptrend is a price over both its "
                  "50- and 200-day averages. Insider figures cover 180 days, fund holdings the "
                  "last quarter&rsquo;s filings.")
    return body + _more(f"{site}/watchlist", "Your watchlist")


# ---- sector rotation -----------------------------------------------------

QUADRANT_TONE = {"powering_up": GAIN, "turning_up": "#2F6B4A",
                 "cooling_off": WARN, "falling_back": LOSS}
QUADRANT_NOTE = ("Powering up: strong and getting stronger. Turning up: weak but improving. "
                 "Cooling off: strong but fading. Falling back: weak and getting weaker.")
# The section is forty-odd rows, so its markup is kept lean: one table per
# list, the figures' face set once per cell. Gmail clips a message past about
# 102 KB and hides the rest behind a link, which would take the unsubscribe
# link with it.
_TD = f"padding:8px 0;border-bottom:1px solid {BORDER};font-size:14px;"
_TD_FIG = (f"padding:8px 0 8px 10px;border-bottom:1px solid {BORDER};"
           f"font:13px Menlo,Consolas,monospace;white-space:nowrap;")


def _rows(rows: list[tuple[str, str]]) -> str:
    """Ruled lines in one table: what it is on the left, figures on the right."""
    return ('<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">'
            + "".join(f'<tr><td style="{_TD}">{left}</td>'
                      + (f'<td align="right" style="{_TD_FIG}">{right}</td>' if right else
                         f'<td style="{_TD}"></td>')
                      + '</tr>' for left, right in rows)
            + '</table>')


def _quad(state: str | None) -> str:
    """A rotation quadrant as a small coloured label."""
    if state not in QUADRANT:
        return ""
    return (f' <b style="font-size:10px;letter-spacing:.06em;color:{QUADRANT_TONE[state]};">'
            f'{esc(QUADRANT[state].upper())}</b>')


def _toned(v, fmt: str = "{:+.1f}%") -> str:
    if v is None:
        return "—"
    return f'<b style="color:{GAIN if v >= 0 else LOSS};">{esc(fmt.format(v))}</b>'


def _small(text_: str) -> str:
    return f'<br><span style="font-size:12px;color:{DIM};">{text_}</span>'


def _link(href: str, label: str) -> str:
    return (f'<a href="{esc(href)}" style="color:{INK};font-weight:700;text-decoration:none;">'
            f'{esc(label)}</a>')


def _ticks(names: list[dict]) -> str:
    return ", ".join(f'{esc(n["symbol"])} {n["rs"]}' for n in names)


def _moved(r: dict) -> str:
    """Where a series' rank stood a week ago, as an arrow and a count."""
    if r.get("was") is None or r["was"] == r["rank"]:
        return f'<span style="color:{DIM};">same</span>'
    up = r["was"] > r["rank"]
    return (f'<span style="color:{GAIN if up else LOSS};">{"&#9650;" if up else "&#9660;"} '
            f'from #{r["was"]}</span>')


def _series_row(r: dict, site: str) -> tuple[str, str]:
    bits = []
    if r.get("leader"):
        bits.append(f'best {esc(r["leader"]["symbol"])} {_pct(r["leader"]["m1"])}')
    if r.get("laggard"):
        bits.append(f'worst {esc(r["laggard"]["symbol"])} {_pct(r["laggard"]["m1"])}')
    if r.get("above") is not None:
        bits.append(f'{r["above"]}% over 50-day')
    return (f'<span style="color:{DIM};">#{r["rank"]}</span> '
            + _link(f"{site}/sectors/{r['slug']}", r["title"])
            + (_small(" &middot; ".join(bits)) if bits else ""),
            f'{_toned(r["m1"])}<br><span style="font-size:12px;">{_moved(r)}</span>')


def _climbers(series: list[dict], up: bool) -> list[dict]:
    moved = [r for r in series if r.get("was") is not None and r["was"] != r["rank"]
             and (r["was"] > r["rank"]) == up]
    moved.sort(key=lambda r: -abs(r["was"] - r["rank"]))
    return moved[:MAX_GROUPS]


def _rotation(rot: dict, site: str) -> str:
    body = ""
    if rot.get("sectors"):
        body += _sub("The eleven sectors, strongest first")
        body += _rows([(f'<b>{esc(s["label"])}</b>{_quad(s["state"])}',
                        f'{_toned(s["m1"])}<br><span style="font-size:12px;color:{DIM};">'
                        f'wk {esc(_pct(s["w1"]))}</span>')
                       for s in rot["sectors"]])
        body += _note("Ranked by strength against the S&amp;P 500 over three to twelve months. "
                      "The month and the week on the right; rising or falling is the month "
                      "against the S&amp;P 500&rsquo;s.")
    if rot.get("themes"):
        body += _sub("Themes, best and weakest stock")
        rows = []
        for t in rot["themes"]:
            ends = []
            if t["best"]:
                ends.append("best " + _ticks(t["best"]))
            if t["worst"] and t["worst"] != t["best"]:
                ends.append("weakest " + _ticks(t["worst"]))
            rows.append((_link(f"{site}/themes/{t['slug']}", t["name"]) + _quad(t["state"])
                         + (_small(" &middot; ".join(ends)) if ends else ""),
                         f'RS {t["rs"]}<br><span style="font-size:12px;">'
                         f'{_toned(t["change"], "{:+.0f}")} mo</span>'))
        body += _rows(rows)
    for key, title, label in (("strong", "Strongest industries", "top"),
                              ("weak", "Weakest industries", "weakest")):
        if rot.get(key):
            body += _sub(title)
            body += _rows([(f'<b>{esc(g["name"])}</b>'
                            + (_small(f'{label} {_ticks(g["names"])}') if g["names"] else ""),
                            f'RS {g["rs"]}') for g in rot[key]])
    moving = []
    if rot.get("heating"):
        moving.append(("<b>Heating up</b>: " + esc(" · ".join(r["name"] for r in rot["heating"])), ""))
    if rot.get("cooling"):
        moving.append(("<b>Cooling off</b>: " + esc(" · ".join(r["name"] for r in rot["cooling"])), ""))
    body += _rows(moving) if moving else ""
    series = rot.get("series") or []
    if series:
        body += _sub("The research series, by their month")
        top = series[:MAX_SERIES]
        bottom = [r for r in series[-MAX_SERIES:] if r not in top]
        rows = [_series_row(r, site) for r in top]
        if bottom:
            rows.append((f'<span style="color:{DIM};">&middot; &middot; &middot;</span>', ""))
            rows += [_series_row(r, site) for r in bottom]
        for up, label in ((True, "Climbing fastest"), (False, "Slipping fastest")):
            moved = _climbers(series, up)
            if moved:
                rows.append((f'<b>{label}</b>: ' + esc(" · ".join(
                    f'{r["title"]} #{r["was"]} to #{r["rank"]}' for r in moved)), ""))
        body += _rows(rows)
        body += _note("Each series is an equal-weight line of its names, ranked by the "
                      "line&rsquo;s return over the last month, beside its rank a week ago. "
                      "Best and worst are from each series&rsquo; first layer.")
    body += _note(esc(QUADRANT_NOTE) + " RS is the 1&ndash;99 rating against the whole market.")
    return body + _more(f"{site}/sectors/rotation", "The full rotation board")


def html(d: Digest, site: str, unsubscribe_url: str, mine: list[dict] | None = None) -> str:
    """The letter. `mine` is the reader's own watchlist rows; None leaves the
    section out, an empty list asks them to star something."""
    parts: list[str] = []

    # ---- masthead, on an ink rule
    parts.append(
        f'<tr><td style="padding:22px {PAD} 12px {PAD};border-bottom:3px solid {INK};">'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr>'
        f'<td style="font-family:{DISPLAY};font-size:24px;font-weight:700;letter-spacing:0.04em;'
        f'color:{INK};white-space:nowrap;">'
        f'<span style="display:inline-block;width:13px;height:13px;background-color:{BRAND};'
        f'border:2px solid {INK};vertical-align:-1px;">&nbsp;</span>&nbsp; THE TAPE</td>'
        f'</tr><tr><td style="padding:6px 0 0 0;">'
        f'{_caps("The week ahead &middot; measured at the close of " + esc(_long_day(d.as_of)))}</td>'
        f'</tr></table></td></tr>')

    # ---- the tape strip: the indexes, white on ink
    if d.indexes:
        cells = "".join(
            f'<span style="display:inline-block;padding:4px 16px 4px 0;font-family:{MONO};font-size:12px;'
            f'color:{TAPE_MUTED};white-space:nowrap;">{esc(r["symbol"])} '
            f'<span style="color:#FFFFFF;font-weight:700;">{esc(str(r.get("close", "—")))}</span>'
            + (f' <span style="color:{"#7BD8A4" if r.get("above_200") else "#F2A08F"};">'
               f'{"▲" if r.get("above_200") else "▼"} {abs(r["vs_200_pct"]):.1f}% '
               f'{"over" if r.get("above_200") else "under"} 200d</span>'
               if r.get("vs_200_pct") is not None else "")
            + '</span>'
            for r in d.indexes[:3])
        parts.append(
            f'<tr><td style="background-color:{INK};padding:6px {PAD};">{cells}</td></tr>')

    # ---- the read
    in_gear = sum(1 for c in d.meter if c["score"] == 1)
    kicker = "The read" + (f" &middot; {in_gear} of {len(d.meter)} checks in gear" if d.meter else "")
    lead = (
        f'<tr><td style="padding:26px {PAD} 0 {PAD};font-family:{FONT};">'
        f'{_caps(kicker)}'
        f'<h1 style="margin:10px 0 0 0;font-family:{DISPLAY};font-size:44px;line-height:1.08;'
        f'font-weight:700;color:{INK};">{_headline(d.verdict)}</h1>'
        f'<p style="margin:14px 0 0 0;font-size:16px;line-height:1.5;color:{MUTED};">'
        f'{esc(d.verdict_blurb)}</p>')
    if d.meter:
        lead += _meter(d.meter)
    lead += "".join(
        f'<p style="margin:{10 if i == 0 else 3}px 0 0 0;font-size:13px;line-height:1.5;'
        f'color:{MUTED};">&middot; {esc(c)}</p>' for i, c in enumerate(d.checks))
    parts.append(lead + '</td></tr>')

    # ---- the reader's own stocks, the one part of the letter that is theirs
    if mine is not None:
        parts.append(_section("Your watchlist", _watchlist(mine, site), "the week"))

    # ---- the week, a day at a time
    dated = any(day["items"] for day in d.week)
    if dated:
        body = _week(d.week)
        if any("±" in item["text"] for day in d.week for item in day["items"]):
            body += _note("&plusmn; " + esc(_priced_note(d.priced_record)))
        body += _more(f"{site}/markets/calendar", "The full calendar")
        parts.append(_section("The week, day by day", body, "dated"))

    if d.setups:
        body = "".join(
            _row(f'<strong>{esc(s["screen"])}</strong> '
                 f'<span style="font-family:{MONO};font-size:12px;color:{DIM};">{s["total"]}</span>',
                 f'<span style="font-family:{MONO};color:{INK};">'
                 + esc("  ".join(r["symbol"] for r in s["rows"])) + '</span>')
            for s in d.setups)
        parts.append(_section("Set up", body, "by screen"))

    # ---- what companies told the SEC, and what analysts changed
    if d.filed or d.lined_up or d.buybacks or d.analysts:
        body = _tiles(d.filed) if d.filed else ""
        if d.buybacks:
            body += _sub("Buybacks announced") + _named(d.buybacks)
        if d.lined_up:
            body += _sub("Where two things landed together") + _named(d.lined_up)
        if d.analysts:
            a = d.analysts
            body += _sub(f"Analysts, the last {a['days']} days")
            body += _row(f'<strong>{a["upgrades"]}</strong> upgrades',
                         f'<span style="font-family:{MONO};color:{INK};">'
                         + esc("  ".join(r["symbol"] for r in a["up_rows"])) + '</span>')
            body += _row(f'<strong>{a["downgrades"]}</strong> downgrades',
                         f'<span style="font-family:{MONO};color:{INK};">'
                         + esc("  ".join(r["symbol"] for r in a["down_rows"])) + '</span>')
        body += _note("From SEC filings read each night, and Yahoo&rsquo;s record of analyst "
                      "actions. What was filed and who changed a rating, not what it means "
                      "for the price.")
        body += _more(f"{site}/stocks/flows/filings", "Every filing worth knowing")
        parts.append(_section("What companies filed", body, "this week"))

    # ---- where prices stood against their own charts
    if d.levels:
        body = _tiles([{"label": row["label"], "value": row["value"]} for row in d.levels])
        body += "".join(
            _row(esc(row["label"]),
                 f'<span style="font-family:{MONO};color:{INK};">'
                 + esc("  ".join(row["names"])) + '</span>')
            for row in d.levels if row["names"])
        body += _note("Support and resistance are prices tested three or more times in 120 "
                      "sessions. RS line leading: the stock against the S&amp;P 500 is at a "
                      "year&rsquo;s high and the price is not. Where prices are, not where "
                      "they go.")
        body += _more(f"{site}/stocks/levels", "The lists in full")
        parts.append(_section("At a level", body, "on the close"))

    if d.radar:
        body = (f'<p style="margin:12px 0 0 0;font-family:{DISPLAY};font-size:26px;font-weight:700;'
                f'line-height:1.15;color:{INK};">{esc(d.radar["label"])}</p>'
                f'<p style="margin:4px 0 0 0;font-size:14px;line-height:1.5;color:{MUTED};">'
                f'{esc(d.radar["sub"])}</p>')
        body += "".join(_ratio(p) for p in d.radar["pairs"])
        body += f'<div style="height:10px;line-height:10px;font-size:0;">&nbsp;</div>'
        body += "".join(_row(esc(line)) for line in _radar_groups(d.radar))
        body += _note(f'Bars run from the centre line: right is ahead of the S&amp;P 500 over '
                      f'six months, left is behind, out to &plusmn;{RATIO_SCALE:.0f}%. '
                      f'Measured, not forecast.')
        parts.append(_section("Where strength sits", body, "six months"))

    if d.rotation:
        parts.append(_section("Sector rotation", _rotation(d.rotation, site), "the month"))

    if d.tenths:
        parts.append(_section(
            "The market in ten cells",
            _tenths(d.tenths)
            + (f'<p style="margin:12px 0 0 0;font-size:14px;line-height:1.5;color:{INK};">'
               f'{esc(tenths_read(d.tenths))}</p>' if tenths_read(d.tenths) else "")
            + _note("Every stock the site ranks, split into ten equal groups by strength, "
                    "strongest on the left. Each cell is the share of that group trading "
                    "above both its 50-day and 200-day averages: in an uptrend."),
            "breadth"))

    # With no dates to lay out day by day (a tree without a calendar), the
    # older two departments stand in.
    if d.week_events and not dated:
        body = "".join(
            _row(f'<span style="font-family:{MONO};font-size:12px;color:{DIM};">'
                 f'{esc(_day(e["date"]).upper())}</span> &nbsp;{esc(e["name"])}')
            for e in d.week_events)
        parts.append(_section("Dated this week", body))

    if d.priced_moves and not dated:
        body = "".join(
            _row(f'<span style="font-family:{MONO};font-size:12px;color:{DIM};">'
                 f'{esc(_day(r["date"]).upper())}</span> &nbsp;'
                 f'<span style="font-family:{MONO};font-weight:700;">{esc(r["symbol"])}</span>',
                 f'<span style="font-family:{MONO};font-weight:700;color:{ONBRAND};'
                 f'background-color:{BRAND};padding:1px 6px;">&plusmn;{r["priced"]:.1f}%</span>')
            for r in d.priced_moves)
        body += _note(esc(_priced_note(d.priced_record)))
        parts.append(_section("Priced for the biggest moves", body, "earnings"))

    if d.quiet:
        parts.append(_section("A quiet week", _row(
            "Nothing is set up and nothing is dated. That is a reading about "
            "the market, not a gap in this letter.")))

    parts.append(
        f'<tr><td style="padding:28px {PAD} 0 {PAD};">'
        f'<a href="{esc(site)}" style="display:inline-block;background-color:{BRAND};'
        f'color:{ONBRAND};font-family:{FONT};font-size:14px;font-weight:700;'
        f'text-decoration:none;padding:11px 18px;border:1px solid {INK};">'
        f'Open tonight&rsquo;s page</a>'
        f'<p style="margin:14px 0 0 0;font-size:13px;line-height:1.5;color:{MUTED};">'
        f'On your phone? <a href="{esc(site)}/app" style="color:{INK};">Add The Tape to your '
        f'home screen</a> and it opens like an app.</p></td></tr>'
        f'<tr><td style="padding:22px {PAD} 28px {PAD};font-family:{FONT};">'
        f'<p style="margin:0;padding:14px 0 0 0;border-top:1px solid {BORDER};font-size:12px;'
        f'line-height:1.5;color:{DIM};">'
        f'Measured at the {esc(d.as_of)} close. A screening and market-analytics '
        f'tool. Not investment advice. We are not a registered investment adviser.'
        f'</p>'
        f'<p style="margin:10px 0 0 0;font-size:12px;color:{DIM};">'
        f'<a href="{esc(site)}" style="color:{MUTED};">Open the site</a>'
        f' &nbsp;&middot;&nbsp; '
        f'<a href="{esc(unsubscribe_url)}" style="color:{MUTED};">Stop these emails</a>'
        f'</p></td></tr>')

    return (
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
        f'border="0" style="background-color:{BG};margin:0;padding:24px 12px;">'
        f'<tr><td align="center">'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
        f'border="0" style="max-width:600px;background-color:{CARD};'
        f'border:1px solid {BORDER};">'
        + "".join(parts) +
        f'</table></td></tr></table>'
    )
