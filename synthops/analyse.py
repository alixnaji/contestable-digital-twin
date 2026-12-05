"""
analyse.py  --  Confirmatory analysis of the parametric baseline run.
                Protocol §10: paired contrasts, Holm correction, Friedman,
                standardised effect sizes, equivalence tests.

Usage:
    python analyse.py                     # uses latest seed42 run
    python analyse.py --run <run_dir>     # specify run directory

Output:
    <run_dir>/analysis/
        primary_contrasts.csv
        secondary_contrasts.csv
        descriptives.csv
        friedman.csv
        equivalence.csv
        analysis_report.md    (human-readable summary)

NOTE: Results from the parametric baseline with PLACEHOLDER parameters
      are code/feasibility checks, NOT findings about real operators.
"""
from __future__ import annotations
import argparse
import os
import sys
import glob
from pathlib import Path
from io import StringIO

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "ccsim"))
from ccsim.analysis import paired_analysis, holm

# ─────────────────────────────────────────────────────────────────
# PRIMARY AND SECONDARY OUTCOMES  (protocol §10)
# ─────────────────────────────────────────────────────────────────

PRIMARY_OUTCOMES = {
    # Decisions / plant (from decisions.csv)
    "good":        ("decisions", "Good units produced"),
    "unmet":       ("decisions", "Unmet demand (units)"),
    "scrap_frac":  ("decisions", "Scrap fraction"),
    "failures":    ("decisions", "Failure count"),
    "hit_rate":    ("decisions", "Hit rate (SDT)"),
    # Well-being (from selfreport_block.csv)
    "tlx_global":  ("selfreport", "NASA-TLX global (0-100)"),
    "wdq_mean":    ("selfreport", "WDQ autonomy mean (1-5)"),
}

SECONDARY_OUTCOMES = {
    "pm_count":          ("decisions",   "PM count"),
    "repair_h":          ("decisions",   "Repair hours"),
    "fa_rate":           ("decisions",   "False-alarm rate (SDT)"),
    "W_mean":            ("decisions",   "Mean operator workload index"),
    "kwh_per_good":      ("decisions",   "kWh per good unit"),
    "kss":               ("selfreport",  "KSS sleepiness (1-9)"),
    "confidence":        ("selfreport",  "Confidence (1-7)"),
    "trust_jian":        ("selfreport",  "Trust in twin (1-7)"),
}

# Registered equivalence margins (placeholder; freeze before pre-registration)
# Protocol §10: registered margins in absolute units for TOST
EQUIV_MARGINS = {
    "good":       20,     # ±20 units/block
    "unmet":      15,
    "tlx_global": 5,      # ±5 TLX points
    "wdq_mean":   0.3,
    "failures":   1.5,
}

CONTRASTS = [("C", "P"), ("C", "M"), ("P", "M")]


# ─────────────────────────────────────────────────────────────────
# ANALYSIS FUNCTIONS
# ─────────────────────────────────────────────────────────────────

def tost_paired(d: np.ndarray, margin: float, alpha: float = 0.05) -> float:
    """Two one-sided tests for equivalence. Returns p-value (smaller = more evidence of equivalence)."""
    n = len(d)
    if n < 3:
        return float("nan")
    m, se = d.mean(), d.std(ddof=1) / np.sqrt(n)
    if se == 0:
        return float("nan")
    return float(max(
        1 - stats.t.cdf((m + margin) / se, n - 1),
        stats.t.cdf((m - margin) / se, n - 1)
    ))


