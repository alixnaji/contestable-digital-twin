# Stage 3: Fair-Budget Comparative Optimization & Override Benchmark

- **Budget:** 30 candidates per architecture; tuning seeds `400000..400007` (pooled D0+D2); eval seeds `31000..31009`; elapsed `465.7s`
- **Best `P*`:** theta=0.65, recal_lag=0.0 min (boundary hits: ['lag=0.0'])
- **Best `M*`:** frac=0.85, thr=1.4 (boundary hits: NONE)
- **Best `C*`:** hold=0.0 min, k=2.0, sigma_fuse=0.1 (boundary hits: ['hold=0.0', 'sigma_fuse=0.1'])

## 1. Top-3 Tuning Candidates per Architecture (Pooled D0+D2)
**P\***
| theta | lag | good | failures | pm_count | unmet |
| --- | --- | --- | --- | --- | --- |
| 0.65 | 0.0 | 5028.5 | 2.44 | 60.12 | 2.25 |
| 0.65 | 360.0 | 5018.25 | 2.69 | 59.31 | 4.62 |
| 0.75 | 360.0 | 5015.88 | 3.88 | 49.12 | 17.38 |

**M\***
| frac | thr | good | failures | pm_count | unmet |
| --- | --- | --- | --- | --- | --- |
| 0.85 | 1.4 | 4920.0 | 3.62 | 75.06 | 29.31 |
| 99.0 | 1.4 | 4888.25 | 4.0 | 73.38 | 47.19 |
| 1.0 | 1.4 | 4875.19 | 4.25 | 72.31 | 58.44 |

**C\***
| hold | k | sigma_fuse | good | failures | pm_count | unmet |
| --- | --- | --- | --- | --- | --- | --- |
| 0.0 | 2.0 | 0.1 | 5004.62 | 3.75 | 48.38 | 14.69 |
| 0.0 | 4.0 | 0.1 | 4951.69 | 2.81 | 65.12 | 34.06 |
| 0.0 | 0.0 | 0.15 | 4949.5 | 6.19 | 42.0 | 43.5 |

