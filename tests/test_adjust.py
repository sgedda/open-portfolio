import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "engine"))

from adjust import validate, bounds
from config import load_portfolio


def test_validate_rejects_out_of_bounds():
    cfg = load_portfolio("open-portfolio")
    try:
        validate(cfg, {"btc_weight": "99"})
        assert False, "expected error"
    except SystemExit:
        pass


def test_validate_accepts_defaults():
    cfg = load_portfolio("open-portfolio")
    b = bounds(cfg)
    vals = validate(cfg, {p["id"]: str(p["default"]) for p in b.values()})
    assert vals["btc_weight"] == 8