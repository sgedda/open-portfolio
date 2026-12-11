"""Load a portfolio instance: portfolios/<name>/portfolio.config.yaml.

Usage from other modules:  from config import load_portfolio
The instance folder holds the config, ledger/, snapshots and theses. Market data is cached OUTSIDE the repo
(default: $OP_DATA_DIR or ~/.cache/open-portfolio) because third-party raw prices/CAPE data are not ours to redistribute."""
import os, yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def portfolio_dir(name_or_path="open-portfolio"):
    if os.path.isdir(name_or_path): return os.path.abspath(name_or_path)
    return os.path.join(REPO, "portfolios", name_or_path)

def load_portfolio(name_or_path="open-portfolio"):
    pdir = portfolio_dir(name_or_path)
    with open(os.path.join(pdir, "portfolio.config.yaml")) as f:
        cfg = yaml.safe_load(f)
    cfg["_dir"] = pdir
    cfg["_data"] = os.environ.get("OP_DATA_DIR", os.path.join(os.path.expanduser("~"), ".cache", "open-portfolio", os.path.basename(pdir)))
    os.makedirs(cfg["_data"], exist_ok=True)
    return cfg

def instruments(cfg):
    """all price series the engine needs: universe + reserve + benchmark, keyed by id"""
    out = {}
    for u in cfg["universe"]: out[u["id"]] = u
    r = cfg["reserve"]; out[r["id"]] = dict(r, role="reserve")
    b = cfg["benchmark"]; out["BENCH"] = dict(b, role="benchmark")
    return out
