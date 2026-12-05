"""
run_round2_checks.py -- supplementary simulation checks.

Stages:
  S1  C-deficit ablations (hold=0, delay=0, kappa=0, combined) under D0 and D2
  S2  Placebo operator control (cue independent of latent wear h) under static & drift-aware fusion
  S3  P controls: tuned theta grid + faster/automatic recalibration lag (0 vs 720 min) under D2
  S4  Extended manual-baseline tuning grid (cue threshold past 1.2 -> 1.4..2.2, off)
  S5  PM counts & repair hours for drift-aware variants (C and P separately) across key grid points
  S6  Verification & scale checks:
        V5 Flow conservation (released == good + scrap + in_system)
        V6 Weibull run-to-failure sanity check (pieces/failure vs mean_life / mean_wf)
        V7 Warm-up exclusion check (full 14 d vs excluding first 2 d / 3 d)
        S6b Scale sensitivity (mean_life x2, repair_mean x0.5 and x2)

Usage:
    cd synthops
    python run_round2_checks.py --quick --jobs 4
    python run_round2_checks.py --jobs 6
"""
from __future__ import annotations

import argparse, os, sys, time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
sys.path.insert(0, str(_HERE.parent))

from panel import generate_panel
from ccsim.model import LineSim, LineParams, TwinParams, OperatorParams, RUN
from ccsim.scenarios import make_disruption
from run_full_pipeline import Cfg, DISRUPTIONS, traits_to_op, median_op, sem_ci, _to_md, say


def _sim_job(args):
    meta, pol, seed, lp, tw, op, dname, cad, days, dis_day, recal_lag = args
    kind, kw = DISRUPTIONS[dname]
    dis = make_disruption(kind, dis_day, **kw)
    if recal_lag is not None and dis.kind == "regime":
        dis = replace(dis, twin_recal_lag_min=recal_lag)
    sim = LineSim(lp, pol, tw=tw, op=op, seed=seed, horizon_min=days * 1440.0,
                  disruption=dis, decide_every_min=cad)
    r = sim.run()
    row = dict(meta)
    row.update(policy=pol, dis=dname, seed=seed,
               good=r["good"], failures=r["failures"], pm_count=r["pm_count"],
               unmet=r["unmet"], repair_h=r["repair_h"], pm_h=r["pm_h"],
               contests=r["contests"], contest_changed=r["contest_changed"])
    return row


def run_pool(jobs, n_jobs: int) -> pd.DataFrame:
    if n_jobs > 1:
        with ProcessPoolExecutor(n_jobs) as ex:
            return pd.DataFrame(list(ex.map(_sim_job, jobs, chunksize=8)))
    return pd.DataFrame([_sim_job(j) for j in jobs])


def s1_ablations(cfg, lp, tw, med_op, reps):
    variants = {
        "P_ref": ("P", med_op),
        "C_full": ("C", med_op),
        "C_no_hold": ("C", replace(med_op, contest_hold_min=0.0)),
        "C_no_delay": ("C", replace(med_op, delay_contest_min=0.0)),
        "C_no_hold_no_delay": ("C", replace(med_op, contest_hold_min=0.0, delay_contest_min=0.0)),
        "C_kappa0": ("C", replace(med_op, contest_propensity=0.0)),
    }
    jobs = []
    for dn in ("D0_none", "D2_regime_strong"):
        for vname, (pol, op) in variants.items():
            for r in range(reps):
                jobs.append(({"variant": vname, "rep": r}, pol, cfg.rep_seed0 + 2000 + r,
                             lp, tw, op, dn, cfg.cadence_min, cfg.days, cfg.dis_day, None))
    df = run_pool(jobs, cfg.n_jobs)
    return df.groupby(["dis", "variant"])[["good", "failures", "pm_count", "repair_h", "unmet"]].mean().reset_index()


def s2_placebo(cfg, lp, tw, med_op, reps):
    jobs = []
    for var, fk in (("static", {}), ("inflate_k4", dict(fuse_inflate_k=4.0))):
        for sc in (0.05, 0.20, 0.395, 0.80):
            for bias in (0.0, 0.20, 0.40):
                t = replace(tw, bias=bias, **fk)
                for mode, op_kw in (("P", {}), ("C_real", dict(sigma_cue=sc, cue_placebo=False)),
                                    ("C_placebo", dict(sigma_cue=sc, cue_placebo=True))):
                    pol = "P" if mode == "P" else "C"
                    o = replace(med_op, **op_kw)
                    for r in range(reps):
                        jobs.append(({"variant": var, "sigma_cue": sc, "bias": bias, "mode": mode, "rep": r},
                                     pol, cfg.rep_seed0 + 3000 + r, lp, t, o, "D2_regime_strong",
                                     cfg.cadence_min, cfg.days, cfg.dis_day, None))
    df = run_pool(jobs, cfg.n_jobs)
    return df.groupby(["variant", "sigma_cue", "bias", "mode"])[["good", "failures", "pm_count", "repair_h"]].mean().reset_index()


