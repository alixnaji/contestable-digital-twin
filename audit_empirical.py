#!/usr/bin/env python3
"""
Stage 1: Empirical Audit for CDT Field Lab (N=30 one-day browser study).
Reads CDT_participants_all.csv, CDT_trials_all.csv, and CDT_device_all.json,
validates data integrity, tests the 6 pre-specified predictions, extracts
operator parameter distributions vs. simulation assumptions, and computes
survey contrasts + scale reliability.

Usage:
    python audit_empirical.py --data-dir . --out empirical_audit_report.md
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import optimize, stats

C_SC = 0.25
C_SF = 0.15


def fmt_mean_sd(x: pd.Series | np.ndarray, dec: int = 3) -> str:
    a = np.asarray(pd.to_numeric(x, errors="coerce"), dtype=float)
    a = a[~np.isnan(a)]
    if len(a) == 0:
        return "NA"
    return f"{np.mean(a):.{dec}f} ± {np.std(a, ddof=1):.{dec}f}"


def fmt_med_iqr(x: pd.Series | np.ndarray, dec: int = 3) -> str:
    a = np.asarray(pd.to_numeric(x, errors="coerce"), dtype=float)
    a = a[~np.isnan(a)]
    if len(a) == 0:
        return "NA"
    q25, q50, q75 = np.percentile(a, [25, 50, 75])
    return f"{q50:.{dec}f} [{q25:.{dec}f}, {q75:.{dec}f}] (min {a.min():.{dec}f}, max {a.max():.{dec}f})"


def paired_summary(a: np.ndarray, b: np.ndarray, dec: int = 2) -> dict:
    mask = ~(np.isnan(a) | np.isnan(b))
    d = a[mask] - b[mask]
    n = len(d)
    if n < 2:
        return {"n": n, "mean": np.nan, "ci_lo": np.nan, "ci_hi": np.nan, "t_p": np.nan, "w_p": np.nan, "dz": np.nan}
    m = float(np.mean(d))
    sd = float(np.std(d, ddof=1))
    se = sd / np.sqrt(n)
    t_crit = float(stats.t.ppf(0.975, df=n - 1))
    ci_lo, ci_hi = m - t_crit * se, m + t_crit * se
    dz = m / sd if sd > 0 else 0.0
    if sd == 0:
        t_p, w_p = 1.0, 1.0
    else:
        _, t_p = stats.ttest_rel(a[mask], b[mask])
        try:
            _, w_p = stats.wilcoxon(d, zero_method="wilcox")
        except ValueError:
            w_p = 1.0
    return {
        "n": n,
        "mean": m,
        "ci_lo": ci_lo,
        "ci_hi": ci_hi,
        "t_p": float(t_p),
        "w_p": float(w_p),
        "dz": dz,
        "str": f"{m:+.{dec}f} [{ci_lo:+.{dec}f}, {ci_hi:+.{dec}f}]",
    }


def cronbach_alpha(df_items: pd.DataFrame) -> float:
    x = df_items.dropna().to_numpy(dtype=float)
    if x.shape[0] < 3 or x.shape[1] < 2:
        return np.nan
    k = x.shape[1]
    item_vars = x.var(axis=0, ddof=1)
    total_var = x.sum(axis=1).var(ddof=1)
    if total_var <= 0:
        return np.nan
    return float((k / (k - 1)) * (1.0 - item_vars.sum() / total_var))


def fit_manual_threshold(df_m: pd.DataFrame) -> float:
    """Estimate manual PM decision threshold c_thr in [0, 1] via L2-regularized logistic regression."""
    x = df_m["est_own"].to_numpy(dtype=float)
    y = df_m["action_pm"].to_numpy(dtype=float)
    if len(x) < 4 or y.min() == y.max():
        return np.nan

    def nll(params: np.ndarray) -> float:
        b0, b1 = params
        z = np.clip(b0 + b1 * x, -30, 30)
        p = 1.0 / (1.0 + np.exp(-z))
        eps = 1e-9
        reg = 1e-3 * (b0**2 + b1**2)
        return float(-np.sum(y * np.log(p + eps) + (1 - y) * np.log(1 - p + eps)) + reg)

    res = optimize.minimize(nll, x0=np.array([-5.0, 8.0]), method="BFGS")
    b0, b1 = res.x
    if b1 <= 0.1:
        return np.nan
    thr = -b0 / b1
    return float(np.clip(thr, 0.0, 1.0))


def holm_adjust(pvals: list[float]) -> list[float]:
    m = len(pvals)
    idx = np.argsort(pvals)
    adj = np.empty(m, dtype=float)
    prev = 0.0
    for rank, i in enumerate(idx):
        val = min(1.0, pvals[i] * (m - rank))
        val = max(val, prev)
        adj[i] = val
        prev = val
    return adj.tolist()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", type=Path, default=Path("."))
    ap.add_argument("--out", type=Path, default=Path("empirical_audit_report.md"))
    args = ap.parse_args()

    p_csv = args.data_dir / "CDT_participants_all.csv"
    t_csv = args.data_dir / "CDT_trials_all.csv"
    j_path = args.data_dir / "CDT_device_all.json"

    df_p = pd.read_csv(p_csv)
    df_t = pd.read_csv(t_csv)

    sessions = []
    if j_path.exists():
        raw = json.loads(j_path.read_text(encoding="utf-8"))
        sessions = raw if isinstance(raw, list) else [raw]
        # Deduplicate by pid keeping last (matches HTML merge logic)
        dedup = {s["pid"]: s for s in sessions if isinstance(s, dict) and "pid" in s}
        sessions = list(dedup.values())

    lines: list[str] = []
    lines.append("# Stage 1: Empirical Audit Report (CDT Field Lab)\n")

    # 1. Sample & Integrity Audit
    n_p = len(df_p)
    trials_per_pid = df_t.groupby("pid").size()
    approve_ok = int(df_p["approve"].sum()) if "approve" in df_p.columns else -1
    lines.append("## 1. Sample & Data Integrity")
    lines.append(f"- **Participants:** N = {n_p} (JSON sessions loaded: {len(sessions)})")
    lines.append(f"- **Approve logged:** {approve_ok}/{n_p}")
    lines.append(
        f"- **Trials:** {len(df_t)} total "
        f"(min {trials_per_pid.min()}, max {trials_per_pid.max()} per participant; expected 36)"
    )
    if "order" in df_p.columns:
        ord_counts = df_p["order"].value_counts().to_dict()
        lines.append(f"- **Latin-square orders:** {ord_counts}")
    if "role" in df_p.columns:
        lines.append(f"- **Roles:** {df_p['role'].value_counts().to_dict()}")
    if "years" in df_p.columns:
        lines.append(f"- **Experience (yrs):** {fmt_med_iqr(df_p['years'], 1)}")
    if "sector" in df_p.columns:
        sec_counts = df_p["sector"].fillna("unspecified").astype(str).str.strip().replace("", "unspecified").value_counts().to_dict()
        lines.append(f"- **Sectors:** {sec_counts}")
    lines.append("")

    # 2. Operator Parameters vs. Simulation Assumptions
    df_p["implied_delta"] = pd.to_numeric(df_p["sigma_est"], errors="coerce") * pd.to_numeric(df_p["dprime_from_auc"], errors="coerce")
    m_thrs = df_t[df_t["mode"] == "M"].groupby("pid").apply(fit_manual_threshold, include_groups=False)
    df_p["c_thr_M"] = df_p["pid"].map(m_thrs)

    wc = pd.to_numeric(df_p["wc_nominal"], errors="coerce").dropna()
    share_15 = 100.0 * (wc >= 0.15).mean() if len(wc) else np.nan
    share_36 = 100.0 * (wc >= 0.36).mean() if len(wc) else np.nan

    # Trial-level contest breakdown & latencies
    df_c = df_t[df_t["mode"] == "C"].copy()
    df_c["disagree"] = (df_c["own_pm"] != df_c["twin_rec_pm"]).astype(int)
    p_con_dis = df_c.loc[df_c["disagree"] == 1, "contested"].mean()
    p_con_agr = df_c.loc[df_c["disagree"] == 0, "contested"].mean()
    n_dis = int((df_c["disagree"] == 1).sum())
    n_agr = int((df_c["disagree"] == 0).sum())

    # Flip rates when contested
    con_rows = df_c[df_c["contested"] == 1].copy()
    con_rows["flipped"] = (con_rows["action_pm"] != con_rows["twin_rec_pm"]).astype(int)
    flip_all = con_rows["flipped"].mean() if len(con_rows) else np.nan
    flip_norm = con_rows.loc[con_rows["cond"] == "normal", "flipped"].mean() if (con_rows["cond"] == "normal").any() else np.nan
    flip_shift = con_rows.loc[con_rows["cond"] == "shift", "flipped"].mean() if (con_rows["cond"] == "shift").any() else np.nan

    rt_est_s = df_t.groupby("pid")["rt_est_ms"].median() / 1000.0
    rt_dec_c_s = df_c.groupby("pid")["rt_dec_ms"].median() / 1000.0
    rt_con_s = con_rows.groupby("pid")["rt_dec_ms"].median() / 1000.0

    lines.append("## 2. Empirical Operator Parameters vs. Simulation Assumptions")
    lines.append("| Parameter | Mean ± SD | Median [IQR] (Min–Max) | Sim Assumption / Benchmark |")
    lines.append("| :--- | :--- | :--- | :--- |")
    param_rows = [
        ("σ_est (health units)", df_p["sigma_est"], 3, f"Display floor σ={C_SC:.2f}"),
        ("eff_vs_display (σ_disp/σ_est)²", df_p["eff_vs_display"], 2, "1.00 = ideal display observer"),
        ("d' (from AUC)", df_p["dprime_from_auc"], 2, "Sim panel range: 0.80–2.50"),
        ("Implied Δ = σ_est · d'", df_p["implied_delta"], 3, "Sim assumed Δ = 0.50"),
        ("Revealed fusion weight w_c", df_p["wc_nominal"], 3, "Break-even band: 0.15–0.36"),
        ("Contest rate in C", df_p["contest_rate_C"], 3, "Empirical κ proxy"),
        ("Contest | disagree (participant)", df_p["contest_when_disagree"], 3, "Targeted contest propensity"),
        ("Accept | twin wrong (C)", df_p["accept_when_twin_wrong"], 3, "Automation-bias / omission"),
        ("Fitted manual threshold c_thr (M)", df_p["c_thr_M"], 3, "Twin threshold θ = 0.80"),
        ("Median est. latency (s)", rt_est_s, 2, "Cognitive inspection time"),
        ("Median C-decision latency (s)", rt_dec_c_s, 2, "Cognitive decision time"),
        ("Median contested-decision RT (s)", rt_con_s, 2, "Lower bound on review time"),
    ]
    for label, ser, dec, bench in param_rows:
        lines.append(f"| {label} | {fmt_mean_sd(ser, dec)} | {fmt_med_iqr(ser, dec)} | {bench} |")
    lines.append("")
    lines.append(f"- **Break-even share:** {share_15:.1f}% of participants have $w_c \\ge 0.15$; {share_36:.1f}% have $w_c \\ge 0.36$.")
    lines.append(f"- **Contest targeting (pooled trials):** P(contest | disagree) = {p_con_dis:.3f} (n={n_dis}) vs. P(contest | agree) = {p_con_agr:.3f} (n={n_agr}).")
    lines.append(
        f"- **Fused flip rate given contest:** overall {flip_all:.3f} (n={len(con_rows)}); "
        f"normal = {flip_norm:.3f} (n={int((con_rows['cond']=='normal').sum())}); "
        f"shift = {flip_shift:.3f} (n={int((con_rows['cond']=='shift').sum())})."
    )
    lines.append("")

    # 3. Downtime & Failure Contrasts (Predictions 1 & 2)
    lines.append("## 3. Downtime Cost & Failure Rates (M / P / C × Normal / Shift)")
    lines.append("| Mode × Condition | Cost (min/dec) Mean ± SD | Failure Rate Mean ± SD |")
    lines.append("| :--- | :--- | :--- |")
    for m in ["P", "C", "M"]:
        for cd in ["normal", "shift"]:
            lines.append(
                f"| {m} — {cd} | {fmt_mean_sd(df_p[f'cost_{m}_{cd}'], 1)} | {fmt_mean_sd(df_p[f'fail_{m}_{cd}'], 3)} |"
            )
    lines.append("")
    lines.append("### Paired Cost Contrasts (min/decision)")
    lines.append("| Contrast | Mean Δ [95% t-CI] | Paired t p | Wilcoxon p | Cohen's d_z |")
    lines.append("| :--- | :--- | :--- | :--- | :--- |")
    for cd in ["normal", "shift"]:
        for a, b in [("C", "P"), ("C", "M"), ("M", "P")]:
            res = paired_summary(df_p[f"cost_{a}_{cd}"].to_numpy(float), df_p[f"cost_{b}_{cd}"].to_numpy(float), dec=2)
            lines.append(f"| {a} − {b} ({cd}) | {res['str']} | {res['t_p']:.4f} | {res['w_p']:.4f} | {res['dz']:+.2f} |")
    lines.append("")

    # 4. Subjective Scales (Workload, Agency, Trust) + Reliability
    lines.append("## 4. Subjective Scales (1–7) & Psychometric Reliability")
    lines.append("| Construct | P (Mean ± SD) | C (Mean ± SD) | M (Mean ± SD) | Friedman χ² (p) |")
    lines.append("| :--- | :--- | :--- | :--- | :--- |")
    for sc in ["workload", "agency", "trust"]:
        vp = df_p[f"{sc}_P"].to_numpy(float)
        vc = df_p[f"{sc}_C"].to_numpy(float)
        vm = df_p[f"{sc}_M"].to_numpy(float)
        mask = ~(np.isnan(vp) | np.isnan(vc) | np.isnan(vm))
        stat, fp = stats.friedmanchisquare(vp[mask], vc[mask], vm[mask])
        lines.append(
            f"| {sc.capitalize()} | {fmt_mean_sd(vp, 2)} | {fmt_mean_sd(vc, 2)} | {fmt_mean_sd(vm, 2)} | {stat:.2f} (p={fp:.4f}) |"
        )
    lines.append("")

    lines.append("### Pairwise Scale Contrasts (Holm-adjusted Wilcoxon p)")
    lines.append("| Construct | Pair | Mean Δ [95% t-CI] | Wilcoxon p_raw | p_Holm | d_z |")
    lines.append("| :--- | :--- | :--- | :--- | :--- | :--- |")
    for sc in ["workload", "agency", "trust"]:
        pairs = [("C", "P"), ("M", "C"), ("M", "P")]
        res_list = [paired_summary(df_p[f"{sc}_{a}"].to_numpy(float), df_p[f"{sc}_{b}"].to_numpy(float), dec=2) for a, b in pairs]
        p_adj = holm_adjust([r["w_p"] for r in res_list])
        for (a, b), r, pa in zip(pairs, res_list, p_adj):
            lines.append(f"| {sc.capitalize()} | {a} − {b} | {r['str']} | {r['w_p']:.4f} | {pa:.4f} | {r['dz']:+.2f} |")
    lines.append("")

    # Reliability & comments from JSON
    if sessions:
        surv_rows = [sv for s in sessions for sv in s.get("surveys", [])]
        if surv_rows:
            df_sv = pd.DataFrame(surv_rows)
            lines.append("### Item-Level Reliability (from JSON surveys, pooled across blocks & by mode)")
            w_all = cronbach_alpha(df_sv[["q1_mental", "q2_effort", "q3_frustr"]])
            a_all = cronbach_alpha(df_sv[["q4_control", "q5_owner", "q6_freedom"]])
            r_tr = df_sv[["q7_trust", "q8_use"]].dropna().corr().iloc[0, 1]
            sb_tr = (2 * r_tr) / (1 + r_tr) if pd.notna(r_tr) else np.nan
            lines.append(f"- **Pooled (n={len(df_sv)} blocks):** Workload α = {w_all:.3f}; Agency α = {a_all:.3f}; Trust/Acceptance r = {r_tr:.3f} (Spearman–Brown = {sb_tr:.3f}).")
            for m in ["P", "C", "M"]:
                sub = df_sv[df_sv["mode"] == m]
                wm = cronbach_alpha(sub[["q1_mental", "q2_effort", "q3_frustr"]])
                am = cronbach_alpha(sub[["q4_control", "q5_owner", "q6_freedom"]])
                rm = sub[["q7_trust", "q8_use"]].dropna().corr().iloc[0, 1]
                sbm = (2 * rm) / (1 + rm) if pd.notna(rm) else np.nan
                lines.append(f"  - Mode {m}: Workload α = {wm:.3f}, Agency α = {am:.3f}, Trust SB = {sbm:.3f}")
            comments = df_sv[df_sv["comment"].fillna("").astype(str).str.strip() != ""]
            lines.append(f"- **Free-text comments recorded:** {len(comments)}")
            if len(comments) > 0:
                for _, crow in comments.head(15).iterrows():
                    lines.append(f"  - [{crow['pid']} / {crow['mode']}]: {crow['comment']}")
            lines.append("")

    # 5. Practitioner vs Non-Practitioner Sensitivity Check
    if "role" in df_p.columns:
        is_prac = df_p["role"].isin([
            "Machine operator",
            "Maintenance technician",
            "Shift lead / supervisor",
            "Reliability / process engineer",
        ])
        n_pr, n_ot = int(is_prac.sum()), int((~is_prac).sum())
        if n_pr >= 3 and n_ot >= 3:
            lines.append(f"## 5. Practitioner ({n_pr}) vs. Other ({n_ot}) Sensitivity Check")
            lines.append("| Metric | Practitioners (Mean ± SD) | Other (Mean ± SD) | Mann–Whitney p |")
            lines.append("| :--- | :--- | :--- | :--- |")
            for col in ["sigma_est", "wc_nominal", "contest_rate_C", "contest_when_disagree", "accept_when_twin_wrong"]:
                g1 = pd.to_numeric(df_p.loc[is_prac, col], errors="coerce").dropna()
                g2 = pd.to_numeric(df_p.loc[~is_prac, col], errors="coerce").dropna()
                _, mwp = stats.mannwhitneyu(g1, g2, alternative="two-sided") if len(g1) >= 2 and len(g2) >= 2 else (np.nan, np.nan)
                lines.append(f"| {col} | {fmt_mean_sd(g1, 3)} | {fmt_mean_sd(g2, 3)} | {mwp:.4f} |")
            lines.append("")

    report = "\n".join(lines)
    args.out.write_text(report, encoding="utf-8")
    print(report)
    print(f"\n[Saved report to {args.out.resolve()}]")


if __name__ == "__main__":
    main()
