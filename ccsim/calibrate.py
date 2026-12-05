"""
ccsim.calibrate -- estimate LineParams from a canonical event log (chronological calibration segment).
Every estimate that is not identified by the data is listed in report['assumptions'].
"""
from __future__ import annotations
import math
from typing import Optional, Tuple
import numpy as np
import pandas as pd
from scipy import optimize
from .model import LineParams

DAY = 1440.0


def power_kw(current_A: float, meta: dict) -> float:
    k = math.sqrt(3.0) if meta.get("three_phase", True) else 1.0
    return k * meta["voltage_V"] * current_A * meta["power_factor"] / 1000.0


def fit_weibull_censored(x: np.ndarray, event: np.ndarray) -> Tuple[float, float]:
    """MLE of Weibull(shape k, scale lam) with right-censoring (event=1 failure, 0 censored)."""
    x = np.asarray(x, float); ev = np.asarray(event, bool)
    def nll(p):
        k, lam = math.exp(p[0]), math.exp(p[1])
        z = (x / lam) ** k
        ll = np.sum(ev * (math.log(k) - math.log(lam) + (k - 1) * (np.log(x) - math.log(lam)))) - np.sum(z)
        return -ll
    m = max(np.mean(x), 1e-6)
    res = optimize.minimize(nll, [math.log(2.0), math.log(m)], method="Nelder-Mead")
    return math.exp(res.x[0]), math.exp(res.x[1])


def _classes(pieces: pd.DataFrame, meta: dict, n_classes: int = 3):
    g = pieces.groupby("product_type").agg(n=("cycle_min", "size"), c=("cycle_min", "mean"),
                                           s=("cycle_min", "std"), i=("mean_current_A", "mean")).sort_values("c")
    share = g["n"].cumsum() / g["n"].sum()
    g["cls"] = np.minimum((share - 1e-9) * n_classes, n_classes - 1e-9).astype(int)
    return g


