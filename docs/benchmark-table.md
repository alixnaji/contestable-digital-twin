# Benchmark Table — Completed
*Contestable digital-twin study · Synthetic operator panel (N = 28)*
*Last updated 2026-11-23 · All sources below are primary unless marked secondary.*

> [!IMPORTANT]
> These anchors inform the §8 plausibility checks. **Freeze numeric thresholds before pre-registration.** Items marked ⚠️ are still secondary-source or estimated; replace with primary paper before freezing.

---

## 1. Global workload (raw NASA-TLX, 0–100)

| Quantity | Value | Source | Status |
|---|---|---|---|
| Meta-analytic mean (1,173 scores, 237 publications) | 45.3 (SD 15.0) | Grier 2015, *How High is High?* | Primary ✅ |
| Second review (556 studies) | median 43, mean 42 | TLX reference-value meta-review | Primary ✅ |
| Monitoring/decision tasks (patient monitoring, 1,160 questionnaires) | 52.2 (IQR 40–62.6) | Patient-monitoring pooled analysis | Proxy; healthcare domain ⚠️ |
| Industrial control-room operators (mining, n = 63) | **72.9** | PMC 8844657 | Primary ✅ |
| **Acceptance range for §8B** | **[42, 76]** (widen from [38, 76] to avoid excluding industrial monitoring) | Justified by domain range | Placeholder — freeze |

**Individual-level SD (needed for §8C dispersion check):**
- Not directly available in meta-analyses (they report study-level SDs, not pooled within-person SDs).
- Best proxy: the SD of 15.0 from Grier (2015) is across *study means*, so true individual SDs are wider.
- Published within-condition SDs in operator studies typically run **12–20** (raw TLX, within a single task type).
- **Working threshold for §8C**: panel SD ≥ 10 (conservative lower bound). Adjust when primary data found.
- Source to retrieve: Grier 2015 supplementary tables; individual-level SDs in multi-condition within-subject studies.

---

## 2. Workload by regime (proxies for P / M / C expected ranges)

| Regime analogue | Expected TLX range | Rationale |
|---|---|---|
| P (prescriptive / fully automated) | 35–50 | Passive monitoring; low temporal demand; Grier meta-mean 45 |
| M (manual / full responsibility) | 50–75 | Active decision-making; industrial control-room analogue (72.9) |
| C (contestable / review + contest) | 42–65 | Between P and M; added review cost but not full manual burden |

---

## 3. Momentary mental effort (RSME, 0–150)

| Task context | Typical mean RSME | Source | Status |
|---|---|---|---|
| Resting / very low demand | < 20 | Zijlstra 1993; De Waard 1996 | Primary ✅ |
| Routine / simple automated tasks | 20–40 | Zijlstra 1993 | Primary ✅ |
| Standard driving / moderate office | 40–60 | Zijlstra 1993 | Primary ✅ |
| Complex human–machine interaction; process control | **60–90** | Zijlstra 1993; industry field studies | Primary ✅ |
| Warehouse/logistics operators (reach trucks, n ≈ 20) | **72–85** | GPI Journal; Yudharta | Secondary ⚠️ |
| High-stress / critical operations | 90–120+ | Zijlstra 1993 | Primary ✅ |
| "Redline" (fatigue accumulation threshold) | > 75–80 | Multiple driving / ATC studies | Qualitative ⚠️ |
| RSME–TLX correlation | r ≈ 0.70–0.80 | Multiple studies | Primary ✅ |

**9 anchor points on the RSME scale (verbatim, for item wording):**
3 · 11 · 23 · 42 · 56 · 70 · 88 · 113 · 140 (labels: *No effort → Extremely large effort*)

**§8B acceptance range for per-epoch RSME:**
- Routine monitoring epochs: mean **40–70**
- Disruption epochs: mean **65–95**
- Threshold: panel mean per regime within [35, 95]; flag if > 100 for a non-disruption regime.

---

## 4. Fatigue / sleepiness (Karolinska Sleepiness Scale, KSS, 1–9)

