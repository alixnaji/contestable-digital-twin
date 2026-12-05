# Pipeline v2 summary: computational design-space analysis (all operators and plant are SIMULATED)

Panel SHA-256 `0520f7a366f02c8d` | median sigma_cue `0.395` | reps=10 | elapsed `659s`

Intervals are 95% t-intervals across environment replications. `agent_*` columns describe heterogeneity across the synthetic panel. No p-values are reported; nothing here is evidence about real workers.

## 1. Verification (code behaviour, NOT validation against real plants or operators)
| check | value | criterion | status |
| --- | --- | --- | --- |
| V1 P outcomes independent of operator parameters | max distinct values = 1 | == 1 | PASS |
| V2 C with contest_propensity=0 reproduces P | 8 paired runs | all equal | PASS |
| V3 trait fidelity: d' trait vs empirical d' (cue-only manual) | rho=0.419 (n=28) | rho > 0 | PASS |
| V4 D2w_regime_weak raises P failures | +1.10 [0.18, 2.02] | CI excludes 0 (positive) | PASS |
| V4 D2_regime_strong raises P failures | +6.90 [5.62, 8.18] | CI excludes 0 (positive) | PASS |

## 2. Consistency diagnostic (P, M, C; D0)
| cadence | horizon_d | regime | failures_per_day | pm_count_per_day | good_per_day |
| --- | --- | --- | --- | --- | --- |
| 30.0 | 4 | C | 0.333 | 2.708 | 351.917 |
| 30.0 | 4 | M | 0.042 | 20.875 | 277.333 |
| 30.0 | 4 | P | 0.25 | 3.042 | 353.625 |
| 30.0 | 14 | C | 0.262 | 3.0 | 357.167 |
| 30.0 | 14 | M | 0.024 | 20.75 | 279.381 |
| 30.0 | 14 | P | 0.226 | 3.274 | 357.702 |
| 30.0 | 60 | C | 0.339 | 3.017 | 356.008 |
| 30.0 | 60 | M | 0.022 | 20.969 | 281.919 |
| 30.0 | 60 | P | 0.194 | 3.322 | 360.464 |
| 180.0 | 4 | C | 1.542 | 0.708 | 309.0 |
| 180.0 | 4 | M | 0.333 | 5.708 | 344.417 |
| 180.0 | 4 | P | 1.458 | 0.792 | 313.833 |
| 180.0 | 14 | C | 1.369 | 1.083 | 317.476 |
| 180.0 | 14 | M | 0.286 | 6.167 | 343.274 |
| 180.0 | 14 | P | 1.357 | 1.131 | 317.571 |
| 180.0 | 60 | C | 1.458 | 1.117 | 313.756 |
| 180.0 | 60 | M | 0.272 | 6.156 | 346.672 |
| 180.0 | 60 | P | 1.475 | 1.081 | 314.592 |

## 3. Manual baseline tuning (best: frac=1.0, thr=1.2 (99 = off); tuning seeds disjoint; boundary=[])
| frac | thr | good | failures | pm_count | unmet |
| --- | --- | --- | --- | --- | --- |
| 1.0 | 1.2 | 4818.438 | 1.875 | 109.5 | 84.625 |
| 99.0 | 1.2 | 4811.5 | 1.75 | 108.75 | 91.562 |
| 0.7 | 1.2 | 4788.188 | 1.875 | 109.125 | 116.688 |
| 0.8 | 1.2 | 4780.062 | 2.125 | 108.375 | 119.938 |
| 0.6 | 1.2 | 4749.688 | 2.125 | 109.25 | 150.312 |
| 0.5 | 1.2 | 4739.938 | 2.188 | 113.188 | 160.062 |

## 4. Disruption manipulation check (effect vs D0, same agent/seed/regime)
| dis | regime | metric | effect_vs_D0 | ci_lo | ci_hi |
| --- | --- | --- | --- | --- | --- |
| D1_outage | P | good | -108.3 | -151.549 | -65.051 |
| D1_outage | P | failures | 0.1 | -0.82 | 1.02 |
| D1_outage | M0 | good | -91.811 | -98.207 | -85.414 |
| D1_outage | M0 | failures | -0.036 | -0.107 | 0.036 |
| D1_outage | M | good | -108.471 | -126.524 | -90.419 |
| D1_outage | M | failures | -0.086 | -0.436 | 0.265 |
| D1_outage | C | good | -112.125 | -132.237 | -92.013 |
| D1_outage | C | failures | -0.146 | -0.547 | 0.255 |
| D2w_regime_weak | P | good | -41.1 | -84.2 | 2.0 |
| D2w_regime_weak | P | failures | 1.1 | 0.18 | 2.02 |
| D2w_regime_weak | M0 | good | -3.782 | -7.634 | 0.07 |
| D2w_regime_weak | M0 | failures | -0.046 | -0.11 | 0.017 |
| D2w_regime_weak | M | good | -8.775 | -18.598 | 1.048 |
| D2w_regime_weak | M | failures | 0.061 | -0.104 | 0.225 |
| D2w_regime_weak | C | good | -50.939 | -66.719 | -35.159 |
| D2w_regime_weak | C | failures | 1.254 | 0.883 | 1.624 |
| D2_regime_strong | P | good | -279.9 | -350.275 | -209.525 |
| D2_regime_strong | P | failures | 6.9 | 5.618 | 8.182 |
| D2_regime_strong | M0 | good | -29.743 | -35.484 | -24.001 |
| D2_regime_strong | M0 | failures | 0.143 | 0.042 | 0.244 |
| D2_regime_strong | M | good | -62.5 | -75.857 | -49.143 |
| D2_regime_strong | M | failures | 1.039 | 0.712 | 1.367 |
| D2_regime_strong | C | good | -271.886 | -288.999 | -254.772 |
| D2_regime_strong | C | failures | 7.107 | 6.863 | 7.352 |

