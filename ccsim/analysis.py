"""
ccsim.analysis -- power analysis and confirmatory statistics for the within-subject P/M/C experiment.
Primary contrasts: C-P and C-M (and P-M exploratory) on each primary outcome; Holm correction within outcome family.
"""
from __future__ import annotations
import math
from typing import Dict, Iterable, List, Tuple
import numpy as np, pandas as pd
from scipy import stats


def power_paired(dz: float, n: int, alpha: float = 0.05) -> float:
    df = n - 1; nc = dz * math.sqrt(n); tcrit = stats.t.ppf(1 - alpha / 2, df)
    return float(1 - stats.nct.cdf(tcrit, df, nc) + stats.nct.cdf(-tcrit, df, nc))


def n_for_power(dz: float, power: float = 0.80, alpha: float = 0.05) -> int:
    n = 4
    while power_paired(dz, n, alpha) < power and n < 2000: n += 1
    return n


def holm(p: Iterable[float]) -> np.ndarray:
    p = np.asarray(list(p), float); m = len(p); order = np.argsort(p); adj = np.empty(m); run = 0.0
    for rank, idx in enumerate(order):
        run = max(run, (m - rank) * p[idx]); adj[idx] = min(1.0, run)
    return adj


def tost_paired(d: np.ndarray, margin: float, alpha: float = 0.05) -> float:
    n = len(d); m, se = d.mean(), d.std(ddof=1) / math.sqrt(n)
    return float(max(1 - stats.t.cdf((m + margin) / se, n - 1), stats.t.cdf((m - margin) / se, n - 1)))


def paired_analysis(blocks: pd.DataFrame, outcome: str, contrasts=(("C", "P"), ("C", "M"), ("P", "M")), nonineq_margin: float = None) -> Dict[str, pd.DataFrame]:
    """blocks: one row per participant x condition (columns participant, condition, <outcome>)."""
    w = blocks.pivot(index="participant", columns="condition", values=outcome).dropna()
    desc = w.agg(["mean", "std", "median"]).T.assign(n=len(w))
    rows = []
    for a, b in contrasts:
        d = (w[a] - w[b]).values; n = len(d); m, sd = d.mean(), d.std(ddof=1); se = sd / math.sqrt(n)
        t, p = stats.ttest_1samp(d, 0.0); h = stats.t.ppf(0.975, n - 1) * se
        try: pw = stats.wilcoxon(d).pvalue
        except ValueError: pw = np.nan
        r = dict(contrast=f"{a}-{b}", mean_diff=m, ci_lo=m - h, ci_hi=m + h, dz=m / sd if sd > 0 else np.nan, t=t, p=p, p_wilcoxon=pw, n=n)
        if nonineq_margin is not None: r["p_tost"] = tost_paired(d, nonineq_margin)
        rows.append(r)
    c = pd.DataFrame(rows); c["p_holm"] = holm(c.p)
    omni = stats.friedmanchisquare(*[w[k] for k in w.columns]) if w.shape[1] >= 3 else None
    return dict(descriptives=desc, contrasts=c, friedman_p=None if omni is None else float(omni.pvalue))


def mixed_model(blocks: pd.DataFrame, outcome: str):
    """outcome ~ condition + block_position + scenario_set + (1|participant); needs statsmodels."""
    try:
        import statsmodels.formula.api as smf
    except ImportError:
        return None
    m = smf.mixedlm(f"{outcome} ~ C(condition) + C(block) + C(scenario_set)", blocks, groups=blocks["participant"]).fit()
    return m


def simulate_pilot_blocks(n: int = 42, seed: int = 3) -> pd.DataFrame:
    """SYNTHETIC participant-level data to exercise the analysis code. Not evidence of anything."""
    from .experiment import assign
    rng = np.random.default_rng(seed); a = assign(n); u = rng.normal(0, 8, n)
    eff = dict(tlx=dict(P=38, M=55, C=47), autonomy=dict(P=2.8, M=5.4, C=5.0))
    a["tlx"] = [eff["tlx"][c] + u[p] + rng.normal(0, 9) for p, c in zip(a.participant, a.condition)]
    a["autonomy"] = [eff["autonomy"][c] + 0.1 * u[p] + rng.normal(0, 0.9) for p, c in zip(a.participant, a.condition)]
    return a