def s3_p_controls(cfg, lp, tw, med_op, reps):
    jobs = []
    for th in (0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90):
        for lag in (720.0, 0.0):
            t = replace(tw, theta=th)
            for r in range(reps):
                jobs.append(({"theta": th, "recal_lag_min": lag, "rep": r}, "P", cfg.rep_seed0 + 4000 + r,
                             lp, t, med_op, "D2_regime_strong", cfg.cadence_min, cfg.days, cfg.dis_day, lag))
    df = run_pool(jobs, cfg.n_jobs)
    return df.groupby(["theta", "recal_lag_min"])[["good", "failures", "pm_count", "unmet"]].mean().reset_index()


def s4_extended_tuning(cfg, lp, tw, med_op, reps):
    FR = (0.5, 0.7, 0.8, 1.0, 99.0)
    TH = (0.9, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 99.0)
    jobs = []
    for f in FR:
        for b in TH:
            o = replace(med_op, fixed_pm_interval_frac=f, cue_threshold=b)
            for dn in ("D0_none", "D2_regime_strong"):
                for r in range(reps):
                    jobs.append(({"frac": f, "thr": b, "rep": r}, "M", cfg.tune_seed0 + 500 + r,
                                 lp, tw, o, dn, cfg.cadence_min, cfg.days, cfg.dis_day, None))
    df = run_pool(jobs, cfg.n_jobs)
    return df.groupby(["frac", "thr"])[["good", "failures", "pm_count", "unmet"]].mean().reset_index().sort_values("good", ascending=False)


