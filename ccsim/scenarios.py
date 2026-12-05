"""
ccsim.scenarios -- run P / M / C on a (calibrated) line with common random numbers (CRN), paired
disruption counterfactuals, global sensitivity analysis, break-even grids and forward stress scenarios.

Pairing: for each seed the three policies see the same initial wear thresholds and product sequence,
and each disrupted run is paired with the undisrupted run of the SAME policy and seed, so that
"resilience loss" isolates the disruption effect from baseline stochasticity.
"""
from __future__ import annotations
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from typing import Dict, Iterable, List, Optional, Sequence
import numpy as np, pandas as pd
from scipy import stats
from .model import LineSim, LineParams, TwinParams, OperatorParams, Disruption

POLICIES = ("P", "M", "C")
OUTCOMES = ["kwh_per_good", "kwh_total_per_good", "scrap_frac", "failures", "pm_count", "unmet", "repair_h", "W_mean",
            "overload_share", "op_minutes", "hit_rate", "fa_rate", "mean_h_at_pm"]


def make_disruption(kind: str, day: float = 5.0, **kw) -> Disruption:
    if kind == "regime" and "duration_min" not in kw:
        kw["duration_min"] = 1440.0          # 24 h unmodelled wear-regime shift (e.g. defective tooling batch)
    return Disruption(kind=kind, t_start_min=day * 1440.0, **kw)


