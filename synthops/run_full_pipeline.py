"""
run_full_pipeline.py (v2) -- computational design-space analysis of decision-rights regimes
(P prescriptive / M manual / C contestable) on a simulated production line.

WHAT CHANGED vs v1:
  * Plant layer is the primary result. All 28 synthetic operators drive the plant with THEIR OWN
    parameters (no median collapse), over R environment replications (fresh seeds), 14-day horizon,
    one decision cadence everywhere.
  * Stage A prints a consistency diagnostic (cadence x horizon) that reproduces/explains the old
    panel-vs-plant discrepancy (180-min vs 30-min decision cadence).
  * Stage B tunes the manual baseline on SEPARATE seeds; the old calendar rule is kept as M0.
  * Disruption D2 is strong (all stations, 48 h) and a manipulation check is reported;
    the old weak shift is kept as D2w.
  * sigma_cue = DELTA_CUE / d' with d' clipped to the cited human range; a d' sweep replaces the
    post-hoc 0.58 constant.
  * Break-even grid and PRCC are extended (sigma_cue down to 0.05, bias up to 0.40, sigma_fuse,
    drift-aware fusion variants, noisier twins) and PRCC has bootstrap CIs.
  * Human-factors outputs are DERIVED from the simulated workload (W) under explicit low/central/high
    assumption scenarios. Hardcoded regime constants (WDQ 1.8/4.5/4.0, TLX bases) are gone; autonomy
    is an input of the regime definition and is NOT reported as a result. No p-values, Friedman,
    Holm or TOST anywhere: intervals are across environment replications; heterogeneity across the
    synthetic panel is reported descriptively.
  * Verification checks are labelled PASS/FAIL (never "CHECK"), the trait-fidelity check uses an
    empirical d' on a cue-only manual variant, and verification is kept separate from validation.
  * Run manifest records config, script/model hashes, panel hash and every post-hoc decision.

Usage:
    cd synthops
    python run_full_pipeline.py            # full run
    python run_full_pipeline.py --quick    # smoke test (minutes)
    python run_full_pipeline.py --jobs 6   # parallel workers

    # Tighten the d'-sweep and stress-scenario CIs (stages D1, D4) WITHOUT re-running the
    # expensive plant layer, break-even grid or PRCC: those are reused verbatim from a prior run.
    # Only D1 (d'-sweep) and D4 (stress) are recomputed, at higher sweep_reps/stress_reps.
    python run_full_pipeline.py --reuse ../runs/v2_seed42 --jobs 6
    python run_full_pipeline.py --reuse ../runs/v2_seed42 --sweep-reps 25 --sweep-agents 10 \
                                 --stress-reps 15 --stress-agents 8

NOTE: requires ccsim/model.py to define TwinParams.fuse_inflate_k and TwinParams.fuse_drift_mult.
"""
from __future__ import annotations

import argparse, hashlib, json, os, platform, sys, time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace, asdict
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
sys.path.insert(0, str(_HERE.parent))

from panel import generate_panel, write_panel, panel_hash                       # noqa: E402
from ccsim.model import LineSim, LineParams, TwinParams, OperatorParams          # noqa: E402
from ccsim.scenarios import make_disruption, lhs, prcc                           # noqa: E402

# --------------------------------------------------------------------------- configuration
REGIMES = ("P", "M0", "M", "C")            # M0 = original calendar rule (naive), M = tuned manual baseline
EPD = 8                                    # 3-hour human epochs per day (for the fatigue trajectory)

DISRUPTIONS = {                             # name -> (kind, kwargs for ccsim.scenarios.make_disruption)
    "D0_none": ("none", {}),
    "D1_outage": ("outage", {}),
    "D2w_regime_weak": ("regime", {}),                                              # v1: station 1 only, 24 h
    "D2_regime_strong": ("regime", dict(stations=(0, 1, 2, 3), duration_min=2880.0)),  # all stations, 48 h
}

# Scenario ASSUMPTIONS for translating simulated workload/fatigue into questionnaire scales.
# These are NOT estimates from data. Report ranges across the three rows, never a single row.
ASSUMPTIONS = {
    "low":     dict(tlx0=30.0, tlx_gain=70.0,  rsme0=35.0, rsme_gain=80.0,  kss0=2.5, kss_gain=3.5),
    "central": dict(tlx0=35.0, tlx_gain=100.0, rsme0=40.0, rsme_gain=120.0, kss0=3.0, kss_gain=4.5),
    "high":    dict(tlx0=40.0, tlx_gain=130.0, rsme0=45.0, rsme_gain=160.0, kss0=3.5, kss_gain=5.5),
}

KEEP = ["good", "scrap", "scrap_frac", "failures", "pm_count", "unmet", "repair_h", "W_mean", "overload_share",
        "op_minutes", "contests", "contest_helpful", "contest_harmful", "contest_changed",
        "hit_rate", "fa_rate", "dec_hit", "dec_fa", "dec_miss", "dec_cr"]
PLANT_METRICS = ["good", "failures", "unmet", "pm_count", "repair_h", "scrap_frac", "W_mean", "overload_share"]
HUMAN_METRICS = [f"{b}_{s}" for b in ("tlx", "rsme", "kss") for s in ASSUMPTIONS]