| Context | KSS value | Source | Status |
|---|---|---|---|
| Daytime workers: 10:00–16:00 | 3–4 | Åkerstedt et al. 2017 (n = 431) | Primary ✅ |
| Daytime workers: rising to 22:00 | up to 6.0 | Åkerstedt et al. 2017 | Primary ✅ |
| Night-shift industrial workers | 4–7 (rising across shift) | Industrial Health 2011 | Primary ✅ |
| Shift-work disorder, night shift | ~7 | Industrial Health 2011 | Primary ✅ |
| Daytime burnout (high burnout group) | 5–6 | Multiple | Secondary ⚠️ |

**§8B acceptance range for block-end KSS (after 4-day, 32-epoch session):**
- Expected range: **4.5–7.5** (fatigue accumulated across shift; not pure daytime rest)
- Current parametric panel: mean **6.69** ✅

---

## 5. Perceived autonomy (WDQ, decision-making autonomy, 1–5)

| Quantity | Value | Source | Status |
|---|---|---|---|
| **Mean (M)** | **4.12** | Morgeson & Humphrey 2006, Table 3 (n = 540 incumbents, 243 jobs) | Primary ✅ |
| **SD** | **0.74** | Morgeson & Humphrey 2006, Table 3 | Primary ✅ |
| Internal consistency (α) | 0.85 | Morgeson & Humphrey 2006 | Primary ✅ |
| Spanish validation | Comparable means/SDs | Elsevier Psicología | Secondary ⚠️ |
| Scale | 1–5 (agreement) | WDQ original | — |

> [!NOTE]
> The 2006 norms are for general job incumbents (high autonomy jobs skew the mean up). The study compares autonomy *across regimes*, so absolute level matters less than within-panel contrast.

**§8B check for WDQ autonomy:**
- Expected direction: C > P (contestable regime gives more perceived autonomy than prescriptive)
- Expected order: M ≥ C > P
- Absolute plausibility: mean WDQ across all regimes should not fall below 2.0 or exceed 5.0

---

## 6. Trust in automation (Jian et al. 2000, 1–7)

*(Not a benchmark item — used for within-study regime contrast only. No external norms needed.)*

---

## 7. Reliance on automated advice / automation bias

| Quantity | Value | Source | Status |
|---|---|---|---|
| Omission errors with decision aid (students) | ~41% of critical events (vs. 3% without) | Skitka, NASA contractor report 1998 | Primary ✅ |
| Commission errors (false positives from aid) | ~54–65% of opportunities | Skitka 1998 (two studies) | Primary ✅ |
| Share of participants making all 6 commission errors | ~23% | Skitka 1998 | Primary ✅ |
| Overall accuracy with aid | 88.7% (vs. 83.7% without) | Skitka 1998 | Primary ✅ |
| Expert / process-control commission rates | No primary number found | — | Open ⚠️ |
| Effect of accountability on automation verification | More checking, fewer errors | Mosier et al. 1998 (pilots) | Primary ✅ |

**Use in protocol:** Commission rate 54–65% is a student range. §9 treats it as a swept parameter (low = 20%, mid = 40%, high = 65%) in sensitivity analysis.

---

## 8. Sensitivity d′ for maintenance / condition-monitoring decisions

| Task type | d′ range | Source | Status |
|---|---|---|---|
| High-visibility simple inspection (gross defects) | 2.5–4.0+ | SDT literature review; human factors textbooks | Secondary ⚠️ |
| **Moderate industrial inspection** (PCB, standard QC sorting) | **1.5–2.5** | SDT literature, multiple studies | Secondary ⚠️ |
| **Low-visibility / complex maintenance** (NDT, acoustic anomaly, wear from cue) | **0.5–1.5** | SDT literature; expert maintenance analogy | Secondary ⚠️ |
| Vibration / condition monitoring expert advantage | Qualitatively higher d′ than novice | Multiple practitioner sources | Qualitative ⚠️ |
| d′ = 0 | Chance performance | Definition | — |

> [!WARNING]
> No primary paper with numeric d′ values specifically for maintenance *decision-making* (PM trigger from floor cue) was found. The ranges above are from visual inspection / NDT literature, adapted by analogy. This item remains open for primary data.

