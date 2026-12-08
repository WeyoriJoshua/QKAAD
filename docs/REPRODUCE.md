# Reproduce the reported QKAAD revision analyses

All commands below assume the repository root as the current directory. Commands are for **PowerShell on Windows**, matching the originating experiments.

## 1. Environment and audit

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-revision.txt
python scripts/verify_release.py
```

The reference requirements are not an exact `pip freeze` lockfile. For bitwise environment provenance, record `python --version` and `python -m pip freeze > environment_freeze_local.txt`; do not commit machine-private data. Original VQC training used Qiskit 2.6.1 and qiskit-machine-learning 0.9.1. The corrected Phase 4 local run recorded Python 3.11.9 and a 2026 dependency set (see `phase4_provenance.json`).

## 2. Phase 2 audit and full training (optional)

```powershell
python experiments/phase2/audit_r2_grid.py --help
python experiments/phase2/reviewer2_new_experiments.py --preflight
python experiments/phase2/reviewer2_new_experiments.py --help
```

The complete saved Phase 2 experiment archive is `artifacts/phase2_complete_120.zip`. It already includes all 120 valid configurations under its original **200-call budget cap**. The saved ZIP uses Windows `\` separators in some member names; the scripts for Phases 3 and 4 normalize ZIP paths. `DONE.json` with `maxeval=200` is not proof that the optimizer actually made 200 calls: consult histories and the recorded actual evaluation counts.

For an entirely fresh full grid, consult `experiments/phase2/reviewer2_new_experiments.py --help`; run your experiments into a *new* output directory. Do not overwrite the frozen archive. The existing controller `experiments/phase2/resume_r2_grid.ps1` was originally designed for the author's `grid_control` and `QKAAD_R2` directory layout. It is preserved for provenance; adapt paths for your local repository rather than assuming a one-command checkout reproduction.

## 3. Phase 3 kernel-tuning reanalysis — no classifier retraining

```powershell
python experiments/phase3_kernel_attack_reanalysis_fixed.py `
    --archive artifacts/phase2_complete_120.zip `
    --output reviewer2_phase3
```

Check `reviewer2_phase3/provenance.json` and `original_metric_reproduction_audit.csv`. The frozen verified CSVs and original Phase 3 output archive are in `results/phase3/` and `artifacts/phase3_verified.zip`.

## 4. Corrected Phase 4 — no classifier retraining

```powershell
python experiments/phase4_independent_calibration_paired_attacks_corrected.py `
    --archive artifacts/phase2_complete_120.zip `
    --phase3 artifacts/phase3_verified.zip `
    --output reviewer2_phase4_preflight --preflight

python experiments/phase4_independent_calibration_paired_attacks_corrected.py `
    --archive artifacts/phase2_complete_120.zip `
    --phase3 artifacts/phase3_verified.zip `
    --output reviewer2_phase4_smoke --smoke

python experiments/phase4_independent_calibration_paired_attacks_corrected.py `
    --archive artifacts/phase2_complete_120.zip `
    --phase3 artifacts/phase3_verified.zip `
    --output reviewer2_phase4_corrected
```

Use **a new output directory**, not the old uncorrected `reviewer2_phase4` path. Original Phase 4 runs with the mistaken Hamming-weight readout are not included in the release. The corrected model predicts with `integer outcome % 2`, matching Qiskit VQC binary interpretation. It checks agreement with archived shot-based test accuracies before accepting the results.

## 5. Verify research tables and interpret differences

`results/phase2/`, `results/phase3/`, `results/phase4_corrected/`, and `analysis/phase4_audit/` provide reference summaries and publication figures. Recomputed CSV numeric values can differ at floating-point precision and shot noise may differ from deterministic statevectors. Compare cohort, seed, kernel, epsilon and checkpoint definition before interpreting changes. A clean-environment end-to-end test of every phase is a further release acceptance gate; until then, the record documents verified local runs, not cross-platform bitwise reproduction.