def run_contrasts(wide: pd.DataFrame, outcome: str) -> pd.DataFrame:
    """
    Paired contrasts for one outcome.
    wide: index=agent_id, columns=[P, M, C]
    """
    rows = []
    for a, b in CONTRASTS:
        if a not in wide.columns or b not in wide.columns:
            continue
        d = (wide[a] - wide[b]).dropna().values
        n = len(d)
        if n < 3:
            rows.append({"contrast": f"{a}-{b}", "outcome": outcome, "n": n,
                         "mean_diff": np.nan, "sd_diff": np.nan, "dz": np.nan,
                         "t": np.nan, "p": np.nan, "ci_lo": np.nan, "ci_hi": np.nan,
                         "p_wilcoxon": np.nan})
            continue
        m, sd = d.mean(), d.std(ddof=1)
        se = sd / np.sqrt(n)
        t, p = stats.ttest_1samp(d, 0.0)
        h = stats.t.ppf(0.975, n - 1) * se
        try:
            pw = stats.wilcoxon(d).pvalue
        except Exception:
            pw = np.nan
        rows.append({
            "contrast": f"{a}-{b}",
            "outcome": outcome,
            "n": n,
            "mean_diff": round(m, 4),
            "sd_diff": round(sd, 4),
            "dz": round(m / sd, 4) if sd > 0 else np.nan,
            "t": round(t, 4),
            "p": round(p, 6),
            "ci_lo": round(m - h, 4),
            "ci_hi": round(m + h, 4),
            "p_wilcoxon": round(pw, 6),
        })
    return pd.DataFrame(rows)


def friedman_test(wide: pd.DataFrame) -> dict:
    cols = [c for c in ("P", "M", "C") if c in wide.columns]
    if len(cols) < 3:
        return {"chi2": np.nan, "p": np.nan, "df": np.nan}
    w = wide[cols].dropna()
    if len(w) < 3:
        return {"chi2": np.nan, "p": np.nan, "df": np.nan}
    result = stats.friedmanchisquare(*[w[c].values for c in cols])
    return {"chi2": round(result.statistic, 4), "p": round(result.pvalue, 6), "df": len(cols) - 1}


def analyse_outcome(merged: pd.DataFrame, outcome: str) -> dict:
    if outcome not in merged.columns:
        return {}
    wide = merged.pivot(index="agent_id", columns="regime", values=outcome)
    contrasts_df = run_contrasts(wide, outcome)
    # Holm correction across the C-P and C-M primary contrasts within this outcome
    primary_p = contrasts_df[contrasts_df.contrast.isin(["C-P", "C-M"])]["p"].values
    if len(primary_p) > 0 and not np.all(np.isnan(primary_p)):
        holm_adj = holm(primary_p)
        contrasts_df.loc[contrasts_df.contrast.isin(["C-P", "C-M"]), "p_holm"] = holm_adj
    # Descriptives
    desc = {}
    for regime in ("P", "M", "C"):
        if regime in wide.columns:
            v = wide[regime].dropna()
            desc[regime] = {"mean": round(v.mean(), 4), "sd": round(v.std(ddof=1), 4),
                            "median": round(v.median(), 4), "n": int(v.notna().sum())}
    # Friedman
    fr = friedman_test(wide)
    # Equivalence (TOST) for registered margins
    equiv = {}
    if outcome in EQUIV_MARGINS:
        margin = EQUIV_MARGINS[outcome]
        for a, b in [("C", "P"), ("C", "M")]:
            if a in wide.columns and b in wide.columns:
                d = (wide[a] - wide[b]).dropna().values
                equiv[f"{a}-{b}"] = round(tost_paired(d, margin), 6)
    return {"contrasts": contrasts_df, "descriptives": desc,
            "friedman": fr, "equivalence": equiv}


# ─────────────────────────────────────────────────────────────────
# REPORT WRITER
# ─────────────────────────────────────────────────────────────────

