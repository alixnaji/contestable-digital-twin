# Confirmatory Analysis — Parametric Baseline
Run: `parametric_20261123_182317_seed42`  
**NOTE: Placeholder parameters. These are code checks, not findings.**

> [!WARNING]
> All parameters (line, twin, operator) are PLACEHOLDERS. Do not interpret numeric results as evidence about real systems or operators.

Primary contrasts: **C−P** and **C−M** on each primary outcome, Holm-corrected.

---

## Good units produced (`good`)

**Descriptives (mean ± SD):**

| Regime | Mean | SD | Median | n |
|---|---|---|---|---|
| P | 1262.2143 | 32.8829 | 1277.0 | 28 |
| M | 1426.7143 | 46.1406 | 1432.5 | 28 |
| C | 1291.25 | 58.3613 | 1295.0 | 28 |

**Paired contrasts:**

| Contrast | Mean diff | 95% CI | dz | t | p | p_holm | p_wilcoxon |
|---|---|---|---|---|---|---|---|
| C-P | 29.0357 | [-0.731, 58.8024] | 0.3782 | 2.0014 | 0.055488 | 0.0555 | 0.05873 |
| C-M | -135.4643 | [-167.155, -103.7735] | -1.6575 | -8.7707 | 0.0 | 0.0000 | 0.0 |
| P-M | -164.5 | [-184.2123, -144.7877] | -3.2359 | -17.1226 | 0.0 | — | 4e-06 |

**Friedman omnibus:** χ²(2) = 39.9286, p = 0.0

**TOST equivalence** (registered margin ±20):
- C-P: p_TOST = 0.730691 ✗ not equivalent
- C-M: p_TOST = 1.0 ✗ not equivalent

---

## Unmet demand (units) (`unmet`)

**Descriptives (mean ± SD):**

| Regime | Mean | SD | Median | n |
|---|---|---|---|---|
| P | 137.7857 | 32.8829 | 123.0 | 28 |
| M | 8.8929 | 19.5795 | 0.0 | 28 |
| C | 108.75 | 58.3613 | 105.0 | 28 |

**Paired contrasts:**

| Contrast | Mean diff | 95% CI | dz | t | p | p_holm | p_wilcoxon |
|---|---|---|---|---|---|---|---|
| C-P | -29.0357 | [-58.8024, 0.731] | -0.3782 | -2.0014 | 0.055488 | 0.0555 | 0.05873 |
| C-M | 99.8571 | [74.7983, 124.916] | 1.5452 | 8.1764 | 0.0 | 0.0000 | 7e-06 |
| P-M | 128.8929 | [115.4603, 142.3254] | 3.7208 | 19.6885 | 0.0 | — | 3e-06 |

**Friedman omnibus:** χ²(2) = 39.9286, p = 0.0

**TOST equivalence** (registered margin ±15):
- C-P: p_TOST = 0.829056 ✗ not equivalent
- C-M: p_TOST = 1.0 ✗ not equivalent

---

## Scrap fraction (`scrap_frac`)

**Descriptives (mean ± SD):**

| Regime | Mean | SD | Median | n |
|---|---|---|---|---|
| P | 0.0512 | 0.0049 | 0.052 | 28 |
| M | 0.0336 | 0.0035 | 0.0342 | 28 |
| C | 0.0498 | 0.004 | 0.0494 | 28 |

**Paired contrasts:**

| Contrast | Mean diff | 95% CI | dz | t | p | p_holm | p_wilcoxon |
|---|---|---|---|---|---|---|---|
| C-P | -0.0014 | [-0.0039, 0.0011] | -0.221 | -1.1697 | 0.252356 | 0.2524 | 0.316293 |
| C-M | 0.0162 | [0.0139, 0.0185] | 2.7776 | 14.6977 | 0.0 | 0.0000 | 4e-06 |
| P-M | 0.0176 | [0.0155, 0.0198] | 3.1658 | 16.7518 | 0.0 | — | 4e-06 |

**Friedman omnibus:** χ²(2) = 42.0714, p = 0.0

---

## Failure count (`failures`)

**Descriptives (mean ± SD):**

| Regime | Mean | SD | Median | n |
|---|---|---|---|---|
| P | 5.4643 | 1.2615 | 6.0 | 28 |
| M | 1.1071 | 1.0659 | 1.0 | 28 |
| C | 5.2143 | 1.228 | 5.0 | 28 |

