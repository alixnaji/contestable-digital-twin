# Stage 1: Empirical Audit Report (CDT Field Lab)

## 1. Sample & Data Integrity
- **Participants:** N = 30 (JSON sessions loaded: 30)
- **approve logged:** 30/30
- **Trials:** 1080 total (min 36, max 36 per participant; expected 36)
- **Latin-square orders:** {'PMC': 5, 'PCM': 5, 'MPC': 5, 'MCP': 5, 'CPM': 5, 'CMP': 5}
- **Roles:** {'Machine operator': 16, 'Reliability / process engineer': 5, 'Shift lead / supervisor': 5, 'Maintenance technician': 4}
- **Experience (yrs):** 7.0 [4.0, 10.0] (min 2.0, max 20.0)
- **Sectors:** {'unspecified': 30}

## 2. Empirical Operator Parameters vs. Simulation Assumptions
| Parameter | Mean ± SD | Median [IQR] (Min–Max) | Sim Assumption / Benchmark |
| :--- | :--- | :--- | :--- |
| σ_est (health units) | 0.225 ± 0.037 | 0.230 [0.204, 0.246] (min 0.157, max 0.289) | Display floor σ=0.25 |
| eff_vs_display (σ_disp/σ_est)² | 1.34 ± 0.49 | 1.19 [1.02, 1.50] (min 0.75, max 2.53) | 1.00 = ideal display observer |
| d' (from AUC) | 1.86 ± 0.20 | 1.83 [1.71, 1.96] (min 1.54, max 2.48) | Sim panel range: 0.80–2.50 |
| Implied Δ = σ_est · d' | 0.417 ± 0.070 | 0.425 [0.365, 0.466] (min 0.286, max 0.546) | Sim assumed Δ = 0.50 |
| Revealed fusion weight w_c | 0.317 ± 0.074 | 0.298 [0.270, 0.351] (min 0.212, max 0.476) | Break-even band: 0.15–0.36 |
| Contest rate in C | 0.433 ± 0.110 | 0.500 [0.417, 0.500] (min 0.167, max 0.583) | Empirical κ proxy |
| Contest | disagree (participant) | 0.759 ± 0.284 | 0.817 [0.667, 1.000] (min 0.000, max 1.000) | Targeted contest propensity |
| Accept | twin wrong (C) | 0.200 ± 0.189 | 0.200 [0.000, 0.200] (min 0.000, max 0.600) | Automation-bias / omission |
| Fitted manual threshold c_thr (M) | 0.561 ± 0.082 | 0.571 [0.514, 0.608] (min 0.387, max 0.752) | Twin threshold θ = 0.80 |
| Median est. latency (s) | 2.43 ± 1.20 | 2.24 [1.87, 2.49] (min 1.42, max 8.13) | Cognitive inspection time |
| Median C-decision latency (s) | 1.35 ± 0.41 | 1.32 [1.01, 1.54] (min 0.74, max 2.69) | Cognitive decision time |
| Median contested-decision RT (s) | 1.56 ± 0.59 | 1.48 [1.07, 1.79] (min 0.86, max 3.29) | Lower bound on review time |

- **Break-even share:** 100.0% of participants have $w_c \ge 0.15$; 23.3% have $w_c \ge 0.36$.
- **Contest targeting (pooled trials):** P(contest | disagree) = 0.792 (n=120) vs. P(contest | agree) = 0.254 (n=240).
- **Fused flip rate given contest:** overall 0.167 (n=156); normal = 0.200 (n=95); shift = 0.115 (n=61).

## 3. Downtime Cost & Failure Rates (M / P / C × Normal / Shift)
| Mode × Condition | Cost (min/dec) Mean ± SD | Failure Rate Mean ± SD |
| :--- | :--- | :--- |
| P — normal | 45.0 ± 0.0 | 0.250 ± 0.000 |
| P — shift | 62.5 ± 0.0 | 0.250 ± 0.000 |
| C — normal | 46.2 ± 6.9 | 0.208 ± 0.060 |
| C — shift | 78.6 ± 17.4 | 0.308 ± 0.108 |
| M — normal | 34.8 ± 10.6 | 0.083 ± 0.083 |
| M — shift | 76.6 ± 31.2 | 0.225 ± 0.231 |

### Paired Cost Contrasts (min/decision)
| Contrast | Mean Δ [95% t-CI] | Paired t p | Wilcoxon p | Cohen's d_z |
| :--- | :--- | :--- | :--- | :--- |
| C − P (normal) | +1.22 [-1.37, +3.81] | 0.3442 | 0.9421 | +0.18 |
| C − M (normal) | +11.44 [+6.86, +16.02] | 0.0000 | 0.0002 | +0.93 |
| M − P (normal) | -10.22 [-14.16, -6.27] | 0.0000 | 0.0001 | -0.97 |
| C − P (shift) | +16.09 [+9.60, +22.59] | 0.0000 | 0.0000 | +0.93 |
| C − M (shift) | +2.04 [-11.93, +16.01] | 0.7677 | 0.7646 | +0.05 |
| M − P (shift) | +14.06 [+2.42, +25.69] | 0.0196 | 0.0028 | +0.45 |

## 4. Subjective Scales (1–7) & Psychometric Reliability
| Construct | P (Mean ± SD) | C (Mean ± SD) | M (Mean ± SD) | Friedman χ² (p) |
| :--- | :--- | :--- | :--- | :--- |
| Workload | 2.18 ± 1.06 | 4.38 ± 0.73 | 4.82 ± 0.85 | 43.77 (p=0.0000) |
| Agency | 2.02 ± 0.73 | 5.57 ± 1.02 | 6.29 ± 0.63 | 53.23 (p=0.0000) |
| Trust | 2.87 ± 1.07 | 5.50 ± 0.94 | 4.85 ± 1.33 | 38.28 (p=0.0000) |

### Pairwise Scale Contrasts (Holm-adjusted Wilcoxon p)
| Construct | Pair | Mean Δ [95% t-CI] | Wilcoxon p_raw | p_Holm | d_z |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Workload | C − P | +2.20 [+1.82, +2.58] | 0.0000 | 0.0000 | +2.16 |
| Workload | M − C | +0.44 [+0.08, +0.80] | 0.0235 | 0.0235 | +0.46 |
| Workload | M − P | +2.64 [+2.29, +3.00] | 0.0000 | 0.0000 | +2.80 |
| Agency | C − P | +3.54 [+3.12, +3.97] | 0.0000 | 0.0000 | +3.11 |
| Agency | M − C | +0.72 [+0.32, +1.13] | 0.0009 | 0.0009 | +0.66 |
| Agency | M − P | +4.27 [+4.01, +4.53] | 0.0000 | 0.0000 | +6.08 |
| Trust | C − P | +2.63 [+2.17, +3.09] | 0.0000 | 0.0000 | +2.14 |
| Trust | M − C | -0.65 [-1.28, -0.02] | 0.0987 | 0.0987 | -0.39 |
| Trust | M − P | +1.98 [+1.40, +2.57] | 0.0000 | 0.0000 | +1.27 |

### Item-Level Reliability (from JSON surveys, pooled across blocks & by mode)
- **Pooled (n=90 blocks):** Workload α = 0.906; Agency α = 0.967; Trust/Acceptance r = 0.904 (Spearman–Brown = 0.949).
  - Mode P: Workload α = 0.921, Agency α = 0.639, Trust SB = 0.862
  - Mode C: Workload α = 0.627, Agency α = 0.907, Trust SB = 0.884
  - Mode M: Workload α = 0.785, Agency α = 0.771, Trust SB = 0.931
- **Free-text comments recorded:** 0