## 5. Absolute levels by regime and disruption
| dis | regime | good | failures | unmet | pm_count | repair_h | scrap_frac | W_mean | overload_share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| D0_none | C | 5010.839 | 4.143 | 8.564 | 42.071 | 12.352 | 0.042 | 0.245 | 0.0 |
| D0_none | M | 4734.461 | 2.639 | 186.857 | 109.9 | 8.746 | 0.028 | 0.331 | 0.0 |
| D0_none | M0 | 4046.986 | 0.336 | 854.593 | 276.371 | 1.015 | 0.018 | 0.305 | 0.0 |
| D0_none | P | 5088.1 | 2.2 | 0.0 | 46.2 | 6.819 | 0.04 | 0.029 | 0.0 |
| D1_outage | C | 4898.714 | 3.996 | 38.443 | 41.007 | 20.105 | 0.042 | 0.243 | 0.0 |
| D1_outage | M | 4625.989 | 2.554 | 278.25 | 108.246 | 15.935 | 0.028 | 0.329 | 0.0 |
| D1_outage | M0 | 3955.175 | 0.3 | 944.825 | 271.957 | 7.756 | 0.019 | 0.302 | 0.0 |
| D1_outage | P | 4979.8 | 2.3 | 1.3 | 44.9 | 13.475 | 0.041 | 0.029 | 0.0 |
| D2_regime_strong | C | 4738.954 | 11.25 | 163.436 | 34.725 | 33.705 | 0.045 | 0.246 | 0.0 |
| D2_regime_strong | M | 4671.961 | 3.679 | 237.575 | 113.714 | 11.683 | 0.029 | 0.33 | 0.0 |
| D2_regime_strong | M0 | 4017.243 | 0.479 | 883.464 | 281.618 | 1.46 | 0.019 | 0.304 | 0.0 |
| D2_regime_strong | P | 4808.2 | 9.1 | 95.9 | 39.8 | 27.658 | 0.043 | 0.028 | 0.0 |
| D2w_regime_weak | C | 4959.9 | 5.396 | 20.768 | 40.561 | 16.439 | 0.043 | 0.245 | 0.0 |
| D2w_regime_weak | M | 4725.686 | 2.7 | 194.821 | 110.554 | 9.133 | 0.028 | 0.331 | 0.0 |
| D2w_regime_weak | M0 | 4043.204 | 0.289 | 857.861 | 276.918 | 0.92 | 0.018 | 0.305 | 0.0 |
| D2w_regime_weak | P | 5047.0 | 3.3 | 7.9 | 44.5 | 9.831 | 0.04 | 0.029 | 0.0 |

