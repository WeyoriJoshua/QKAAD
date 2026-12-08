# Fresh-environment replay verification — 2026-12-08

## Status

**PASS — local Windows fresh virtual environment: Phase 3 full replay, corrected Phase 4 smoke test, and an additional full Phase 4 execution covering 15 configurations.** All statements below are based on author-supplied PowerShell transcripts and released audit metadata. This is **not** independent off-machine replication or full retraining of the 120 Phase 2 VQCs.

**Detailed A/B numerical comparison:** [Phase 4 version reconciliation](PHASE4_VERSION_RECONCILIATION_2026-12-08.md).

**Canonical replay result (subsequent author-supplied terminal transcript): PASS.** The exact frozen-release script was checked against its SHA-256, run over all 15 Phase 4 configurations in a fresh environment, and compared with four canonical CSVs by row keys and numeric tolerance (`rel_tol=1e-9`, `abs_tol=1e-10`): 12 attack-summary rows (maximum difference 0), 288 detector-summary rows (1.110e-16), 45 classification rows (1.110e-16), and 1,440 detector metric rows (8.327e-17). **All four comparisons passed (1,785 rows).** This establishes numerical reproduction of the frozen release under these checks, not third-party replication or full retraining.

**Historical noncanonical uploaded replay:** The provenance JSON uploaded from the full Phase 4 replay reports analysis-script SHA-256 `c68d0fcda37f3a4d2648cb3746d31037f3ee38cd3a8577563ba91bb29166aaff`, whereas the frozen GitHub Phase 4 release and checked-out script record `dd32f25fa10960066ba4ffa981ee19f73609d42541aaa2f5f4386002189d229e`. Those earlier uploaded outputs are **not** an exact numerical reproduction of the frozen Phase 4 release. The subsequent canonical exact-source replay **does** reproduce the frozen tables. The original frozen archive and its hashes remain unchanged.

## Test procedure

1. Created a fresh Python 3.11 virtual environment distinct from the original QKAAD environment and installed `requirements-revision.txt`.
2. Executed `python scripts/verify_release.py` to validate the research archives and source provenance.
3. Replayed Phase 3 using `experiments/phase3_kernel_attack_reanalysis_fixed.py` and the frozen Phase 2 source ZIP.
4. Ran corrected Phase 4 preflight and smoke test with `experiments/phase4_independent_calibration_paired_attacks_corrected.py`, `--archive artifacts/phase2_complete_120.zip`, `--phase3 artifacts/phase3_verified.zip`, and `--smoke`.
5. Subsequently ran the Phase 4 script without `--smoke` into a new clean-environment output directory. The user-supplied terminal output shows five seeds and three four-qubit circuit cells completed.
6. Synchronized local revision branch to commit `04cbb66`, confirmed a clean working tree, and reran the integrity verifier successfully. The checked-out Phase 4 script SHA-256 matches the frozen release manifest. The script's exact version **at the time of the separate full replay** remains unproven because of the uploaded provenance mismatch.

## Results (from the author-supplied execution logs and GitHub integrity records)

| Check | Observed result |
|---|---|
| Dependency installation in fresh environment | Completed without errors |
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
| Additional full Phase 4 execution | PASS: 5 seeds × 3 cells = 15 configurations |
| Full replay common clean-correct cohort | 30 cases per reported configuration |
| Full replay output | 5,400 case rows; 1,440 detector rows |
| Full replay summary location | `%TEMP%\qkaad_clean_phase4_full\phase4_five_seed_attack_summary.csv` |
| Current revision branch and release audit | `04cbb66`; `scripts/verify_release.py` PASS on all checks |
| Earlier uploaded noncanonical replay vs frozen release | **Not equivalent; analysis-script SHA differs** |
| Subsequent canonical exact-source full replay vs frozen release | **PASS: all four keyed CSV comparisons, 1,785 rows, maximum absolute difference 1.110e-16** |

## Environment observed during the original fresh-environment test

- Python 3.11; Qiskit 2.6.1; Qiskit Machine Learning 0.9.1; Qiskit Algorithms 0.4.0; Qiskit Aer 0.18.2
- NumPy 2.4.6; SciPy 1.17.1; scikit-learn 1.9.1; pandas 3.0.6; Matplotlib 3.11.2

The requirements file constrains some packages with ranges rather than pinning every transitive dependency. This demonstrates functional execution in a fresh Windows environment, not a bitwise-identical environment.

## Remaining acceptance checks

- Canonical exact-source full replay and keyed numerical comparisons: **COMPLETE / PASS**. Preserve the author-supplied console log and comparison outputs as supporting records.
- The producing script for the earlier noncanonical uploaded replay remains unidentified; do not use those outputs for publication.
- Regenerate the publication figures and tables from the canonical released evidence.
- Optional: reproduce the full 120-model training grid, and obtain off-machine third-party replication.
- Choose a software license, create an immutable release/tag, and optionally link a DOI after final acceptance checks.

## Scientific reporting caveat

Phase 4 deterministic exact statevector inference and independent checkpoint selection form a separate sensitivity analysis; they are not directly interchangeable with Phase 2 finite-shot VQC inference. The known-invalid original Phase 4 Hamming-weight parity run is excluded. These classical randomized PCA-coordinate perturbations are not evidence of quantum-generated attacks or a quantum detector advantage.
