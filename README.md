# QKAAD — reproducibility companion for Reviewer 2 revision

**Study:** *Diagnosis Using Variational Quantum Classifiers and Quantum Kernel-Based Adversarial Anomaly Detection* (manuscript 7559033).
**Repository:** [WeyoriJoshua/QKAAD](https://github.com/WeyoriJoshua/QKAAD).
**Status:** Audited research artifacts; not an assertion of quantum advantage or clinical readiness.

This release separates three experimental phases rather than treating them as one interchangeable protocol:

| Phase | Scope | Inference and selection | Research artifacts |
|---|---|---|---|
| **2 — architecture/optimizer grid** | 4 qubit counts (2,4,6,8) × 3 ansatz repetitions × 2 ansätze × 5 seeds = **120** configurations | Qiskit VQC; nominal COBYLA 200-call cap, with early termination possible; original 1,024-shot inference | `artifacts/phase2_complete_120.zip`, `results/phase2/`, `experiments/phase2/` |
| **3 — kernel sensitivity** | All **120** trained configurations; 20 seed–qubit tuning groups | Frozen Phase 2 models and attacks; expanded quantum scale and RBF gamma search, original checkpoint selection retained | `artifacts/phase3_verified.zip`, `results/phase3/`, `experiments/phase3_kernel_attack_reanalysis_fixed.py` |
| **4 — independently calibrated paired attacks** | **15** selected four-qubit model–seed configurations | Separate validation-tuning / calibration halves, common clean-correct 30-case cohort, 12 candidate attack queries, deterministic Qiskit statevectors and corrected VQC integer-mod-2 readout | `artifacts/phase4_corrected.zip`, `results/phase4_corrected/`, `experiments/phase4_independent_calibration_paired_attacks_corrected.py` |

## Reproduce and audit

1. Python **3.11** recommended; see `requirements-revision.txt` (recorded reference stack).
2. Read [reproduction instructions](docs/REPRODUCE.md) and [protocol details](docs/PROTOCOL.md).
3. Run **`python scripts/verify_release.py`** to check source ZIP hashes, phase counts, provenance chain and required scripts.
4. Regenerate Phase 3/4 result CSVs using the provided frozen archives and scripts. Re-running 120 VQC trainings is **not required** to validate the published post-processing.
5. See [the Reviewer 2 evidence matrix](docs/REVIEWER2_MATRIX.md) and [limitations](docs/LIMITATIONS.md).

### Minimal verification

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-revision.txt
python scripts/verify_release.py
```

### Scientific interpretation

The 120-run study supports architecture and training-budget sensitivity, notably strong performance from shallow EfficientSU2. Paired Phase 4 data show reduced success for the **tested fixed-budget randomized PCA-coordinate attacks** after optimizing EfficientSU2. **Quantum fidelity detection did not consistently outperform the matched classical RBF detector.** These are simulator-based, public WDBC diagnostic-data experiments; **not quantum-generated attacks, medical deployment, or hardware quantum advantage**.

### Dataset provenance and licensing

WDBC, UCI Machine Learning Repository, DOI: [10.24432/C5DW2B](https://doi.org/10.24432/C5DW2B). The workflow also uses `sklearn.datasets.load_breast_cancer`. The experimental input retains ten mean descriptors and maps benign=0, malignant=1. Original source-data SHA-256: `0a924b352d985cd26e8e644e5b11d0a6ad81821910d96b58e461d0cc172fd299`. Refer to `docs/PROVENANCE.md` for a complete artifact integrity chain.

**Release boundaries:** this directory intentionally excludes the known-invalid **uncorrected Phase 4** results from scientific output. Original Phase 2 and Phase 3 data are not modified. Documentation is not a substitute for an independently successful fresh-environment reproduction test. A code license must be chosen by the rights holders before a software reuse license can be claimed.
