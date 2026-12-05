#!/usr/bin/env python3
"""
Stage 3: Symmetric Fair-Budget Comparative Optimization (P*, M*, C*, C*_Pth)
+ Unilateral Override Benchmarks (C_ovr, C_ovr_hold) on both N=28 synthetic
and N=30 empirical practitioner panels.

Usage (from project root):
    python synthops/run_fair_comparison.py --jobs 6
    python synthops/run_fair_comparison.py --quick --jobs 4
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd

_HERE = Path(__file__).resolve().parent
_ROOT = _HERE.parent
sys.path.insert(0, str(_HERE))
sys.path.insert(0, str(_ROOT))

from ccsim.model import LineParams, LineSim, OperatorParams, TwinParams  # noqa: E402
from ccsim.scenarios import make_disruption                              # noqa: E402
from panel import generate_panel, panel_hash                             # noqa: E402
from run_full_pipeline import (                                          # noqa: E402
    Cfg,
    DISRUPTIONS,
    KEEP,
    PLANT_METRICS,
    _to_md,
    median_op,
    paired_table,
    sha256_file,
    traits_to_op,
    tuned_threshold,
)

EVAL_DIS = ("D0_none", "D2_regime_strong")
FAIR_TUNE_SEED0 = 400000

# Equal 30-candidate grids per architecture
P_THETA = (0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85)  # 10
P_LAG = (0.0, 360.0, 720.0)                                             # 3  -> 30

M_FRAC = (0.50, 0.70, 0.85, 1.00, 99.0)                                 # 5
M_THR = (1.00, 1.20, 1.40, 1.60, 1.80, 99.0)                            # 6  -> 30

C_HOLD = (0.0, 120.0)                                                    # 2
C_INFLATE_K = (0.0, 2.0, 4.0, 6.0, 8.0)                                 # 5
C_SIGMA_FUSE = (0.10, 0.15, 0.25)                                       # 3  -> 30


def say(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def _sim_job(args):
    meta, pol, seed, lp, tw, op, dname, cad, days, dis_day, recal_lag = args
    kind, kw = DISRUPTIONS[dname]
    dis = make_disruption(kind, dis_day, **kw)
    if recal_lag is not None and dis.kind == "regime":
        dis = replace(dis, twin_recal_lag_min=recal_lag)
    sim = LineSim(
        lp,
        pol,
        tw=tw,
        op=op,
        seed=seed,
        horizon_min=days * 1440.0,
        disruption=dis,
        decide_every_min=cad,
    )
    r = sim.run()
    row = dict(meta)
    row.update(policy=pol, dis=dname, seed=seed)
    row.update({k: r[k] for k in KEEP})
    return row


def run_pool(jobs: list, n_jobs: int) -> pd.DataFrame:
    if n_jobs > 1:
        with ProcessPoolExecutor(n_jobs) as ex:
            return pd.DataFrame(list(ex.map(_sim_job, jobs, chunksize=12)))
    return pd.DataFrame([_sim_job(j) for j in jobs])


def check_boundary(best: dict, grids: dict[str, tuple]) -> list[str]:
    edges = []
    for k, g in grids.items():
        finite = [v for v in g if v < 50.0]
        if not finite:
            continue
        val = best[k]
        if val < 50.0 and val in (min(finite), max(finite)):
            edges.append(f"{k}={val}")
    return edges


def tune_all(cfg: Cfg, lp: LineParams, tw: TwinParams, med_op: OperatorParams, tune_reps: int):
    # 1. Tune P* (30 candidates)
    say(f"Tuning P* (30 candidates x 2 dis x {tune_reps} reps)...")
    jobs_p = []
    for th in P_THETA:
        for lag in P_LAG:
            t = replace(tw, theta=th)
            for dn in EVAL_DIS:
                for r in range(tune_reps):
                    jobs_p.append(
                        ({"theta": th, "lag": lag, "rep": r}, "P", FAIR_TUNE_SEED0 + r,
                         lp, t, med_op, dn, cfg.cadence_min, cfg.days, cfg.dis_day, lag)
                    )
    df_p = run_pool(jobs_p, cfg.n_jobs)
    tbl_p = df_p.groupby(["theta", "lag"])[["good", "failures", "pm_count", "unmet"]].mean().reset_index()
    tbl_p = tbl_p.sort_values(["good", "failures"], ascending=[False, True]).reset_index(drop=True)
    best_p = {"theta": float(tbl_p.iloc[0]["theta"]), "lag": float(tbl_p.iloc[0]["lag"])}
    best_p["boundary"] = check_boundary(best_p, {"theta": P_THETA, "lag": P_LAG})

    # 2. Tune M* (30 candidates)
    say(f"Tuning M* (30 candidates x 2 dis x {tune_reps} reps)...")
    jobs_m = []
    for f in M_FRAC:
        for b in M_THR:
            o = replace(med_op, fixed_pm_interval_frac=f, cue_threshold=b)
            for dn in EVAL_DIS:
                for r in range(tune_reps):
                    jobs_m.append(
                        ({"frac": f, "thr": b, "rep": r}, "M", FAIR_TUNE_SEED0 + r,
                         lp, tw, o, dn, cfg.cadence_min, cfg.days, cfg.dis_day, None)
                    )
    df_m = run_pool(jobs_m, cfg.n_jobs)
    tbl_m = df_m.groupby(["frac", "thr"])[["good", "failures", "pm_count", "unmet"]].mean().reset_index()
    tbl_m = tbl_m.sort_values(["good", "failures"], ascending=[False, True]).reset_index(drop=True)
    best_m = {"frac": float(tbl_m.iloc[0]["frac"]), "thr": float(tbl_m.iloc[0]["thr"])}
    best_m["boundary"] = check_boundary(best_m, {"frac": M_FRAC, "thr": M_THR})

    # 3. Tune C* (30 candidates; default twin theta=0.80, lag=720)
    say(f"Tuning C* (30 candidates x 2 dis x {tune_reps} reps)...")
    jobs_c = []
    for h in C_HOLD:
        for k in C_INFLATE_K:
            for sf in C_SIGMA_FUSE:
                t = replace(tw, sigma_fuse=sf, fuse_inflate_k=k)
                o = replace(med_op, contest_hold_min=h)
                for dn in EVAL_DIS:
                    for r in range(tune_reps):
                        jobs_c.append(
                            ({"hold": h, "k": k, "sigma_fuse": sf, "rep": r}, "C", FAIR_TUNE_SEED0 + r,
                             lp, t, o, dn, cfg.cadence_min, cfg.days, cfg.dis_day, None)
                        )
    df_c = run_pool(jobs_c, cfg.n_jobs)
    tbl_c = df_c.groupby(["hold", "k", "sigma_fuse"])[["good", "failures", "pm_count", "unmet"]].mean().reset_index()
    tbl_c = tbl_c.sort_values(["good", "failures"], ascending=[False, True]).reset_index(drop=True)
    best_c = {
        "hold": float(tbl_c.iloc[0]["hold"]),
        "k": float(tbl_c.iloc[0]["k"]),
        "sigma_fuse": float(tbl_c.iloc[0]["sigma_fuse"]),
    }
    best_c["boundary"] = check_boundary(best_c, {"hold": C_HOLD, "k": C_INFLATE_K, "sigma_fuse": C_SIGMA_FUSE})

    return (best_p, tbl_p), (best_m, tbl_m), (best_c, tbl_c)


def evaluate_panel(
    panel_name: str,
    panel_df: pd.DataFrame,
    ops: dict[str, OperatorParams],
    cfg: Cfg,
    lp: LineParams,
    tw: TwinParams,
    best_p: dict,
    best_m: dict,
    best_c: dict,
    eval_reps: int,
) -> pd.DataFrame:
    """Evaluate P*, M*, C*, C*_Pth, C_ovr (hold=0), C_ovr_hold (hold=120) on evaluation seeds."""
    # P* is invariant across operators; run once per (dis, rep) and broadcast
    tw_p = replace(tw, theta=best_p["theta"])
    first_op = next(iter(ops.values()))
    p_jobs = [
        ({"panel": panel_name, "regime": "P_star", "rep": r}, "P", cfg.rep_seed0 + r,
         lp, tw_p, first_op, dn, cfg.cadence_min, cfg.days, cfg.dis_day, best_p["lag"])
        for dn in EVAL_DIS
        for r in range(eval_reps)
    ]
    df_p_base = run_pool(p_jobs, cfg.n_jobs)
    p_rows = []
    for aid in panel_df["agent_id"]:
        tmp = df_p_base.copy()
        tmp["agent_id"] = aid
        p_rows.append(tmp)
    df_p_all = pd.concat(p_rows, ignore_index=True)

    # Operator-dependent regimes
    tw_c = replace(tw, sigma_fuse=best_c["sigma_fuse"], fuse_inflate_k=best_c["k"])
    tw_cp = replace(tw_c, theta=best_p["theta"])

    jobs = []
    for _, row in panel_df.iterrows():
        aid = row["agent_id"]
        op = ops[aid]
        pm_bias = float(row["pm_bias"])

        configs = [
            ("M_star", "M", tw, replace(op, fixed_pm_interval_frac=best_m["frac"],
                                        cue_threshold=tuned_threshold(best_m["thr"], pm_bias)), None),
            ("C_star", "C", tw_c, replace(op, contest_hold_min=best_c["hold"]), None),
            ("C_star_Pth", "C", tw_cp, replace(op, contest_hold_min=best_c["hold"]), best_p["lag"]),
            ("C_ovr", "C", tw, replace(op, contest_hold_min=0.0, unilateral_override=True), None),
            ("C_ovr_hold", "C", tw, replace(op, contest_hold_min=120.0, unilateral_override=True), None),
        ]
        for reg, pol, t_use, o_use, lag_use in configs:
            for dn in EVAL_DIS:
                for r in range(eval_reps):
                    jobs.append(
                        ({"panel": panel_name, "agent_id": aid, "regime": reg, "rep": r},
                         pol, cfg.rep_seed0 + r, lp, t_use, o_use, dn,
                         cfg.cadence_min, cfg.days, cfg.dis_day, lag_use)
                    )

    say(f"Evaluating {panel_name} ({len(jobs)} operator-dependent runs + {len(p_jobs)} P* runs)...")
    df_rest = run_pool(jobs, cfg.n_jobs)
    return pd.concat([df_p_all, df_rest], ignore_index=True)


def load_empirical_ops(emp_csv: Path, med_synth_op: OperatorParams):
    df = pd.read_csv(emp_csv)
    ops = {}
    for _, r in df.iterrows():
        ops[str(r["agent_id"])] = replace(
            med_synth_op,
            sigma_cue=float(r["sigma_cue"]),
            cue_threshold=float(r["cue_threshold"]),
            contest_propensity=float(r["contest_propensity"]),
            gamma_w=float(r["gamma_w"]),
            tau_w_min=float(r["tau_w_min"]),
            delay_contest_min=float(r["delay_contest_min"]),
        )
    return df, ops


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--emp-panel", type=Path, default=_ROOT / "runs" / "empirical_n30" / "empirical_panel.csv")
    ap.add_argument("--out", type=Path, default=_ROOT / "runs" / "fair_comparison")
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()

    # Verify the required field is present in ccsim/model.py
    if not hasattr(OperatorParams(), "unilateral_override"):
        raise SystemExit("ERROR: Please add `unilateral_override: bool = False` to OperatorParams in ccsim/model.py first.")

    t0 = time.time()
    cfg = Cfg(n_jobs=args.jobs)
    tune_reps = 3 if args.quick else 8
    eval_reps = 3 if args.quick else 10
    (args.out / "tables").mkdir(parents=True, exist_ok=True)
    save = lambda df, name: df.to_csv(args.out / "tables" / name, index=False)

    lp, tw = LineParams(), TwinParams()
    synth_panel = generate_panel(cfg.seed)
    synth_ops = {r["agent_id"]: traits_to_op(r, cfg) for _, r in synth_panel.iterrows()}
    med_op = median_op(list(synth_ops.values()))

    (best_p, tbl_p), (best_m, tbl_m), (best_c, tbl_c) = tune_all(cfg, lp, tw, med_op, tune_reps)
    save(tbl_p, "F_tune_P.csv")
    save(tbl_m, "F_tune_M.csv")
    save(tbl_c, "F_tune_C.csv")
    say(f"Best P*: {best_p} | Best M*: {best_m} | Best C*: {best_c}")

    dfs = [evaluate_panel("synth_N28", synth_panel, synth_ops, cfg, lp, tw, best_p, best_m, best_c, eval_reps)]
    if args.emp_panel.exists():
        emp_panel, emp_ops = load_empirical_ops(args.emp_panel, med_op)
        dfs.append(evaluate_panel("emp_N30", emp_panel, emp_ops, cfg, lp, tw, best_p, best_m, best_c, eval_reps))
    else:
        say(f"WARNING: {args.emp_panel} not found; evaluating synthetic N=28 panel only.")

    df_all = pd.concat(dfs, ignore_index=True)
    save(df_all, "F_eval_runs.csv")

    levels = (
        df_all.groupby(["panel", "dis", "regime"])[PLANT_METRICS + ["contests", "contest_changed", "contest_helpful", "contest_harmful"]]
        .mean()
        .reset_index()
    )
    save(levels, "F_levels.csv")

    pairs = [
        ("C_star", "P_star"),
        ("C_star_Pth", "P_star"),
        ("C_star", "M_star"),
        ("C_star_Pth", "M_star"),
        ("M_star", "P_star"),
        ("C_ovr", "P_star"),
        ("C_ovr", "C_star"),
        ("C_ovr_hold", "C_ovr"),
    ]
    contrasts = paired_table(df_all, ["panel", "dis"], pairs, ["good", "failures", "unmet", "pm_count", "W_mean"])
    save(contrasts, "F_contrasts.csv")

    # Collect SHA-256 hashes for reproducibility manifest (Stage 4)
    hash_targets = [
        _ROOT / "ccsim" / "model.py",
        _HERE / "panel.py",
        _HERE / "tracker.py",
        _HERE / "run_full_pipeline.py",
        _HERE / "run_round2_checks.py",
        _HERE / "run_empirical_bridge.py",
        Path(__file__),
    ]
    hashes = {str(p.relative_to(_ROOT)): sha256_file(p) for p in hash_targets if p.exists()}

    manifest = dict(
        config=asdict(cfg),
        tune_seed0=FAIR_TUNE_SEED0,
        tune_reps=tune_reps,
        eval_reps=eval_reps,
        budget_per_arch=dict(P=len(P_THETA) * len(P_LAG), M=len(M_FRAC) * len(M_THR), C=len(C_HOLD) * len(C_INFLATE_K) * len(C_SIGMA_FUSE)),
        best_P=best_p,
        best_M=best_m,
        best_C=best_c,
        file_sha256=hashes,
        python=platform.python_version(),
        elapsed_s=round(time.time() - t0, 1),
    )
    (args.out / "run_manifest.json").write_text(json.dumps(manifest, indent=1, default=str), encoding="utf-8")

    # Compact Markdown summary
    def fmt_ci(r):
        return f"{r.mean_diff:+.2f} [{r.ci_lo:+.2f}, {r.ci_hi:+.2f}]"

    md = StringIO()
    md.write("# Stage 3: Fair-Budget Comparative Optimization & Override Benchmark\n\n")
    md.write(f"- **Budget:** 30 candidates per architecture; tuning seeds `{FAIR_TUNE_SEED0}..{FAIR_TUNE_SEED0 + tune_reps - 1}` (pooled D0+D2); eval seeds `{cfg.rep_seed0}..{cfg.rep_seed0 + eval_reps - 1}`; elapsed `{time.time() - t0:.1f}s`\n")
    md.write(f"- **Best `P*`:** theta={best_p['theta']}, recal_lag={best_p['lag']} min (boundary hits: {best_p['boundary'] or 'NONE'})\n")
    md.write(f"- **Best `M*`:** frac={best_m['frac']}, thr={best_m['thr']} (boundary hits: {best_m['boundary'] or 'NONE'})\n")
    md.write(f"- **Best `C*`:** hold={best_c['hold']} min, k={best_c['k']}, sigma_fuse={best_c['sigma_fuse']} (boundary hits: {best_c['boundary'] or 'NONE'})\n\n")

    md.write("## 1. Top-3 Tuning Candidates per Architecture (Pooled D0+D2)\n")
    md.write("**P\\***\n" + _to_md(tbl_p.head(3), nd=2) + "\n\n")
    md.write("**M\\***\n" + _to_md(tbl_m.head(3), nd=2) + "\n\n")
    md.write("**C\\***\n" + _to_md(tbl_c.head(3), nd=2) + "\n\n")

    md.write("## 2. Absolute Levels on Disjoint Evaluation Seeds\n")
    md.write(_to_md(levels[["panel", "dis", "regime", "good", "failures", "unmet", "pm_count", "W_mean", "contests", "contest_changed"]], nd=2) + "\n\n")

    md.write("## 3. Key Paired Contrasts (good units & failures, 95% t-CI across reps)\n")
    cc = contrasts[contrasts["metric"].isin(["good", "failures"])].copy()
    cc["diff [95% CI]"] = cc.apply(fmt_ci, axis=1)
    md.write(_to_md(cc[["panel", "dis", "metric", "contrast", "diff [95% CI]", "frac_agents_neg"]], nd=2) + "\n\n")

    md.write("## 4. Reproducibility SHA-256 Hashes\n")
    for k, v in hashes.items():
        md.write(f"- `{k}`: `{v}`\n")

    out_md = args.out / "fair_comparison_summary.md"
    out_md.write_text(md.getvalue(), encoding="utf-8")
    print(md.getvalue())
    say(f"Saved summary -> {out_md}")


if __name__ == "__main__":
    main()
