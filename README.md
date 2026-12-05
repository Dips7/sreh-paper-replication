# Reviewer Replication Package — Sequential Gated Evaluation of a Hybrid Inflation Forecaster

This repository contains the replication scripts and frozen non-restricted outputs for:

> **Confirmed, then broken: a sequential gated evaluation of a hybrid inflation forecaster across advanced and emerging economies**  
> Dipesh Gurung, Dr. Deepika Sharma, Dr. Rashmi Dahiya (Noida International University)

**Note on scope:**
- Manuscript files and Nepal-specific target series (subject to data-source terms) are **excluded** from this repository.
- All cross-country summary tables (`table4.md`, `table4.json`, `counterfactual_table.md`, `counterfactual.json`) and figure data (`repro/out_v2/*.csv`) are included so reviewers can inspect and regenerate the empirical figures and summary tables directly.

## Contents

- `repro/paperA_repro.py` — Recomputes Table 4 and figure CSVs from the frozen confirmation outputs listed in `repro/out_v2/inputs_manifest.json`.
- `repro/paperA_figs.py` — Generates Figures 3–5 from `repro/out_v2/*.csv`.
- `repro/out_v2/` — Frozen outputs (`table4.json`, `table4.md`, `figure_tables.md`, `inputs_manifest.json`, figure CSVs, and rendered PNGs).
- `counterfactual.py`, `counterfactual.json`, `counterfactual_table.md` — Counterfactual selective-reporting analysis (Table 6).
- `r1_out/` — Post hoc attribution and timing outputs (`c1_counterfactual.json`, `c3_conditions.json`, `c4_timing.json`).

## Reproducing the Figures

```bash
python3 -m pip install -r requirements.txt
python3 repro/paperA_figs.py
```
