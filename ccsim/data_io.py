"""
ccsim.data_io -- canonical industrial event-log schema, adapters, and a SYNTHETIC stand-in.

Canonical schema (three files in one folder):
  pieces.csv : piece_id, t_start_min, cycle_min, product_type, mean_current_A, defect(0/1)
  stops.csv  : t_start_min, duration_min, kind in {failure, pm, other}
  meta.json  : voltage_V, power_factor, three_phase(bool), idle_current_A, standby_current_A,
               source, synthetic(bool)

Real data (e.g. Hoelzl et al. 2023 CNC line) must be mapped onto this schema with adapt_tables().
The synthetic generator exists ONLY so the pipeline can be tested without the real files;
it is deliberately structurally different from the simulator (log-logistic life, gamma repair).
"""
from __future__ import annotations
import json, os
from typing import Dict, Tuple
import numpy as np
import pandas as pd

PIECES_COLS = ["piece_id", "t_start_min", "cycle_min", "product_type", "mean_current_A", "defect"]
STOPS_COLS = ["t_start_min", "duration_min", "kind"]


def save_canonical(folder: str, pieces: pd.DataFrame, stops: pd.DataFrame, meta: dict):
    os.makedirs(folder, exist_ok=True)
    pieces[PIECES_COLS].to_csv(os.path.join(folder, "pieces.csv"), index=False)
    stops[STOPS_COLS].to_csv(os.path.join(folder, "stops.csv"), index=False)
    with open(os.path.join(folder, "meta.json"), "w") as f:
        json.dump(meta, f, indent=2)


def load_canonical(folder: str) -> Tuple[pd.DataFrame, pd.DataFrame, dict]:
    pieces = pd.read_csv(os.path.join(folder, "pieces.csv"))
    stops = pd.read_csv(os.path.join(folder, "stops.csv"))
    with open(os.path.join(folder, "meta.json")) as f:
        meta = json.load(f)
    missing = [c for c in PIECES_COLS if c not in pieces] + [c for c in STOPS_COLS if c not in stops]
    if missing:
        raise ValueError(f"canonical files lack columns: {missing}")
    return pieces.sort_values("t_start_min").reset_index(drop=True), stops.sort_values("t_start_min").reset_index(drop=True), meta


def adapt_tables(raw_pieces: pd.DataFrame, raw_events: pd.DataFrame, mapping: Dict[str, dict]):
    """Map raw DataFrames onto the canonical schema.

    mapping = {"pieces": {"piece_id": "<src col>", "t_start_min": ("<src col>", scale_to_minutes), ...},
               "stops":  {"t_start_min": (...), "duration_min": (...), "kind": ("<src col>", {src_label: 'failure'|'pm'|'other'})}}
    A value may be a column name, a (column, multiplier) tuple, or (column, dict) for label recoding.
    NOTE: the source files of the candidate real dataset were NOT inspected in the authoring
    environment (no network access); this mapping must be written after inspecting them.
    """
    def apply(df, spec):
        out = {}
        for tgt, src in spec.items():
            if isinstance(src, str):
                out[tgt] = df[src]
            else:
                col, how = src
                out[tgt] = df[col].map(how) if isinstance(how, dict) else df[col] * how
        return pd.DataFrame(out)
    return apply(raw_pieces, mapping["pieces"]), apply(raw_events, mapping["stops"])


def load_h5_tables(path: str, datasets: Dict[str, str]) -> Dict[str, pd.DataFrame]:
    """Read named datasets from an HDF5 file into DataFrames (requires h5py)."""
    try:
        import h5py
    except ImportError as e:
        raise ImportError("pip install h5py to read .h5 industrial datasets") from e
    out = {}
    with h5py.File(path, "r") as f:
        for name, key in datasets.items():
            out[name] = pd.DataFrame(np.asarray(f[key]))
    return out


# --------------------------------------------------------------------------- synthetic stand-in
def make_synthetic_standin(seed: int = 1, days: int = 120, pm_every: int = 700):
    """SYNTHETIC single-machine event log. NOT real data. For testing the pipeline only."""
    rng = np.random.default_rng(seed)
    probs = np.array([.25, .2, .2, .15, .12, .08]); cyc = np.array([2.8, 3.1, 3.5, 3.9, 4.3, 5.0])
    wf = np.array([.9, 1.0, 1.05, 1.15, 1.25, 1.4]); cur = 11.0 + 0.9 * np.arange(6)
    def life():  # log-logistic, mean ~600 wear units
        u = rng.random(); return 500.0 * (u / (1 - u)) ** (1 / 3.0)
    rows, stops = [], []
    t, age, L, since_pm, pid = 0.0, 0.0, life(), 0, 0
    T = days * 1440.0
    while t < T:
        k = rng.choice(6, p=probs)
        ct = rng.gamma(25.0, cyc[k] / 25.0)
        inc = wf[k] * rng.lognormal(-0.03, 0.25)
        pid += 1
        if age + inc >= L:                      # failure mid-cycle, piece lost
            tf = t + rng.random() * ct
            d = rng.gamma(2.0, 75.0)
            rows.append((pid, t, tf - t, k, cur[k] + rng.normal(0, .3), 1))
            stops.append((tf, d, "failure"))
            t = tf + d; age, L, since_pm = 0.0, life(), 0
            continue
        h = age / L
        defect = int(rng.random() < 0.004 + 0.03 * h * h)
        rows.append((pid, t, ct, k, cur[k] + rng.normal(0, .3), defect))
        t += ct; age += inc; since_pm += 1
        if since_pm >= pm_every:
            d = rng.gamma(30.0, 40.0 / 30.0)
            stops.append((t, d, "pm")); t += d; age, L, since_pm = 0.0, life(), 0
    pieces = pd.DataFrame(rows, columns=PIECES_COLS)
    stops = pd.DataFrame(stops, columns=STOPS_COLS)
    meta = dict(voltage_V=400.0, power_factor=0.85, three_phase=True, idle_current_A=3.0,
                standby_current_A=1.2, source="SYNTHETIC STAND-IN (not real data)", synthetic=True)
    return pieces, stops, meta
