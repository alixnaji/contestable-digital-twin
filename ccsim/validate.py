"""
ccsim.validate -- chronological hold-out validation of the BASELINE (as-is) simulation.

Protocol (declared before looking at the hold-out data):
  calibration  first  60% of the timeline  -> parameters estimated
  validation   next   20%                  -> structural adequacy check; model may be revised ONCE
  test         last   20%                  -> evaluated once, reported as-is
Simulation: single-station line, AS_IS policy, burn-in discarded, R replications, compared with the
real segment on daily output, failure count, repair durations and energy per good unit.
Acceptance thresholds are in Acceptance and must be fixed in the study protocol/pre-registration.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Dict
import numpy as np, pandas as pd
from scipy import stats
from .model import LineSim, LineParams
from .calibrate import calibrate, power_kw, DAY


@dataclass
class Acceptance:
    max_rel_err_output: float = 0.10      # |sim - real| / real, mean daily good output
    equivalence_margin: float = 0.10      # TOST margin (fraction of simulated mean)
    max_w1_over_mean: float = 0.15        # Wasserstein-1 distance of daily output / real mean
    pi_level: float = 0.90                # real failure count & energy/good inside sim 90% PI
    coverage_range: tuple = (0.80, 0.98)  # share of real daily outputs inside sim 90% PI
    max_rel_err_energy: float = 0.15      # energy per good unit


def split_segments(pieces, stops, fracs=(0.6, 0.2, 0.2)):
    t0, t1 = pieces.t_start_min.min(), pieces.t_start_min.max()
    b = [t0, t0 + fracs[0] * (t1 - t0), t0 + (fracs[0] + fracs[1]) * (t1 - t0), t1 + 1e-9]
    segs = {}
    for name, a, c in zip(["calibration", "validation", "test"], b[:-1], b[1:]):
        segs[name] = (pieces[(pieces.t_start_min >= a) & (pieces.t_start_min < c)].copy(),
                      stops[(stops.t_start_min >= a) & (stops.t_start_min < c)].copy(), (a, c))
    return segs


def real_summary(pieces, stops, meta, window) -> Dict[str, np.ndarray]:
    a, c = window; nd = int((c - a) // DAY)
    pieces = pieces.assign(day=((pieces.t_start_min - a) // DAY).astype(int))
    stops = stops.assign(day=((stops.t_start_min - a) // DAY).astype(int))
    good = pieces[pieces.defect == 0].groupby("day").size().reindex(range(nd), fill_value=0).values
    fail = stops[stops.kind == "failure"]
    p_run = pieces.mean_current_A.map(lambda i: power_kw(i, meta))
    e_run = (p_run * pieces.cycle_min / 60.0).groupby(pieces.day).sum().reindex(range(nd), fill_value=0).values
    p_idle = power_kw(meta.get("idle_current_A", 0.0), meta); p_dn = power_kw(meta.get("standby_current_A", 0.0), meta)
    e_stop = (stops.duration_min / 60.0 * p_dn).groupby(stops.day).sum().reindex(range(nd), fill_value=0).values
    busy = (pieces.cycle_min.groupby(pieces.day).sum().reindex(range(nd), fill_value=0).values +
            stops.duration_min.groupby(stops.day).sum().reindex(range(nd), fill_value=0).values)
    e_idle = np.maximum(0.0, DAY - busy) / 60.0 * p_idle
    energy = e_run + e_stop + e_idle
    return dict(daily_good=good[:nd], n_fail=int(len(fail)), repair=fail.duration_min.values,
                energy_per_good=float(energy[:nd].sum() / max(1, good[:nd].sum())), n_pieces=int(len(pieces)), n_days=nd)


def simulate_segment(lp: LineParams, asis_n, n_days: int, reps: int, seed: int, burn_in_days: int = 10):
    out = dict(daily_good=[], n_fail=[], repair=[], epg=[])
    for r in range(reps):
        sim = LineSim(lp, "AS_IS", seed=seed + r, horizon_min=(burn_in_days + n_days) * DAY, asis_pm_interval_pieces=asis_n)
        res = sim.run(); S = res["series"]
        cum = lambda col, d: S[24 * d - 1, col]
        g = np.array([cum(0, d + 1) - cum(0, d) for d in range(burn_in_days, burn_in_days + n_days)])
        out["daily_good"].append(g)
        out["n_fail"].append(cum(2, burn_in_days + n_days) - cum(2, burn_in_days))
        e = cum(4, burn_in_days + n_days) - cum(4, burn_in_days)
        out["epg"].append(e / max(1.0, g.sum()))
        out["repair"] += [d for (t, d, i) in res["fail_log"] if t >= burn_in_days * DAY]
    out["daily_good"] = np.concatenate(out["daily_good"]); out["repair"] = np.array(out["repair"])
    return {k: np.asarray(v) for k, v in out.items()}


def tost_one_sample(x: np.ndarray, mu0: float, delta: float):
    n = len(x); m, se = x.mean(), x.std(ddof=1) / np.sqrt(n)
    p_lo = 1 - stats.t.cdf((m - (mu0 - delta)) / se, n - 1)
    p_hi = stats.t.cdf((m - (mu0 + delta)) / se, n - 1)
    return float(max(p_lo, p_hi))


def validate_segment(real: Dict, sim: Dict, acc: Acceptance = Acceptance()) -> Dict:
    r, s = real["daily_good"].astype(float), sim["daily_good"].astype(float)
    rel = (s.mean() - r.mean()) / r.mean()
    p_tost = tost_one_sample(r, s.mean(), acc.equivalence_margin * s.mean()) if len(r) > 3 else float("nan")
    w1 = stats.wasserstein_distance(r, s) / r.mean()
    ks = stats.ks_2samp(r, s)
    lo, hi = np.percentile(s, [5, 95]); cover = float(np.mean((r >= lo) & (r <= hi)))
    fl, fh = np.percentile(sim["n_fail"], [5, 95])
    rep_ks = stats.ks_2samp(real["repair"], sim["repair"]) if len(real["repair"]) >= 5 and len(sim["repair"]) >= 5 else None
    el, eh = np.percentile(sim["epg"], [5, 95]); e_rel = (np.median(sim["epg"]) - real["energy_per_good"]) / real["energy_per_good"]
    checks = {
        "mean daily output within tolerance": abs(rel) <= acc.max_rel_err_output,
        "TOST equivalence of mean daily output": bool(p_tost < 0.05),
        "distribution of daily output (W1/mean)": w1 <= acc.max_w1_over_mean,
        "daily-output PI coverage in range": acc.coverage_range[0] <= cover <= acc.coverage_range[1],
        "real failure count inside sim 90% PI": bool(fl <= real["n_fail"] <= fh),
        "energy per good unit within tolerance": abs(e_rel) <= acc.max_rel_err_energy,
    }
    return dict(real_mean_daily=float(r.mean()), sim_mean_daily=float(s.mean()), rel_err_output=float(rel),
                tost_p=p_tost, w1_over_mean=float(w1), ks_stat=float(ks.statistic), pi_coverage=cover,
                real_failures=real["n_fail"], sim_failures_pi=[float(fl), float(fh)],
                repair_ks_stat=None if rep_ks is None else float(rep_ks.statistic),
                real_energy_per_good=real["energy_per_good"], sim_energy_per_good=float(np.median(sim["epg"])),
                rel_err_energy=float(e_rel), checks=checks, all_passed=bool(all(checks.values())))


def run_validation(pieces, stops, meta, reps: int = 200, seed: int = 9000, acc: Acceptance = Acceptance(), fracs=(0.6, 0.2, 0.2)):
    segs = split_segments(pieces, stops, fracs)
    p_cal, s_cal, _ = segs["calibration"]
    lp, asis_n, cal_report = calibrate(p_cal, s_cal, meta, n_stations=1)
    out = dict(calibration=cal_report, synthetic=bool(meta.get("synthetic", False)), segments={}, _plot={})
    for name in ["validation", "test"]:
        pc, sc, win = segs[name]
        real = real_summary(pc, sc, meta, win)
        sim = simulate_segment(lp, asis_n, real["n_days"], reps, seed)
        out["segments"][name] = validate_segment(real, sim, acc)
        out["_plot"][name] = (real, sim)
    out["lp"] = lp; out["asis_n"] = asis_n
    return out


def plot_validation(out, path):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 3, figsize=(13, 7))
    for row, name in enumerate(["validation", "test"]):
        real, sim = out["_plot"][name]
        a = ax[row, 0]; a.hist(sim["daily_good"], bins=25, density=True, alpha=.5, label="simulation")
        a.hist(real["daily_good"], bins=15, density=True, alpha=.5, label="real"); a.set_title(f"{name}: daily good output"); a.legend()
        a = ax[row, 1]; a.hist(sim["n_fail"], bins=15, alpha=.6, label="simulation"); a.axvline(real["n_fail"], color="k", ls="--", label="real")
        a.set_title(f"{name}: failures in segment"); a.legend()
        a = ax[row, 2]
        if len(real["repair"]) and len(sim["repair"]):
            a.hist(np.log10(sim["repair"]), bins=25, density=True, alpha=.5, label="simulation"); a.hist(np.log10(real["repair"]), bins=12, density=True, alpha=.5, label="real")
        a.set_title(f"{name}: log10 repair duration (min)"); a.legend()
    if out["synthetic"]:
        fig.suptitle("SYNTHETIC STAND-IN DATA - code check only, not a validation result", color="red")
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)