## 2. Absolute Levels on Disjoint Evaluation Seeds
| panel | dis | regime | good | failures | unmet | pm_count | W_mean | contests | contest_changed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| emp_N30 | D0_none | C_ovr | 4595.47 | 0.18 | 312.44 | 164.2 | 0.21 | 164.34 | 164.34 |
| emp_N30 | D0_none | C_ovr_hold | 4596.08 | 0.17 | 311.86 | 164.31 | 0.21 | 164.47 | 164.47 |
| emp_N30 | D0_none | C_star | 5086.51 | 1.49 | 0.35 | 51.41 | 0.49 | 605.94 | 35.27 |
| emp_N30 | D0_none | C_star_Pth | 5070.41 | 0.39 | 0.21 | 67.23 | 0.39 | 453.13 | 47.55 |
| emp_N30 | D0_none | M_star | 4800.27 | 9.35 | 122.5 | 40.51 | 0.33 | 0.0 | 0.0 |
| emp_N30 | D0_none | P_star | 5060.6 | 0.9 | 0.0 | 62.7 | 0.03 | 0.0 | 0.0 |
| emp_N30 | D2_regime_strong | C_ovr | 4547.95 | 0.39 | 355.38 | 172.77 | 0.21 | 173.02 | 173.02 |
| emp_N30 | D2_regime_strong | C_ovr_hold | 4547.69 | 0.39 | 355.5 | 172.78 | 0.21 | 173.04 | 173.04 |
| emp_N30 | D2_regime_strong | C_star | 4915.34 | 5.64 | 28.96 | 48.85 | 0.5 | 629.36 | 35.74 |
| emp_N30 | D2_regime_strong | C_star_Pth | 4987.55 | 1.96 | 3.82 | 68.95 | 0.41 | 481.42 | 51.36 |
| emp_N30 | D2_regime_strong | M_star | 4690.53 | 11.56 | 214.62 | 40.71 | 0.32 | 0.0 | 0.0 |
| emp_N30 | D2_regime_strong | P_star | 4925.0 | 4.5 | 20.7 | 58.7 | 0.03 | 0.0 | 0.0 |
| synth_N28 | D0_none | C_ovr | 4653.85 | 1.02 | 262.64 | 142.24 | 0.2 | 139.37 | 139.37 |
| synth_N28 | D0_none | C_ovr_hold | 4654.88 | 1.04 | 261.93 | 141.98 | 0.2 | 139.02 | 139.02 |
| synth_N28 | D0_none | C_star | 5080.49 | 1.78 | 0.52 | 50.38 | 0.29 | 280.04 | 25.18 |
| synth_N28 | D0_none | C_star_Pth | 5069.58 | 0.54 | 0.11 | 66.57 | 0.26 | 224.2 | 31.47 |
| synth_N28 | D0_none | M_star | 4775.92 | 3.77 | 141.03 | 92.07 | 0.33 | 0.0 | 0.0 |
| synth_N28 | D0_none | P_star | 5060.6 | 0.9 | 0.0 | 62.7 | 0.02 | 0.0 | 0.0 |
| synth_N28 | D2_regime_strong | C_ovr | 4588.9 | 2.08 | 317.12 | 146.26 | 0.2 | 143.93 | 143.93 |
| synth_N28 | D2_regime_strong | C_ovr_hold | 4587.25 | 2.1 | 319.94 | 146.09 | 0.2 | 143.89 | 143.89 |
| synth_N28 | D2_regime_strong | C_star | 4851.8 | 7.34 | 69.99 | 45.44 | 0.3 | 289.54 | 24.79 |
| synth_N28 | D2_regime_strong | C_star_Pth | 4947.38 | 3.3 | 16.52 | 65.7 | 0.26 | 234.67 | 33.63 |
| synth_N28 | D2_regime_strong | M_star | 4692.7 | 5.28 | 211.74 | 94.74 | 0.33 | 0.0 | 0.0 |
| synth_N28 | D2_regime_strong | P_star | 4925.0 | 4.5 | 20.7 | 58.7 | 0.02 | 0.0 | 0.0 |