**Paired contrasts:**

| Contrast | Mean diff | 95% CI | dz | t | p | p_holm | p_wilcoxon |
|---|---|---|---|---|---|---|---|
| C-P | -0.25 | [-0.9706, 0.4706] | -0.1345 | -0.7118 | 0.482676 | 0.4827 | 0.44524 |
| C-M | 4.1071 | [3.5453, 4.669] | 2.8347 | 15.0 | 0.0 | 0.0000 | 3e-06 |
| P-M | 4.3571 | [3.7309, 4.9834] | 2.6978 | 14.2754 | 0.0 | — | 5e-06 |

**Friedman omnibus:** χ²(2) = 41.6697, p = 0.0

**TOST equivalence** (registered margin ±1.5):
- C-P: p_TOST = 0.000701 ✓ equivalent
- C-M: p_TOST = 1.0 ✗ not equivalent

---

## Hit rate (SDT) (`hit_rate`)

**Descriptives (mean ± SD):**

| Regime | Mean | SD | Median | n |
|---|---|---|---|---|
| P | 0.214 | 0.0738 | 0.1818 | 28 |
| M | 0.775 | 0.2967 | 0.9 | 16 |
| C | 0.2922 | 0.0894 | 0.3 | 28 |

**Paired contrasts:**

| Contrast | Mean diff | 95% CI | dz | t | p | p_holm | p_wilcoxon |
|---|---|---|---|---|---|---|---|
| C-P | 0.0782 | [0.0255, 0.1309] | 0.5754 | 3.0446 | 0.005149 | 0.0051 | 0.015995 |
| C-M | -0.4735 | [-0.638, -0.309] | -1.5341 | -6.1365 | 1.9e-05 | 0.0000 | 0.000933 |
| P-M | -0.5737 | [-0.7645, -0.383] | -1.6029 | -6.4115 | 1.2e-05 | — | 0.000738 |

**Friedman omnibus:** χ²(2) = 20.129, p = 4.3e-05

---

## NASA-TLX global (0-100) (`tlx_global`)

**Descriptives (mean ± SD):**

| Regime | Mean | SD | Median | n |
|---|---|---|---|---|
| P | 36.7711 | 6.3519 | 37.63 | 28 |
| M | 49.8318 | 7.1856 | 49.79 | 28 |
| C | 43.2746 | 6.1169 | 44.21 | 28 |

**Paired contrasts:**

| Contrast | Mean diff | 95% CI | dz | t | p | p_holm | p_wilcoxon |
|---|---|---|---|---|---|---|---|
| C-P | 6.5036 | [4.4587, 8.5484] | 1.2332 | 6.5257 | 1e-06 | 0.0000 | 2e-06 |
| C-M | -6.5571 | [-8.7694, -4.3449] | -1.1493 | -6.0817 | 2e-06 | 0.0000 | 3e-06 |
| P-M | -13.0607 | [-15.347, -10.7745] | -2.2152 | -11.7216 | 0.0 | — | 0.0 |

**Friedman omnibus:** χ²(2) = 44.6429, p = 0.0

**TOST equivalence** (registered margin ±5):
- C-P: p_TOST = 0.928503 ✗ not equivalent
- C-M: p_TOST = 0.919911 ✗ not equivalent

---

## WDQ autonomy mean (1-5) (`wdq_mean`)

**Descriptives (mean ± SD):**

| Regime | Mean | SD | Median | n |
|---|---|---|---|---|
| P | 1.8757 | 0.305 | 1.865 | 28 |
| M | 4.4825 | 0.2689 | 4.405 | 28 |
| C | 4.0307 | 0.2738 | 4.035 | 28 |

**Paired contrasts:**

| Contrast | Mean diff | 95% CI | dz | t | p | p_holm | p_wilcoxon |
|---|---|---|---|---|---|---|---|
| C-P | 2.155 | [2.0199, 2.2901] | 6.1851 | 32.7283 | 0.0 | 0.0000 | 4e-06 |
| C-M | -0.4518 | [-0.5975, -0.3061] | -1.2021 | -6.361 | 1e-06 | 0.0000 | 2.1e-05 |
| P-M | -2.6068 | [-2.7556, -2.458] | -6.7917 | -35.9381 | 0.0 | — | 4e-06 |

**Friedman omnibus:** χ²(2) = 50.6429, p = 0.0