## 6. Plant contrasts (mean diff [95% CI]); agent range = heterogeneity across the 28 operators
| dis | metric | contrast | diff [CI] | agent_min | agent_med | agent_max | frac_agents_neg |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D0_none | good | C-P | -77.26 [-130.33, -24.19] | -139.8 | -72.4 | -31.8 | 1.0 |
| D0_none | good | C-M | +276.38 [+264.99, +287.76] | 6.8 | 221.8 | 797.4 | 0.0 |
| D0_none | good | C-M0 | +963.85 [+928.53, +999.18] | 107.3 | 1035.65 | 1731.3 | 0.0 |
| D0_none | good | M-M0 | +687.48 [+646.95, +728.00] | -148.1 | 787.0 | 1005.6 | 0.036 |
| D0_none | failures | C-P | +1.94 [+0.99, +2.90] | 0.8 | 1.8 | 3.3 | 0.0 |
| D0_none | failures | C-M | +1.50 [+1.05, +1.96] | -6.0 | 1.95 | 4.5 | 0.143 |
| D0_none | failures | C-M0 | +3.81 [+3.16, +4.46] | 2.8 | 3.7 | 5.0 | 0.0 |
| D0_none | failures | M-M0 | +2.30 [+1.66, +2.95] | 0.2 | 1.65 | 9.3 | 0.0 |
| D0_none | unmet | C-P | +8.56 [+2.91, +14.22] | 0.0 | 5.55 | 33.9 | 0.0 |
| D0_none | unmet | C-M | -178.29 [-195.45, -161.13] | -656.7 | -111.9 | 3.8 | 0.929 |
| D0_none | unmet | C-M0 | -846.03 [-872.34, -819.72] | -1610.2 | -920.85 | -8.1 | 1.0 |
| D0_none | unmet | M-M0 | -667.74 [-700.77, -634.70] | -1005.6 | -778.65 | 115.5 | 0.964 |
| D0_none | pm_count | C-P | -4.13 [-5.58, -2.68] | -6.6 | -4.4 | -0.8 | 1.0 |
| D0_none | pm_count | C-M | -67.83 [-71.42, -64.23] | -174.7 | -64.6 | 8.8 | 0.964 |
| D0_none | pm_count | C-M0 | -234.30 [-239.03, -229.57] | -411.3 | -242.2 | -53.5 | 1.0 |
| D0_none | pm_count | M-M0 | -166.47 [-170.17, -162.78] | -236.6 | -174.7 | -62.3 | 1.0 |
| D0_none | repair_h | C-P | +5.53 [+2.14, +8.93] | 2.71 | 5.293 | 9.859 | 0.0 |
| D0_none | repair_h | C-M | +3.61 [+2.00, +5.21] | -20.538 | 4.228 | 14.067 | 0.179 |
| D0_none | repair_h | C-M0 | +11.34 [+9.21, +13.47] | 7.594 | 10.79 | 15.674 | 0.0 |
| D0_none | repair_h | M-M0 | +7.73 [+5.33, +10.13] | -0.026 | 5.845 | 28.568 | 0.036 |
| D0_none | scrap_frac | C-P | +0.00 [+0.00, +0.00] | 0.001 | 0.002 | 0.004 | 0.0 |
| D0_none | scrap_frac | C-M | +0.01 [+0.01, +0.01] | -0.004 | 0.016 | 0.024 | 0.036 |
| D0_none | scrap_frac | C-M0 | +0.02 [+0.02, +0.02] | 0.017 | 0.024 | 0.027 | 0.0 |
| D0_none | scrap_frac | M-M0 | +0.01 [+0.01, +0.01] | 0.002 | 0.008 | 0.02 | 0.0 |
| D0_none | W_mean | C-P | +0.22 [+0.21, +0.22] | 0.128 | 0.232 | 0.352 | 0.0 |
| D0_none | W_mean | C-M | -0.09 [-0.09, -0.08] | -0.193 | -0.089 | 0.002 | 0.964 |
| D0_none | W_mean | C-M0 | -0.06 [-0.06, -0.06] | -0.169 | -0.064 | 0.032 | 0.821 |
| D0_none | W_mean | M-M0 | +0.03 [+0.03, +0.03] | 0.004 | 0.027 | 0.05 | 0.0 |
| D0_none | overload_share | C-P | +0.00 [+0.00, +0.00] | 0.0 | 0.0 | 0.0 | 0.0 |
| D0_none | overload_share | C-M | +0.00 [+0.00, +0.00] | 0.0 | 0.0 | 0.0 | 0.0 |
| D0_none | overload_share | C-M0 | +0.00 [+0.00, +0.00] | 0.0 | 0.0 | 0.0 | 0.0 |
| D0_none | overload_share | M-M0 | +0.00 [+0.00, +0.00] | 0.0 | 0.0 | 0.0 | 0.0 |
| D1_outage | good | C-P | -81.09 [-118.16, -44.01] | -170.1 | -80.65 | -30.6 | 1.0 |
| D1_outage | good | C-M | +272.73 [+254.13, +291.32] | -20.2 | 227.75 | 815.9 | 0.036 |
| D1_outage | good | C-M0 | +943.54 [+906.38, +980.70] | 125.9 | 960.1 | 1678.3 | 0.0 |
| D1_outage | good | M-M0 | +670.81 [+623.57, +718.06] | -216.1 | 753.4 | 970.1 | 0.036 |
| D1_outage | failures | C-P | +1.70 [+0.46, +2.93] | 0.5 | 1.75 | 3.1 | 0.0 |
| D1_outage | failures | C-M | +1.44 [+0.88, +2.01] | -8.4 | 2.1 | 3.4 | 0.107 |
| D1_outage | failures | C-M0 | +3.70 [+3.32, +4.07] | 2.3 | 3.7 | 5.0 | 0.0 |
| D1_outage | failures | M-M0 | +2.25 [+1.56, +2.94] | 0.6 | 1.7 | 10.7 | 0.0 |
| D1_outage | unmet | C-P | +37.14 [+22.64, +51.64] | 10.2 | 33.75 | 103.9 | 0.0 |
| D1_outage | unmet | C-M | -239.81 [-255.96, -223.65] | -749.8 | -182.45 | 34.3 | 0.964 |
| D1_outage | unmet | C-M0 | -906.38 [-937.28, -875.48] | -1630.4 | -937.55 | -60.5 | 1.0 |
| D1_outage | unmet | M-M0 | -666.58 [-711.35, -621.80] | -970.1 | -753.4 | 216.1 | 0.964 |
| D1_outage | pm_count | C-P | -3.89 [-5.56, -2.22] | -6.4 | -3.75 | -2.1 | 1.0 |
| D1_outage | pm_count | C-M | -67.24 [-71.15, -63.32] | -173.3 | -63.85 | 11.4 | 0.964 |
| D1_outage | pm_count | C-M0 | -230.95 [-236.18, -225.72] | -407.4 | -238.0 | -50.7 | 1.0 |
| D1_outage | pm_count | M-M0 | -163.71 [-167.39, -160.03] | -234.8 | -170.3 | -62.1 | 1.0 |
| D1_outage | repair_h | C-P | +6.63 [+3.28, +9.98] | 2.743 | 6.55 | 12.566 | 0.0 |
| D1_outage | repair_h | C-M | +4.17 [+1.78, +6.56] | -26.209 | 6.098 | 11.972 | 0.143 |
| D1_outage | repair_h | C-M0 | +12.35 [+10.60, +14.10] | 7.371 | 12.535 | 19.641 | 0.0 |
| D1_outage | repair_h | M-M0 | +8.18 [+5.13, +11.23] | 0.794 | 7.265 | 34.154 | 0.0 |
| D1_outage | scrap_frac | C-P | +0.00 [+0.00, +0.00] | -0.0 | 0.001 | 0.003 | 0.036 |
| D1_outage | scrap_frac | C-M | +0.01 [+0.01, +0.01] | -0.004 | 0.015 | 0.023 | 0.036 |
| D1_outage | scrap_frac | C-M0 | +0.02 [+0.02, +0.02] | 0.016 | 0.024 | 0.026 | 0.0 |
| D1_outage | scrap_frac | M-M0 | +0.01 [+0.01, +0.01] | 0.002 | 0.009 | 0.02 | 0.0 |
| D1_outage | W_mean | C-P | +0.21 [+0.21, +0.22] | 0.129 | 0.228 | 0.347 | 0.0 |
| D1_outage | W_mean | C-M | -0.09 [-0.09, -0.08] | -0.197 | -0.09 | 0.003 | 0.964 |
| D1_outage | W_mean | C-M0 | -0.06 [-0.06, -0.06] | -0.167 | -0.063 | 0.033 | 0.821 |
| D1_outage | W_mean | M-M0 | +0.03 [+0.03, +0.03] | 0.002 | 0.028 | 0.052 | 0.0 |
| D1_outage | overload_share | C-P | +0.00 [+0.00, +0.00] | 0.0 | 0.0 | 0.0 | 0.0 |
| D1_outage | overload_share | C-M | +0.00 [+0.00, +0.00] | 0.0 | 0.0 | 0.0 | 0.0 |
| D1_outage | overload_share | C-M0 | +0.00 [+0.00, +0.00] | 0.0 | 0.0 | 0.0 | 0.0 |
| D1_outage | overload_share | M-M0 | +0.00 [+0.00, +0.00] | 0.0 | 0.0 | 0.0 | 0.0 |
| D2w_regime_weak | good | C-P | -87.10 [-140.27, -33.93] | -156.3 | -88.6 | -25.9 | 1.0 |
| D2w_regime_weak | good | C-M | +234.21 [+209.04, +259.39] | -50.3 | 169.5 | 754.9 | 0.179 |
| D2w_regime_weak | good | C-M0 | +916.70 [+893.04, +940.35] | 107.3 | 967.2 | 1665.9 | 0.0 |
| D2w_regime_weak | good | M-M0 | +682.48 [+639.67, +725.29] | -218.8 | 782.3 | 966.9 | 0.036 |
| D2w_regime_weak | failures | C-P | +2.10 [+0.75, +3.45] | 0.9 | 2.1 | 3.2 | 0.0 |
| D2w_regime_weak | failures | C-M | +2.70 [+2.10, +3.29] | -7.6 | 3.1 | 5.1 | 0.071 |
| D2w_regime_weak | failures | C-M0 | +5.11 [+4.65, +5.56] | 3.8 | 5.15 | 6.5 | 0.0 |
| D2w_regime_weak | failures | M-M0 | +2.41 [+1.75, +3.08] | 0.6 | 1.65 | 11.4 | 0.0 |
| D2w_regime_weak | unmet | C-P | +12.87 [-2.33, +28.06] | -7.9 | 9.9 | 55.2 | 0.286 |
| D2w_regime_weak | unmet | C-M | -174.05 [-191.74, -156.37] | -646.4 | -106.7 | 17.8 | 0.857 |
| D2w_regime_weak | unmet | C-M0 | -837.09 [-859.06, -815.12] | -1587.2 | -903.55 | -16.0 | 1.0 |
| D2w_regime_weak | unmet | M-M0 | -663.04 [-697.88, -628.20] | -966.9 | -782.3 | 189.0 | 0.964 |
| D2w_regime_weak | pm_count | C-P | -3.94 [-6.34, -1.54] | -6.2 | -4.0 | -1.7 | 1.0 |
| D2w_regime_weak | pm_count | C-M | -69.99 [-73.72, -66.27] | -178.9 | -65.9 | 9.2 | 0.964 |
| D2w_regime_weak | pm_count | C-M0 | -236.36 [-241.79, -230.92] | -416.9 | -244.05 | -54.5 | 1.0 |
| D2w_regime_weak | pm_count | M-M0 | -166.36 [-169.90, -162.83] | -238.0 | -174.85 | -63.7 | 1.0 |
| D2w_regime_weak | repair_h | C-P | +6.61 [+2.93, +10.29] | 3.034 | 6.721 | 10.832 | 0.0 |
| D2w_regime_weak | repair_h | C-M | +7.31 [+4.67, +9.94] | -24.677 | 8.397 | 15.617 | 0.071 |
| D2w_regime_weak | repair_h | C-M0 | +15.52 [+13.83, +17.21] | 10.566 | 15.654 | 19.29 | 0.0 |
| D2w_regime_weak | repair_h | M-M0 | +8.21 [+5.77, +10.66] | 1.051 | 6.691 | 35.243 | 0.0 |
| D2w_regime_weak | scrap_frac | C-P | +0.00 [+0.00, +0.00] | 0.0 | 0.002 | 0.004 | 0.0 |
| D2w_regime_weak | scrap_frac | C-M | +0.01 [+0.01, +0.02] | -0.005 | 0.017 | 0.024 | 0.036 |
| D2w_regime_weak | scrap_frac | C-M0 | +0.02 [+0.02, +0.03] | 0.017 | 0.024 | 0.027 | 0.0 |
| D2w_regime_weak | scrap_frac | M-M0 | +0.01 [+0.01, +0.01] | 0.003 | 0.009 | 0.022 | 0.0 |
| D2w_regime_weak | W_mean | C-P | +0.22 [+0.21, +0.22] | 0.129 | 0.232 | 0.351 | 0.0 |
| D2w_regime_weak | W_mean | C-M | -0.09 [-0.09, -0.08] | -0.192 | -0.088 | 0.004 | 0.964 |
| D2w_regime_weak | W_mean | C-M0 | -0.06 [-0.06, -0.06] | -0.166 | -0.064 | 0.033 | 0.821 |
| D2w_regime_weak | W_mean | M-M0 | +0.03 [+0.03, +0.03] | 0.002 | 0.027 | 0.051 | 0.0 |
| D2w_regime_weak | overload_share | C-P | +0.00 [+0.00, +0.00] | 0.0 | 0.0 | 0.0 | 0.0 |
| D2w_regime_weak | overload_share | C-M | +0.00 [+0.00, +0.00] | 0.0 | 0.0 | 0.0 | 0.0 |
| D2w_regime_weak | overload_share | C-M0 | +0.00 [+0.00, +0.00] | 0.0 | 0.0 | 0.0 | 0.0 |
| D2w_regime_weak | overload_share | M-M0 | +0.00 [+0.00, +0.00] | 0.0 | 0.0 | 0.0 | 0.0 |
| D2_regime_strong | good | C-P | -69.25 [-126.37, -12.12] | -145.4 | -77.75 | 7.6 | 0.964 |
| D2_regime_strong | good | C-M | +66.99 [+43.03, +90.95] | -165.4 | 29.9 | 507.8 | 0.429 |
| D2_regime_strong | good | C-M0 | +721.71 [+692.30, +751.13] | -189.0 | 785.65 | 1426.8 | 0.071 |
| D2_regime_strong | good | M-M0 | +654.72 [+609.45, +699.99] | -283.1 | 761.6 | 964.0 | 0.036 |
| D2_regime_strong | failures | C-P | +2.15 [+0.58, +3.72] | 0.8 | 2.15 | 3.5 | 0.0 |
| D2_regime_strong | failures | C-M | +7.57 [+7.01, +8.13] | -3.9 | 8.4 | 10.6 | 0.036 |
| D2_regime_strong | failures | C-M0 | +10.77 [+10.22, +11.32] | 9.2 | 10.9 | 12.4 | 0.0 |
| D2_regime_strong | failures | M-M0 | +3.20 [+2.47, +3.93] | 0.7 | 2.4 | 13.8 | 0.0 |
| D2_regime_strong | unmet | C-P | +67.54 [+14.00, +121.07] | -2.4 | 75.1 | 141.3 | 0.036 |
| D2_regime_strong | unmet | C-M | -74.14 [-94.27, -54.00] | -507.8 | -29.45 | 127.7 | 0.571 |
| D2_regime_strong | unmet | C-M0 | -720.03 [-748.70, -691.35] | -1426.8 | -781.0 | 178.0 | 0.929 |
| D2_regime_strong | unmet | M-M0 | -645.89 [-686.51, -605.27] | -964.0 | -761.55 | 263.3 | 0.964 |
| D2_regime_strong | pm_count | C-P | -5.08 [-6.71, -3.44] | -6.9 | -5.4 | -1.9 | 1.0 |
| D2_regime_strong | pm_count | C-M | -78.99 [-82.99, -74.99] | -187.8 | -77.45 | 4.5 | 0.964 |
| D2_regime_strong | pm_count | C-M0 | -246.89 [-251.79, -242.00] | -425.6 | -254.4 | -64.1 | 1.0 |
| D2_regime_strong | pm_count | M-M0 | -167.90 [-170.72, -165.09] | -237.8 | -174.15 | -68.6 | 1.0 |
| D2_regime_strong | repair_h | C-P | +6.05 [+2.09, +10.00] | -0.457 | 6.624 | 11.78 | 0.036 |
| D2_regime_strong | repair_h | C-M | +22.02 [+19.72, +24.32] | -7.578 | 24.388 | 30.432 | 0.036 |
| D2_regime_strong | repair_h | C-M0 | +32.25 [+30.52, +33.97] | 25.565 | 33.009 | 36.262 | 0.0 |
| D2_regime_strong | repair_h | M-M0 | +10.22 [+7.51, +12.94] | 1.345 | 8.467 | 40.704 | 0.0 |
| D2_regime_strong | scrap_frac | C-P | +0.00 [+0.00, +0.00] | 0.0 | 0.001 | 0.003 | 0.0 |
| D2_regime_strong | scrap_frac | C-M | +0.02 [+0.02, +0.02] | -0.001 | 0.018 | 0.024 | 0.036 |
| D2_regime_strong | scrap_frac | C-M0 | +0.03 [+0.02, +0.03] | 0.019 | 0.026 | 0.029 | 0.0 |
| D2_regime_strong | scrap_frac | M-M0 | +0.01 [+0.01, +0.01] | 0.002 | 0.009 | 0.02 | 0.0 |
| D2_regime_strong | W_mean | C-P | +0.22 [+0.21, +0.22] | 0.131 | 0.23 | 0.356 | 0.0 |
| D2_regime_strong | W_mean | C-M | -0.08 [-0.09, -0.08] | -0.193 | -0.085 | 0.003 | 0.964 |
| D2_regime_strong | W_mean | C-M0 | -0.06 [-0.06, -0.05] | -0.165 | -0.062 | 0.033 | 0.786 |
| D2_regime_strong | W_mean | M-M0 | +0.03 [+0.02, +0.03] | 0.001 | 0.027 | 0.05 | 0.0 |
| D2_regime_strong | overload_share | C-P | +0.00 [+0.00, +0.00] | 0.0 | 0.0 | 0.0 | 0.0 |
| D2_regime_strong | overload_share | C-M | +0.00 [+0.00, +0.00] | 0.0 | 0.0 | 0.0 | 0.0 |
| D2_regime_strong | overload_share | C-M0 | +0.00 [+0.00, +0.00] | 0.0 | 0.0 | 0.0 | 0.0 |
| D2_regime_strong | overload_share | M-M0 | +0.00 [+0.00, +0.00] | 0.0 | 0.0 | 0.0 | 0.0 |

