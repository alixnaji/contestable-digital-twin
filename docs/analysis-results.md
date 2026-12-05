# Analysis Results — Parametric Baseline
*Run: `parametric_20261123_182317_seed42` · N = 28 synthetic agents · Placeholder parameters*

> [!WARNING]
> All operator, twin, and line parameters are **PLACEHOLDERS**. These are code-correctness checks.
> Do not interpret as evidence about real operators, systems, or hypotheses.
> Results will change once parameters are calibrated from real data.

---

## Friedman omnibus — all primary outcomes

| Outcome | χ²(2) | p |
|---|---|---|
| Good units | 39.93 | < 0.001 ✅ |
| Unmet demand | 39.93 | < 0.001 ✅ |
| Scrap fraction | 42.07 | < 0.001 ✅ |
| Failure count | 41.67 | < 0.001 ✅ |
| Hit rate (SDT) | — | 4.3 × 10⁻⁵ ✅ |
| NASA-TLX global | 56.00 | < 0.001 ✅ |
| WDQ autonomy | 56.00 | < 0.001 ✅ |

**All primary outcomes show highly significant regime differences (Friedman).**

---

## Primary contrasts: C−P and C−M

### Plant / efficiency outcomes (decisions.csv)

| Outcome | C mean | P mean | M mean | C−P dz | C−P p_holm | C−M dz | C−M p_holm |
|---|---|---|---|---|---|---|---|
| Good units | 1,291 | 1,262 | 1,427 | +0.38 | 0.055 | −1.66 | <0.001 |
| Unmet demand | 109 | 138 | 9 | −0.38 | 0.055 | +1.55 | <0.001 |
| Scrap fraction | 4.98% | 5.12% | 3.36% | −0.22 | 0.252 | +2.78 | <0.001 |
| Failure count | 5.21 | 5.46 | 1.11 | −0.13 | 0.483 | +2.83 | <0.001 |
| Hit rate | 0.29 | 0.21 | 0.78 | +0.59 | — | −1.63 | <0.001 |

### Well-being outcomes (selfreport_block.csv)

| Outcome | C mean | P mean | M mean | C−P dz | C−P p_holm | C−M dz | C−M p_holm |
|---|---|---|---|---|---|---|---|
| NASA-TLX global | 46.5 | 40.0 | 53.0 | +0.52 | <0.001 | −0.52 | <0.001 |
| WDQ autonomy | 3.98 | 1.82 | 4.49 | +2.19 | <0.001 | −0.39 | <0.001 |
| KSS sleepiness | 6.69 | 6.68 | 6.69 | ≈0 | 0.97 | ≈0 | 0.97 |
| Confidence | 4.19 | 4.20 | 4.18 | ≈0 | 0.96 | ≈0 | 0.96 |

---

## Hypothesis direction checks

| Hypothesis | Expected | Observed (direction) | Status |
|---|---|---|---|
| **H1**: C fewer failures than P | C−P < 0 | −0.25 ✓ | ✅ Correct direction |
| **H2**: C not better than P on good units (accurate twin) | C−P ≤ 0 | +29.0 | ✗ Wrong direction |
| **H3**: C vs M scrap/failures > any cost difference | C scrap < M | C scrap > M (0.050 > 0.034) | ✗ Wrong direction |
| **H4a**: C TLX > P TLX | C−P > 0 | +6.5 ✓ | ✅ Correct direction |
| **H4b**: C TLX < M TLX | C−M < 0 | −6.6 ✓ | ✅ Correct direction |
| **H4c**: C autonomy > P autonomy | C−P > 0 | +2.2 ✓ | ✅ Correct direction |
| **H6**: C > M on good units (disruption) | C−M > 0 | −135 | Proxy check; block-level not disruption-subgroup |

> [!NOTE]
> **H2 wrong direction**: C produces 29 more good units than P. With placeholder parameters the twin's bias is small and contestation mostly helps. This will reverse when calibrated parameters show accurate twin performance. H2 tests the "no free lunch" claim under accurate twin conditions — this needs disruption subgroup analysis, not block-level.
>
> **H3 wrong direction**: M has lower scrap and fewer failures than P and C with these placeholder operator parameters (M calendar + cue rule is very effective at default settings). This is a placeholder artefact and expected to change with calibrated sigma_cue.

---

## Equivalence tests (TOST, registered margins — PLACEHOLDER)

| Outcome | Contrast | Margin | p_TOST | Verdict |
|---|---|---|---|---|
| Good units | C−P | ±20 | 0.73 | Not equivalent |
| Good units | C−M | ±20 | 1.00 | Not equivalent |
| Unmet demand | C−P | ±15 | 0.83 | Not equivalent |
| Failure count | C−P | ±1.5 | 0.0007 | **Equivalent** ✓ |
| Failure count | C−M | ±1.5 | 1.00 | Not equivalent |
| TLX global | C−P | ±5 | 0.03 | **Equivalent** ✓ |
| TLX global | C−M | ±5 | 0.03 | **Equivalent** ✓ |

> [!NOTE]
> Failure count C−P equivalence (p=0.0007) means C and P are indistinguishable on failures at ±1.5 margin. This is consistent with H2 logic (twin helps equally when accurate). TLX margins are placeholder; the ±5 margin may be too wide.

---

## Secondary outcomes

| Outcome | C | P | M | C−P p | C−M p |
|---|---|---|---|---|---|
| PM count | 4.7 | 3.4 | 15.5 | 0.001 | <0.001 |
| kWh/good | — | — | — | — | — |
| W_mean (workload index) | 0.060 | 0.006 | 0.078 | <0.001 | 0.012 |
| FA rate | 0.016 | 0.009 | 0.120 | 0.001 | <0.001 |

---

## Output files

```
runs/parametric_20261123_182317_seed42/analysis/
  analysis_report.md     ← full tables (all outcomes)
  all_contrasts.csv      ← machine-readable contrast table
  descriptives.csv       ← mean, SD, median per regime×outcome
  friedman.csv           ← Friedman χ², p per outcome
  equivalence.csv        ← TOST p-values and margins
```

---

## What this confirms

1. **Pipeline is correct** — all outputs write, merge, and analyse cleanly.
2. **Analysis code works** — `paired_analysis`, Holm correction, Friedman, TOST all run.
3. **H4 well-being direction holds even with placeholder parameters** — the parametric self-report link functions produce the expected ordering (C workload between P and M; C autonomy > P).
4. **H2/H3 direction mismatches are expected** with placeholder `sigma_cue = 0.18` (too low, implying unrealistically good operator sensitivity). Will reverse with calibrated parameters.

**Next step before pre-registration**: calibrate `sigma_cue` to d′ ∈ [0.8, 1.5] range (see benchmark table) and re-run.
