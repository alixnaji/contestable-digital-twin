"""Generator-quality diagnostics (protocol 8). Report-only: these functions return numbers and
never modify data. Thresholds are registered before the main run."""
from __future__ import annotations
import numpy as np
import pandas as pd
from scipy import stats


def trait_fidelity(panel: pd.DataFrame, behaviour: pd.DataFrame, checks) -> pd.DataFrame:
    """checks: list of (panel_col, behaviour_col, expected_sign). Agent-level Spearman."""
    m = panel.merge(behaviour, on="agent_id")
    rows = []
    for a, b, sign in checks:
        rho, p = stats.spearmanr(m[a], m[b])
        rows.append(dict(trait=a, behaviour=b, rho=rho, p=p, expected=sign, ok=bool(np.sign(rho) == sign)))
    return pd.DataFrame(rows)


def dispersion_ratio(sim_values, ref_sd: float) -> float:
    """Simulated SD over published SD. Values well below 1 flag under-dispersion."""
    return float(np.std(sim_values, ddof=1) / ref_sd)


def heaping_index(values, step: int = 5) -> float:
    """Observed share of integer values divisible by `step`, divided by the chance share 1/step."""
    v = np.asarray(values).astype(int)
    return float(np.mean(v % step == 0) * step)


def straightlining(df: pd.DataFrame, item_cols, group_cols) -> float:
    """Share of groups (e.g. agent x block) whose items are all identical."""
    same = df.groupby(group_cols)[item_cols].apply(lambda g: bool((g.nunique(axis=1) == 1).all()))
    return float(same.mean())


def icc_oneway(df: pd.DataFrame, value: str, group: str) -> float:
    g = df.groupby(group)[value]
    k = g.size().mean(); msb = g.mean().var(ddof=1) * k; msw = g.var(ddof=1).mean()
    return float((msb - msw) / (msb + (k - 1) * msw))


def benford_first_digit(values, min_orders: float = 2.0):
    """Chi-square p-value of first-digit counts vs Benford. Returns None unless the positive
    values span at least `min_orders` orders of magnitude (the test is otherwise uninformative)."""
    v = np.asarray(values, float); v = v[v > 0]
    if len(v) < 100 or np.log10(v.max() / v.min()) < min_orders:
        return None
    d = (v / 10 ** np.floor(np.log10(v))).astype(int)
    obs = np.bincount(d, minlength=10)[1:10]
    exp = len(v) * np.log10(1 + 1 / np.arange(1, 10))
    return float(stats.chisquare(obs, exp).pvalue)