def recovery_hours(series: np.ndarray, t_d_min: float, window_h: int = 12, frac: float = 0.90, pre_h: int = 72):
    """First hour after t_d at which the 12-h mean good output is >= frac*baseline and stays so for 12 more hours."""
    g = np.diff(np.concatenate([[0.0], series[:, 0]]))
    td = int(t_d_min // 60)
    base = g[max(0, td - pre_h):td].mean()
    if base <= 0:
        return np.nan
    roll = np.convolve(g, np.ones(window_h) / window_h, mode="valid")  # roll[j] = mean g[j:j+window_h]
    ok = roll >= frac * base
    for tau in range(td, len(roll) - window_h):
        if ok[tau] and ok[tau + window_h]:
            return float(tau - td)
    return np.nan


def _one(args):
    policy, seed, lp, tw, op, dis, days, asis = args
    sim = LineSim(lp, policy, tw=tw, op=op, seed=seed, horizon_min=days * 1440.0, disruption=dis, asis_pm_interval_pieces=asis)
    r = sim.run()
    row = {k: r[k] for k in OUTCOMES + ["good", "scrap", "energy_kwh", "contests", "contest_helpful", "contest_harmful", "contest_changed"]}
    row.update(policy=policy, seed=seed, disruption=dis.kind)
    if dis.kind != "none":
        row["recovery_h"] = recovery_hours(r["series"], dis.t_start_min)
    return row


def run_scenarios(lp: LineParams, tw: TwinParams, op: OperatorParams, n_reps: int = 50, seed0: int = 1000,
                  disruptions: Sequence[str] = ("none", "outage", "regime"), days: int = 14,
                  policies: Sequence[str] = POLICIES, n_jobs: int = 1, dis_kwargs: Optional[Dict[str, dict]] = None) -> pd.DataFrame:
    dis_kwargs = dis_kwargs or {}
    jobs = [(p, seed0 + r, lp, tw, op, make_disruption(d, **dis_kwargs.get(d, {})), days, None)
            for d in set(["none", *disruptions]) for p in policies for r in range(n_reps)]
    if n_jobs > 1:
        with ProcessPoolExecutor(n_jobs) as ex:
            rows = list(ex.map(_one, jobs, chunksize=8))
    else:
        rows = [_one(j) for j in jobs]
    df = pd.DataFrame(rows)
    base = df[df.disruption == "none"].set_index(["policy", "seed"])
    df["lost_good"] = [base.loc[(p, s), "good"] - g if d != "none" else 0.0 for p, s, g, d in zip(df.policy, df.seed, df.good, df.disruption)]
    df["extra_kwh_per_good"] = [k - base.loc[(p, s), "kwh_per_good"] if d != "none" else 0.0 for p, s, k, d in zip(df.policy, df.seed, df.kwh_per_good, df.disruption)]
    return df


def _ci(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    if len(x) < 2: return (np.nan, np.nan, np.nan)
    m, se = x.mean(), x.std(ddof=1) / np.sqrt(len(x)); h = stats.t.ppf(0.975, len(x) - 1) * se
    return (m, m - h, m + h)


def summarize(df: pd.DataFrame, metrics: Iterable[str] = ("kwh_per_good", "scrap_frac", "failures", "pm_count", "unmet", "W_mean", "lost_good", "extra_kwh_per_good", "recovery_h")) -> pd.DataFrame:
    rows = []
    for (d, p), g in df.groupby(["disruption", "policy"]):
        for m in metrics:
            if m in g and g[m].notna().any():
                mu, lo, hi = _ci(g[m]); rows.append(dict(disruption=d, policy=p, metric=m, mean=mu, ci_lo=lo, ci_hi=hi, n=int(g[m].notna().sum())))
    return pd.DataFrame(rows)


def paired_contrasts(df: pd.DataFrame, metrics: Iterable[str] = ("kwh_per_good", "failures", "unmet", "lost_good", "W_mean", "scrap_frac"),
                     pairs=(("C", "P"), ("C", "M"), ("P", "M"))) -> pd.DataFrame:
    rows = []
    for d, gd in df.groupby("disruption"):
        for m in metrics:
            if m not in gd: continue
            wide = gd.pivot(index="seed", columns="policy", values=m)
            for a, b in pairs:
                x = (wide[a] - wide[b]).dropna()
                if len(x) < 3: continue
                mu, lo, hi = _ci(x); sd = x.std(ddof=1)
                rows.append(dict(disruption=d, metric=m, contrast=f"{a}-{b}", mean_diff=mu, ci_lo=lo, ci_hi=hi, dz=mu / sd if sd > 0 else np.nan, n=len(x)))
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- sensitivity & break-even
SENS_RANGES = dict(  # (object, field, low, high): ASSUMPTION ranges -> replace with data / experiment-based ranges
    sigma_cue=("op", "sigma_cue", 0.08, 0.35), cue_threshold=("op", "cue_threshold", 0.55, 0.85),
    contest_propensity=("op", "contest_propensity", 0.3, 1.0), delay_contest_min=("op", "delay_contest_min", 3.0, 20.0),
    w_contest=("op", "w_contest", 0.02, 0.15), gamma_w=("op", "gamma_w", 0.0, 2.0),
    twin_sigma_raw=("tw", "sigma_raw", 0.05, 0.25), twin_bias=("tw", "bias", 0.0, 0.25))


def lhs(n: int, d: int, rng: np.random.Generator) -> np.ndarray:
    u = (np.arange(n)[:, None] + rng.random((n, d))) / n
    for j in range(d): u[:, j] = rng.permutation(u[:, j])
    return u


def prcc(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Partial rank correlation coefficients of each column of X with y."""
    R = np.column_stack([stats.rankdata(X[:, j]) for j in range(X.shape[1])]); ry = stats.rankdata(y)
    out = []
    for j in range(R.shape[1]):
        others = np.column_stack([np.ones(len(ry)), np.delete(R, j, axis=1)])
        res_x = R[:, j] - others @ np.linalg.lstsq(others, R[:, j], rcond=None)[0]
        res_y = ry - others @ np.linalg.lstsq(others, ry, rcond=None)[0]
        out.append(np.corrcoef(res_x, res_y)[0, 1])
    return np.array(out)


def sensitivity(lp: LineParams, tw0: TwinParams, op0: OperatorParams, n_samples: int = 40, reps_each: int = 4, seed: int = 7,
                disruption: str = "regime", days: int = 14, ranges=SENS_RANGES) -> Dict[str, object]:
    rng = np.random.default_rng(seed); names = list(ranges); U = lhs(n_samples, len(names), rng)
    X = np.array([[ranges[n][2] + u * (ranges[n][3] - ranges[n][2]) for n, u in zip(names, row)] for row in U])
    Y = {k: [] for k in ["d_kwh_per_good", "d_failures", "d_unmet", "d_W"]}
    for row in X:
        tw, op = replace(tw0), replace(op0)
        for n, v in zip(names, row):
            obj, fld = ranges[n][0], ranges[n][1]; setattr(tw if obj == "tw" else op, fld, float(v))
        dz = make_disruption(disruption)
        acc = {k: [] for k in Y}
        for r in range(reps_each):
            s = 50000 + r
            a = _one(("C", s, lp, tw, op, dz, days, None)); b = _one(("P", s, lp, tw, op, dz, days, None))
            acc["d_kwh_per_good"].append(a["kwh_per_good"] - b["kwh_per_good"]); acc["d_failures"].append(a["failures"] - b["failures"])
            acc["d_unmet"].append(a["unmet"] - b["unmet"]); acc["d_W"].append(a["W_mean"] - b["W_mean"])
        for k in Y: Y[k].append(np.mean(acc[k]))
    tab = pd.DataFrame({k: prcc(X, np.array(v)) for k, v in Y.items()}, index=names)
    return dict(prcc=tab, samples=pd.DataFrame(X, columns=names).assign(**{k: v for k, v in Y.items()}))


def breakeven_grid(lp, tw0, op0, sigma_cue_vals=(0.10, 0.15, 0.25, 0.35), twin_bias_vals=(0.0, 0.10, 0.20, 0.30),
                   reps: int = 12, days: int = 14, disruption: str = "none") -> pd.DataFrame:
    rows = []
    for sc in sigma_cue_vals:
        for tb in twin_bias_vals:
            tw, op = replace(tw0, bias=tb), replace(op0, sigma_cue=sc); dz = make_disruption(disruption)
            d_e, d_f = [], []
            for r in range(reps):
                a = _one(("C", 70000 + r, lp, tw, op, dz, days, None)); b = _one(("P", 70000 + r, lp, tw, op, dz, days, None))
                d_e.append(a["kwh_per_good"] - b["kwh_per_good"]); d_f.append(a["failures"] - b["failures"])
            rows.append(dict(sigma_cue=sc, twin_bias=tb, d_kwh_per_good=np.mean(d_e), d_failures=np.mean(d_f)))
    return pd.DataFrame(rows)


def stress_scenarios(lp, tw0, op0, reps: int = 12, days: int = 60) -> pd.DataFrame:
    """Forward scenarios beyond the study window (assumption-based; label as scenarios, not forecasts)."""
    sc = {
        "baseline": (lp, tw0, op0),
        "ageing equipment (-25% life)": (replace(lp, mean_life_pieces=lp.mean_life_pieces * 0.75), tw0, op0),
        "operator skill erosion (cue noise x1.5)": (lp, tw0, replace(op0, sigma_cue=op0.sigma_cue * 1.5)),
        "twin model drift (+0.20 bias)": (lp, replace(tw0, bias=tw0.bias + 0.20), op0),
    }
    rows = []
    for name, (l, t, o) in sc.items():
        for p in POLICIES:
            for r in range(reps):
                row = _one((p, 90000 + r, l, t, o, make_disruption("none"), days, None)); row["scenario"] = name; rows.append(row)
    return pd.DataFrame(rows)


def plot_summary(df: pd.DataFrame, path: str, label: str = ""):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    mets = [("kwh_per_good", "kWh per good unit"), ("failures", "failures / 14 d"), ("lost_good", "good units lost to disruption"), ("W_mean", "mean operator workload index (model)")]
    fig, ax = plt.subplots(1, 4, figsize=(15, 3.8)); cols = dict(P="tab:blue", M="tab:orange", C="tab:green")
    for a, (m, t) in zip(ax, mets):
        for j, d in enumerate(["none", "outage", "regime"]):
            for k, p in enumerate(POLICIES):
                g = df[(df.disruption == d) & (df.policy == p)][m].dropna()
                if len(g) < 2: continue
                mu, lo, hi = _ci(g); a.errorbar(j + (k - 1) * 0.22, mu, yerr=[[mu - lo], [hi - mu]], fmt="o", color=cols[p], label=p if j == 0 else None, capsize=3)
        a.set_xticks(range(3)); a.set_xticklabels(["none", "outage", "regime"]); a.set_title(t, fontsize=10)
    ax[0].legend(title="policy")
    if label: fig.suptitle(label, color="red", fontsize=10)
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)
