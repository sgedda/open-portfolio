import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "engine"))

from ledger_rules import rule_map, thesis_link
from config import load_portfolio


def test_rule_map_tranches():
    assert rule_map("T1") == "R-DROP-T1"
    assert rule_map("overflow") == "R-OVERFLOW"


def test_thesis_links():
    cfg = load_portfolio("open-portfolio")
    assert thesis_link(cfg, "VVSM") == "theses/ai-infrastructure.md"
    assert thesis_link(cfg, "CSPX") == "core"