@dataclass(frozen=True)
class Cfg:
    seed: int = 42
    days: int = 14
    cadence_min: float = 30.0       # ASSUMPTION: decision/twin-update cadence, same for every regime and layer
    dis_day: float = 5.0
    reps: int = 10                  # environment replications (CRN across regimes, agents, disruptions)
    rep_seed0: int = 31000
    tune_seed0: int = 200000        # disjoint from evaluation seeds
    tune_reps: int = 8
    delta_cue: float = 0.50         # ASSUMPTION: separation (in wear fraction) between "needs PM" and "healthy"
    dprime_lo: float = 0.8          # cited human d' range
    dprime_hi: float = 2.5
    dprime_sweep: tuple = (0.8, 1.3, 1.8, 2.5)
    sweep_agents: int = 10
    sweep_reps: int = 25
    be_sigma: tuple = (0.05, 0.10, 0.20, 0.35, 0.55, 0.80)
    be_bias: tuple = (0.0, 0.10, 0.20, 0.30, 0.40)
    be_reps: int = 6
    prcc_samples: int = 150
    prcc_reps: int = 3
    prcc_boot: int = 300
    stress_days: int = 60
    stress_agents: int = 8
    stress_reps: int = 15
    n_jobs: int = 1
    quick: bool = False


def quick_cfg(c: Cfg) -> Cfg:
    return replace(c, reps=3, tune_reps=3, sweep_agents=3, sweep_reps=2, be_sigma=(0.05, 0.20, 0.55),
                   be_bias=(0.0, 0.20, 0.40), be_reps=2, prcc_samples=30, prcc_reps=2, prcc_boot=100,
                   stress_days=30, stress_agents=3, stress_reps=1, quick=True)


# --------------------------------------------------------------------------- helpers
def _to_md(df: pd.DataFrame, index: bool = False, nd: int = 3) -> str:
    d = df.reset_index() if index else df.copy()
    d = d.round(nd)
    cols = [str(c) for c in d.columns]
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join(["---"] * len(cols)) + " |"]
    for _, r in d.iterrows():
        lines.append("| " + " | ".join("" if (isinstance(v, float) and np.isnan(v)) else str(v) for v in r.values) + " |")
    return "\n".join(lines)


def sem_ci(x):
    """Mean and 95% t-interval across environment replications."""
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    if len(x) < 2:
        return (float(x.mean()) if len(x) else np.nan, np.nan, np.nan)
    m, h = x.mean(), stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))
    return float(m), float(m - h), float(m + h)


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def say(msg: str):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


# --------------------------------------------------------------------------- operators
def traits_to_op(row: pd.Series, cfg: Cfg, dprime: float | None = None) -> OperatorParams:
    """Latent traits -> OperatorParams. sigma_cue = DELTA_CUE / d', d' clipped to the cited human range."""
    d = float(np.clip(row["d_floor"], cfg.dprime_lo, cfg.dprime_hi)) if dprime is None else float(dprime)
    return replace(
        OperatorParams(),
        sigma_cue=cfg.delta_cue / d,
        cue_threshold=float(np.clip(0.70 + 0.15 * row["pm_bias"], 0.45, 0.90)),
        contest_propensity=float(np.clip(1.0 - row["twin_weight"], 0.05, 0.95)),
        gamma_w=float(np.clip(1.0 + 1.5 * row["workload_sens"], 0.3, 4.0)),
        tau_w_min=float(np.clip(180.0 / max(row["fatigue_slope"] / 0.06, 0.5), 60.0, 360.0)),
        delay_contest_min=float(np.clip(8.0 * row["contest_time_cost"], 2.0, 30.0)),
    )


def median_op(ops) -> OperatorParams:
    """ONLY for tuning/diagnostics/grids (scalar summaries). Never used for the headline plant results."""
    f = ["sigma_cue", "cue_threshold", "contest_propensity", "gamma_w", "tau_w_min", "delay_contest_min"]
    return replace(OperatorParams(), **{k: float(np.median([getattr(o, k) for o in ops])) for k in f})


def tuned_threshold(base: float, pm_bias: float) -> float:
    """Per-operator cue threshold around the tuned base. 99 is the 'cue off' sentinel (calendar-only rule)."""
    return base if base >= 50 else float(np.clip(base + 0.15 * pm_bias, 0.45, 1.30))


def regime_ops(op: OperatorParams, pm_bias: float, tuned: dict) -> dict:
    """Operator parameter set per regime label -> (sim policy, OperatorParams)."""
    m_tuned = replace(op, fixed_pm_interval_frac=tuned["frac"], cue_threshold=tuned_threshold(tuned["thr"], pm_bias))
    return {"P": ("P", op), "M0": ("M", op), "M": ("M", m_tuned), "C": ("C", op)}


# --------------------------------------------------------------------------- human layer (scenario translation)
def human_layer(series: np.ndarray, w_mean: float, traits: dict, days: int) -> dict:
    """Simulated workload W (from the plant) -> fatigue trajectory -> questionnaire-scale scenarios.
    Autonomy/WDQ is deliberately absent: it is an input of the regime definition, not a result."""
    n_ep = days * EPD
    W = series[:, 5] if len(series) else np.zeros(n_ep * 3)
    if len(W) < n_ep * 3:
        W = np.concatenate([W, np.full(n_ep * 3 - len(W), W[-1] if len(W) else 0.0)])
    wep = W[: n_ep * 3].reshape(n_ep, 3).mean(axis=1)
    f, fs = 0.0, []
    for e, w in enumerate(wep):                      # same rules as tracker.py, driven by SIMULATED workload
        if e > 0 and e % EPD == 0:
            f *= 0.35
        f = float(np.clip(f + traits["slope"] * (1.0 + 0.5 * w), 0, 1)); fs.append(f)
    fbar = float(np.mean(fs)); ws = traits["ws"]
    out = {"fatigue_mean": fbar}
    for name, a in ASSUMPTIONS.items():
        out[f"tlx_{name}"] = float(np.clip(a["tlx0"] + a["tlx_gain"] * ws * w_mean + 15.0 * fbar, 0, 100))
        out[f"rsme_{name}"] = float(np.clip(a["rsme0"] + a["rsme_gain"] * ws * w_mean + 20.0 * fbar, 0, 150))
        out[f"kss_{name}"] = float(np.clip(a["kss0"] + a["kss_gain"] * fbar, 1, 9))
    return out