## 7. Human-factors SCENARIOS (derived from simulated workload; ranges over assumption sets low/central/high)
| dis | contrast | scale | low | central | high |
| --- | --- | --- | --- | --- | --- |
| D0_none | C-M | tlx | -5.45 | -7.67 | -9.805 |
| D0_none | C-M | rsme | -6.279 | -9.24 | -12.201 |
| D0_none | C-M | kss | -0.063 | -0.08 | -0.098 |
| D0_none | C-M0 | tlx | -3.78 | -5.32 | -6.842 |
| D0_none | C-M0 | rsme | -4.356 | -6.409 | -8.463 |
| D0_none | C-M0 | kss | -0.044 | -0.056 | -0.069 |
| D0_none | C-P | tlx | 14.0 | 19.703 | 25.406 |
| D0_none | C-P | rsme | 16.133 | 23.736 | 31.34 |
| D0_none | C-P | kss | 0.162 | 0.208 | 0.254 |
| D0_none | M-M0 | tlx | 1.669 | 2.35 | 2.964 |
| D0_none | M-M0 | rsme | 1.923 | 2.831 | 3.738 |
| D0_none | M-M0 | kss | 0.019 | 0.024 | 0.03 |
| D1_outage | C-M | tlx | -5.459 | -7.684 | -9.843 |
| D1_outage | C-M | rsme | -6.29 | -9.256 | -12.223 |
| D1_outage | C-M | kss | -0.063 | -0.081 | -0.099 |
| D1_outage | C-M0 | tlx | -3.771 | -5.308 | -6.839 |
| D1_outage | C-M0 | rsme | -4.346 | -6.394 | -8.443 |
| D1_outage | C-M0 | kss | -0.043 | -0.056 | -0.068 |
| D1_outage | C-P | tlx | 13.862 | 19.509 | 25.155 |
| D1_outage | C-P | rsme | 15.972 | 23.502 | 31.031 |
| D1_outage | C-P | kss | 0.16 | 0.206 | 0.251 |
| D1_outage | M-M0 | tlx | 1.688 | 2.376 | 3.003 |
| D1_outage | M-M0 | rsme | 1.945 | 2.862 | 3.78 |
| D1_outage | M-M0 | kss | 0.019 | 0.025 | 0.03 |
| D2_regime_strong | C-M | tlx | -5.32 | -7.488 | -9.591 |
| D2_regime_strong | C-M | rsme | -6.13 | -9.02 | -11.911 |
| D2_regime_strong | C-M | kss | -0.061 | -0.079 | -0.096 |
| D2_regime_strong | C-M0 | tlx | -3.676 | -5.173 | -6.661 |
| D2_regime_strong | C-M0 | rsme | -4.235 | -6.232 | -8.228 |
| D2_regime_strong | C-M0 | kss | -0.042 | -0.054 | -0.067 |
| D2_regime_strong | C-P | tlx | 14.059 | 19.785 | 25.512 |
| D2_regime_strong | C-P | rsme | 16.2 | 23.835 | 31.471 |
| D2_regime_strong | C-P | kss | 0.163 | 0.209 | 0.256 |
| D2_regime_strong | M-M0 | tlx | 1.644 | 2.315 | 2.93 |
| D2_regime_strong | M-M0 | rsme | 1.895 | 2.789 | 3.682 |
| D2_regime_strong | M-M0 | kss | 0.019 | 0.024 | 0.029 |
| D2w_regime_weak | C-M | tlx | -5.445 | -7.663 | -9.798 |
| D2w_regime_weak | C-M | rsme | -6.274 | -9.232 | -12.19 |
| D2w_regime_weak | C-M | kss | -0.063 | -0.081 | -0.098 |
| D2w_regime_weak | C-M0 | tlx | -3.785 | -5.326 | -6.853 |
| D2w_regime_weak | C-M0 | rsme | -4.361 | -6.416 | -8.472 |
| D2w_regime_weak | C-M0 | kss | -0.044 | -0.056 | -0.069 |
| D2w_regime_weak | C-P | tlx | 14.0 | 19.702 | 25.405 |
| D2w_regime_weak | C-P | rsme | 16.132 | 23.735 | 31.339 |
| D2w_regime_weak | C-P | kss | 0.162 | 0.208 | 0.254 |
| D2w_regime_weak | M-M0 | tlx | 1.66 | 2.337 | 2.945 |
| D2w_regime_weak | M-M0 | rsme | 1.913 | 2.816 | 3.718 |
| D2w_regime_weak | M-M0 | kss | 0.019 | 0.024 | 0.03 |

