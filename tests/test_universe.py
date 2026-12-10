import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "engine"))

from universe_export import load_universe_csv


def test_universe_has_display_fields():
    path = os.path.join(HERE, "portfolios", "open-portfolio", "universe.csv")
    u = load_universe_csv(path)
    assert "CSPX" in u
    assert u["CSPX"]["holds_plain_en"]
    assert u["CSPX"]["issuer"]
    assert u["BTCW"]["yahoo_symbol"] == "BTCW.L"