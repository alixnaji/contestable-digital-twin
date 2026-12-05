# Contestable Digital Twins: data and code

Data, simulation code and analysis scripts for the article

> Naji, A.; et al. *Can Worker-Contestable Digital Twins Improve Operator Agency, Maintenance Burden and Resilience? A Controlled Industry 5.0 Study.* Systems, 2026.

The repository reproduces every table and figure in the article from the shipped data and fixed random seeds. Nothing is downloaded at run time and no external service is needed.

## What is here

| Path | Content |
|---|---|
| `ccsim/` | Four-station discrete-event production-line simulator, twin regimes (P, C, M), disruptions, calibration and analysis helpers |
| `synthops/` | Synthetic operator panel and the scripts that run each study stage (see run order) |
| `CDT_trials_all.csv` | Trial-level records of the 30-practitioner experiment (de-identified) |
| `CDT_participants_all.csv` | Per-practitioner ratings and session data (de-identified, no personal identifiers) |
| `CDT_device_all.json` | Device and display information for the experiment sessions |
| `audit_empirical.py` | Independent re-computation of the empirical parameters from the raw files |
| `make_new_figs.py` | Figures 7 and 8 |
| `runs/` | Reference outputs (CSV tables, summaries, run manifests) for comparison with your own run |

## Environment

Python **3.13.1** (3.13.x should work). Pure-Python simulator; the only dependencies are:

```
numpy==2.2.2
scipy==1.15.1
pandas==2.2.3
matplotlib==3.10.0
```

```bash
python3.13 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

`requirements.txt` pins the exact versions used for the article:

## Fixed random seeds

All randomness is seeded; there are no unseeded calls. Seed ranges are kept disjoint so that tuning never touches evaluation runs.

| Purpose | Seed(s) | Where used |
|---|---|---|
| Synthetic operator panel (N = 28, Gaussian copula) | `42` | Section 3.3 |
| Manual-baseline (M) tuning | from `200000` (8 replications) | Section 3.4 |
| Equal-budget tuning of P, M and C (30 candidates each) | `400000`–`400007` | Section 3.4, Table 7 |
| Evaluation of all regimes, both panels, D0 and D2 | `31000`–`31009` (10 replications) | Sections 3.5, 3.6, 4.2, 4.8, 4.9 |
| Supplementary controls (S1–S6) | offset seeds set inside `run_round2_checks.py` | Sections 3.7, 4.6 |
| d′ sweep, break-even grid, sensitivity and stress scenarios | set inside `run_full_pipeline.py` (25, 6, 150 × 3 and 15 replications) | Sections 3.8, 4.4, 4.5 |

Common random numbers are used across regimes within a replication, so paired differences are exact functions of the seed.

## Run order

Run all commands from the repository root. Each step writes to its own folder under `runs/`, together with a `run_manifest.json` that records the seeds and settings used.

| Step | Command | Produces | Article |
|---|---|---|---|
| 1 | `python synthops/run_full_pipeline.py` | Verification (V), cadence diagnostic (A), manual tuning (B), as-deployed levels and contrasts (C), design-space analyses (D: d′ sweep, break-even grid, PRCC, stress scenarios) | Sections 3.2–3.4, 3.6, 3.8, 4.1–4.5, Appendices A–B |
| 2 | `python synthops/run_round2_checks.py` | Ablations, placebo operator, P controls, extended tuning, scale sensitivity (S1–S6) | Sections 3.7, 4.3, 4.6 |
| 3 | `python synthops/run_empirical_bridge.py` | Operator parameters estimated from the practitioner data, replay on the plant (E tables) | Sections 3.5, 4.7, 4.8 |
| 4 | `python synthops/run_fair_comparison.py` | Equal-budget tuning and authority benchmark (F tables) | Sections 3.4, 4.9, Table 7 |
| 5 | `python audit_empirical.py` | `empirical_audit_report.md`, a cross-check of step 3 against the raw files | Section 4.7 |
| 6 | `python make_new_figs.py` | `fig7_equal_budget_contrasts.*`, `fig8_practitioner_lab.*` | Figures 7–8 |

Steps 1–4 are independent of one another except that step 4 reads the operator parameters written by step 3. Figures 1–6 are drawn from the step 1 tables by `make_figures.py`.

## Checking your run

Reference outputs are in `runs/`. A reproduced run should match them exactly, because the simulator is deterministic given the seed. To compare:

```bash
python - <<'EOF'
import pandas as pd
a = pd.read_csv("runs/fair_comparison/tables/F_contrasts.csv")
b = pd.read_csv("YOUR_OUTPUT_DIR/tables/F_contrasts.csv")
print("identical:", a.equals(b))
EOF
```

If a floating-point difference appears in the last digits on another platform, compare with a tolerance (`numpy.allclose`); conclusions do not change.


## Citation and licence

Cite the article above. Code is released under the **MIT** licence and data under **CC BY 4.0**.