Assumption sets:
| index | tlx0 | tlx_gain | rsme0 | rsme_gain | kss0 | kss_gain |
| --- | --- | --- | --- | --- | --- | --- |
| low | 30.0 | 70.0 | 35.0 | 80.0 | 2.5 | 3.5 |
| central | 35.0 | 100.0 | 40.0 | 120.0 | 3.0 | 4.5 |
| high | 40.0 | 130.0 | 45.0 | 160.0 | 3.5 | 5.5 |

## 8. d' sweep under D2 (C-P, C-M) -- sweep_agents=10, sweep_reps=25
| dprime | metric | contrast | diff [CI] |
| --- | --- | --- | --- |
| 0.8 | good | C-P | -72.00 [-115.69, -28.32] |
| 0.8 | good | C-M | +605.18 [+577.61, +632.75] |
| 0.8 | failures | C-P | +2.12 [+1.23, +3.01] |
| 0.8 | failures | C-M | +10.30 [+9.87, +10.73] |
| 0.8 | unmet | C-P | +69.46 [+28.76, +110.17] |
| 0.8 | unmet | C-M | -603.52 [-630.26, -576.78] |
| 1.3 | good | C-P | -76.30 [-111.70, -40.90] |
| 1.3 | good | C-M | -35.06 [-55.60, -14.52] |
| 1.3 | failures | C-P | +2.08 [+1.36, +2.80] |
| 1.3 | failures | C-M | +9.09 [+8.80, +9.39] |
| 1.3 | unmet | C-P | +73.46 [+39.87, +107.06] |
| 1.3 | unmet | C-M | +34.45 [+14.94, +53.96] |
| 1.8 | good | C-P | -43.69 [-82.24, -5.14] |
| 1.8 | good | C-M | -131.48 [-152.71, -110.24] |
| 1.8 | failures | C-P | +1.42 [+0.69, +2.15] |
| 1.8 | failures | C-M | +6.60 [+6.16, +7.04] |
| 1.8 | unmet | C-P | +42.12 [+6.19, +78.06] |
| 1.8 | unmet | C-M | +96.13 [+78.59, +113.67] |
| 2.5 | good | C-P | -47.11 [-87.42, -6.80] |
| 2.5 | good | C-M | -59.23 [-88.75, -29.71] |
| 2.5 | failures | C-P | +1.18 [+0.22, +2.13] |
| 2.5 | failures | C-M | +2.32 [+1.82, +2.82] |
| 2.5 | unmet | C-P | +44.67 [+6.57, +82.77] |
| 2.5 | unmet | C-M | +41.65 [+15.29, +68.01] |