def s6_verification_and_scale(cfg, lp, tw, med_op, reps):
    ver = []
    # V5: Flow conservation
    diffs = []
    for s in range(5):
        sim = LineSim(lp, "C", tw=tw, op=med_op, seed=5000 + s, horizon_min=cfg.days * 1440.0, decide_every_min=cfg.cadence_min)
        sim.run()
        in_sys = sum(len(b) for b in sim.buf) + sum(1 for st in sim.st if st.holding is not None) + sum(1 for st in sim.st if st.state == RUN)
        diffs.append(abs(sim.released - (sim.good + sim.scrap + in_sys)))
    ver.append(dict(check="V5 Flow conservation (released == good + scrap + WIP)",
                    value=f"max |diff| = {max(diffs)} (5 runs)", criterion="== 0", status="PASS" if max(diffs) == 0 else "FAIL"))

    # V6: Weibull run-to-failure sanity check (60 days, 5 seeds)
    op_rtf = replace(med_op, fixed_pm_interval_frac=99.0, cue_threshold=99.0)
    mean_wf = sum(p * wf for p, _, _, wf, _ in lp.product_mix)
    expected = lp.mean_life_pieces / mean_wf
    emp_vals = []
    for s in range(5):
        sim = LineSim(lp, "M", op=op_rtf, seed=5100 + s, horizon_min=60 * 1440.0, decide_every_min=cfg.cadence_min)
        r = sim.run()
        approx_st_pieces = lp.n_stations * (sim.released + sim.good) / 2.0
        emp_vals.append(approx_st_pieces / max(1, r["failures"]))
    emp_mean = float(np.mean(emp_vals))
    rel_err = abs(emp_mean - expected) / expected
    ver.append(dict(check="V6 Weibull RTF mean pieces/failure (60d, 5 runs)",
                    value=f"emp={emp_mean:.1f} vs exp={expected:.1f} (err={rel_err:.1%})",
                    criterion="err < 5%", status="PASS" if rel_err < 0.05 else "FAIL"))

    # V7: Warm-up exclusion (compare C-P on days 0..14 vs days 3..14 using hourly series)
    d_full, d_trim = [], []
    for s in range(reps):
        rp = LineSim(lp, "P", tw=tw, op=med_op, seed=5200 + s, horizon_min=cfg.days * 1440.0, decide_every_min=cfg.cadence_min).run()["series"]
        rc = LineSim(lp, "C", tw=tw, op=med_op, seed=5200 + s, horizon_min=cfg.days * 1440.0, decide_every_min=cfg.cadence_min).run()["series"]
        # col 0 = cumulative good, col 2 = cumulative failures
        d_full.append((rc[-1, 0] - rp[-1, 0]) / cfg.days)
        d_trim.append(((rc[-1, 0] - rc[71, 0]) - (rp[-1, 0] - rp[71, 0])) / (cfg.days - 3))
    ver.append(dict(check="V7 Warm-up check: C-P good/day (full 14d vs excl. 3d warm-up)",
                    value=f"full={np.mean(d_full):+.2f}/d vs trim={np.mean(d_trim):+.2f}/d",
                    criterion="same sign & magnitude", status="INFO"))

    # S6b: Scale sensitivity (mean_life x2; repair_mean x0.5 and x2)
    scales = {
        "baseline": lp,
        "life_x2": replace(lp, mean_life_pieces=lp.mean_life_pieces * 2.0),
        "repair_x0.5": replace(lp, repair_mean_min=lp.repair_mean_min * 0.5),
        "repair_x2": replace(lp, repair_mean_min=lp.repair_mean_min * 2.0),
    }
    jobs = []
    for sname, l in scales.items():
        for pol in ("P", "C"):
            for r in range(reps):
                jobs.append(({"scale": sname, "rep": r}, pol, cfg.rep_seed0 + 6000 + r,
                             l, tw, med_op, "D2_regime_strong", cfg.cadence_min, cfg.days, cfg.dis_day, None))
    sc_df = run_pool(jobs, cfg.n_jobs).groupby(["scale", "policy"])[["good", "failures", "pm_count", "repair_h"]].mean().reset_index()
    return pd.DataFrame(ver), sc_df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--out", type=str, default=None)
    a = ap.parse_args()

    cfg = Cfg(n_jobs=a.jobs)
    reps = 3 if a.quick else 10
    out = Path(a.out) if a.out else _HERE.parent / "runs" / f"round2_checks{'_quick' if a.quick else ''}"
    (out / "tables").mkdir(parents=True, exist_ok=True)
    save = lambda df, name: df.to_csv(out / "tables" / name, index=False)

    t0 = time.time()
    lp, tw = LineParams(), TwinParams()
    panel = generate_panel(cfg.seed)
    med_op = median_op([traits_to_op(r, cfg) for _, r in panel.iterrows()])

    say("S1: C-deficit ablations")
    t_s1 = s1_ablations(cfg, lp, tw, med_op, reps); save(t_s1, "S1_ablations.csv")
    say("S2/S5: Placebo control + PM counts for drift-aware fusion")
    t_s2 = s2_placebo(cfg, lp, tw, med_op, reps); save(t_s2, "S2_placebo_and_pm.csv")
    say("S3: P controls (tuned theta + recalibration lag)")
    t_s3 = s3_p_controls(cfg, lp, tw, med_op, reps); save(t_s3, "S3_p_controls.csv")
    say("S4: Extended manual-baseline tuning grid")
    t_s4 = s4_extended_tuning(cfg, lp, tw, med_op, reps); save(t_s4, "S4_extended_tuning.csv")
    say("S6: Verification (V5-V7) & scale sensitivity")
    t_ver, t_sc = s6_verification_and_scale(cfg, lp, tw, med_op, reps)
    save(t_ver, "S6_verification.csv"); save(t_sc, "S6_scale_sensitivity.csv")

    md = StringIO()
    md.write(f"# Round 2 Supplementary Checks (reps={reps}, elapsed={time.time()-t0:.0f}s)\n\n")
    md.write("## S1. C-deficit ablations\n" + _to_md(t_s1) + "\n\n")
    md.write("## S2 & S5. Placebo operator control & PM counts (D2)\n" + _to_md(t_s2) + "\n\n")
    md.write("## S3. P controls: tuned theta & recalibration lag (D2)\n" + _to_md(t_s3) + "\n\n")
    md.write("## S4. Extended manual tuning grid (top 10)\n" + _to_md(t_s4.head(10)) + "\n\n")
    md.write("## S6a. Verification checks (V5-V7)\n" + _to_md(t_ver) + "\n\n")
    md.write("## S6b. Scale sensitivity (D2)\n" + _to_md(t_sc) + "\n")
    (out / "round2_summary.md").write_text(md.getvalue(), encoding="utf-8")
    say(f"Done in {time.time()-t0:.0f}s -> {out / 'round2_summary.md'}")


if __name__ == "__main__":
    main()