# --------------------------------------------------------------------------- simulation job (picklable)
def _job(a):
    meta, policy, seed, lp, tw, op, dname, cadence, days, day, traits = a
    kind, kw = DISRUPTIONS[dname]
    sim = LineSim(lp, policy, tw=tw, op=op, seed=seed, horizon_min=days * 1440.0,
                  disruption=make_disruption(kind, day, **kw), decide_every_min=cadence)
    r = sim.run()
    row = dict(meta); row.update(policy=policy, seed=seed, dis=dname)
    row.setdefault("regime", policy)
    row.update({k: r[k] for k in KEEP})
    if traits is not None:
        row.update(human_layer(r["series"], r["W_mean"], traits, days))
    return row


def run_jobs(jobs, n_jobs: int) -> pd.DataFrame:
    if n_jobs > 1:
        with ProcessPoolExecutor(n_jobs) as ex:
            rows = list(ex.map(_job, jobs, chunksize=16))
    else:
        rows = [_job(j) for j in jobs]
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- statistics (descriptive, no p-values)
def paired_table(df, by, pairs, metrics, idx=("agent_id", "rep"), reg="regime") -> pd.DataFrame:
    """Paired contrasts a-b. CI is a t-interval across environment replications of the panel-mean difference.
    Heterogeneity across the synthetic panel is reported descriptively (agent_*), not as inference."""
    rows = []
    for key, g in df.groupby(list(by), sort=False):
        key = key if isinstance(key, tuple) else (key,)
        for m in metrics:
            if m not in g:
                continue
            w = g.pivot_table(index=list(idx), columns=reg, values=m, aggfunc="mean")
            for a, b in pairs:
                if a not in w or b not in w:
                    continue
                d = (w[a] - w[b]).dropna()
                if len(d) < 2:
                    continue
                per_rep = d.groupby(level="rep").mean() if "agent_id" in idx else d
                mu, lo, hi = sem_ci(per_rep.values)
                row = dict(zip(by, key)); row.update(metric=m, contrast=f"{a}-{b}", mean_diff=mu, ci_lo=lo, ci_hi=hi, n_rep=len(per_rep))
                if "agent_id" in idx:
                    pa = d.groupby(level="agent_id").mean()
                    row.update(agent_min=pa.min(), agent_med=pa.median(), agent_max=pa.max(), frac_agents_neg=float((pa < 0).mean()))
                rows.append(row)
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- Stage A: consistency diagnostic
def stage_consistency(cfg, lp, tw, op) -> pd.DataFrame:
    jobs = []
    for cad in (30.0, 180.0):
        for days in (4, 14, 60):
            for pol in ("P", "M", "C"):
                for s in range(6):
                    jobs.append(({"cadence": cad, "horizon_d": days, "regime": pol}, pol, 900 + s, lp, tw, op,
                                 "D0_none", cad, days, cfg.dis_day, None))
    df = run_jobs(jobs, cfg.n_jobs)
    g = df.groupby(["cadence", "horizon_d", "regime"])[["failures", "pm_count", "good", "unmet"]].mean().reset_index()
    for c in ("failures", "pm_count", "good"):
        g[c + "_per_day"] = g[c] / g["horizon_d"]
    return g[["cadence", "horizon_d", "regime", "failures_per_day", "pm_count_per_day", "good_per_day"]]


# --------------------------------------------------------------------------- Stage B: tune the manual baseline
def stage_tune_manual(cfg, lp, tw, op):
    # 99 = off. (frac=99, thr=99) is run-to-failure; (frac<99, thr=99) is a pure calendar rule (optimised preventive schedule).
    FR, TH = (0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 1.0, 99.0), (0.7, 0.8, 0.9, 1.0, 1.2, 99.0)
    grid = [(f, b) for f in FR for b in TH]
    jobs = []
    for f, b in grid:
        o = replace(op, fixed_pm_interval_frac=f, cue_threshold=b)
        for dn in ("D0_none", "D2_regime_strong"):
            for r in range(cfg.tune_reps):
                jobs.append(({"frac": f, "thr": b, "regime": "M"}, "M", cfg.tune_seed0 + r, lp, tw, o, dn, cfg.cadence_min,
                             cfg.days, cfg.dis_day, None))
    df = run_jobs(jobs, cfg.n_jobs)
    res = df.groupby(["frac", "thr"])[["good", "failures", "pm_count", "unmet"]].mean().reset_index().sort_values("good", ascending=False)
    best = res.iloc[0]
    tied = res[np.isclose(res["good"], best["good"])]
    if len(tied) > 1:      # ties (e.g. a calendar that never binds) -> prefer the rule that keeps the operator's cue and the earliest calendar
        best = tied.sort_values(["thr", "frac"]).iloc[0]
    edge = [n for n, v, g in (("frac", best["frac"], FR), ("thr", best["thr"], TH)) if v in (min(g), max(g)) and v < 50]
    if edge:
        say(f"   WARNING: tuned optimum on grid boundary for {edge}; extend the grid before trusting the manual baseline")
    return {"frac": float(best["frac"]), "thr": float(best["thr"]), "boundary": edge}, res.reset_index(drop=True)


