"""Education copy must not use outdated 50–75% hedge drawdown wording."""
from __future__ import annotations

import os
import re

ROOT = os.path.join(os.path.dirname(__file__), "..")

PATHS = (
    "portfolios/open-portfolio/theses/bitcoin.md",
    "portfolios/open-portfolio/theses/gold.md",
    "engine/federal_debt_gdp.py",
    "engine/cape_stay_expensive.py",
)

BANNED = (
    re.compile(r"50\s*[-–]\s*75\s*%\+?", re.I),
    re.compile(r"75\s*%\s*\+", re.I),
)


def test_new_hedge_copy_no_stale_50_75_phrasing():
    for rel in PATHS:
        text = open(os.path.join(ROOT, rel)).read()
        for pat in BANNED:
            assert not pat.search(text), f"{rel} matches banned pattern {pat.pattern}"