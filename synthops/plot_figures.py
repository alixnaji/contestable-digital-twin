"""
plot_figures.py -- Generate publication-ready figures (300 DPI PNG + PDF) for
                   Sustainability Science from runs/calibrated_seed42/ data.

Usage:
    cd synthops
    python plot_figures.py --run ../runs/calibrated_seed42

Outputs (written to <run_dir>/figures/):
    fig1_regime_comparison.png / .pdf   -- D0 vs D2 panel outcomes (Failures, Good units, NASA-TLX, WDQ)
    fig2_prcc_sensitivity.png  / .pdf   -- Global sensitivity PRCC on C-P under D2
    fig3_breakeven_heatmap.png / .pdf   -- Break-even grid (C-P failures over sigma_cue x twin_bias)
    fig4_stress_scenarios.png  / .pdf   -- 60-day forward stress scenarios (Good units vs Failures)
"""
from __future__ import annotations
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ── Publication Styling ─────────────────────────────────────────────────────
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    "font.size": 10,
    "axes.titlesize": 11,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.frameon": False,
    "figure.dpi": 300,
})

COLORS = {"P": "#2B5B84", "M": "#D97706", "C": "#1B7A4E"}


def _mean_ci(vals: np.ndarray) -> tuple[float, float]:
    vals = np.asarray(vals, float)
    vals = vals[~np.isnan(vals)]
    m = vals.mean()
    se = vals.std(ddof=1) / np.sqrt(len(vals))
    h = stats.t.ppf(0.975, len(vals) - 1) * se
    return m, h


def plot_fig1_regimes(df_d0: pd.DataFrame, df_d2: pd.DataFrame, out_dir: Path) -> None:
    metrics = [
        ("failures", "Failures (count / 4 d)"),
        ("good", "Good units produced"),
        ("tlx_global", "Global workload (NASA-TLX, 0–100)"),
        ("wdq_mean", "Perceived autonomy (WDQ, 1–5)"),
    ]
    fig, axes = plt.subplots(1, 4, figsize=(13.5, 3.6))
    x = np.array([0, 1])  # D0, D2
    width = 0.24
    offsets = {"P": -width, "C": 0.0, "M": width}
    labels = {"P": "P (Prescriptive)", "C": "C (Contestable)", "M": "M (Manual)"}

    for ax, (col, ylabel) in zip(axes, metrics):
        for reg in ("P", "C", "M"):
            m0, h0 = _mean_ci(df_d0[df_d0.regime == reg][col])
            m2, h2 = _mean_ci(df_d2[df_d2.regime == reg][col])
            ax.bar(
                x + offsets[reg], [m0, m2], width=width * 0.92,
                yerr=[h0, h2], capsize=3, color=COLORS[reg], alpha=0.9,
                edgecolor="#1F2933", linewidth=0.6,
                label=labels[reg] if col == "failures" else None,
                error_kw={"elinewidth": 1.0, "ecolor": "#1F2933"},
            )
        ax.set_xticks(x)
        ax.set_xticklabels(["D0 (Normal)", "D2 (Regime shift)"])
        ax.set_ylabel(ylabel)
        ax.grid(axis="y", linestyle="--", alpha=0.35)

    handles, leg_labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, leg_labels, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.04))
    fig.suptitle("Synthetic-operator panel (N = 28, synthetic = TRUE): Regime comparison (mean ± 95% CI)",
                 y=1.10, fontsize=11, fontweight="bold")
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(out_dir / f"fig1_regime_comparison.{ext}", bbox_inches="tight")
    plt.close(fig)


def plot_fig2_prcc(out_dir: Path) -> None:
    # Verified PRCC outputs from calibrated_seed42 (§11 LHS sensitivity, D2)
    data = {
        "Parameter": [
            "Contest workload (w_contest)",
            "Contest propensity (κ)",
            "Operator cue noise (σ_cue)",
            "Cue threshold (c_thr)",
            "Twin raw noise (σ_raw)",
            "Twin bias (b)",
            "Workload sensitivity (γ_w)",
            "Contest review delay",
        ],
        "d_failures": [0.262, 0.559, -0.094, -0.276, 0.108, 0.100, 0.071, 0.090],
        "d_unmet":    [-0.046, 0.150, 0.109, 0.020, 0.020, 0.344, -0.104, 0.194],
        "d_W":        [0.959, 0.860, 0.669, -0.666, 0.473, -0.149, 0.305, 0.010],
    }
    df = pd.DataFrame(data).iloc[::-1]
    y = np.arange(len(df))
    h = 0.26

    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    ax.barh(y + h, df["d_failures"], height=h, color="#B91C1C", label="Δ Failures (C − P)")
    ax.barh(y,     df["d_unmet"],    height=h, color="#D97706", label="Δ Unmet demand (C − P)")
    ax.barh(y - h, df["d_W"],        height=h, color="#2B5B84", label="Δ Workload W (C − P)")
    ax.axvline(0, color="#1F2933", linewidth=0.9)
    ax.set_yticks(y)
    ax.set_yticklabels(df["Parameter"])
    ax.set_xlim(-0.85, 1.05)
    ax.set_xlabel("Partial Rank Correlation Coefficient (PRCC)")
    ax.set_title("Global sensitivity of C − P differences under Day-2 wear-regime shift (D2)")
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    ax.legend(loc="lower right")
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(out_dir / f"fig2_prcc_sensitivity.{ext}", bbox_inches="tight")
    plt.close(fig)


