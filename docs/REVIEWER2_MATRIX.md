# Reviewer 2 experimental evidence matrix

| Concern | Released evidence | Where to inspect | Boundary |
|---|---|---|---|
| Qubits, circuit depth, ansatz and seeds | 120-run sweep | `results/phase2/`, original runner, frozen archive | Tested 2/4/6/8 qubits only; ansatz repetitions rather than calibrated hardware depth |
| Under-training/optimizer budget | 40/80/100/200 observations where available and actual termination counts | `results/phase2/checkpoint_accuracy_by_budget.csv`, `artifacts/phase2_complete_120.zip` | COBYLA may stop before 200 |
| Quantum vs classical detection | Expanded quantum-scale and RBF tuning on matched data | `results/phase3/`, `artifacts/phase3_verified.zip` | No consistent quantum AUC advantage |
| Reference-size / threshold / successful-only | 20/50/100/200 reference groups, clean calibration, attack conditioning | `results/phase3/`, `results/phase4_corrected/` | Undefined successful-only AUC in zero-success groups must not be imputed |
| Calibration independence + paired robustness | Separate checkpoint tuning and threshold calibration, common 30-case correctly classified cohort, fixed 12-query attacks | `results/phase4_corrected/`, `analysis/phase4_audit/` | 15 targeted cells; deterministic statevector; 12-query randomized attacks only |
| Reproducibility | Frozen hashes, source code, full archives, a verified clean-environment Phase 3 replay, Phase 4 smoke test, and author-reported full 15-configuration Phase 4 execution | `docs/PROVENANCE.md`, `scripts/verify_release.py`, `docs/CLEAN_ENVIRONMENT_VALIDATION_2026-12-08.md` | Fresh full-run execution reported; uploaded replay script hash differs from frozen Phase 4 release; numeric equivalence awaits reconciliation. Off-machine replication and immutable release/DOI remain open |

Page/figure numbers for the response letter must be added only after the revised manuscript is typeset.

**Status note (2026-12-08):** The frozen release passes its complete artifact/provenance verification and the author reports a successful additional 15-configuration clean-environment Phase 4 replay. The replay's uploaded provenance hash does not match the frozen release script hash. Do not claim exact release-level numerical replication until the discrepancy is resolved and canonical tables are compared. Reviewer concern coverage is an evidence map, not proof of quantum detection superiority or guaranteed reviewer acceptance.

For the measured disagreement between the author-uploaded full Phase 4 replay and the canonical corrected release (including differing script hashes, cohort sizes, classifier accuracy and attack success), see [Phase 4 version reconciliation](PHASE4_VERSION_RECONCILIATION_2026-12-08.md). Use canonical release outputs for manuscript tables until the exact-source full replay is confirmed.