# --------------------------------------------------------------------------- Stage C: plant layer (all 28 operators)
def stage_plant(cfg, lp, tw, panel, ops, tuned, dnames):
    jobs = []
    for _, row in panel.iterrows():
        aid = row["agent_id"]; traits = {"slope": float(row["fatigue_slope"]), "ws": float(row["workload_sens"]) / 0.15}
        for reg, (pol, o) in regime_ops(ops[aid], float(row["pm_bias"]), tuned).items():
            for dn in dnames:
                for r in range(cfg.reps):
                    jobs.append(({"agent_id": aid, "regime": reg, "rep": r, "tier": row["tier"], "role": row["role"]},
                                 pol, cfg.rep_seed0 + r, lp, tw, o, dn, cfg.cadence_min, cfg.days, cfg.dis_day, traits))
    return run_jobs(jobs, cfg.n_jobs)


def manipulation_check(df) -> pd.DataFrame:
    base = df[df.dis == "D0_none"].set_index(["agent_id", "regime", "rep"])
    rows = []
    for dn in [d for d in df.dis.unique() if d != "D0_none"]:
        g = df[df.dis == dn].set_index(["agent_id", "regime", "rep"])
        for reg in REGIMES:
            for m in ("good", "failures", "unmet", "scrap", "repair_h"):
                d = (g.xs(reg, level="regime")[m] - base.xs(reg, level="regime")[m]).dropna()
                mu, lo, hi = sem_ci(d.groupby(level="rep").mean().values)
                rows.append(dict(dis=dn, regime=reg, metric=m, effect_vs_D0=mu, ci_lo=lo, ci_hi=hi))
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- verification (NOT validation)
def stage_verification(cfg, lp, tw, panel, ops, plant_df, med_op):
    rows = []
    # V1: P must not depend on operator parameters (outcomes identical across agents within environment)
    p = plant_df[plant_df.regime == "P"]
    nun = p.groupby(["dis", "rep"])[["good", "failures", "pm_count"]].nunique().max().max()
    rows.append(dict(check="V1 P outcomes independent of operator parameters", value=f"max distinct values = {int(nun)}",
                     criterion="== 1", status="PASS" if nun == 1 else "FAIL"))
    # V2: C with contest_propensity = 0 reproduces P
    ok = True
    for dn in ("D0_none", "D2_regime_strong"):
        kind, kw = DISRUPTIONS[dn]
        for s in range(4):
            mk = lambda pol, o: LineSim(lp, pol, tw=tw, op=o, seed=cfg.tune_seed0 + 500 + s, horizon_min=cfg.days * 1440.0,
                                        disruption=make_disruption(kind, cfg.dis_day, **kw), decide_every_min=cfg.cadence_min).run()
            a, b = mk("C", replace(med_op, contest_propensity=0.0)), mk("P", med_op)
            ok &= all(a[k] == b[k] for k in ("good", "failures", "pm_count", "scrap"))
    rows.append(dict(check="V2 C with contest_propensity=0 reproduces P", value="8 paired runs", criterion="all equal", status="PASS" if ok else "FAIL"))
    # V3: trait fidelity on a CUE-ONLY manual variant (calendar off), empirical d' from decision counts
    jobs = []
    for _, row in panel.iterrows():
        o = replace(ops[row["agent_id"]], fixed_pm_interval_frac=99.0)
        for r in range(cfg.reps):
            jobs.append(({"agent_id": row["agent_id"], "regime": "Mcue", "rep": r}, "M", cfg.rep_seed0 + r, lp, tw, o,
                         "D0_none", cfg.cadence_min, cfg.days, cfg.dis_day, None))
    fd = run_jobs(jobs, cfg.n_jobs).groupby("agent_id")[["dec_hit", "dec_miss", "dec_fa", "dec_cr"]].sum()
    H = (fd.dec_hit + .5) / (fd.dec_hit + fd.dec_miss + 1); F = (fd.dec_fa + .5) / (fd.dec_fa + fd.dec_cr + 1)
    dprime_emp = pd.Series(stats.norm.ppf(H) - stats.norm.ppf(F), index=fd.index)
    d_trait = panel.set_index("agent_id")["d_floor"].clip(cfg.dprime_lo, cfg.dprime_hi).loc[fd.index]
    rho, pv = stats.spearmanr(d_trait, dprime_emp)
    rows.append(dict(check="V3 trait fidelity: d' trait vs empirical d' (cue-only manual)", value=f"rho={rho:.3f} (n={len(fd)})",
                     criterion="rho > 0", status="PASS" if rho > 0 else "FAIL"))
    # V4: disruption manipulation (P is the diagnostic regime: it cannot react to the disruption)
    mc = manipulation_check(plant_df)
    for dn in ("D2w_regime_weak", "D2_regime_strong"):
        r = mc[(mc.dis == dn) & (mc.regime == "P") & (mc.metric == "failures")]
        if len(r):
            r = r.iloc[0]
            rows.append(dict(check=f"V4 {dn} raises P failures", value=f"{r.effect_vs_D0:+.2f} [{r.ci_lo:.2f}, {r.ci_hi:.2f}]",
                             criterion="CI excludes 0 (positive)", status="PASS" if r.ci_lo > 0 else "FAIL"))
    return pd.DataFrame(rows), dprime_emp


# --------------------------------------------------------------------------- Stage D: d' sweep, break-even grid, PRCC, stress
def pick_agents(panel, n):
    s = panel.sort_values("d_floor").reset_index(drop=True)
    return s.iloc[np.unique(np.linspace(0, len(s) - 1, n).round().astype(int))]