**TOST equivalence** (registered margin ±0.3):
- C-P: p_TOST = 1.0 ✗ not equivalent
- C-M: p_TOST = 0.979099 ✗ not equivalent

---

## PM count (`pm_count`)

**Descriptives (mean ± SD):**

| Regime | Mean | SD | Median | n |
|---|---|---|---|---|
| P | 3.3929 | 0.4973 | 3.0 | 28 |
| M | 15.5357 | 1.8355 | 15.0 | 28 |
| C | 4.7143 | 1.2128 | 4.5 | 28 |

**Paired contrasts:**

| Contrast | Mean diff | 95% CI | dz | t | p | p_holm | p_wilcoxon |
|---|---|---|---|---|---|---|---|
| C-P | 1.3214 | [0.7828, 1.8601] | 0.9512 | 5.0333 | 2.8e-05 | 0.0000 | 0.000155 |
| C-M | -10.8214 | [-11.5606, -10.0823] | -5.677 | -30.0397 | 0.0 | 0.0000 | 3e-06 |
| P-M | -12.1429 | [-12.8944, -11.3913] | -6.265 | -33.1514 | 0.0 | — | 4e-06 |

**Friedman omnibus:** χ²(2) = 50.4906, p = 0.0

---

## Repair hours (`repair_h`)

**Descriptives (mean ± SD):**

| Regime | Mean | SD | Median | n |
|---|---|---|---|---|
| P | 17.1657 | 1.2258 | 16.66 | 28 |
| M | 2.9375 | 2.8761 | 2.45 | 28 |
| C | 14.9671 | 3.7483 | 14.605 | 28 |

**Paired contrasts:**

| Contrast | Mean diff | 95% CI | dz | t | p | p_holm | p_wilcoxon |
|---|---|---|---|---|---|---|---|
| C-P | -2.1986 | [-3.8478, -0.5494] | -0.5169 | -2.7353 | 0.010875 | 0.0109 | 0.015765 |
| C-M | 12.0296 | [10.0581, 14.0011] | 2.366 | 12.5198 | 0.0 | 0.0000 | 4e-06 |
| P-M | 14.2282 | [13.0965, 15.3599] | 4.875 | 25.7963 | 0.0 | — | 4e-06 |

**Friedman omnibus:** χ²(2) = 42.0714, p = 0.0

---

## False-alarm rate (SDT) (`fa_rate`)

**Descriptives (mean ± SD):**

| Regime | Mean | SD | Median | n |
|---|---|---|---|---|
| P | 0.009 | 0.0002 | 0.009 | 28 |
| M | 0.1199 | 0.0192 | 0.125 | 28 |
| C | 0.0161 | 0.0074 | 0.0174 | 28 |

**Paired contrasts:**

| Contrast | Mean diff | 95% CI | dz | t | p | p_holm | p_wilcoxon |
|---|---|---|---|---|---|---|---|
| C-P | 0.0071 | [0.0042, 0.0099] | 0.9511 | 5.0327 | 2.8e-05 | 0.0000 | 0.00014 |
| C-M | -0.1038 | [-0.1108, -0.0968] | -5.7598 | -30.4778 | 0.0 | 0.0000 | 4e-06 |
| P-M | -0.1108 | [-0.1183, -0.1034] | -5.76 | -30.4792 | 0.0 | — | 4e-06 |

**Friedman omnibus:** χ²(2) = 49.1429, p = 0.0

---

## Mean operator workload index (`W_mean`)

**Descriptives (mean ± SD):**

| Regime | Mean | SD | Median | n |
|---|---|---|---|---|
| P | 0.0063 | 0.0009 | 0.0061 | 28 |
| M | 0.0784 | 0.0106 | 0.0764 | 28 |
| C | 0.0599 | 0.0192 | 0.0536 | 28 |

**Paired contrasts:**

| Contrast | Mean diff | 95% CI | dz | t | p | p_holm | p_wilcoxon |
|---|---|---|---|---|---|---|---|
| C-P | 0.0536 | [0.0463, 0.061] | 2.8258 | 14.9527 | 0.0 | 0.0000 | 4e-06 |
| C-M | -0.0185 | [-0.0257, -0.0113] | -1.0011 | -5.2975 | 1.4e-05 | 0.0000 | 5.5e-05 |
| P-M | -0.0721 | [-0.0759, -0.0683] | -7.4112 | -39.2162 | 0.0 | — | 4e-06 |

