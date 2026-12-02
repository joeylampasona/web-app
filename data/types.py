"""The shapes that cross the adapter boundary."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Bar:
    symbol: str
    date: dt.date
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass(frozen=True)
class TickerRef:
    symbol: str
    name: str
    type: str = "CS"          # CS, ETF, ADRC, WARRANT, UNIT, PFD, …
    exchange: str = ""
    industry: str = ""
    list_date: dt.date | None = None
    active: bool = True


@dataclass(frozen=True)
class EarningsEvent:
    symbol: str
    date: dt.date
    confirmed: str = "tentative"     # confirmed | tentative | window
    # Once reported: the figure and the estimate it was measured against.
    eps: float | None = None
    estimate: float | None = None


@dataclass
class OptionExpiry:
    expiry: dt.date
    implied_volatility: float        # mean IV across near-the-money contracts
    contracts: int = 0


@dataclass
class OptionContract:
    """One strike on one expiry, one side. What gamma concentration is built from.

    The chain is already downloaded for the implied-volatility reading, which
    keeps six near-the-money contracts per expiry and discards the rest. These
    are those same rows kept whole, so gamma costs no extra request.
    """
    expiry: dt.date
    side: str                        # "call" | "put"
    strike: float
    open_interest: int = 0
    implied_volatility: float = 0.0


@dataclass
class OptionChain:
    symbol: str
    spot: float
    expiries: list[OptionExpiry] = field(default_factory=list)
    # Every contract, not just the near-the-money summary above. Empty when the
    # source gave no usable rows, which the caller reports rather than hides.
    rows: list[OptionContract] = field(default_factory=list)
    # Which source answered. "cboe" and "occ+yahoo" carry the cleared open
    # interest for every series; "yahoo" carries Yahoo's own, which is a
    # fraction of it. Gamma is a statement about the whole book, so a reading
    # built from the thinner one has to be able to say so.
    source: str = ""
    # The session's option trading for the company (catalysts/optvol.summary),
    # from the same rows. None from a source that does not carry volume.
    activity: dict | None = None
    # Whether the chain's volatility readings agree with what its own
    # options cost (catalysts/chains.consistency): "ok", "set_aside" (its
    # readings were dropped and only open interest stands), or "" unchecked.
    consistency: str = ""