def stage_dprime_sweep(cfg, lp, tw, panel, tuned):
    jobs = []
    for _, row in pick_agents(panel, cfg.sweep_agents).iterrows():
        for dp in cfg.dprime_sweep:
            op = traits_to_op(row, cfg, dprime=dp)
            for reg, (pol, o) in regime_ops(op, float(row["pm_bias"]), tuned).items():
                if reg == "M0":
                    continue
                for r in range(cfg.sweep_reps):
                    jobs.append(({"agent_id": row["agent_id"], "regime": reg, "rep": r, "dprime": dp}, pol, cfg.rep_seed0 + r, lp, tw, o,
                                 "D2_regime_strong", cfg.cadence_min, cfg.days, cfg.dis_day, None))
    df = run_jobs(jobs, cfg.n_jobs)
    return paired_table(df, ["dprime"], [("C", "P"), ("C", "M")], ["good", "failures", "unmet"])


FUSION = {"orig": dict(), "inflate_k4": dict(fuse_inflate_k=4.0), "oracle_x3": dict(fuse_drift_mult=3.0)}


def stage_breakeven(cfg, lp, tw, med_op):
    jobs = []
    for var, fk in FUSION.items():
        for dn in ("D0_none", "D2_regime_strong"):
            for sc in cfg.be_sigma:
                for b in cfg.be_bias:
                    t, o = replace(tw, bias=b, **fk), replace(med_op, sigma_cue=sc)
                    for r in range(cfg.be_reps):
                        for pol in ("C", "P"):
                            jobs.append(({"variant": var, "sigma_cue": sc, "bias": b, "rep": r, "regime": pol}, pol, cfg.rep_seed0 + 700 + r,
                                         lp, t, o, dn, cfg.cadence_min, cfg.days, cfg.dis_day, None))
    df = run_jobs(jobs, cfg.n_jobs)
    return paired_table(df, ["variant", "dis", "sigma_cue", "bias"], [("C", "P")], ["good", "failures", "unmet"], idx=("rep",))


PRCC_RANGES = dict(  # (target, field, low, high); target tw=TwinParams, op=OperatorParams
    sigma_cue=("op", "sigma_cue", 0.15, 0.70), cue_threshold=("op", "cue_threshold", 0.55, 0.85),
    contest_propensity=("op", "contest_propensity", 0.2, 0.9), delay_contest_min=("op", "delay_contest_min", 3.0, 20.0),
    w_contest=("op", "w_contest", 0.02, 0.15), gamma_w=("op", "gamma_w", 0.5, 2.5),
    twin_sigma_raw=("tw", "sigma_raw", 0.05, 0.45), twin_bias=("tw", "bias", 0.0, 0.40),
    sigma_fuse=("tw", "sigma_fuse", 0.05, 0.40), fuse_inflate_k=("tw", "fuse_inflate_k", 0.0, 6.0))


def stage_prcc(cfg, lp, tw, med_op):
    rng = np.random.default_rng(cfg.seed + 7)
    names = list(PRCC_RANGES); U = lhs(cfg.prcc_samples, len(names), rng)
    X = np.array([[PRCC_RANGES[n][2] + u * (PRCC_RANGES[n][3] - PRCC_RANGES[n][2]) for n, u in zip(names, row)] for row in U])
    jobs = []
    for i, row in enumerate(X):
        kw = {"tw": {}, "op": {}}
        for n, v in zip(names, row):
            kw[PRCC_RANGES[n][0]][PRCC_RANGES[n][1]] = float(v)
        t, o = replace(tw, **kw["tw"]), replace(med_op, **kw["op"])
        for r in range(cfg.prcc_reps):
            for pol in ("C", "P"):
                jobs.append(({"sample": i, "rep": r, "regime": pol}, pol, cfg.rep_seed0 + 900 + r, lp, t, o, "D2_regime_strong",
                             cfg.cadence_min, cfg.days, cfg.dis_day, None))
    df = run_jobs(jobs, cfg.n_jobs)
    out = []
    for m in ("good", "failures", "unmet"):
        w = df.pivot_table(index=["sample", "rep"], columns="regime", values=m)
        y = (w["C"] - w["P"]).groupby(level="sample").mean().sort_index().values
        pt = prcc(X, y); bs = []
        for _ in range(cfg.prcc_boot):
            ix = rng.integers(0, len(y), len(y)); bs.append(prcc(X[ix], y[ix]))
        bs = np.array(bs)
        for j, n in enumerate(names):
            out.append(dict(outcome=f"d_{m}", parameter=n, prcc=pt[j], ci_lo=np.nanpercentile(bs[:, j], 2.5), ci_hi=np.nanpercentile(bs[:, j], 97.5)))
    return pd.DataFrame(out)


def stage_stress(cfg, lp, tw, panel, tuned):
    sc = {"baseline": (lp, tw, 1.0),
          "ageing equipment (-25% life)": (replace(lp, mean_life_pieces=lp.mean_life_pieces * 0.75), tw, 1.0),
          "operator skill erosion (cue noise x1.5)": (lp, tw, 1.5),
          "twin model drift (+0.20 bias)": (lp, replace(tw, bias=tw.bias + 0.20), 1.0)}
    jobs = []
    for name, (l, t, sk) in sc.items():
        for _, row in pick_agents(panel, cfg.stress_agents).iterrows():
            op = traits_to_op(row, cfg); op = replace(op, sigma_cue=op.sigma_cue * sk)
            for reg, (pol, o) in regime_ops(op, float(row["pm_bias"]), tuned).items():
                for r in range(cfg.stress_reps):
                    jobs.append(({"scenario": name, "agent_id": row["agent_id"], "regime": reg, "rep": r}, pol, cfg.rep_seed0 + 1300 + r,
                                 l, t, o, "D0_none", cfg.cadence_min, cfg.stress_days, cfg.dis_day, None))
    df = run_jobs(jobs, cfg.n_jobs)
    lv = df.groupby(["scenario", "regime"])[["good", "failures", "pm_count", "unmet"]].mean().round(2)
    ct = paired_table(df, ["scenario"], [("C", "P"), ("C", "M"), ("C", "M0")], ["good", "failures", "unmet"])
    return lv, ct


