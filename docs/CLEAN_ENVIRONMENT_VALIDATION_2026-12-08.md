# Fresh-environment replay verification — 2026-12-08

## Status

**PASS — local Windows fresh virtual environment, complete Phase 3 replay, and corrected Phase 4 smoke test.** This record is based on the author-supplied PowerShell transcript. It is not a cross-machine independent replication, nor a rerun of the 120 model-training jobs or all 15 Phase 4 configurations.

## Test procedure

1. Created a new Python 3.11 virtual environment distinct from the original QKAAD environment.
2. Installed `requirements-revision.txt` into the fresh environment.
3. Ran `python scripts/verify_release.py` against the checked-out research branch.
4. Ran `python experiments/phase3_kernel_attack_reanalysis_fixed.py --archive artifacts/phase2_complete_120.zip --output <fresh-output>`.
5. Ran `python experiments/phase4_independent_calibration_paired_attacks_corrected.py --archive artifacts/phase2_complete_120.zip --phase3 artifacts/phase3_verified.zip --output <fresh-output> --smoke`.

## Results (transcribed from execution log)

| Check | Observed result |
|---|---|
| Dependency installation | Completed without errors |
| Phase 2 completion-marker audit | 120 unique configurations; no duplicate completion markers |
| Phase 3 replay | Completed all 20 seed × qubit tuning groups |
| Phase 3 detector records | 7,680 |
| Original detector metric reproduction, maximum absolute difference | `1.7763568394002505e-15` |
| Expanded quantum attempted-attack mean ROC-AUC | `0.527778` |
| Expanded RBF attempted-attack mean ROC-AUC | `0.533278` |
| Original quantum attempted-attack mean ROC-AUC | `0.532074` |
| Phase 4 corrected preflight | PASS: one seed × one architecture |
| Phase 4 smoke model | `seed123_q4_depth1_EfficientSU2` |
| Phase 4 smoke eligible clean-correct cases | 5 |
| Phase 4 smoke selected independent checkpoint | 200 |
| Phase 4 smoke outputs | 15 case rows; 6 detector rows |

## Fresh environment package versions observed

- Qiskit 2.6.1; Qiskit Machine Learning 0.9.1; Qiskit Algorithms 0.4.0; Qiskit Aer 0.18.2
- NumPy 2.4.6; SciPy 1.17.1; scikit-learn 1.9.1; pandas 3.0.6; Matplotlib 3.11.2

The requirements file constrains some packages by version ranges rather than pinning every transitive dependency. Therefore this is *functional reproducibility* of the tested analysis under a newly resolved environment, not a bitwise-identical installation.

## Remaining tests

- Full clean-environment Phase 4 replay across all 15 model–seed configurations and comparison of summary tables against frozen results
- Scripted regeneration of publication figures and tables from released data
- Complete independent 120-model retraining (optional and computationally costly)
- Third-party/off-machine independent reproduction (stronger evidence)
- Final license, merge, immutable tag and optional DOI

## Scientific reporting caveat

Phase 4 exact statevector inference and its independent checkpoint selection are a separately reported sensitivity analysis; they are not the same measurement protocol as Phase 2 finite-shot VQC inference. The known-invalid original Phase 4 Hamming-weight parity run remains excluded.