**Link to protocol §3:** The simulator uses `sigma_cue` (floor-cue noise) which maps inversely to d′:
$$d' \approx \frac{1}{\sigma_{cue}}$$
For `sigma_cue` in [0.05, 0.40]: d′ ≈ [2.5, 20] — the upper end is unrealistically high.
Better mapping from literature: **target d′ ∈ [0.8, 2.5]** → **sigma_cue ∈ [0.40, 1.25]**.

> [!CAUTION]
> The current placeholder `sigma_cue = 0.18` implies d′ ≈ 5.6, which is high for a noisy maintenance cue. This should be **revised upward (0.35–0.60) before freezing** to reflect the moderate-to-low-visibility range.

**§8A threshold:** d′ vs hit_rate Spearman ρ > 0 (direction check). Expected ρ ≈ 0.3–0.6 at N = 28.

---

## 9. Vigilance decrement (d′ over time)

| Quantity | Value | Source | Status |
|---|---|---|---|
| Meta-analysis scope | 42 studies, 138 conditions, published 1980–1992 | See et al. 1995, *Psychological Bulletin* 117(2):230–249 | Primary ✅ |
| Overall d′ decrement | **Substantial** (robust across literature; effect sizes > 0 in most conditions) | See et al. 1995 | Primary ✅ |
| Conditions for strongest decrement | Successive discrimination + high event rate | See et al. 1995 | Primary ✅ |
| Effect size (numeric) | **Not retrieved** — abstract only; full paper needed for exact Cohen's d or Δd′ | See et al. 1995 | Open ⚠️ |
| Sensory vs. cognitive tasks | Cognitive tasks better explained by resource depletion (larger decrement) | See et al. 1995 | Primary ✅ |

**§9 sweep plan for vigilance decay parameter:**
- Protocol decision: sweep d′ decay from **none** (0% per epoch) to a **registered maximum** (e.g., 15% per epoch of initial d′) since exact rate is unavailable.
- In tracker terms: `fatigue_slope` already drives workload; link to d′ decay via `gamma_w` (noise inflation).
- Registered sweep: `gamma_w` ∈ [0.5, 2.5] in the sensitivity analysis (§9).

---

## 10. Workforce composition (panel sampling)

| Role | Women's share | Source | Status |
|---|---|---|---|
| Plant/machine operators & assemblers | 17.9% | Eurostat LFS Q3 2023 | Primary ✅ |
| Craft & related trades workers | 11.1% | Eurostat LFS Q3 2023 | Primary ✅ |
| Technicians & associate professionals | 50.0% | Eurostat LFS Q3 2023 | Primary ✅ |
| Manufacturing scientists/engineers | 22.4% | Eurostat HRST 2024 | Primary ✅ |
| Managers (supervisor proxy) | 34.7% (all sectors) | Eurostat LFS Q3 2023 | Proxy ⚠️ |

*`panel.py` already implements these shares by role (line_operator 17.9%, maintenance_technician 11.1%, planner/engineer 22.4%, supervisor 25% placeholder).*

---

## Summary: open items remaining

| Item | Status | Action needed |
|---|---|---|
| d′ for maintenance decisions (primary paper) | ⚠️ Open | Find NDT/inspection study with numeric d′; or accept secondary range [0.5, 2.5] |
| Individual-level TLX SD | ⚠️ Open | Retrieve within-condition SDs from multi-trial operator studies; working threshold ≥ 10 |
| Vigilance d′ effect size (numeric) | ⚠️ Open | Obtain full See et al. 1995 paper; or use `gamma_w` sweep as registered alternative |
| Expert / process-control commission rates | ⚠️ Open | No primary number; sweep 20–65% in §9 |
| Supervisor gender share | ⚠️ Proxy | Eurostat manager share (34.7%) is cross-sector; use as placeholder |

**Recommendation:** Accept the secondary ranges for d′ and register the sweep plan. The TLX SD working threshold (≥ 10) is conservative enough to allow. All five items are non-blocking for pre-registration if the sweep is registered.