# --------------------------------------------------------------------------- main
def _read_table(d: Path, name: str) -> pd.DataFrame:
    return pd.read_csv(d / "tables" / name)


def run_tighten(cfg: Cfg, out: Path, reuse: Path):
    """Reuse a prior run's panel/tuning/plant/break-even/PRCC tables verbatim (they already have
    tight CIs) and recompute ONLY the d'-sweep (D1) and stress scenarios (D4) at higher rep counts.
    This is 5-10x cheaper than a full re-run because it skips the plant layer (stage C), the
    break-even grid and PRCC, which do not need tightening."""
    t0 = time.time()
    (out / "tables").mkdir(parents=True, exist_ok=True)
    save = lambda df, name: df.to_csv(out / "tables" / name, index=False)
    if not (reuse / "run_manifest.json").exists():
        raise SystemExit(f"--reuse {reuse} has no run_manifest.json; is this a v2 run directory?")
    prior = json.loads((reuse / "run_manifest.json").read_text())
    tuned = prior["tuned_manual"]
    prior_cfg = prior["config"]
    if prior_cfg["seed"] != cfg.seed:
        raise SystemExit(f"--reuse seed ({prior_cfg['seed']}) != cfg.seed ({cfg.seed}); panel would not match")

    lp, tw = LineParams(), TwinParams()
    panel = generate_panel(cfg.seed)   # deterministic from seed; reproduces the reused run's panel exactly
    assert panel_hash(panel) == prior["panel_sha256"], "regenerated panel does not match the reused run's panel hash"
    med_sigma_cue = median_op([traits_to_op(r, cfg) for _, r in panel.iterrows()]).sigma_cue   # display only, no simulation
    say(f"reusing {reuse} | panel sha matches | tuned_manual={tuned}")

    say(f"D1 (tightened): sweep_agents={cfg.sweep_agents} sweep_reps={cfg.sweep_reps} (was {prior_cfg['sweep_agents']}/{prior_cfg['sweep_reps']})")
    sweep = stage_dprime_sweep(cfg, lp, tw, panel, tuned); save(sweep, "D_dprime_sweep.csv")
    say(f"D4 (tightened): stress_agents={cfg.stress_agents} stress_reps={cfg.stress_reps} (was {prior_cfg['stress_agents']}/{prior_cfg['stress_reps']})")
    st_lv, st_ct = stage_stress(cfg, lp, tw, panel, tuned)
    save(st_lv.reset_index(), "D_stress_levels.csv"); save(st_ct, "D_stress_contrasts.csv")

    # Carry every other table forward BYTE-IDENTICAL from the reused run (copy, not a read/write
    # round-trip, so float string formatting isn't perturbed by a second to_csv() pass).
    import shutil
    carried = ["A_consistency_diagnostic.csv", "B_manual_tuning.csv", "C_contest_counts.csv", "C_contrasts.csv",
              "C_levels.csv", "C_manipulation_check.csv", "D_breakeven_grid.csv", "D_prcc.csv", "V_verification.csv"]
    for name in carried:
        shutil.copy(reuse / "tables" / name, out / "tables" / name)
    cons, tune_tbl, manip = _read_table(out, "A_consistency_diagnostic.csv"), _read_table(out, "B_manual_tuning.csv"), _read_table(out, "C_manipulation_check.csv")
    levels, contrasts, ver = _read_table(out, "C_levels.csv"), _read_table(out, "C_contrasts.csv"), _read_table(out, "V_verification.csv")
    be, pr = _read_table(out, "D_breakeven_grid.csv"), _read_table(out, "D_prcc.csv")
    if (reuse / "panel.csv").exists():
        shutil.copy(reuse / "panel.csv", out / "panel.csv")

    manifest = dict(config=asdict(cfg), tuned_manual=tuned, panel_sha256=prior["panel_sha256"],
                    script_sha256=sha256_file(Path(__file__)), model_sha256=sha256_file(_HERE.parent / "ccsim" / "model.py"),
                    python=platform.python_version(), numpy=np.__version__, pandas=pd.__version__,
                    elapsed_s=round(time.time() - t0, 1), reused_from=str(reuse), reused_from_elapsed_s=prior.get("elapsed_s"),
                    recomputed_stages=["D1_dprime_sweep", "D4_stress"], carried_over_stages=carried,
                    deviations=prior["deviations"] + [f"D1/D4 recomputed at sweep_reps={cfg.sweep_reps} (was {prior_cfg['sweep_reps']}), "
                                                       f"stress_reps={cfg.stress_reps} (was {prior_cfg['stress_reps']}); all other stages reused verbatim from {reuse}."])
    (out / "run_manifest.json").write_text(json.dumps(manifest, indent=1, default=str), encoding="utf-8")
    write_summary(out, cfg, t0, panel, med_sigma_cue, tuned, tune_tbl, cons, manip, levels, contrasts, ver, sweep, be, pr, st_lv, st_ct, manifest["deviations"])
    say(f"Done in {time.time()-t0:.0f}s -> {out / 'pipeline_summary.md'}")