## 3. Key Paired Contrasts (good units & failures, 95% t-CI across reps)
| panel | dis | metric | contrast | diff [95% CI] | frac_agents_neg |
| --- | --- | --- | --- | --- | --- |
| synth_N28 | D0_none | good | C_star-P_star | +19.89 [-13.24, +53.01] | 0.21 |
| synth_N28 | D0_none | good | C_star_Pth-P_star | +8.97 [-23.48, +41.43] | 0.29 |
| synth_N28 | D0_none | good | C_star-M_star | +304.56 [+276.73, +332.40] | 0.0 |
| synth_N28 | D0_none | good | C_star_Pth-M_star | +293.65 [+262.03, +325.27] | 0.0 |
| synth_N28 | D0_none | good | M_star-P_star | -284.68 [-327.67, -241.68] | 1.0 |
| synth_N28 | D0_none | good | C_ovr-P_star | -406.75 [-449.06, -364.44] | 1.0 |
| synth_N28 | D0_none | good | C_ovr-C_star | -426.64 [-447.83, -405.45] | 1.0 |
| synth_N28 | D0_none | good | C_ovr_hold-C_ovr | +1.03 [-5.60, +7.65] | 0.5 |
| synth_N28 | D0_none | failures | C_star-P_star | +0.88 [+0.16, +1.60] | 0.0 |
| synth_N28 | D0_none | failures | C_star_Pth-P_star | -0.36 [-0.97, +0.26] | 0.89 |
| synth_N28 | D0_none | failures | C_star-M_star | -1.99 [-2.50, -1.48] | 0.79 |
| synth_N28 | D0_none | failures | C_star_Pth-M_star | -3.23 [-3.82, -2.63] | 1.0 |
| synth_N28 | D0_none | failures | M_star-P_star | +2.87 [+2.08, +3.66] | 0.0 |
| synth_N28 | D0_none | failures | C_ovr-P_star | +0.12 [-0.50, +0.75] | 0.36 |
| synth_N28 | D0_none | failures | C_ovr-C_star | -0.75 [-1.03, -0.48] | 0.89 |
| synth_N28 | D0_none | failures | C_ovr_hold-C_ovr | +0.01 [-0.11, +0.13] | 0.32 |
| synth_N28 | D2_regime_strong | good | C_star-P_star | -73.20 [-125.93, -20.47] | 0.93 |
| synth_N28 | D2_regime_strong | good | C_star_Pth-P_star | +22.38 [-23.93, +68.68] | 0.32 |
| synth_N28 | D2_regime_strong | good | C_star-M_star | +159.10 [+122.00, +196.21] | 0.14 |
| synth_N28 | D2_regime_strong | good | C_star_Pth-M_star | +254.68 [+216.97, +292.39] | 0.0 |
| synth_N28 | D2_regime_strong | good | M_star-P_star | -232.30 [-300.39, -164.22] | 1.0 |
| synth_N28 | D2_regime_strong | good | C_ovr-P_star | -336.10 [-376.66, -295.54] | 0.96 |
| synth_N28 | D2_regime_strong | good | C_ovr-C_star | -262.90 [-285.49, -240.32] | 0.89 |
| synth_N28 | D2_regime_strong | good | C_ovr_hold-C_ovr | -1.64 [-9.75, +6.47] | 0.39 |
| synth_N28 | D2_regime_strong | failures | C_star-P_star | +2.84 [+1.62, +4.06] | 0.0 |
| synth_N28 | D2_regime_strong | failures | C_star_Pth-P_star | -1.20 [-2.20, -0.19] | 0.93 |
| synth_N28 | D2_regime_strong | failures | C_star-M_star | +2.06 [+1.44, +2.68] | 0.14 |
| synth_N28 | D2_regime_strong | failures | C_star_Pth-M_star | -1.98 [-2.59, -1.36] | 0.68 |
| synth_N28 | D2_regime_strong | failures | M_star-P_star | +0.78 [-0.67, +2.23] | 0.57 |
| synth_N28 | D2_regime_strong | failures | C_ovr-P_star | -2.42 [-3.52, -1.33] | 0.93 |
| synth_N28 | D2_regime_strong | failures | C_ovr-C_star | -5.26 [-5.64, -4.88] | 1.0 |
| synth_N28 | D2_regime_strong | failures | C_ovr_hold-C_ovr | +0.02 [-0.13, +0.18] | 0.36 |
| emp_N30 | D0_none | good | C_star-P_star | +25.91 [-2.00, +53.83] | 0.17 |
| emp_N30 | D0_none | good | C_star_Pth-P_star | +9.81 [-25.33, +44.95] | 0.23 |
| emp_N30 | D0_none | good | C_star-M_star | +286.25 [+236.75, +335.75] | 0.0 |
| emp_N30 | D0_none | good | C_star_Pth-M_star | +270.14 [+218.22, +322.06] | 0.0 |
| emp_N30 | D0_none | good | M_star-P_star | -260.33 [-314.95, -205.72] | 1.0 |
| emp_N30 | D0_none | good | C_ovr-P_star | -465.13 [-504.60, -425.66] | 1.0 |
| emp_N30 | D0_none | good | C_ovr-C_star | -491.04 [-517.73, -464.35] | 1.0 |
| emp_N30 | D0_none | good | C_ovr_hold-C_ovr | +0.60 [-0.17, +1.37] | 0.1 |
| emp_N30 | D0_none | failures | C_star-P_star | +0.59 [-0.16, +1.34] | 0.03 |
| emp_N30 | D0_none | failures | C_star_Pth-P_star | -0.51 [-1.15, +0.13] | 1.0 |
| emp_N30 | D0_none | failures | C_star-M_star | -7.86 [-8.95, -6.77] | 1.0 |
| emp_N30 | D0_none | failures | C_star_Pth-M_star | -8.96 [-10.12, -7.80] | 1.0 |
| emp_N30 | D0_none | failures | M_star-P_star | +8.45 [+7.24, +9.66] | 0.0 |
| emp_N30 | D0_none | failures | C_ovr-P_star | -0.72 [-1.35, -0.10] | 1.0 |
| emp_N30 | D0_none | failures | C_ovr-C_star | -1.31 [-1.67, -0.96] | 1.0 |
| emp_N30 | D0_none | failures | C_ovr_hold-C_ovr | -0.01 [-0.03, +0.02] | 0.07 |
| emp_N30 | D2_regime_strong | good | C_star-P_star | -9.66 [-53.28, +33.97] | 0.67 |
| emp_N30 | D2_regime_strong | good | C_star_Pth-P_star | +62.55 [+6.42, +118.68] | 0.0 |
| emp_N30 | D2_regime_strong | good | C_star-M_star | +224.82 [+167.28, +282.35] | 0.0 |
| emp_N30 | D2_regime_strong | good | C_star_Pth-M_star | +297.02 [+243.56, +350.49] | 0.0 |
| emp_N30 | D2_regime_strong | good | M_star-P_star | -234.47 [-318.24, -150.71] | 1.0 |
| emp_N30 | D2_regime_strong | good | C_ovr-P_star | -377.05 [-422.47, -331.62] | 0.97 |
| emp_N30 | D2_regime_strong | good | C_ovr-C_star | -367.39 [-393.87, -340.91] | 0.97 |
| emp_N30 | D2_regime_strong | good | C_ovr_hold-C_ovr | -0.27 [-1.57, +1.04] | 0.13 |
| emp_N30 | D2_regime_strong | failures | C_star-P_star | +1.14 [+0.09, +2.20] | 0.07 |
| emp_N30 | D2_regime_strong | failures | C_star_Pth-P_star | -2.54 [-3.68, -1.40] | 1.0 |
| emp_N30 | D2_regime_strong | failures | C_star-M_star | -5.92 [-6.88, -4.96] | 0.97 |
| emp_N30 | D2_regime_strong | failures | C_star_Pth-M_star | -9.60 [-10.70, -8.51] | 1.0 |
| emp_N30 | D2_regime_strong | failures | M_star-P_star | +7.06 [+5.26, +8.87] | 0.0 |
| emp_N30 | D2_regime_strong | failures | C_ovr-P_star | -4.11 [-5.13, -3.09] | 1.0 |
| emp_N30 | D2_regime_strong | failures | C_ovr-C_star | -5.25 [-5.77, -4.73] | 1.0 |
| emp_N30 | D2_regime_strong | failures | C_ovr_hold-C_ovr | +0.00 [-0.02, +0.03] | 0.07 |

## 4. Reproducibility SHA-256 Hashes
- `ccsim\model.py`: `c93231c702615dee0f673e415af0d409861e6896147d1b0e10a7ae6138f9038b`
- `synthops\panel.py`: `2aa13d607c8541db613bc462267771f9da815521ac675b1f672ec4fc6aff612f`
- `synthops\tracker.py`: `cca0a7abfb4f55c5653330116a842c272dc22a1e61b637cb870c09dea3290e84`
- `synthops\run_full_pipeline.py`: `a3330d198bfbe3f9e5bf161078f0a652e16151e14819bdadf3ae5df67230e946`
- `synthops\run_round2_checks.py`: `b6c22a51489ce0c5aa432adfc9ba6fce8872421713f0d5cb26368f032a045796`
- `synthops\run_empirical_bridge.py`: `dfc8dfe47ffba6e180447f6d8dc1f9d10be143f5ca514f2197cc8978918ab6d8`
- `synthops\run_fair_comparison.py`: `89174c476cf77fbd2e71182b609f0c41c74f98596b37768a4cd6ccd55f577ad3`