def write_report(results: dict, out_dir: Path, run_id: str) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    # Collect all contrasts
    all_contrasts = []
    for outcome, r in results.items():
        if "contrasts" in r and not r["contrasts"].empty:
            all_contrasts.append(r["contrasts"])
    if all_contrasts:
        pd.concat(all_contrasts).to_csv(out_dir / "all_contrasts.csv", index=False)

    # Descriptives table
    desc_rows = []
    for outcome, r in results.items():
        for regime, d in r.get("descriptives", {}).items():
            desc_rows.append({"outcome": outcome, "regime": regime, **d})
    if desc_rows:
        pd.DataFrame(desc_rows).to_csv(out_dir / "descriptives.csv", index=False)

    # Friedman table
    fr_rows = [{"outcome": o, **r["friedman"]} for o, r in results.items() if "friedman" in r]
    if fr_rows:
        pd.DataFrame(fr_rows).to_csv(out_dir / "friedman.csv", index=False)

    # Equivalence table
    eq_rows = []
    for outcome, r in results.items():
        for contrast, p in r.get("equivalence", {}).items():
            margin = EQUIV_MARGINS.get(outcome, "—")
            eq_rows.append({"outcome": outcome, "contrast": contrast,
                            "margin": margin, "p_tost": p})
    if eq_rows:
        pd.DataFrame(eq_rows).to_csv(out_dir / "equivalence.csv", index=False)

    # Markdown report
    md = StringIO()
    md.write(f"# Confirmatory Analysis — Parametric Baseline\n")
    md.write(f"Run: `{run_id}`  \n")
    md.write(f"**NOTE: Placeholder parameters. These are code checks, not findings.**\n\n")
    md.write("> [!WARNING]\n> All parameters (line, twin, operator) are PLACEHOLDERS. ")
    md.write("Do not interpret numeric results as evidence about real systems or operators.\n\n")
    md.write("Primary contrasts: **C−P** and **C−M** on each primary outcome, Holm-corrected.\n\n")
    md.write("---\n\n")

    for outcome, r in results.items():
        label = PRIMARY_OUTCOMES.get(outcome, SECONDARY_OUTCOMES.get(outcome, (None, outcome)))[1]
        md.write(f"## {label} (`{outcome}`)\n\n")

        # Descriptives
        md.write("**Descriptives (mean ± SD):**\n\n")
        md.write("| Regime | Mean | SD | Median | n |\n|---|---|---|---|---|\n")
        for regime in ("P", "M", "C"):
            d = r.get("descriptives", {}).get(regime, {})
            md.write(f"| {regime} | {d.get('mean','—')} | {d.get('sd','—')} | {d.get('median','—')} | {d.get('n','—')} |\n")

        # Contrasts
        if "contrasts" in r and not r["contrasts"].empty:
            md.write("\n**Paired contrasts:**\n\n")
            md.write("| Contrast | Mean diff | 95% CI | dz | t | p | p_holm | p_wilcoxon |\n")
            md.write("|---|---|---|---|---|---|---|---|\n")
            for _, row in r["contrasts"].iterrows():
                ci = f"[{row.get('ci_lo','—')}, {row.get('ci_hi','—')}]"
                p_holm = f"{row['p_holm']:.4f}" if 'p_holm' in row and pd.notna(row.get('p_holm')) else "—"
                md.write(f"| {row['contrast']} | {row.get('mean_diff','—')} | {ci} | "
                         f"{row.get('dz','—')} | {row.get('t','—')} | {row.get('p','—')} | "
                         f"{p_holm} | {row.get('p_wilcoxon','—')} |\n")

        # Friedman
        fr = r.get("friedman", {})
        md.write(f"\n**Friedman omnibus:** χ²({fr.get('df','?')}) = {fr.get('chi2','—')}, p = {fr.get('p','—')}\n")

        # Equivalence
        eq = r.get("equivalence", {})
        if eq:
            md.write("\n**TOST equivalence** (registered margin ±{}):\n".format(
                EQUIV_MARGINS.get(outcome, "?")))
            for contrast, p in eq.items():
                sig = "✓ equivalent" if (isinstance(p, float) and p < 0.05) else "✗ not equivalent"
                md.write(f"- {contrast}: p_TOST = {p} {sig}\n")

        md.write("\n---\n\n")

    with open(out_dir / "analysis_report.md", "w", encoding="utf-8") as fh:
        fh.write(md.getvalue())
    print(f"  wrote analysis_report.md")