def calibrate(pieces: pd.DataFrame, stops: pd.DataFrame, meta: dict, n_stations: int = 1,
              buffer_cap: int = 5, wear_noise_cv: float = 0.25, base_lp: Optional[LineParams] = None):
    lp = base_lp or LineParams()
    A = []  # assumptions not identified by the data
    pieces = pieces.sort_values("t_start_min").reset_index(drop=True)
    days = (pieces.t_start_min.max() - pieces.t_start_min.min()) / DAY
    # --- product classes (cycle time, power); wear factor is an assumption
    g = _classes(pieces, meta)
    tot = g["n"].sum(); c_all = (g["c"] * g["n"]).sum() / tot; i_all = (g["i"] * g["n"]).sum() / tot
    mix = []
    for _, cl in g.groupby("cls"):
        n = cl["n"].sum(); cm = (cl["c"] * cl["n"]).sum() / n
        cv = float(np.sqrt((((cl["s"] / cl["c"]) ** 2) * cl["n"]).sum() / n))
        wf = cm / c_all
        pf = ((cl["i"] * cl["n"]).sum() / n) / i_all
        mix.append((n / tot, cm, cv, wf, pf))
    A.append("wear factor per product class assumed proportional to its mean cycle time")
    wbar = sum(m[0] * m[3] for m in mix)
    # --- failure process: life in wear units between renewals (failure or PM), PM-ended spells censored
    fails = stops[stops.kind == "failure"].t_start_min.values; pms = stops[stops.kind == "pm"].t_start_min.values
    ren = np.sort(np.concatenate([fails, pms])); kind = np.array(["f"] * len(fails) + ["p"] * len(pms))[np.argsort(np.concatenate([fails, pms]))]
    cls_of = pieces.product_type.map(g["cls"]).values
    wf_piece = np.array([mix[c][3] for c in cls_of]); cum = np.concatenate([[0.0], np.cumsum(wf_piece)])
    idx = np.searchsorted(pieces.t_start_min.values, ren)
    life, ev = [], []
    for j in range(1, len(ren)):                       # first spell is left-truncated: skipped
        life.append(cum[idx[j]] - cum[idx[j - 1]]); ev.append(kind[j] == "f")
    life.append(cum[-1] - cum[idx[-1]] if len(ren) else cum[-1]); ev.append(False)  # final spell censored
    life, ev = np.array(life), np.array(ev)
    ok = life > 0
    if ev[ok].sum() >= 5:
        k, lam = fit_weibull_censored(life[ok], ev[ok])
        mean_life = lam * math.gamma(1 + 1 / k)
    else:
        k, mean_life = lp.weibull_shape, lp.mean_life_pieces
        A.append("too few failures to fit the life distribution; defaults retained")
    # --- repair and PM durations
    def lognorm_stats(x, default_mean, default_cv, label):
        x = np.asarray(x, float)
        if len(x) >= 5:
            return float(x.mean()), float(x.std(ddof=1) / x.mean())
        A.append(f"too few {label} stops; default duration retained"); return default_mean, default_cv
    rep_m, rep_cv = lognorm_stats(stops[stops.kind == "failure"].duration_min, lp.repair_mean_min, lp.repair_cv, "failure")
    pm_m, pm_cv = lognorm_stats(stops[stops.kind == "pm"].duration_min, lp.pm_mean_min, lp.pm_cv, "pm")
    asis_n = None   # calendar PM trigger = pieces since the previous renewal (failure or PM) at each PM
    pm_spells = [idx[j] - idx[j - 1] for j in range(1, len(ren)) if kind[j] == "p"]
    if len(pm_spells) >= 3:
        asis_n = int(np.median(pm_spells))
    # --- scrap: observed defect rate minus failure-piece losses minus assumed wear term
    p_def = float(pieces.defect.mean()); fail_per_piece = len(fails) / len(pieces)
    scrap_wear = lp.scrap_wear
    scrap_base = max(0.0005, p_def - fail_per_piece - scrap_wear * 0.3)
    A.append("wear-related scrap term (scrap_wear) and E[h^2]=0.3 are assumed; only total defect rate is identified")
    # --- power (kW) from current, voltage, power factor
    p_run = power_kw(i_all, meta)
    p_idle = power_kw(meta["idle_current_A"], meta) if "idle_current_A" in meta else 0.3 * p_run
    p_down = power_kw(meta["standby_current_A"], meta) if "standby_current_A" in meta else 0.1 * p_run
    if "idle_current_A" not in meta or "standby_current_A" not in meta:
        A.append("idle/standby power not measured; set to 30% / 10% of run power")
    A.append("electric power derived from phase current, nominal voltage and constant power factor (proxy for the monitored load only)")
    good_per_day = float((pieces.defect == 0).sum() / days)
    lp2 = LineParams(n_stations=n_stations, buffer_cap=buffer_cap, station_speed=(1.0,),
                     product_mix=tuple(mix), weibull_shape=k, mean_life_pieces=mean_life,
                     wear_noise_cv=wear_noise_cv, repair_mean_min=rep_m, repair_cv=rep_cv,
                     pm_mean_min=pm_m, pm_cv=pm_cv, scrap_base=scrap_base, scrap_wear=scrap_wear,
                     p_run_kw=p_run, p_idle_kw=p_idle, p_down_kw=p_down, p_pm_kw=1.5 * p_down,
                     demand_per_day=good_per_day)
    # product_mix power factors are relative to p_run (which is the overall-average run power)
    report = dict(n_pieces=int(len(pieces)), days=float(days), n_failures=int(len(fails)), n_pm=int(len(pms)),
                  weibull_shape=k, mean_life_wear_units=mean_life, repair_mean_min=rep_m, repair_cv=rep_cv,
                  pm_mean_min=pm_m, asis_pm_interval_pieces=asis_n, defect_rate=p_def,
                  p_run_kw=p_run, p_idle_kw=p_idle, p_down_kw=p_down, mean_wear_factor=wbar,
                  assumptions=A)
    return lp2, asis_n, report