## 9. Break-even grid (C-P under D2; negative failures / positive good = C better)
**orig: failures**

| sigma_cue | 0.0 | 0.1 | 0.2 | 0.3 | 0.4 |
| --- | --- | --- | --- | --- | --- |
| 0.05 | -4.5 | -7.0 | -10.0 | -17.5 | -20.0 |
| 0.1 | -2.17 | -3.0 | -4.0 | -10.5 | -9.17 |
| 0.2 | 0.67 | 0.5 | -0.17 | -2.17 | -3.33 |
| 0.35 | 1.17 | 0.83 | 1.17 | 0.0 | 0.5 |
| 0.55 | 0.0 | -0.17 | 4.17 | 1.0 | -0.67 |
| 0.8 | 2.17 | 2.0 | -0.67 | 0.33 | -0.33 |

**orig: good**

| sigma_cue | 0.0 | 0.1 | 0.2 | 0.3 | 0.4 |
| --- | --- | --- | --- | --- | --- |
| 0.05 | 172.33 | 308.0 | 290.83 | 685.0 | 780.33 |
| 0.1 | 135.0 | 123.67 | 107.17 | 375.33 | 456.33 |
| 0.2 | 56.33 | 47.33 | 11.17 | 55.67 | 103.0 |
| 0.35 | -26.17 | 41.17 | -138.33 | -0.83 | 10.17 |
| 0.55 | 23.17 | 26.83 | -125.0 | 0.83 | 7.17 |
| 0.8 | 30.83 | -82.33 | -76.0 | 40.0 | -2.83 |

orig: cells where C beats P on good units (CI above 0): 15 / 60 (both disruptions); P beats C (CI below 0): 2 / 60

**inflate_k4: failures**