def write_summary(out, cfg, t0, panel, sigma_cue_display, tuned, tune_tbl, cons, manip, levels, contrasts, ver, sweep, be, pr, st_lv, st_ct, deviations):
    def fmt_ci(r): return f"{r.mean_diff:+.2f} [{r.ci_lo:+.2f}, {r.ci_hi:+.2f}]"
    md = StringIO()
    md.write("# Pipeline v2 summary: computational design-space analysis (all operators and plant are SIMULATED)\n\n")
    md.write(f"Panel SHA-256 `{panel_hash(panel)[:16]}` | median sigma_cue `{sigma_cue_display:.3f}` | reps={cfg.reps} | elapsed `{time.time()-t0:.0f}s`\n\n")
    md.write("Intervals are 95% t-intervals across environment replications. `agent_*` columns describe heterogeneity across the synthetic panel. "
             "No p-values are reported; nothing here is evidence about real workers.\n\n")
    md.write("## 1. Verification (code behaviour, NOT validation against real plants or operators)\n" + _to_md(ver) + "\n\n")
    md.write("## 2. Consistency diagnostic (P, M, C; D0)\n" + _to_md(cons) + "\n\n")
    md.write(f"## 3. Manual baseline tuning (best: frac={tuned['frac']}, thr={tuned['thr']} (99 = off); tuning seeds disjoint; boundary={tuned.get('boundary', [])})\n" + _to_md(tune_tbl.head(6)) + "\n\n")
    md.write("## 4. Disruption manipulation check (effect vs D0, same agent/seed/regime)\n" + _to_md(manip[manip.metric.isin(["failures", "good"])]) + "\n\n")
    md.write("## 5. Absolute levels by regime and disruption\n" + _to_md(levels[["dis", "regime"] + PLANT_METRICS]) + "\n\n")
    md.write("## 6. Plant contrasts (mean diff [95% CI]); agent range = heterogeneity across the 28 operators\n")
    cc = contrasts[contrasts.metric.isin(PLANT_METRICS)].copy(); cc["diff [CI]"] = cc.apply(fmt_ci, axis=1)
    md.write(_to_md(cc[["dis", "metric", "contrast", "diff [CI]", "agent_min", "agent_med", "agent_max", "frac_agents_neg"]]) + "\n\n")
    md.write("## 7. Human-factors SCENARIOS (derived from simulated workload; ranges over assumption sets low/central/high)\n")
    hh = []
    for (dn, ctn), g in contrasts[contrasts.metric.isin(HUMAN_METRICS)].groupby(["dis", "contrast"]):
        for b in ("tlx", "rsme", "kss"):
            v = g[g.metric.isin([f"{b}_{s}" for s in ASSUMPTIONS])].set_index("metric")["mean_diff"]
            hh.append(dict(dis=dn, contrast=ctn, scale=b, low=v.get(f"{b}_low"), central=v.get(f"{b}_central"), high=v.get(f"{b}_high")))
    md.write(_to_md(pd.DataFrame(hh)) + "\n\nAssumption sets:\n" + _to_md(pd.DataFrame(ASSUMPTIONS).T, index=True) + "\n\n")
    md.write(f"## 8. d' sweep under D2 (C-P, C-M) -- sweep_agents={cfg.sweep_agents}, sweep_reps={cfg.sweep_reps}\n" + _to_md(sweep.assign(**{"diff [CI]": sweep.apply(fmt_ci, axis=1)})[["dprime", "metric", "contrast", "diff [CI]"]]) + "\n\n")
    md.write("## 9. Break-even grid (C-P under D2; negative failures / positive good = C better)\n")
    for var in FUSION:
        for m in ("failures", "good"):
            g = be[(be.variant == var) & (be.dis == "D2_regime_strong") & (be.metric == m)]
            md.write(f"**{var}: {m}**\n\n" + _to_md(g.pivot(index="sigma_cue", columns="bias", values="mean_diff"), index=True, nd=2) + "\n\n")
        g = be[(be.variant == var) & (be.metric == "good")]
        md.write(f"{var}: cells where C beats P on good units (CI above 0): {(g.ci_lo > 0).sum()} / {len(g)} (both disruptions); "
                 f"P beats C (CI below 0): {(g.ci_hi < 0).sum()} / {len(g)}\n\n")
    md.write("## 10. PRCC of C-P under D2 (bootstrap 95% CI)\n" + _to_md(pr) + "\n\n")
    md.write(f"## 11. Forward stress scenarios ({cfg.stress_days} days, {cfg.stress_agents} agents spanning the d' range, stress_reps={cfg.stress_reps})\n" + _to_md(st_lv, index=True) + "\n\n")
    md.write(_to_md(st_ct.assign(**{"diff [CI]": st_ct.apply(fmt_ci, axis=1)})[["scenario", "metric", "contrast", "diff [CI]"]]) + "\n\n")
    md.write("## 12. Post-hoc decisions and deviations\n" + "\n".join(f"- {d}" for d in deviations) + "\n")
    (out / "pipeline_summary.md").write_text(md.getvalue(), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true"); ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--reps", type=int, default=None); ap.add_argument("--out", type=str, default=None)
    ap.add_argument("--reuse", type=str, default=None, help="prior v2 run dir: reuse its plant/break-even/PRCC tables, recompute only D1+D4")
    ap.add_argument("--sweep-agents", type=int, default=None); ap.add_argument("--sweep-reps", type=int, default=None)
    ap.add_argument("--stress-agents", type=int, default=None); ap.add_argument("--stress-reps", type=int, default=None)
    a = ap.parse_args()
    cfg = Cfg(n_jobs=a.jobs)
    if a.quick:
        cfg = quick_cfg(cfg)
    if a.reps:
        cfg = replace(cfg, reps=a.reps)
    overrides = {k: v for k, v in dict(sweep_agents=a.sweep_agents, sweep_reps=a.sweep_reps,
                                       stress_agents=a.stress_agents, stress_reps=a.stress_reps).items() if v is not None}
    if overrides:
        cfg = replace(cfg, **overrides)
    if a.reuse:
        out = Path(a.out) if a.out else _HERE.parent / "runs" / f"v2_seed{cfg.seed}_tightened"
        run_tighten(cfg, out, Path(a.reuse))
        return
    t0 = time.time()
    out = Path(a.out) if a.out else _HERE.parent / "runs" / f"v2_seed{cfg.seed}{'_quick' if cfg.quick else ''}"
    (out / "tables").mkdir(parents=True, exist_ok=True)
    save = lambda df, name: df.to_csv(out / "tables" / name, index=False)

    lp, tw = LineParams(), TwinParams()
    panel = generate_panel(cfg.seed)
    write_panel(panel, str(out / "panel.csv"), {"seed": cfg.seed, "delta_cue": cfg.delta_cue})
    ops = {r["agent_id"]: traits_to_op(r, cfg) for _, r in panel.iterrows()}
    med_op = median_op(list(ops.values()))
    say(f"panel n={len(panel)} sha={panel_hash(panel)[:12]} | median sigma_cue={med_op.sigma_cue:.3f} | jobs={cfg.n_jobs}")

    say("A: consistency diagnostic (cadence x horizon)")
    cons = stage_consistency(cfg, lp, tw, med_op); save(cons, "A_consistency_diagnostic.csv")

    say("B: tuning the manual baseline (separate seeds)")
    tuned, tune_tbl = stage_tune_manual(cfg, lp, tw, med_op); save(tune_tbl, "B_manual_tuning.csv")
    say(f"   tuned manual rule: calendar frac={tuned['frac']}, base cue threshold={tuned['thr']}")

    say("C: plant layer, all operators x regimes x disruptions")
    plant = stage_plant(cfg, lp, tw, panel, ops, tuned, list(DISRUPTIONS)); save(plant, "C_plant_runs.csv")
    pairs = [("C", "P"), ("C", "M"), ("C", "M0"), ("M", "M0")]
    contrasts = paired_table(plant, ["dis"], pairs, PLANT_METRICS + HUMAN_METRICS); save(contrasts, "C_contrasts.csv")
    levels = plant.groupby(["dis", "regime"])[PLANT_METRICS + ["fatigue_mean"] + HUMAN_METRICS].mean().reset_index(); save(levels, "C_levels.csv")
    manip = manipulation_check(plant); save(manip, "C_manipulation_check.csv")
    ctr = plant.groupby(["dis", "regime"])[["contests", "contest_helpful", "contest_harmful", "contest_changed"]].mean().reset_index(); save(ctr, "C_contest_counts.csv")

    say("V: verification checks")
    ver, dprime_emp = stage_verification(cfg, lp, tw, panel, ops, plant, med_op); save(ver, "V_verification.csv")

    say("D1: d' sweep"); sweep = stage_dprime_sweep(cfg, lp, tw, panel, tuned); save(sweep, "D_dprime_sweep.csv")
    say("D2: break-even grid (extended, 3 fusion variants)"); be = stage_breakeven(cfg, lp, tw, med_op); save(be, "D_breakeven_grid.csv")
    say("D3: PRCC with bootstrap CIs"); pr = stage_prcc(cfg, lp, tw, med_op); save(pr, "D_prcc.csv")
    say("D4: forward stress scenarios"); st_lv, st_ct = stage_stress(cfg, lp, tw, panel, tuned); save(st_lv.reset_index(), "D_stress_levels.csv"); save(st_ct, "D_stress_contrasts.csv")

    # ---- manifest
    deviations = [
        "sigma_cue mapping changed from 0.58/d_floor to DELTA_CUE/d' (explicit, d' clipped to 0.8-2.5); v1 value was set after an earlier run.",
        "Plant cadence fixed at 30 min for all layers; v1 panel used 180 min (explains the v1 panel/plant failure-rate discrepancy).",
        "Manual baseline tuned (calendar fraction, base cue threshold) on seeds disjoint from evaluation seeds; v1 rule kept as M0.",
        "D2 strengthened to all stations / 48 h; v1 disruption kept as D2w for comparability.",
        "Drift-aware fusion (fuse_inflate_k deployable; fuse_drift_mult ORACLE upper bound) added to model.py; defaults reproduce v1 exactly.",
        "Human-factors outputs are derived scenarios; no hypothesis tests. Trust and WDQ are not reported (no event log / input-only).",
        "Counterbalancing and scenario sets A/B/C removed: no order or carry-over effects are modelled.",
        "This protocol is NOT pre-registered; do not describe it as pre-specified.",
    ]
    manifest = dict(config=asdict(cfg), tuned_manual=tuned, panel_sha256=panel_hash(panel),
                    script_sha256=sha256_file(Path(__file__)), model_sha256=sha256_file(_HERE.parent / "ccsim" / "model.py"),
                    python=platform.python_version(), numpy=np.__version__, pandas=pd.__version__,
                    elapsed_s=round(time.time() - t0, 1), deviations=deviations)
    (out / "run_manifest.json").write_text(json.dumps(manifest, indent=1, default=str), encoding="utf-8")
    write_summary(out, cfg, t0, panel, med_op.sigma_cue, tuned, tune_tbl, cons, manip, levels, contrasts, ver, sweep, be, pr, st_lv, st_ct, deviations)
    say(f"Done in {time.time()-t0:.0f}s -> {out / 'pipeline_summary.md'}")


if __name__ == "__main__":
    main()