# ─────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", default=None, help="Path to run directory")
    args = parser.parse_args()

    if args.run:
        run_dir = Path(args.run)
    else:
        candidates = sorted(glob.glob("runs/parametric_*seed42*"))
        if not candidates:
            candidates = sorted(glob.glob("runs/parametric_*"))
        if not candidates:
            raise FileNotFoundError("No parametric run found in ./runs/")
        run_dir = Path(candidates[-1])

    run_id = run_dir.name
    print(f"\n{'='*60}")
    print(f"Confirmatory Analysis")
    print(f"Run: {run_id}")
    print(f"{'='*60}\n")
    print("NOTE: Placeholder parameters. Code check only.\n")

    # ── Load data ────────────────────────────────────────────────
    dec = pd.read_csv(run_dir / "decisions.csv", comment="#")
    sr  = pd.read_csv(run_dir / "selfreport_block.csv", comment="#")
    pan = pd.read_csv(run_dir / "panel.csv", comment="#")

    # Merge decisions and self-reports on agent_id + regime
    merged = dec.merge(sr.drop(columns=["block", "scenario_set", "synthetic"],
                                errors="ignore"),
                       on=["agent_id", "regime"], how="left")
    merged = merged.merge(pan[["agent_id", "role", "tier", "years_experience"]],
                          on="agent_id", how="left")
    print(f"Merged table: {len(merged)} rows × {len(merged.columns)} cols")

    # ── Run all outcomes ─────────────────────────────────────────
    all_outcomes = {**PRIMARY_OUTCOMES, **SECONDARY_OUTCOMES}
    results = {}
    for outcome, (source, label) in all_outcomes.items():
        if outcome in merged.columns:
            r = analyse_outcome(merged, outcome)
            if r:
                results[outcome] = r
                print(f"  ✓  {label:40s}  Friedman p = {r['friedman'].get('p','?')}")
        else:
            print(f"  –  {label:40s}  (column not found)")

    # ── Hypothesis checks (direction only) ──────────────────────
    print("\n[Hypothesis checks — direction only, placeholder parameters]\n")

    def direction_check(outcome, contrast_name, expected_sign, label):
        if outcome not in results:
            print(f"  ?  {label}: {outcome} not in results")
            return
        cr = results[outcome]["contrasts"]
        row = cr[cr.contrast == contrast_name]
        if row.empty:
            print(f"  ?  {label}: contrast {contrast_name} not found")
            return
        diff = row.iloc[0]["mean_diff"]
        ok = (diff > 0) == (expected_sign > 0)
        icon = "✓" if ok else "✗"
        print(f"  {icon}  {label}: {contrast_name} mean diff = {diff:.3f} "
              f"({'positive' if diff > 0 else 'negative'}, expected {'positive' if expected_sign > 0 else 'negative'})")

    # H1: C < P on failures under disruption (use full block; no disruption subgroup in this run)
    direction_check("failures", "C-P", -1,
                    "H1 direction (C fewer failures than P)")
    # H2: C not better than P on good units under accurate twin (C-P on good, expected ≈ 0 or negative)
    direction_check("good", "C-P", -1,
                    "H2 direction (C no better good units than P)")
    # H3: Regime differences on scrap/failures > any cost indicator
    direction_check("scrap_frac", "C-M", -1,
                    "H3 direction (C lower scrap_frac than M)")
    # H4a: TLX higher in C than P (C imposes more workload than P)
    direction_check("tlx_global", "C-P", +1,
                    "H4a direction (C higher TLX than P)")
    # H4b: TLX lower in C than M
    direction_check("tlx_global", "C-M", -1,
                    "H4b direction (C lower TLX than M)")
    # H4c: Autonomy higher in C than P
    direction_check("wdq_mean", "C-P", +1,
                    "H4c direction (C higher autonomy than P)")
    # H6: C good > P good under disruption (block-level; approximate)
    direction_check("good", "C-M", -1,
                    "H6 proxy (C vs M good units; not disruption-subgroup)")

    # ── Write outputs ────────────────────────────────────────────
    out_dir = run_dir / "analysis"
    write_report(results, out_dir, run_id)

    print(f"\nOutputs written to: {out_dir}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
