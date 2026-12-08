# Reviewer 2 experimental evidence matrix

| Concern | Released evidence | Where to inspect | Boundary |
|---|---|---|---|
| Qubits, circuit depth, ansatz and seeds | 120-run sweep | `results/phase2/`, original runner, frozen archive | Tested 2/4/6/8 qubits only; ansatz repetitions rather than calibrated hardware depth |
| Under-training/optimizer budget | 40/80/100/200 observations where available and actual termination counts | `results/phase2/checkpoint_accuracy_by_budget.csv`, `artifacts/phase2_complete_120.zip` | COBYLA may stop before 200 |
| Quantum vs classical detection | Expanded quantum-scale and RBF tuning on matched data | `results/phase3/`, `artifacts/phase3_verified.zip` | No consistent quantum AUC advantage |
| Reference-size / threshold / successful-only | 20/50/100/200 reference groups, clean calibration, attack conditioning | `results/phase3/`, `results/phase4_corrected/` | Undefined successful-only AUC in zero-success groups must not be imputed |
| Calibration independence + paired robustness | Separate checkpoint tuning and threshold calibration, common 30-case correctly classified cohort, fixed 12-query attacks | `results/phase4_corrected/`, `analysis/phase4_audit/` | 15 targeted cells; deterministic statevector; 12-query randomized attacks only |
| Reproducibility | Frozen hashes, full original ZIP artifacts, code, requirements, verification script, protocol and limitations | `docs/PROVENANCE.md`, `scripts/verify_release.py`, GitHub release when tagged | Requires clean-environment repeat and DOI confirmation |

Page/figure numbers for the response letter must be added only after the revised manuscript is typeset.
