import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "engine"))

from config import load_portfolio


def test_load_open_portfolio_config():
    cfg = load_portfolio("open-portfolio")
    assert cfg["portfolio"]["base_currency"] == "SEK"
    assert cfg["benchmark"]["yahoo_symbol"] == "IUSQ.DE"
    assert len(cfg["universe"]) >= 15
    adj = cfg.get("adjustable", {}).get("params", [])
    assert len(adj) == 5
    assert cfg["trend_filter"]["variant"] == "B"


def test_btcw_uses_london_listing():
    cfg = load_portfolio("open-portfolio")
    btc = next(u for u in cfg["universe"] if u["id"] == "BTCW")
    assert btc["yahoo_symbol"] == "BTCW.L"
    assert btc["currency"] == "USD"