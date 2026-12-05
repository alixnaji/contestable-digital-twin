"""
make_figures.py -- regenerates the manuscript figures from the v2 pipeline's CSV tables.

Run locally with: python make_figures.py
Requires: pandas, numpy, matplotlib (pip install pandas numpy matplotlib)
Expects the 12 CSVs (A_*, B_*, C_*, D_*, V_*) in the SAME DIRECTORY as this script,
or edit IN_DIR below. Figures are written to ./figures/ as both .png (300 dpi) and .pdf.

Figures produced (replace the original manuscript's Fig 1-4):
  fig1_absolute_levels.png/pdf   -- good units & failures by regime x disruption (bar)
  fig2_contrasts_forest.png/pdf  -- C-P / C-M / C-M0 forest plot, D0 vs D2 (replaces old Fig 1)
  fig3_dprime_sweep.png/pdf      -- C-P vs d' with 95% CI band (new)
  fig4_breakeven_heatmap.png/pdf -- sigma_cue x twin_bias heatmap, orig vs drift-aware fusion (replaces old Fig 3)
  fig5_prcc_tornado.png/pdf      -- PRCC of C-P(good) and C-P(failures) under D2, with bootstrap CIs (replaces old Fig 2)
  fig6_stress_scenarios.png/pdf  -- forward stress scenarios, C-P with CI (replaces old Fig 4)
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

IN_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(IN_DIR, "figures")
os.makedirs(OUT_DIR, exist_ok=True)

plt.rcParams.update({
    "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
    "figure.dpi": 150, "savefig.bbox": "tight",
})

REGIME_ORDER = ["P", "M", "M0", "C"]
REGIME_COLOR = {"P": "#4C72B0", "M": "#DD8452", "M0": "#B0B0B0", "C": "#55A868"}
DIS_ORDER = ["D0_none", "D2w_regime_weak", "D2_regime_strong"]
DIS_LABEL = {"D0_none": "D0 (none)", "D2w_regime_weak": "D2w (weak)", "D2_regime_strong": "D2 (strong)", "D1_outage": "D1 (outage)"}


def save(fig, name):
    fig.savefig(os.path.join(OUT_DIR, name + ".png"))
    fig.savefig(os.path.join(OUT_DIR, name + ".pdf"))
    plt.close(fig)
    print(f"  wrote figures/{name}.png (+.pdf)")


# ---------------------------------------------------------------- Fig 1: absolute levels
def fig1_absolute_levels():
    df = pd.read_csv(os.path.join(IN_DIR, "C_levels.csv"))
    df = df[df.dis.isin(DIS_ORDER)]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, metric, ylab in zip(axes, ["good", "failures"], ["Good units / 14 d", "Failures / 14 d"]):
        x = np.arange(len(DIS_ORDER)); width = 0.2
        for i, reg in enumerate(REGIME_ORDER):
            vals = [df[(df.dis == d) & (df.regime == reg)][metric].values[0] for d in DIS_ORDER]
            ax.bar(x + (i - 1.5) * width, vals, width, label=reg, color=REGIME_COLOR[reg])
        ax.set_xticks(x); ax.set_xticklabels([DIS_LABEL[d] for d in DIS_ORDER])
        ax.set_ylabel(ylab)
    axes[0].legend(title="Regime", frameon=False, ncol=4, loc="lower center", bbox_to_anchor=(1.05, -0.32))
    fig.suptitle("Absolute plant outcomes by regime and disruption", y=1.02)
    save(fig, "fig1_absolute_levels")


# ---------------------------------------------------------------- Fig 2: contrasts forest plot
def fig2_contrasts_forest():
    df = pd.read_csv(os.path.join(IN_DIR, "C_contrasts.csv"))
    pairs = ["C-P", "C-M", "C-M0"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
    dis_list = ["D0_none", "D2_regime_strong"]
    labels = [f"{c} ({DIS_LABEL[d].split(' ')[0]})" for d in dis_list for c in pairs]
    for ax, metric, title in zip(axes, ["good", "failures"], ["Good units", "Failures"]):
        for i, dis in enumerate(dis_list):
            for j, c in enumerate(pairs):
                row = df[(df.dis == dis) & (df.metric == metric) & (df.contrast == c)].iloc[0]
                y = i * len(pairs) + j   # must match the flat order used to build `labels` above
                color = "#C44E52" if row.ci_lo > 0 or row.ci_hi < 0 else "#999999"
                ax.errorbar(row.mean_diff, y, xerr=[[row.mean_diff - row.ci_lo], [row.ci_hi - row.mean_diff]],
                           fmt="o", color=color, capsize=3)
        ax.axhline(len(pairs) - 0.5, color="black", lw=0.5, ls=":")  # separates the D0 and D2 groups
        ax.axvline(0, color="black", lw=0.8, ls="--")
        ax.set_yticks(range(len(labels))); ax.set_ylim(-0.7, len(labels) - 0.3); ax.set_title(title)
        ax.set_xlabel(f"Mean difference, {title.lower()}")
    axes[0].set_yticklabels(labels)
    fig.suptitle("C vs. P / M / M0: mean difference [95% CI], D0 vs. D2 (strong)", y=1.02)
    save(fig, "fig2_contrasts_forest")


# ---------------------------------------------------------------- Fig 3: d'-sweep
def fig3_dprime_sweep():
    df = pd.read_csv(os.path.join(IN_DIR, "D_dprime_sweep.csv"))
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, metric, ylab in zip(axes, ["good", "failures"], ["C-P, good units", "C-P, failures"]):
        d = df[(df.metric == metric) & (df.contrast == "C-P")].sort_values("dprime")
        ax.plot(d.dprime, d.mean_diff, "-o", color="#55A868")
        ax.fill_between(d.dprime, d.ci_lo, d.ci_hi, color="#55A868", alpha=0.2)
        ax.axhline(0, color="black", lw=0.8, ls="--")
        ax.set_xlabel("Operator sensitivity d'  (cited human range: 0.8-2.5)")
        ax.set_ylabel(ylab)
        ax.axvspan(0.8, 2.5, color="grey", alpha=0.08)
    fig.suptitle("C-P across the cited human d' range (D2, strong disruption)", y=1.02)
    save(fig, "fig3_dprime_sweep")


# ---------------------------------------------------------------- Fig 4: break-even heatmap
def fig4_breakeven_heatmap():
    df = pd.read_csv(os.path.join(IN_DIR, "D_breakeven_grid.csv"))
    d = df[(df.dis == "D2_regime_strong") & (df.metric == "failures")]
    variants = [("orig", "Static fusion (original)"), ("inflate_k4", "Drift-aware fusion (deployable)")]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.3))
    vmax = np.nanmax(np.abs(d.mean_diff.values))
    for ax, (var, title) in zip(axes, variants):
        g = d[d.variant == var].pivot(index="sigma_cue", columns="bias", values="mean_diff")
        im = ax.imshow(g.values, cmap="RdBu_r", vmin=-vmax, vmax=vmax, aspect="auto", origin="lower")
        ax.set_xticks(range(len(g.columns))); ax.set_xticklabels(g.columns)
        ax.set_yticks(range(len(g.index))); ax.set_yticklabels(g.index)
        ax.set_xlabel("Twin bias"); ax.set_ylabel("sigma_cue")
        ax.set_title(title)
        for i in range(g.shape[0]):
            for j in range(g.shape[1]):
                ax.text(j, i, f"{g.values[i, j]:.1f}", ha="center", va="center", fontsize=8)
    fig.colorbar(im, ax=axes, label="Failures, C-P (negative = C better)", shrink=0.85)
    fig.suptitle("Break-even grid: where does C beat P on failures? (D2, strong disruption)", y=1.02)
    save(fig, "fig4_breakeven_heatmap")


# ---------------------------------------------------------------- Fig 5: PRCC tornado
def fig5_prcc_tornado():
    df = pd.read_csv(os.path.join(IN_DIR, "D_prcc.csv"))
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
    for ax, outcome, title in zip(axes, ["d_good", "d_failures"], ["d(good units)", "d(failures)"]):
        d = df[df.outcome == outcome].copy()
        d["abs"] = d.prcc.abs(); d = d.sort_values("abs")
        colors = ["#C44E52" if (r.ci_lo > 0 or r.ci_hi < 0) else "#999999" for r in d.itertuples()]
        ax.barh(d.parameter, d.prcc, xerr=[d.prcc - d.ci_lo, d.ci_hi - d.prcc], color=colors, capsize=3)
        ax.axvline(0, color="black", lw=0.8)
        ax.set_xlabel(f"PRCC on {title}"); ax.set_xlim(-1, 1)
    fig.suptitle("PRCC of C-P under D2 (strong), bootstrap 95% CI", y=1.02)
    save(fig, "fig5_prcc_tornado")


# ---------------------------------------------------------------- Fig 6: stress scenarios
def fig6_stress_scenarios():
    df = pd.read_csv(os.path.join(IN_DIR, "D_stress_contrasts.csv"))
    d = df[(df.contrast == "C-P") & (df.metric.isin(["good", "failures"]))]
    scenarios = d.scenario.unique()
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.3))
    for ax, metric, title in zip(axes, ["good", "failures"], ["Good units", "Failures"]):
        g = d[d.metric == metric].set_index("scenario").loc[scenarios]
        y = np.arange(len(scenarios))
        colors = ["#C44E52" if (r.ci_lo > 0 or r.ci_hi < 0) else "#999999" for r in g.itertuples()]
        ax.errorbar(g.mean_diff, y, xerr=[g.mean_diff - g.ci_lo, g.ci_hi - g.mean_diff], fmt="o", capsize=3)
        for yy, c in zip(y, colors):
            ax.plot(g.mean_diff.iloc[yy], yy, "o", color=c)
        ax.axvline(0, color="black", lw=0.8, ls="--")
        ax.set_yticks(y); ax.set_yticklabels(scenarios if ax is axes[0] else [])
        ax.set_xlabel(f"C-P, {title.lower()}"); ax.set_title(title)
    fig.suptitle("Forward stress scenarios: C-P, 95% CI (static fusion, 60 days)", y=1.02)
    save(fig, "fig6_stress_scenarios")


if __name__ == "__main__":
    print("Generating figures into", OUT_DIR)
    fig1_absolute_levels()
    fig2_contrasts_forest()
    fig3_dprime_sweep()
    fig4_breakeven_heatmap()
    fig5_prcc_tornado()
    fig6_stress_scenarios()
    print("Done.")
