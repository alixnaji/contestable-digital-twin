#!/usr/bin/env python3
"""
Stage 2: Empirical-to-Simulator Bridge (N=30 practitioners -> ccsim plant replay).

Reads CDT_participants_all.csv and CDT_trials_all.csv, extracts per-participant
OperatorParams (direct sigma_cue from sigma_est, EB-shrunk contest_propensity from
contest_when_disagree, logistic-fitted manual cue_threshold from Block M), replays
all 30 participants through LineSim on the exact v2 evaluation seeds (31000-31009)
under D0_none and D2_regime_strong, and compares the empirical replay against the
N=28 synthetic panel in runs/v2_seed42_tightened.

Usage (from project root):
    python synthops/run_empirical_bridge.py --data-dir . --jobs 6
    python synthops/run_empirical_bridge.py --data-dir . --quick   # smoke test
"""
from __future__ import annotations

import argparse
import hashlib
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
from scipy import optimize, stats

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

EMP_DISRUPTIONS = ("D0_none", "D2_regime_strong")
EMP_REGIMES = ("P", "M0", "M", "C")


def say(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def fit_manual_threshold(df_m: pd.DataFrame) -> float:
    """L2-regularized logistic midpoint of action_pm on est_own in Block M."""
    x = df_m["est_own"].to_numpy(dtype=float)
    y = df_m["action_pm"].to_numpy(dtype=float)
    if len(x) < 4 or y.min() == y.max():
        return np.nan

    def nll(params: np.ndarray) -> float:
        b0, b1 = params
        z = np.clip(b0 + b1 * x, -30.0, 30.0)
        p = 1.0 / (1.0 + np.exp(-z))
        eps = 1e-9
        return float(-np.sum(y * np.log(p + eps) + (1 - y) * np.log(1 - p + eps)) + 1e-3 * (b0**2 + b1**2))

    res = optimize.minimize(nll, x0=np.array([-5.0, 8.0]), method="BFGS")
    b0, b1 = res.x
    if b1 <= 0.1:
        return np.nan
    return float(np.clip(-b0 / b1, 0.35, 0.90))


def build_empirical_panel(
    p_csv: Path,
    t_csv: Path,
    med_synth_op: OperatorParams,
    eb_prior_n: float = 2.0,
) -> tuple[pd.DataFrame, dict[str, OperatorParams]]:
    """Convert N=30 field-lab exports into a ccsim-compatible panel and OperatorParams map."""
    df_p = pd.read_csv(p_csv)
    df_t = pd.read_csv(t_csv)

    # 1. Manual threshold c_thr from Block M
    m_thrs = df_t[df_t["mode"] == "M"].groupby("pid").apply(fit_manual_threshold, include_groups=False)
    med_cthr = float(m_thrs.dropna().median()) if m_thrs.notna().any() else 0.70

    # 2. Empirical-Bayes shrunk contest propensity when disagreeing in Block C
    df_c = df_t[df_t["mode"] == "C"].copy()
    df_c["disagree"] = (df_c["own_pm"] != df_c["twin_rec_pm"]).astype(int)
    dis_stats = df_c[df_c["disagree"] == 1].groupby("pid")["contested"].agg(["count", "sum"])
    global_k = float(df_c.loc[df_c["disagree"] == 1, "contested"].mean())

    # 3. Median contested decision RT (s) for reporting
    rt_con = df_c[df_c["contested"] == 1].groupby("pid")["rt_dec_ms"].median() / 1000.0

    rows = []
    ops: dict[str, OperatorParams] = {}
    for _, r in df_p.iterrows():
        pid = str(r["pid"])
        sigma_cue = float(np.clip(float(r["sigma_est"]), 0.05, 0.90))
        d_emp = float(r["dprime_from_auc"])
        wc = float(r["wc_nominal"])

        c_thr_raw = float(m_thrs.get(pid, np.nan))
        c_thr = c_thr_raw if np.isfinite(c_thr_raw) else med_cthr

        n_dis = int(dis_stats.loc[pid, "count"]) if pid in dis_stats.index else 0
        k_sum = float(dis_stats.loc[pid, "sum"]) if pid in dis_stats.index else 0.0
        k_raw = k_sum / n_dis if n_dis > 0 else np.nan
        k_eb = float(np.clip((k_sum + eb_prior_n * global_k) / (n_dis + eb_prior_n), 0.05, 0.95))

        # Centered pm_bias proxy (used only for per-operator offset around tuned M base)
        pm_bias_emp = float((c_thr - med_cthr) / 0.15)

        op = replace(
            med_synth_op,
            sigma_cue=sigma_cue,
            cue_threshold=c_thr,
            contest_propensity=k_eb,
        )
        ops[pid] = op

        rows.append(
            dict(
                agent_id=pid,
                role=str(r.get("role", "unspecified")),
                years_experience=float(r.get("years", np.nan)),
                regime_order=str(r.get("order", "")),
                sigma_cue=round(sigma_cue, 4),
                d_floor=round(d_emp, 4),
                wc_nominal=round(wc, 4),
                c_thr_raw=round(c_thr_raw, 4) if np.isfinite(c_thr_raw) else np.nan,
                cue_threshold=round(c_thr, 4),
                pm_bias=round(pm_bias_emp, 4),
                n_disagree_C=n_dis,
                contest_prop_raw=round(k_raw, 4) if np.isfinite(k_raw) else np.nan,
                contest_propensity=round(k_eb, 4),
                rt_contest_s=round(float(rt_con.get(pid, np.nan)), 3) if pid in rt_con.index else np.nan,
                gamma_w=round(op.gamma_w, 4),
                tau_w_min=round(op.tau_w_min, 2),
                delay_contest_min=round(op.delay_contest_min, 2),
                synthetic=False,
            )
        )

    emp_panel = pd.DataFrame(rows).sort_values("agent_id").reset_index(drop=True)
    return emp_panel, ops


def _emp_job(a):
    meta, policy, seed, lp, tw, op, dname, cadence, days, dis_day = a
    kind, kw = DISRUPTIONS[dname]
    sim = LineSim(
        lp,
        policy,
        tw=tw,
        op=op,
        seed=seed,
        horizon_min=days * 1440.0,
        disruption=make_disruption(kind, dis_day, **kw),
        decide_every_min=cadence,
    )
    r = sim.run()
    row = dict(meta)
    row.update(policy=policy, seed=seed, dis=dname)
    row.update({k: r[k] for k in KEEP})
    return row


def run_jobs(jobs: list, n_jobs: int) -> pd.DataFrame:
    if n_jobs > 1:
        with ProcessPoolExecutor(n_jobs) as ex:
            rows = list(ex.map(_emp_job, jobs, chunksize=16))
    else:
        rows = [_emp_job(j) for j in jobs]
    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", type=Path, default=_ROOT)
    ap.add_argument("--synth-run", type=Path, default=_ROOT / "runs" / "v2_seed42_tightened")
    ap.add_argument("--out", type=Path, default=_ROOT / "runs" / "empirical_n30")
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--reps", type=int, default=None)
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()

    t0 = time.time()
    cfg = Cfg(n_jobs=args.jobs)
    if args.quick:
        cfg = replace(cfg, reps=3, quick=True)
    if args.reps is not None:
        cfg = replace(cfg, reps=args.reps)

    (args.out / "tables").mkdir(parents=True, exist_ok=True)
    save = lambda df, name: df.to_csv(args.out / "tables" / name, index=False)

    # Load tuned manual config from prior v2 manifest (falls back to frac=1.0, thr=1.2)
    tuned = {"frac": 1.0, "thr": 1.2}
    prior_manifest = args.synth_run / "run_manifest.json"
    if prior_manifest.exists():
        prior = json.loads(prior_manifest.read_text(encoding="utf-8"))
        tuned = prior.get("tuned_manual", tuned)

    # Compute synthetic-panel median operator for unmeasured plant-scale params (gamma_w, tau_w_min, delay_contest_min)
    synth_panel = generate_panel(cfg.seed)
    med_synth_op = median_op([traits_to_op(r, cfg) for _, r in synth_panel.iterrows()])

    p_csv = args.data_dir / "CDT_participants_all.csv"
    t_csv = args.data_dir / "CDT_trials_all.csv"
    emp_panel, emp_ops = build_empirical_panel(p_csv, t_csv, med_synth_op)
    emp_panel.to_csv(args.out / "empirical_panel.csv", index=False)

    say(
        f"Empirical panel N={len(emp_panel)} | median sigma_cue={emp_panel['sigma_cue'].median():.3f} "
        f"(synth median={med_synth_op.sigma_cue:.3f}) | tuned_M={tuned} | reps={cfg.reps} | jobs={cfg.n_jobs}"
    )

    lp, tw = LineParams(), TwinParams()
    jobs = []
    for _, row in emp_panel.iterrows():
        aid = row["agent_id"]
        op = emp_ops[aid]
        m_tuned = replace(
            op,
            fixed_pm_interval_frac=tuned["frac"],
            cue_threshold=tuned_threshold(tuned["thr"], float(row["pm_bias"])),
        )
        reg_map = {"P": ("P", op), "M0": ("M", op), "M": ("M", m_tuned), "C": ("C", op)}
        for reg, (pol, o) in reg_map.items():
            for dn in EMP_DISRUPTIONS:
                for r in range(cfg.reps):
                    jobs.append(
                        (
                            {"agent_id": aid, "regime": reg, "rep": r, "role": row["role"]},
                            pol,
                            cfg.rep_seed0 + r,
                            lp,
                            tw,
                            o,
                            dn,
                            cfg.cadence_min,
                            cfg.days,
                            cfg.dis_day,
                        )
                    )

    say(f"Running {len(jobs)} empirical-replay plant simulations...")
    df_runs = run_jobs(jobs, cfg.n_jobs)
    save(df_runs, "E_plant_runs.csv")

    # Verification V1: P must be invariant across participants within each (dis, rep)
    p_sub = df_runs[df_runs["regime"] == "P"]
    v1_max = int(p_sub.groupby(["dis", "rep"])[["good", "failures", "pm_count"]].nunique().max().max())

    levels = (
        df_runs.groupby(["dis", "regime"])[PLANT_METRICS + ["contests", "contest_helpful", "contest_harmful", "contest_changed"]]
        .mean()
        .reset_index()
    )
    save(levels, "E_levels.csv")

    pairs = [("C", "P"), ("C", "M"), ("C", "M0"), ("M", "M0")]
    contrasts = paired_table(df_runs, ["dis"], pairs, PLANT_METRICS)
    save(contrasts, "E_contrasts.csv")

    # Side-by-side comparison vs synthetic N=28 panel (if available)
    synth_c_path = args.synth_run / "tables" / "C_contrasts.csv"
    comp_df = pd.DataFrame()
    if synth_c_path.exists():
        sc = pd.read_csv(synth_c_path)
        sc = sc[sc["dis"].isin(EMP_DISRUPTIONS) & sc["metric"].isin(["good", "failures", "unmet", "W_mean"])]
        ec = contrasts[contrasts["metric"].isin(["good", "failures", "unmet", "W_mean"])]
        comp_df = ec.merge(
            sc[["dis", "metric", "contrast", "mean_diff", "ci_lo", "ci_hi"]],
            on=["dis", "metric", "contrast"],
            suffixes=("_emp30", "_synth28"),
        )
        save(comp_df, "E_vs_synth_comparison.csv")

    # Overlay empirical sigma_cue onto existing break-even grid (if available)
    be_path = args.synth_run / "tables" / "D_breakeven_grid.csv"
    be_summary = []
    if be_path.exists():
        be = pd.read_csv(be_path)
        be_d2 = be[(be["dis"] == "D2_regime_strong") & (be["metric"] == "good")]
        sig_vals = np.sort(be_d2["sigma_cue"].unique())
        # Map each participant to nearest break-even sigma_cue bin
        emp_sig = emp_panel["sigma_cue"].to_numpy()
        nearest = sig_vals[np.argmin(np.abs(emp_sig[:, None] - sig_vals[None, :]), axis=1)]
        for s_bin in sig_vals:
            cnt = int((nearest == s_bin).sum())
            if cnt > 0:
                sub = be_d2[be_d2["sigma_cue"] == s_bin].pivot(index="variant", columns="bias", values="mean_diff")
                be_summary.append((s_bin, cnt, 100.0 * cnt / len(emp_sig), sub))

    # Write manifest
    manifest = dict(
        config=asdict(cfg),
        tuned_manual=tuned,
        n_empirical=len(emp_panel),
        empirical_panel_sha256=panel_hash(emp_panel),
        participants_csv_sha256=sha256_file(p_csv),
        trials_csv_sha256=sha256_file(t_csv),
        script_sha256=sha256_file(Path(__file__)),
        model_sha256=sha256_file(_ROOT / "ccsim" / "model.py"),
        v1_p_invariance_max_unique=v1_max,
        python=platform.python_version(),
        elapsed_s=round(time.time() - t0, 1),
    )
    (args.out / "run_manifest.json").write_text(json.dumps(manifest, indent=1, default=str), encoding="utf-8")

    # Compact Markdown summary
    def fmt_ci(r, pref=""):
        m, lo, hi = r[f"mean_diff{pref}"], r[f"ci_lo{pref}"], r[f"ci_hi{pref}"]
        return f"{m:+.2f} [{lo:+.2f}, {hi:+.2f}]"

    md = StringIO()
    md.write("# Stage 2: Empirical-Panel Plant Replay Summary (N=30 Practitioners)\n\n")
    md.write(
        f"- **Panel:** N={len(emp_panel)} real practitioners (`synthetic=False`), reps={cfg.reps}, "
        f"seeds={cfg.rep_seed0}..{cfg.rep_seed0 + cfg.reps - 1}, elapsed={time.time() - t0:.1f}s\n"
    )
    md.write(
        f"- **Empirical vs. Synthetic median parameters:** "
        f"sigma_cue = {emp_panel['sigma_cue'].median():.3f} (IQR {emp_panel['sigma_cue'].quantile(0.25):.3f}–{emp_panel['sigma_cue'].quantile(0.75):.3f}) "
        f"vs. synth {med_synth_op.sigma_cue:.3f}; "
        f"contest_propensity = {emp_panel['contest_propensity'].median():.3f} vs. synth {med_synth_op.contest_propensity:.3f}; "
        f"c_thr (M0) = {emp_panel['cue_threshold'].median():.3f} vs. synth {med_synth_op.cue_threshold:.3f}\n"
    )
    md.write(f"- **Verification V1 (P invariance across participants):** max unique = {v1_max} ({'PASS' if v1_max == 1 else 'FAIL'})\n\n")

    md.write("## 1. Absolute Plant Levels (N=30 Empirical Replay)\n")
    md.write(_to_md(levels[["dis", "regime", "good", "failures", "unmet", "pm_count", "W_mean", "contests", "contest_changed"]], nd=2) + "\n\n")

    md.write("## 2. Paired Contrasts (N=30 Empirical Replay, 95% t-CI across reps)\n")
    cc = contrasts[contrasts["metric"].isin(["good", "failures", "unmet", "pm_count", "W_mean"])].copy()
    cc["diff [95% CI]"] = cc.apply(lambda r: fmt_ci(r, ""), axis=1)
    md.write(_to_md(cc[["dis", "metric", "contrast", "diff [95% CI]", "agent_min", "agent_med", "agent_max", "frac_agents_neg"]], nd=2) + "\n\n")

    if len(comp_df):
        md.write("## 3. Side-by-Side: Empirical N=30 Replay vs. Synthetic N=28 Panel\n")
        c2 = comp_df.copy()
        c2["Empirical N=30 [CI]"] = c2.apply(lambda r: fmt_ci(r, "_emp30"), axis=1)
        c2["Synthetic N=28 [CI]"] = c2.apply(lambda r: fmt_ci(r, "_synth28"), axis=1)
        md.write(_to_md(c2[["dis", "metric", "contrast", "Empirical N=30 [CI]", "Synthetic N=28 [CI]"]], nd=2) + "\n\n")

    if be_summary:
        md.write("## 4. Empirical Practitioners Mapped onto Break-Even Grid (D2, C − P good units)\n")
        for s_bin, cnt, pct, sub in be_summary:
            md.write(f"**Nearest sigma_cue bin = {s_bin:.2f}: {cnt}/30 participants ({pct:.1f}%)**\n\n")
            md.write(_to_md(sub, index=True, nd=1) + "\n\n")

    out_md = args.out / "empirical_bridge_summary.md"
    out_md.write_text(md.getvalue(), encoding="utf-8")
    print(md.getvalue())
    say(f"Saved summary -> {out_md}")


if __name__ == "__main__":
    main()