**Friedman omnibus:** χ²(2) = 46.5714, p = 0.0

---

## kWh per good unit (`kwh_per_good`)

**Descriptives (mean ± SD):**

| Regime | Mean | SD | Median | n |
|---|---|---|---|---|
| P | 1.9808 | 0.0166 | 1.9692 | 28 |
| M | 1.9023 | 0.0218 | 1.907 | 28 |
| C | 1.9655 | 0.0293 | 1.9618 | 28 |

**Paired contrasts:**

| Contrast | Mean diff | 95% CI | dz | t | p | p_holm | p_wilcoxon |
|---|---|---|---|---|---|---|---|
| C-P | -0.0153 | [-0.0309, 0.0003] | -0.3803 | -2.0123 | 0.05426 | 0.0543 | 0.065095 |
| C-M | 0.0631 | [0.0465, 0.0798] | 1.4746 | 7.8028 | 0.0 | 0.0000 | 0.0 |
| P-M | 0.0785 | [0.0679, 0.089] | 2.8731 | 15.2028 | 0.0 | — | 4e-06 |

**Friedman omnibus:** χ²(2) = 38.0, p = 0.0

---

## KSS sleepiness (1-9) (`kss`)

**Descriptives (mean ± SD):**

| Regime | Mean | SD | Median | n |
|---|---|---|---|---|
| P | 6.6846 | 1.0381 | 6.645 | 28 |
| M | 6.535 | 0.9107 | 6.645 | 28 |
| C | 6.8554 | 1.053 | 7.095 | 28 |

**Paired contrasts:**

| Contrast | Mean diff | 95% CI | dz | t | p | p_holm | p_wilcoxon |
|---|---|---|---|---|---|---|---|
| C-P | 0.1707 | [-0.1293, 0.4707] | 0.2207 | 1.1677 | 0.253147 | 0.2531 | 0.27938 |
| C-M | 0.3204 | [0.0286, 0.6121] | 0.4257 | 2.2528 | 0.032602 | 0.0652 | 0.063463 |
| P-M | 0.1496 | [-0.1688, 0.4681] | 0.1822 | 0.9642 | 0.343507 | — | 0.3805 |

**Friedman omnibus:** χ²(2) = 2.3964, p = 0.301737

---

## Confidence (1-7) (`confidence`)

**Descriptives (mean ± SD):**

| Regime | Mean | SD | Median | n |
|---|---|---|---|---|
| P | 2.9586 | 0.5151 | 3.025 | 28 |
| M | 2.7379 | 0.5629 | 2.69 | 28 |
| C | 2.7436 | 0.721 | 2.715 | 28 |

**Paired contrasts:**

| Contrast | Mean diff | 95% CI | dz | t | p | p_holm | p_wilcoxon |
|---|---|---|---|---|---|---|---|
| C-P | -0.215 | [-0.4945, 0.0645] | -0.2983 | -1.5786 | 0.126079 | 0.2522 | 0.174604 |
| C-M | 0.0057 | [-0.3537, 0.3651] | 0.0062 | 0.0326 | 0.974218 | 0.9742 | 0.732665 |
| P-M | 0.2207 | [0.0126, 0.4288] | 0.4112 | 2.1761 | 0.038473 | — | 0.042608 |

**Friedman omnibus:** χ²(2) = 3.1532, p = 0.206681

---

## Trust in twin (1-7) (`trust_jian`)

**Descriptives (mean ± SD):**

| Regime | Mean | SD | Median | n |
|---|---|---|---|---|
| P | 4.5161 | 1.063 | 4.42 | 28 |
| M | nan | nan | nan | 0 |
| C | 4.4721 | 1.1304 | 4.44 | 28 |

**Paired contrasts:**

| Contrast | Mean diff | 95% CI | dz | t | p | p_holm | p_wilcoxon |
|---|---|---|---|---|---|---|---|
| C-P | -0.0439 | [-0.3101, 0.2222] | -0.064 | -0.3387 | 0.737468 | 1.0000 | 0.694702 |
| C-M | nan | [nan, nan] | nan | nan | nan | 1.0000 | nan |
| P-M | nan | [nan, nan] | nan | nan | nan | — | nan |

**Friedman omnibus:** χ²(nan) = nan, p = nan

---