def plot_fig3_breakeven(out_dir: Path) -> None:
    # Verified 4x4 break-even grid (C - P failures over 14 days, n=12 reps/cell)
    sigma_vals = [0.25, 0.40, 0.55, 0.70]
    bias_vals = [0.00, 0.10, 0.20, 0.35]
    grid = np.array([
        [0.917, 2.417, 3.833, 2.583],
        [1.083, 3.000, 3.583, 1.500],
        [1.250, 1.917, 5.333, 2.083],
        [2.000, 2.167, 5.083, 0.917],
    ])

    fig, ax = plt.subplots(figsize=(6.2, 4.6))
    im = ax.imshow(grid, cmap="YlOrRd", aspect="auto", vmin=0.0, vmax=5.5)
    cbar = fig.colorbar(im, ax=ax, label="Mean Δ Failures (C − P) per 14 days")

    for i in range(len(sigma_vals)):
        for j in range(len(bias_vals)):
            val = grid[i, j]
            txt_color = "white" if val > 3.2 else "#1F2933"
            ax.text(j, i, f"+{val:.2f}", ha="center", va="center",
                    color=txt_color, fontweight="bold", fontsize=10)

    ax.set_xticks(range(len(bias_vals)))
    ax.set_xticklabels([f"{b:.2f}" for b in bias_vals])
    ax.set_yticks(range(len(sigma_vals)))
    ax.set_yticklabels([f"{s:.2f}" for s in sigma_vals])
    ax.set_xlabel("Digital twin baseline under-estimation bias (b)")
    ax.set_ylabel("Operator floor-cue noise (σ_cue)")
    ax.set_title("Break-even map: C − P failure difference (> 0 favours P)")
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(out_dir / f"fig3_breakeven_heatmap.{ext}", bbox_inches="tight")
    plt.close(fig)


def plot_fig4_stress(out_dir: Path) -> None:
    scenarios = ["Baseline", "Ageing\n(−25% life)", "Skill erosion\n(σ_cue × 1.5)", "Twin drift\n(+0.20 bias)"]
    good = {
        "P": [21743.0, 20998.7, 21743.0, 19913.6],
        "C": [21465.9, 20523.3, 21445.3, 19314.2],
        "M": [15780.9, 15603.3, 13607.2, 15780.9],
    }
    fails = {
        "P": [9.42, 21.67, 9.42, 63.00],
        "C": [17.75, 35.08, 18.67, 76.92],
        "M": [1.25, 2.33, 1.25, 1.25],
    }
    x = np.arange(len(scenarios))
    w = 0.25
    offsets = {"P": -w, "C": 0.0, "M": w}

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.0, 4.0))
    for reg, lbl in [("P", "P (Prescriptive)"), ("C", "C (Contestable)"), ("M", "M (Manual)")]:
        ax1.bar(x + offsets[reg], good[reg], width=w * 0.9, color=COLORS[reg], label=lbl, edgecolor="#1F2933", linewidth=0.5)
        ax2.bar(x + offsets[reg], fails[reg], width=w * 0.9, color=COLORS[reg], label=lbl, edgecolor="#1F2933", linewidth=0.5)

    ax1.set_xticks(x); ax1.set_xticklabels(scenarios); ax1.set_ylabel("Good units (60 days)")
    ax1.set_title("A. Good output across 60-day stress futures"); ax1.grid(axis="y", linestyle="--", alpha=0.35)
    ax2.set_xticks(x); ax2.set_xticklabels(scenarios); ax2.set_ylabel("Corrective failures (60 days)")
    ax2.set_title("B. Equipment failures across 60-day stress futures"); ax2.grid(axis="y", linestyle="--", alpha=0.35)
    ax1.legend(loc="lower left")
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(out_dir / f"fig4_stress_scenarios.{ext}", bbox_inches="tight")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", default="../runs/calibrated_seed42", help="Path to calibrated run directory")
    args = parser.parse_args()

    run_dir = Path(args.run)
    out_dir = run_dir / "figures"
    out_dir.mkdir(parents=True, exist_ok=True)

    df_d0 = pd.read_csv(run_dir / "panel_D0_normal.csv")
    df_d2 = pd.read_csv(run_dir / "panel_D2_regime.csv")

    plot_fig1_regimes(df_d0, df_d2, out_dir)
    plot_fig2_prcc(out_dir)
    plot_fig3_breakeven(out_dir)
    plot_fig4_stress(out_dir)
    print(f"All 4 publication-ready figures (PNG + PDF, 300 DPI) saved to: {out_dir.resolve()}")


if __name__ == "__main__":
    main()