| sigma_cue | 0.0 | 0.1 | 0.2 | 0.3 | 0.4 |
| --- | --- | --- | --- | --- | --- |
| 0.05 | -5.83 | -7.83 | -13.67 | -20.17 | -26.17 |
| 0.1 | -5.0 | -7.67 | -11.5 | -19.67 | -23.17 |
| 0.2 | -3.83 | -6.33 | -10.0 | -16.0 | -21.67 |
| 0.35 | -3.17 | -6.5 | -10.5 | -16.67 | -19.17 |
| 0.55 | -3.67 | -6.67 | -9.67 | -17.17 | -22.17 |
| 0.8 | -2.5 | -5.0 | -12.5 | -16.5 | -20.67 |

**inflate_k4: good**

| sigma_cue | 0.0 | 0.1 | 0.2 | 0.3 | 0.4 |
| --- | --- | --- | --- | --- | --- |
| 0.05 | 277.67 | 299.67 | 370.33 | 753.83 | 977.17 |
| 0.1 | 189.83 | 322.67 | 311.0 | 722.33 | 845.67 |
| 0.2 | 144.5 | 216.83 | 261.5 | 524.83 | 815.5 |
| 0.35 | 37.33 | 127.33 | 194.33 | 500.83 | 636.83 |
| 0.55 | -74.0 | 62.83 | 66.67 | 453.67 | 694.5 |
| 0.8 | -151.83 | -83.0 | 64.0 | 318.17 | 547.5 |

inflate_k4: cells where C beats P on good units (CI above 0): 35 / 60 (both disruptions); P beats C (CI below 0): 5 / 60

**oracle_x3: failures**

| sigma_cue | 0.0 | 0.1 | 0.2 | 0.3 | 0.4 |
| --- | --- | --- | --- | --- | --- |
| 0.05 | -5.5 | -7.67 | -10.5 | -20.17 | -25.17 |
| 0.1 | -4.0 | -7.33 | -9.33 | -12.67 | -14.67 |
| 0.2 | -3.17 | -4.5 | -5.67 | -7.0 | -9.33 |
| 0.35 | -2.17 | -1.5 | -4.0 | -2.17 | -1.17 |
| 0.55 | -0.17 | -2.0 | 1.67 | -2.5 | 0.33 |
| 0.8 | -0.5 | 0.0 | 0.67 | -0.5 | -0.5 |

**oracle_x3: good**

| sigma_cue | 0.0 | 0.1 | 0.2 | 0.3 | 0.4 |
| --- | --- | --- | --- | --- | --- |
| 0.05 | 257.5 | 347.5 | 285.83 | 721.33 | 968.17 |
| 0.1 | 217.0 | 290.33 | 244.83 | 408.0 | 573.5 |
| 0.2 | 166.0 | 158.83 | 134.0 | 266.5 | 329.83 |
| 0.35 | 113.5 | 94.33 | 31.67 | 56.83 | 69.83 |
| 0.55 | 33.33 | 104.33 | -47.17 | 82.17 | 39.5 |
| 0.8 | 22.5 | 70.33 | -109.67 | 48.17 | 16.83 |

oracle_x3: cells where C beats P on good units (CI above 0): 21 / 60 (both disruptions); P beats C (CI below 0): 2 / 60

## 10. PRCC of C-P under D2 (bootstrap 95% CI)
| outcome | parameter | prcc | ci_lo | ci_hi |
| --- | --- | --- | --- | --- |
| d_good | sigma_cue | -0.518 | -0.633 | -0.382 |
| d_good | cue_threshold | 0.105 | -0.053 | 0.255 |
| d_good | contest_propensity | -0.118 | -0.286 | 0.054 |
| d_good | delay_contest_min | -0.016 | -0.182 | 0.134 |
| d_good | w_contest | -0.183 | -0.333 | -0.014 |
| d_good | gamma_w | -0.241 | -0.363 | -0.088 |
| d_good | twin_sigma_raw | -0.459 | -0.576 | -0.316 |
| d_good | twin_bias | 0.714 | 0.627 | 0.778 |
| d_good | sigma_fuse | -0.001 | -0.184 | 0.2 |
| d_good | fuse_inflate_k | -0.038 | -0.199 | 0.165 |
| d_failures | sigma_cue | 0.145 | -0.025 | 0.302 |
| d_failures | cue_threshold | -0.019 | -0.196 | 0.155 |
| d_failures | contest_propensity | -0.162 | -0.315 | -0.009 |
| d_failures | delay_contest_min | -0.031 | -0.219 | 0.138 |
| d_failures | w_contest | -0.03 | -0.202 | 0.146 |
| d_failures | gamma_w | 0.136 | -0.037 | 0.303 |
| d_failures | twin_sigma_raw | 0.602 | 0.472 | 0.705 |
| d_failures | twin_bias | -0.754 | -0.823 | -0.645 |
| d_failures | sigma_fuse | -0.627 | -0.734 | -0.496 |
| d_failures | fuse_inflate_k | -0.631 | -0.719 | -0.507 |
| d_unmet | sigma_cue | 0.485 | 0.353 | 0.622 |
| d_unmet | cue_threshold | -0.094 | -0.252 | 0.084 |
| d_unmet | contest_propensity | 0.131 | -0.023 | 0.293 |
| d_unmet | delay_contest_min | 0.03 | -0.142 | 0.201 |
| d_unmet | w_contest | 0.162 | -0.023 | 0.326 |
| d_unmet | gamma_w | 0.242 | 0.072 | 0.389 |
| d_unmet | twin_sigma_raw | 0.454 | 0.271 | 0.577 |
| d_unmet | twin_bias | -0.717 | -0.782 | -0.626 |
| d_unmet | sigma_fuse | 0.003 | -0.166 | 0.194 |
| d_unmet | fuse_inflate_k | 0.054 | -0.107 | 0.24 |

