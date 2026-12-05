# Paper A reproducibility (note 51, item 4), 4 Dec 2026

The project now lives in Google Drive (`My Drive/NIU/Experiment`). The scripts locate the root from their own directory automatically, or from the environment variable `SREH_EXP` if set. The recommended Python environment is `~/.venvs/sreh-em1` (numpy, pandas, scipy).

Builds every number in Table 4 and Figures 3-5 from frozen, hashed outputs. Nothing here reads raw data or Nepal forecast files.

```bash
# Set SREH_EXP if running from a non-standard location:
# export SREH_EXP="/Users/dips/Library/CloudStorage/GoogleDrive-dips.grg7@gmail.com/My Drive/NIU/Experiment"

~/.venvs/sreh-em1/bin/python paperA_repro.py     # numbers -> out_v2/ (refuses if it exists); set SREH_REPRO_OUT=<folder> to re-run elsewhere
/usr/bin/python3 paperA_figs.py out_v2 _r3                          # figures (system python has matplotlib)
/usr/bin/python3 paperA_figs12.py                                  # Figures 1-2 -> out_fig12/ (refuses if it exists)
```

- `paperA_repro.py` checks every input's SHA-256 against the project's records, recomputes each group's registered pooled
  number from its forecast file (must match within 1e-9; all matched, largest difference 2.2e-16), and only then writes.
- **Final versions:** `out_v2/table4.md`, `figure3_reduction_by_period_r3`, `figure4_L_weight_r3`,
  `figure5_loss_by_horizon_r3` (PNG and PDF), and `figure_tables.md` (table view of each figure).
- **Superseded, kept:** `out_v1/` has Figure 5 data split only before/after 2023, which mixes the 2023-25Q1 gains with
  the 2025-26 failure (AE-2 h12 shows +28% instead of +34.5% then −47.1%). The un-suffixed and `_r2` figures in
  `out_v2/` are layout drafts.
- **Limit (Figure 4):** EM-2 saved only window metrics, not windowed weight series, so Figure 4 shows the frozen runs'
  expanding-window L weights. The W = 36/60 comparison is in `fig4_window_metrics_em2.json`.
- **Input hash note:** `hb1_weights.csv` was never hashed by the HB-1 run (its log holds only forecasts and result). Its
  hash was first recorded in `hb1/HB1_RECORD.sha256` on 4 Dec 2026, with that stated.
