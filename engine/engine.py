#!/usr/bin/env python3
"""Unified rule engine used for (1) the day-one allocation and (2) the 12-month HINDSIGHT comparison (NOT a track record).
Implements, for a design spec (v1 = previous, v2 = new): valuation dial per group (+benchmark-drawdown boost, clamp 50-95 %), reserve (XEON) cap + overflow
into the cheapest-valued instruments, monthly contributions, drop-buying tranches with vol-scaled triggers (quarterly refresh, fill at next close,
re-arm after unwind), caps (position/theme/group), trims (1.5x->1.25x; AI theme 1.35x->1.15x), costs 0.10 %
per risk-instrument trade (XEON trades free), TWR (chained) and XIRR, benchmark with identical flows.  Real data only (data/prices_*.csv, Shiller, Portfolio Lab).
Known simplifications (stated in the output): non-US regional percentiles are held constant at the 2026-11-30 reading for the whole window (no free monthly
history) = look-ahead for v2; rebalancing 'bands' are not simulated beyond the trim/cap rules; no taxes; unofficial Yahoo prices."""
import csv, json, os, sys, copy, bisect, subprocess, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
D = os.environ.get("OP_DATA_DIR", os.path.expanduser("~/.cache/open-portfolio/open-portfolio"))
import fetch_cape as fc
# ---------------------------------------------------------------- configuration (portfolios/<name>/portfolio.config.yaml)
import yaml
from config import load_portfolio
CFG = load_portfolio(os.environ.get("OP_PORTFOLIO") or "open-portfolio")
vj = {}
for u in CFG["universe"]: vj[u["id"]] = dict(symbol=u["yahoo_symbol"], currency=u["currency"])
vj[CFG["reserve"]["id"]] = dict(symbol=CFG["reserve"]["yahoo_symbol"], currency=CFG["reserve"]["currency"])
vj["BENCH"] = dict(symbol=CFG["benchmark"]["yahoo_symbol"], currency=CFG["benchmark"]["currency"])
V1_FILE = os.path.join(CFG["_dir"], "designs", "v1-previous.yaml")
V1_CFG = yaml.safe_load(open(V1_FILE)) if os.path.exists(V1_FILE) else None
if V1_CFG:
    for k, v in (V1_CFG.get("legacy_price_series") or {}).items(): vj[k] = dict(symbol=v["yahoo_symbol"], currency=v["currency"])
COST = CFG["costs"]["per_trade_risk_instruments"]
MA_DAYS = int((CFG.get("trend_filter") or {}).get("ma_days", 200))
_dl = CFG["dial"]
fc.BANDS = [(0 if n == 0 else _dl["bands"][n-1]["below"], b["below"], b["dial"]) for n, b in enumerate(_dl["bands"])]
fc.DD_BOOST = sorted([(b["at_least"], b["boost"]) for b in _dl["drawdown_boost"]], reverse=True)
fc.MIN_INV, fc.MAX_INV = _dl["min_invested"], _dl["max_invested"]
def _regional_percentiles():
    rp = os.path.join(D, "valuation", "regional", "regional_reading.json")
    if os.path.isfile(rp):
        return json.load(open(rp))["portfoliolab"]
    dial_p = 50.0
    dp = os.path.join(D, "valuation", "dial_reading.json")
    if os.path.isfile(dp):
        dial_p = float(json.load(open(dp)).get("percentile", 50))
    markets = {g.get("market") for g in CFG.get("dial", {}).get("groups", []) if g.get("market")}
    return {m: {"percentile": dial_p} for m in markets if m}


reg = _regional_percentiles()
def pl(name): return reg.get(name, {}).get("percentile", 50.0)

def load_px(i):
    f = os.path.join(D, f"prices_{vj[i]['symbol']}.csv")
    return {r[0]: float(r[1]) for r in list(csv.reader(open(f)))[1:]}