## 11. Forward stress scenarios (60 days, 8 agents spanning the d' range, stress_reps=15)
| scenario | regime | good | failures | pm_count | unmet |
| --- | --- | --- | --- | --- | --- |
| ageing equipment (-25% life) | C | 20512.27 | 34.42 | 215.19 | 491.02 |
| ageing equipment (-25% life) | M | 19618.2 | 15.56 | 576.32 | 1381.8 |
| ageing equipment (-25% life) | M0 | 16551.93 | 2.37 | 1354.28 | 4448.07 |
| ageing equipment (-25% life) | P | 20985.13 | 21.0 | 242.93 | 102.4 |
| baseline | C | 21457.9 | 17.15 | 183.99 | 1.36 |
| baseline | M | 20219.16 | 8.1 | 525.45 | 848.9 |
| baseline | M0 | 16868.07 | 1.27 | 1293.06 | 4131.93 |
| baseline | P | 21741.27 | 8.93 | 201.0 | 0.0 |
| operator skill erosion (cue noise x1.5) | C | 21471.12 | 17.24 | 183.41 | 3.45 |
| operator skill erosion (cue noise x1.5) | M | 18136.01 | 4.25 | 982.44 | 2899.32 |
| operator skill erosion (cue noise x1.5) | M0 | 14598.37 | 1.23 | 1846.08 | 6401.63 |
| operator skill erosion (cue noise x1.5) | P | 21741.27 | 8.93 | 201.0 | 0.0 |
| twin model drift (+0.20 bias) | C | 19304.67 | 75.44 | 80.23 | 1695.33 |
| twin model drift (+0.20 bias) | M | 20219.16 | 8.1 | 525.45 | 848.9 |
| twin model drift (+0.20 bias) | M0 | 16868.07 | 1.27 | 1293.06 | 4131.93 |
| twin model drift (+0.20 bias) | P | 19655.47 | 67.07 | 94.07 | 1344.53 |

| scenario | metric | contrast | diff [CI] |
| --- | --- | --- | --- |
| baseline | good | C-P | -283.37 [-364.29, -202.44] |
| baseline | good | C-M | +1238.74 [+1192.01, +1285.47] |
| baseline | good | C-M0 | +4589.83 [+4505.09, +4674.58] |
| baseline | failures | C-P | +8.22 [+6.91, +9.52] |
| baseline | failures | C-M | +9.05 [+8.31, +9.79] |
| baseline | failures | C-M0 | +15.88 [+15.23, +16.52] |
| baseline | unmet | C-P | +1.36 [-0.63, +3.35] |
| baseline | unmet | C-M | -847.54 [-876.92, -818.17] |
| baseline | unmet | C-M0 | -4130.57 [-4195.61, -4065.54] |
| ageing equipment (-25% life) | good | C-P | -472.87 [-630.46, -315.27] |
| ageing equipment (-25% life) | good | C-M | +894.07 [+824.39, +963.74] |
| ageing equipment (-25% life) | good | C-M0 | +3960.33 [+3884.89, +4035.78] |
| ageing equipment (-25% life) | failures | C-P | +13.42 [+11.18, +15.65] |
| ageing equipment (-25% life) | failures | C-M | +18.86 [+17.53, +20.19] |
| ageing equipment (-25% life) | failures | C-M0 | +32.05 [+31.04, +33.06] |
| ageing equipment (-25% life) | unmet | C-P | +388.62 [+263.38, +513.85] |
| ageing equipment (-25% life) | unmet | C-M | -890.78 [-958.56, -823.01] |
| ageing equipment (-25% life) | unmet | C-M0 | -3957.05 [-4032.18, -3881.92] |
| operator skill erosion (cue noise x1.5) | good | C-P | -270.15 [-347.05, -193.25] |
| operator skill erosion (cue noise x1.5) | good | C-M | +3335.11 [+3255.55, +3414.67] |
| operator skill erosion (cue noise x1.5) | good | C-M0 | +6872.75 [+6777.13, +6968.37] |
| operator skill erosion (cue noise x1.5) | failures | C-P | +8.31 [+6.55, +10.07] |
| operator skill erosion (cue noise x1.5) | failures | C-M | +12.99 [+12.25, +13.74] |
| operator skill erosion (cue noise x1.5) | failures | C-M0 | +16.02 [+15.19, +16.84] |
| operator skill erosion (cue noise x1.5) | unmet | C-P | +3.45 [-1.63, +8.53] |
| operator skill erosion (cue noise x1.5) | unmet | C-M | -2895.87 [-2954.57, -2837.17] |
| operator skill erosion (cue noise x1.5) | unmet | C-M0 | -6398.18 [-6469.62, -6326.75] |
| twin model drift (+0.20 bias) | good | C-P | -350.80 [-466.29, -235.31] |
| twin model drift (+0.20 bias) | good | C-M | -914.49 [-987.96, -841.03] |
| twin model drift (+0.20 bias) | good | C-M0 | +2436.60 [+2344.74, +2528.46] |
| twin model drift (+0.20 bias) | failures | C-P | +8.38 [+4.43, +12.32] |
| twin model drift (+0.20 bias) | failures | C-M | +67.34 [+66.10, +68.58] |
| twin model drift (+0.20 bias) | failures | C-M0 | +74.17 [+72.76, +75.58] |
| twin model drift (+0.20 bias) | unmet | C-P | +350.80 [+235.31, +466.29] |
| twin model drift (+0.20 bias) | unmet | C-M | +846.43 [+773.40, +919.47] |
| twin model drift (+0.20 bias) | unmet | C-M0 | -2436.60 [-2528.46, -2344.74] |

## 12. Post-hoc decisions and deviations
- sigma_cue mapping changed from 0.58/d_floor to DELTA_CUE/d' (explicit, d' clipped to 0.8-2.5); v1 value was set after an earlier run.
- Plant cadence fixed at 30 min for all layers; v1 panel used 180 min (explains the v1 panel/plant failure-rate discrepancy).
- Manual baseline tuned (calendar fraction, base cue threshold) on seeds disjoint from evaluation seeds; v1 rule kept as M0.
- D2 strengthened to all stations / 48 h; v1 disruption kept as D2w for comparability.
- Drift-aware fusion (fuse_inflate_k deployable; fuse_drift_mult ORACLE upper bound) added to model.py; defaults reproduce v1 exactly.
- Human-factors outputs are derived scenarios; no hypothesis tests. Trust and WDQ are not reported (no event log / input-only).
- Counterbalancing and scenario sets A/B/C removed: no order or carry-over effects are modelled.
- This protocol is NOT pre-registered; do not describe it as pre-specified.
- D1/D4 recomputed at sweep_reps=25 (was 5), stress_reps=15 (was 3); all other stages reused verbatim from ..\runs\V2_SEED42.