def yf(sym):
    f = os.path.join(D, f"fx_{sym.replace('=X','')}.csv")
    if not os.path.exists(f):
        from zoneinfo import ZoneInfo
        j = json.loads(subprocess.run(["curl", "-s", "-m", "40", "-A", "Mozilla/5.0", f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=2y&interval=1d"], capture_output=True, text=True).stdout)["chart"]["result"][0]
        rows = [(str(dt.datetime.fromtimestamp(t, ZoneInfo("Europe/Stockholm")).date()), c) for t, c in zip(j["timestamp"], j["indicators"]["quote"][0]["close"]) if c is not None]
        csv.writer(open(f, "w", newline="")).writerows([["date", "close"]] + rows)
    return {r[0]: float(r[1]) for r in list(csv.reader(open(f)))[1:]}

def I(id, w, cap, kind, theme, grp): return dict(id=id, w=w, cap=cap, kind=kind, theme=theme, grp=grp)

def design_from_config(cfg, name=None):
    inst, ovf = [], []
    for u in cfg["universe"]:
        if u["role"] == "overflow": ovf.append(dict(id=u["id"], grp=u["valuation_group"], cap=u["cap"]))
        else: inst.append(I(u["id"], u["weight"], u["cap"], "core" if u["role"] == "core" else "sat", u["theme"] if u["role"] == "satellite" else None, u["valuation_group"]))
    gcaps = [(g["members"] if g["members"] != "SATELLITES" else "SAT", g["cap"]) for g in cfg["group_caps"]]
    groups = cfg["dial"]["groups"]
    def grp_pct(us):
        out = {"US": us}
        for g, spec in groups.items():
            if spec["source"] == "portfoliolab": out[g] = pl(spec["market"])
        return out
    d = dict(name=name or cfg["portfolio"]["name"], mix_total=sum(x["w"] for x in inst), xeon_cap=cfg["reserve"]["cap"], inst=inst, overflow=ovf,
             theme_caps=dict(cfg["theme_caps"]), group_caps=gcaps, grp_pct=grp_pct, ai_theme=cfg["profit_taking"]["ai_theme"], overflow_eligible_below=cfg["overflow"]["eligible_below_percentile"])
    fz = cfg["fear_tranche"]
    if fz.get("enabled"): d["fear"] = dict(levels=[(l["vix_at_least"], l["size"]) for l in fz["levels"]], unwind_below=fz["unwind_below"], exclude=fz.get("exclude_themes", []))
    rb = cfg["rebalancing"]
    d["rebal"] = dict(members=rb["members"], cal_band=rb["calendar_band"], mon_band=rb["monthly_band"])
    return d

def design_v1():
    c = V1_CFG
    d = dict(name=c["name"], mix_total=c["mix_total"], xeon_cap=c["xeon_cap"], overflow=[], ai_theme=None,
             inst=[I(x["id"], x["w"], x["cap"], x["kind"], x["theme"], x["grp"]) for x in c["inst"]],
             theme_caps=dict(c["theme_caps"]), group_caps=[(g["members"], g["cap"]) for g in c["group_caps"]], grp_pct=lambda us: {"US": us})
    return d

V3 = design_from_config(CFG, "b) new version v2.1 (config)")
V2 = copy.deepcopy(V3); V2["name"] = "b) v2 without edge additions"; V2["fear"] = None; V2["rebal"] = None
V2["inst"] = [x for x in V2["inst"] if x["id"] not in ("VVSM", "GRID", "VPN", "NUKL")] + [I("VVSM",15,.20,"sat","AI","US"), I("GRID",7,.10,"sat","AI","US"), I("VPN",4,.06,"sat","AI","US")]
V1 = design_v1() if V1_CFG else None
OVERFLOW_ELIGIBLE_BELOW = CFG["overflow"]["eligible_below_percentile"]
PT = CFG["profit_taking"]; AI_TRIM_HI, AI_TRIM_LO = PT["ai_trim_above"], PT["ai_trim_to"]
TRIM_HI, TRIM_LO = PT["trim_above"], PT["trim_to"]
DB = CFG["drop_buying"]; TR_LEVELS = [(t["level"], t["size"]) for t in DB["tranches"]]; REARM = DB["rearm_at"]

class Env:
    def __init__(self, ids):
        self.P = {i: load_px(i) for i in ids}
        self.ccy = {i: vj[i]["currency"] for i in ids}
        self.fxe, self.fxu = yf("EURSEK=X"), yf("USDSEK=X")
        self.sorted = {i: sorted(self.P[i]) for i in ids}
        self.US_pct, self.cape_month = self._us()
        self.vix = {}
        import datetime as _d
        for r in list(csv.reader(open(os.path.join(D, "fear", "VIX_History.csv"))))[1:]:
            m, dd, y = r[0].split("/"); self.vix[f"{y}-{m}-{dd}"] = float(r[4])
        self.vix_dates = sorted(self.vix)
    def _us(self):
        rows = fc.load(); ps = fc.percentile_series(rows); return ps, None
    def us_pct(self, d):
        def add(m, n):
            y, mo = int(m[:4]), int(m[5:]); t = y*12+mo-1+n; return f"{t//12}-{t%12+1:02d}"
        m = add(d[:7], -2)
        while m not in self.US_pct: m = add(m, -1)
        return self.US_pct[m], m
    def fx(self, ccy, d):
        s = self.fxu if ccy == "USD" else self.fxe
        if d in s: return s[d]
        k = sorted(s); j = bisect.bisect_right(k, d) - 1; return s[k[j]]
    def vix_at(self, d):
        j = bisect.bisect_right(self.vix_dates, d) - 1; return self.vix[self.vix_dates[j]]
    def vix_max_since(self, d0, d):
        j0 = bisect.bisect_right(self.vix_dates, d0); j1 = bisect.bisect_right(self.vix_dates, d)
        return max([self.vix[x] for x in self.vix_dates[j0:j1]] or [self.vix_at(d)])
    def sek(self, i, d): return self.P[i][d] * self.fx(self.ccy[i], d)
    def hist(self, i, d, n):
        k = self.sorted[i]; j = bisect.bisect_right(k, d); return [self.P[i][x] for x in k[max(0, j-n):j]]

def vol(c):
    import math, statistics
    r = [math.log(c[j]/c[j-1]) for j in range(1, len(c))]; return statistics.stdev(r) * math.sqrt(252)
def clampf(x, lo, hi): return max(lo, min(hi, x))

def xirr(cfs):
    t0 = cfs[0][0]
    f = lambda r: sum(cf / (1 + r) ** ((d - t0).days / 365.0) for d, cf in cfs)
    lo, hi = -0.99, 20.0
    for _ in range(300):
        mid = (lo + hi) / 2
        if f(mid) > 0: lo = mid
        else: hi = mid
    return (lo + hi) / 2


def run(design, env, start, end, contrib=10_000.0, launch=1_000_000.0, verbose_trades=False, park_contributions=False, rebal_full=False, trend=None, want_daily=False):
    """trend variants (official since v2.2 = B; configurable via `trend_filter`):  A = no trend filter (v2.1);  B = T2/T3 and fear tranche need price > 200-day average (T1 always buys; otherwise they wait);
    C = every tranche/fear buy needs price > 200-day average, and satellite money in dial deployments/launch below its 200-day average is redirected to the core funds (the v2.0 rule);
    D = like B but with the 50-day average.  Default (trend=None): `trend_filter` section of the portfolio config (variant applied only if enabled: true; official v2.1 = none)."""
    if trend is None:
        _tf = CFG.get("trend_filter", {}) or {}; trend = _tf.get("variant", "A") if _tf.get("enabled") else "A"
    ids = [x["id"] for x in design["inst"]] + [o["id"] for o in design["overflow"]]
    byid = {x["id"]: x for x in design["inst"]}; ovf = {o["id"]: o for o in design["overflow"]}
    dates = sorted(d for d in env.P["BENCH"] if start <= d <= end and all(d in env.P[i] for i in ids + ["XEON"]))
    first_of_month = lambda k: k == 0 or dates[k][:7] != dates[k-1][:7]
    units = {i: 0.0 for i in ids + ["XEON"]}; fear_units = {i: {} for i in byid}; f_fired = set(); tr_units = {i: {} for i in byid}; fired = {i: set() for i in byid}
    trig = {}; T = {}; Xt = 0.0; I_app = None; pend = []; trades = []; log = []
    fear_wait = {}; daily = []
    def above(i, d, n):
        h = env.hist(i, d, n); return len(h) < n or h[-1] > sum(h) / len(h)
    def tranche_allowed(i, lv, d):
        if trend == "A": return True
        if trend == "B": return lv == 0 or above(i, d, MA_DAYS)
        if trend == "C": return above(i, d, MA_DAYS)
        if trend == "D": return lv == 0 or above(i, d, 50)
    def fear_allowed(i, d):
        if trend == "A": return True
        return above(i, d, 50 if trend == "D" else MA_DAYS)
    sat_ids = [x["id"] for x in design["inst"] if x["kind"] == "sat"]
    def val(i, d): return units[i] * env.sek(i, d)
    def nav(d): return sum(val(i, d) for i in units)
    def cost_of(i): return 0.0 if i == "XEON" else COST
    def buy(i, amt, d, rule):   # amt = cash out (SEK); cash comes from XEON units
        if amt <= 1: return 0.0
        units[i] += amt * (1 - cost_of(i)) / env.sek(i, d); trades.append((d, "BUY", i, round(amt), rule)); return amt
    def sell(i, amt, d, rule):  # amt = gross sale (SEK); returns net proceeds
        amt = min(amt, val(i, d))
        if amt <= 1: return 0.0
        units[i] -= amt / env.sek(i, d); trades.append((d, "SELL", i, round(amt), rule)); return amt * (1 - cost_of(i))
    def to_xeon(net, d): units["XEON"] += net / env.sek("XEON", d)
    def from_xeon(amt, d):
        amt = min(amt, val("XEON", d)); units["XEON"] -= amt / env.sek("XEON", d); return amt
    def pct_us(d): return env.us_pct(d)
    def headroom(i, d, nv):
        x = byid[i]; h = x["cap"] * nv - val(i, d)
        if x["theme"] and x["theme"] in design["theme_caps"]:
            h = min(h, design["theme_caps"][x["theme"]] * nv - sum(val(j, d) for j, y in byid.items() if y["theme"] == x["theme"]))
        for ids_, cap in design["group_caps"]:
            mem = sat_ids if ids_ == "SAT" else ids_
            if i in mem: h = min(h, cap * nv - sum(val(j, d) for j in mem))
        return max(0.0, h)
    def refresh_triggers(d):
        bv = vol(env.hist("BENCH", d, 253)); 
        for i in byid:
            trig[i] = clampf(DB["base_drop"] * vol(env.hist(i, d, 253)) / bv, DB["trigger_floor"], DB["trigger_cap"])
    def dd_of(i, d):
        h = env.hist(i, d, 252); return 1 - h[-1] / max(h)
    def dial(d):
        us, m = pct_us(d); gp = design["grp_pct"](us)
        bh = env.hist("BENCH", d, 252); bdd = 1 - bh[-1] / max(bh)
        dg = {g: fc.dial_base(p) for g, p in gp.items()}
        mt = design["mix_total"]
        fixed = sum(x["w"] for x in design["inst"] if x["grp"] is None) / mt
        dial_sum = sum(x["w"] / mt * dg[x["grp"]] for x in design["inst"] if x["grp"] is not None)
        Iraw = fixed + dial_sum
        Inew = clampf(Iraw + fc.dd_boost(bdd), fc.MIN_INV, fc.MAX_INV)
        return Inew, dg, gp, bdd, fixed, dial_sum, us, m
    def set_targets(d, Inew, dg, gp, fixed, dial_sum):
        nonlocal T, Xt, I_app
        mt = design["mix_total"]; s = (Inew - fixed) / dial_sum if dial_sum > 0 else 1.0
        T = {}
        for x in design["inst"]:
            T[x["id"]] = x["w"] / mt if x["grp"] is None else x["w"] / mt * dg[x["grp"]] * s
        Ucash = 1 - Inew; Xt = min(Ucash, design["xeon_cap"]); O = Ucash - Xt
        for o in ovf: T[o] = 0.0
        elig = [(o, gp[ovf[o]["grp"]]) for o in ovf if gp[ovf[o]["grp"]] < OVERFLOW_ELIGIBLE_BELOW]
        rem = O; act = dict(elig)
        while rem > 1e-9 and act:                      # water-filling, weights ∝ (60 − percentile), respecting caps
            tw = sum(OVERFLOW_ELIGIBLE_BELOW - p for p in act.values()); done = True
            for o, p in list(act.items()):
                add = rem * (OVERFLOW_ELIGIBLE_BELOW - p) / tw
                room = ovf[o]["cap"] - T[o]
                if add >= room - 1e-12: T[o] += room; rem -= room; del act[o]; done = False; break
            if done:
                for o, p in act.items(): T[o] += rem * (OVERFLOW_ELIGIBLE_BELOW - p) / tw
                rem = 0; break
        Xt += rem                                       # nothing eligible / all capped -> stays in reserve above 20 %
        I_app = Inew
    def powder_ok(d, level):
        nv = nav(d); U = 1 - I_app
        P = (val("XEON", d) + sum(val(o, d) for o in ovf)) / nv
        floor = max(CFG["reserve"]["powder_floor_min"], U - CFG["reserve"]["powder_floor_offset"])
        return P, floor
    def spendable_xeon(d, excess_only):
        nv = nav(d); return max(0.0, val("XEON", d) - (Xt * nv if excess_only else 0.0))
    def fund(amount, d, rule, excess_only):
        """make `amount` of cash available: use XEON first; sell overflow only for the shortfall. returns amount actually available."""
        nv = nav(d); x_avail = spendable_xeon(d, excess_only)
        if x_avail >= amount: return amount
        # sell overflow (highest-percentile first) to cover shortfall
        need = amount - x_avail
        for o in sorted(ovf, key=lambda o: -env.grp_p[ovf[o]["grp"]]):
            if need <= 1: break
            held = val(o, d) - (T[o] * nv if excess_only else 0.0)
            if excess_only is False and dd_of_safe(o, d): continue
            if held > 1:
                net = sell(o, min(held, need / (1 - COST)), d, rule); to_xeon(net, d); need -= net
        return min(amount, spendable_xeon(d, excess_only))
    def dd_of_safe(o, d):      # an overflow instrument that itself sits at/below its own trigger is not sold to fund tranches
        t = clampf(DB["base_drop"] * vol(env.hist(o, d, 253)) / vol(env.hist("BENCH", d, 253)), DB["trigger_floor"], DB["trigger_cap"]); return dd_of(o, d) >= t
    def invested_share_frac(d):
        nv = nav(d)
        return (nv - val("XEON", d)) / nv if nv > 1 else 0.0

    def valuation_brake_on(d):
        vb = CFG.get("valuation_brake") or {}
        if not vb.get("enabled"):
            return False
        if I_app is None:
            return False
        return invested_share_frac(d) > I_app + 1e-9

    def execute_tranche(i, k, d, nv, rule="T%d"):
        mult, share = TR_LEVELS[k]; P, floor = powder_ok(d, k)
        size = share * T[i] * nv
        if valuation_brake_on(d):
            size *= 0.5
        if P <= 1e-9: return
        if P < floor:
            if k == 2: return
            size *= 0.5
        size = min(size, headroom(i, d, nv))
        size = min(size, (val("XEON", d) + sum(val(o, d) for o in ovf)) )
        if size <= 1: return
        got = fund(size, d, "tranche-funding", False); size = min(size, got)
        if size <= 1: return
        from_xeon(size, d); n0 = units[i]; buy(i, size, d, f"T{k+1}"); tr_units[i][k] = tr_units[i].get(k, 0) + (units[i] - n0)
    def do_trims(d):
        nv = nav(d)
        for i, x in byid.items():           # hard cap (also daily) handled by caller; here 1.5x -> 1.25x on the base position (tranche units excluded)
            base = val(i, d) - (sum(tr_units[i].values()) + sum(fear_units[i].values())) * env.sek(i, d)
            if x["theme"] == design["ai_theme"] and design["ai_theme"]: continue
            if T[i] > 0 and base > TRIM_HI * T[i] * nv:
                net = sell(i, base - TRIM_LO * T[i] * nv, d, "trim 1.5x->1.25x"); to_xeon(net, d)
        if design["ai_theme"]:
            ai = [i for i, x in byid.items() if x["theme"] == design["ai_theme"]]
            base = {i: val(i, d) - (sum(tr_units[i].values()) + sum(fear_units[i].values())) * env.sek(i, d) for i in ai}
            Tt = sum(T[i] for i in ai) * nv
            if Tt > 0 and sum(base.values()) > AI_TRIM_HI * Tt:
                f = (sum(base.values()) - AI_TRIM_LO * Tt) / sum(base.values())
                for i in ai:
                    net = sell(i, base[i] * f, d, "AI-theme trim 1.35x->1.15x"); to_xeon(net, d)
    def cap_trims(d):
        nv = nav(d)
        for i, x in byid.items():
            over = val(i, d) - x["cap"] * nv
            if over > 1: net = sell(i, over, d, "hard cap"); to_xeon(net, d)
        for th, cp in design["theme_caps"].items():
            mem = [i for i, x in byid.items() if x["theme"] == th]
            tot = sum(val(i, d) for i in mem)
            if tot > cp * nv + 1:
                for i in mem: net = sell(i, val(i, d) * (tot - cp * nv) / tot, d, "theme cap"); to_xeon(net, d)
    def execute_fear(lvl, d, only=None):
        fz = design["fear"]; share = fz["levels"][lvl][1]; nv = nav(d); P, floor = powder_ok(d, 0)
        for i, x in byid.items():
            if only is not None and i != only: continue
            if x["theme"] in fz.get("exclude", ["BTC", "GOLD"]): continue       # equity-fear tranche: only equity-like instruments
            if not fear_allowed(i, d): fear_wait.setdefault(lvl, set()).add(i); continue
            if P <= 1e-9: return
            size = share * T[i] * nv
            if P < floor: size *= 0.5
            size = min(size, headroom(i, d, nv), val("XEON", d) + sum(val(o, d) for o in ovf))
            if size <= 1: continue
            got = fund(size, d, "fear-funding", False); size = min(size, got)
            if size <= 1: continue
            from_xeon(size, d); n0 = units[i]; buy(i, size, d, f"F{lvl+1}"); fear_units[i][lvl] = fear_units[i].get(lvl, 0) + (units[i] - n0)
    def rebal_excess_to_short(d, band):
        """v2.1: if the basket rebalance leaves a member still underweight (no winner's proceeds were available), use XEON ABOVE its target
        (parked contributions) to top it up. Only XEON is used (overflow is not sold for rebalancing)."""
        rb = design["rebal"]; nv = nav(d); ex = spendable_xeon(d, True)
        if ex <= 1: return
        short = {}
        for m, lst in rb["members"].items():
            lst = [i for i in lst if i in byid]
            base = sum(val(i, d) - (sum(tr_units[i].values()) + sum(fear_units[i].values())) * env.sek(i, d) for i in lst)
            Tm = sum(T[i] for i in lst) * nv
            if Tm > 0 and base < (1 - band) * Tm: short[m] = ([i for i in lst], Tm - base)
        tot = sum(v[1] for v in short.values())
        if tot <= 1: return
        f = min(1.0, ex / tot)
        for m, (lst, sh) in short.items():
            Tl = sum(T[i] for i in lst)
            for i in lst:
                a = min(sh * f * T[i] / Tl, headroom(i, d, nv), val("XEON", d))
                if a > 1: from_xeon(a, d); buy(i, a, d, f"rebalance buy from reserve ({m})")
    def rebalance(d, band):
        rb = design["rebal"]; nv = nav(d); mem = {}
        for m, lst in rb["members"].items():
            lst = [i for i in lst if i in byid]
            base = {i: val(i, d) - (sum(tr_units[i].values()) + sum(fear_units[i].values())) * env.sek(i, d) for i in lst}
            mem[m] = (lst, base, sum(T[i] for i in lst) * nv)
        raised = 0.0
        for m, (lst, base, Tm) in mem.items():
            b = sum(base.values())
            if Tm > 0 and b > (1 + band) * Tm and (b - Tm) > 0.001 * nv:
                ex = b - Tm
                for i in lst:
                    if b > 0: raised += sell(i, ex * base[i] / b, d, f"rebalance sell ({m})")
        if raised <= 1: return
        to_xeon(raised, d)
        short = {m: Tm - sum(base.values()) for m, (lst, base, Tm) in mem.items() if Tm > 0 and sum(base.values()) < (1 - band) * Tm}
        tot = sum(short.values())
        if tot <= 1: return
        f = min(1.0, raised / tot)
        for m, sh in short.items():
            lst = mem[m][0]; Tl = sum(T[i] for i in lst)
            for i in lst:
                a = min(sh * f * T[i] / Tl, headroom(i, d, nv), val("XEON", d))
                if a > 1: from_xeon(a, d); buy(i, a, d, f"rebalance buy ({m})")
    def deploy(d, fill_overflow=True):
        nv = nav(d); P, floor = powder_ok(d, 0)
        if P < floor: return                      # red zone: no dial deployments
        gaps = {i: max(0.0, T[i] * nv - val(i, d)) for i in byid}
        redirect = 0.0   # (v2.1 / variant A: no trend filter)
        core = [i for i, x in byid.items() if x["kind"] == "core"]
        if trend == "C":
            for i, x in byid.items():
                if x["kind"] == "sat" and gaps[i] > 0 and not above(i, d, MA_DAYS): redirect += gaps[i]; gaps[i] = 0.0
        tot = sum(gaps.values()) + redirect
        funds = fund(min(tot, 1e18), d, "dial-deployment", True) if tot > 1 else 0.0
        # (fund() returns spendable amount, never above `amount`)
        scale = min(1.0, funds / tot) if tot > 0 else 0
        if redirect > 0 and core:
            cg = {i: max(0.0, T[i] * nv - val(i, d)) for i in core}; tc = sum(cg.values())
            for i in core: gaps[i] += redirect * (cg[i] / tc if tc > 0 else T[i] / sum(T[j] for j in core))
        for i in byid:
            a = gaps[i] * scale
            a = min(a, headroom(i, d, nv))
            if a > 1: from_xeon(a, d); buy(i, a, d, "dial/contribution")
        if fill_overflow: fill_ovf(d)
    def fill_ovf(d):
        nv = nav(d)
        og = {o: max(0.0, T[o] * nv - val(o, d)) for o in ovf}
        ex = spendable_xeon(d, True); tg = sum(og.values())
        if tg > 1 and ex > 1:
            f = min(1.0, ex / tg)
            for o, g in og.items():
                a = g * f
                if a > 1: from_xeon(a, d); buy(o, a, d, "overflow")
    res_days = []; twr = 1.0; prev_post = None; cfs = []; contrib_dates = []
    bench_units = 0.0; btwr = 1.0; bprev = None; bcfs = []
    ts_peak = {"p": 1.0, "b": 1.0}; mdd = {"p": 0.0, "b": 0.0}; idxp = 1.0; idxb = 1.0
    env.grp_p = {}
    quarter_first = lambda k: first_of_month(k) and dates[k][5:7] in ("01", "04", "07", "10")
    for k, d in enumerate(dates):
        # pre-trade value
        E = nav(d); EB = bench_units * env.sek("BENCH", d)
        cf = launch if k == 0 else (contrib if first_of_month(k) else 0.0)
        if cf:
            to_xeon(cf, d); cfs.append((dt.date.fromisoformat(d), cf))
            bench_units += cf * (1 - COST) / env.sek("BENCH", d)
            if k > 0: contrib_dates.append(d)
        # pending orders from yesterday (fill at today's close)
        carry = []
        for lvl_, ws in list(fear_wait.items()):          # fear tranches that waited for the trend condition
            if lvl_ not in f_fired: fear_wait.pop(lvl_); continue
            for j in list(ws):
                if fear_allowed(j, d): ws.discard(j); execute_fear(lvl_, d, only=j)
        for kind, i, lvl in pend:
            nvv = nav(d)
            if kind == "T":
                if lvl not in fired[i]: continue
                if not tranche_allowed(i, lvl, d): carry.append((kind, i, lvl)); continue
                execute_tranche(i, lvl, d, nvv)
            elif kind == "F": execute_fear(lvl, d)
            elif kind == "FU":
                for j in byid:
                    q = sum(fear_units[j].values())
                    if q > 0: net = sell(j, q * env.sek(j, d), d, "fear unwind"); to_xeon(net, d)
                    fear_units[j] = {}
                f_fired.clear(); fear_wait.clear()
            elif kind == "U":
                if tr_units[i]:
                    q = sum(tr_units[i].values()); net = sell(i, q * env.sek(i, d), d, "tranche unwind"); to_xeon(net, d); tr_units[i] = {}
                fired[i] = set()
        carry = [c for c in carry if c[2] in fired[c[1]]]
        pend = carry
        if k == 0 or quarter_first(k): refresh_triggers(d)
        us, m = pct_us(d); env.grp_p = design["grp_pct"](us)
        dial_rose = False
        if k == 0 or first_of_month(k):
            Inew, dg, gp, bdd, fixed, dial_sum, us, m = dial(d)
            if I_app is None or abs(Inew - I_app) >= CFG["dial"]["min_change_to_act"] - 1e-12:
                dial_rose = I_app is not None and Inew > I_app
                set_targets(d, Inew, dg, gp, fixed, dial_sum)
            do_trims(d)
            if k == 0: deploy(d, fill_overflow=False)
            elif dial_rose or not park_contributions: deploy(d, fill_overflow=True)
            if design.get("rebal") and k > 0:
                band = design["rebal"]["cal_band"] if quarter_first(k) else design["rebal"]["mon_band"]
                rebalance(d, band)
                if rebal_full: rebal_excess_to_short(d, band)
        cap_trims(d)
        # signals after the close -> executed at next close (launch day: executed immediately, 'already crossed')
        sig = []
        for i in byid:
            dd = dd_of(i, d)
            if dd <= REARM * trig[i] and (tr_units[i] or fired[i]): sig.append(("U", i, None)); continue
            for lv, (mult, share) in enumerate(TR_LEVELS):
                if lv not in fired[i] and dd >= mult * trig[i]: sig.append(("T", i, lv)); fired[i].add(lv)
        if design.get("fear"):
            v = env.vix_at(d); vmax = env.vix_max_since(dates[k-1], d) if k > 0 else v; fz = design["fear"]
            if v < fz["unwind_below"] and (f_fired or any(fear_units[j] for j in byid)): sig.append(("FU", None, None))
            else:
                for lv, (th, sh) in enumerate(fz["levels"]):
                    if lv not in f_fired and vmax >= th: sig.append(("F", None, lv)); f_fired.add(lv)
        if k == 0:
            for kind, i, lv in sig:
                if kind == "T":
                    if tranche_allowed(i, lv, d): execute_tranche(i, lv, d, nav(d))
                    else: pend.append((kind, i, lv))
                elif kind == "F": execute_fear(lv, d)
            fill_ovf(d)
        else: pend = pend + sig
        assert units['XEON'] > -1e-6 and all(u > -1e-9 for u in units.values()), (d, units)
        post = nav(d); PB = bench_units * env.sek("BENCH", d)
        if k == 0:
            f = post / cf; fb = PB / cf
        else:
            f = (post - cf) / prev_post; fb = (PB - cf) / bprev
        twr *= f; btwr *= fb; idxp *= f; idxb *= fb
        for key, ix in (("p", idxp), ("b", idxb)):
            ts_peak[key] = max(ts_peak[key], ix); mdd[key] = min(mdd[key], ix / ts_peak[key] - 1)
        prev_post, bprev = post, PB
        res_days.append((d, post, PB))
        if want_daily: daily.append((d, f - 1, fb - 1))
    last = dates[-1]; nvf = nav(last)
    snap = {i: dict(sek=round(val(i, last)), pct=round(100 * val(i, last) / nvf, 2)) for i in units}
    eq = 1 - val("XEON", last) / nvf
    tot_in = sum(c for _, c in cfs)
    xp = xirr([(a, -b) for a, b in cfs] + [(dt.date.fromisoformat(last), nvf)]); xb = xirr([(a, -b) for a, b in cfs] + [(dt.date.fromisoformat(last), bench_units * env.sek("BENCH", last))])
    out = dict(design=design["name"], window=[dates[0], last], n_days=len(dates), contributions_made=len(contrib_dates), total_contributed_sek=tot_in,
               end_value_sek=round(nvf), bench_end_value_sek=round(bench_units * env.sek("BENCH", last)), twr=twr - 1, bench_twr=btwr - 1, xirr=xp, bench_xirr=xb,
               max_drawdown_portfolio=mdd["p"], max_drawdown_benchmark=mdd["b"], risk_asset_share_end=eq, final_weights=snap,
               n_trades=len(trades), targets_last={i: round(v, 4) for i, v in T.items()}, xeon_target=round(Xt, 4), I_applied=round(I_app, 4),
               triggers={i: round(v, 4) for i, v in trig.items()})
    if want_daily: out['daily'] = daily
    out['trend_variant'] = trend
    out['pending_trend_tranches'] = [dict(id=i, level="T%d" % (lv + 1)) for kind, i, lv in pend if kind == "T"]
    out['pending_trend_fear'] = {str(k + 1): sorted(v) for k, v in fear_wait.items() if v}
    return out, trades, dates
