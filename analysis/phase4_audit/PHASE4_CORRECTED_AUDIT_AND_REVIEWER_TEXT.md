# QKAAD Reviewer 2 — Corrected Phase 4: Independent Scientific Audit

**Status:** Archive integrity, complete-run markers, provenance keys, atomic attack outcomes and aggregate success counts verified. This report is based exclusively on the uploaded corrected Phase 4 archive and the inspected Phase 4 analysis script. The primary original 120-run study and the Phase 3 results remain separately scoped.

## 1. Evidence and protocol

- Input archive SHA-256: `2f050b7e25ed2c9af97a687b4dbbbd4185634ae520137a75d36d6dbfd1dae566`.
- Recorded original experiment archive SHA-256: `fff82cd620815cbfb107e70796ea9110e19312997d5c921590ff5d684f0e4d2a`; Phase 3 archive SHA-256: `bcb48ff07559bb30e244bbeb8877acdd876ecb7de04d7e9d7ce789544b573517`. All three recorded SHA-256 values were independently verified against the mounted original 120-run ZIP, Phase 3 ZIP and corrected Phase 4 Python script, respectively.
- 5 seeds × 3 prespecified 4-qubit architectures = **15 completed runs**, with 45 checkpoint accuracy records and 45 readout reproduction checks.
- **1,800 paired attack observations** (15 runs × 30 common-correct cases × 4 ε values); **5,400 checkpoint-level attack outcomes** (40, max-200, tune-only selected); **1,440 detector metric records** (3 checkpoints × 4 ε × 4 reference sizes × 2 kernels × 15 runs).
- Checkpoint selection: 57-case *validation-tuning* half only. The separate 57-case *validation-calibration* half establishes each detector’s empirical 95th-percentile clean-score threshold. The held-out test cases are evaluation-only.
- Comparisons: exact, noiseless statevector inference with the corrected Qiskit VQC binary readout (`integer outcome % 2`), not the original 1,024-shot inference.
- Attack: 12 identical candidate directions per sample across checkpoints, L∞ ≤ ε **in PCA feature units**, for 30 test cases sampled from those classified correctly by all three checkpoints. Attacks are randomized, query-limited classical perturbations; **not quantum-generated adversarial attacks**.

## 2. Readout replication audit

- Across 45 archived 1,024-shot versus exact-statevector accuracy checks: mean absolute gap **0.74 percentage points**; maximum **2.63 percentage points**.
- All observed gaps are below the predefined 12.5-percentage-point script stop threshold. Agreement is close in observed data; the threshold itself is permissive and should not be described as proof of identical stochastic and exact inference.

## 3. Classifier accuracy — five-seed means

| 4-qubit architecture | 40 objective-call cap | Max-200 cap | Tuning-only selected |
|---|---:|---:|---:|
| EfficientSU2, depth 1 | 83.68% | 92.11% | 90.18% |
| EfficientSU2, depth 3 | 78.07% | 89.12% | 84.91% |
| RealAmplitudes, depth 3 | 66.14% | 66.49% | 66.49% |

The maximum-200 cap denotes a budget limit, not necessarily 200 completed optimizer calls. Tuning-only selection may choose a worse held-out-test classifier and is not retroactively changed to maximize test accuracy.

## 4. Paired adversarial susceptibility at ε = 0.05

| Architecture | 40 success | Max-200 success | Difference (pp) | Exploratory paired-seed 95% t CI (pp) | Paired discordant counts 40-only / 200-only |
|---|---:|---:|---:|---:|---:|
| EfficientSU2 D1 | 26.00% (39/150) | 2.00% (3/150) | -24.00 | [-46.37, -1.63] | 37 / 1 |
| EfficientSU2 D3 | 32.67% (49/150) | 6.67% (10/150) | -26.00 | [-42.14, -9.86] | 42 / 3 |
| RealAmplitudes D3 | 12.67% (19/150) | 14.00% (21/150) | +1.33 | [-3.39, +6.05] | 5 / 7 |

Intervals are **unadjusted** five-seed t intervals; the architecture × epsilon grid creates multiplicity, so these are descriptive/exploratory rather than confirmatory discoveries. The common-correct cohort is conditioned on the classifiers’ clean predictions; results should not be extrapolated to all test observations.

## 5. Independently calibrated quantum versus RBF detection at ε = 0.05, 20 references

| Architecture | Quantum attempted ROC-AUC | RBF attempted ROC-AUC | Paired Q–RBF Δ AUC, 95% seed CI | Successful attacks available (five seeds) |
|---|---:|---:|---:|---:|
| EfficientSU2 D1 | 0.5198 | 0.5178 | +0.0020 [-0.0071, +0.0111] | 6 (AUC defined for 3/5 seeds) |
| EfficientSU2 D3 | 0.5253 | 0.5258 | -0.0004 [-0.0127, +0.0118] | 18 (AUC defined for 3/5 seeds) |
| RealAmplitudes D3 | 0.5189 | 0.5160 | +0.0029 [-0.0083, +0.0140] | 19 (AUC defined for 5/5 seeds) |

The independently selected models’ quantum and RBF attempted-attack AUCs remain near 0.5. There is **no demonstrated quantum detection advantage**. Both detectors’ threshold-based attempted-attack recall is generally below 10% in the ε=0.05, 20-reference analysis.

**Successful-only AUC warning:** At ε=0.05, only 6, 18 and 19 successful attacks arise in the selected checkpoints for the three architectures, respectively, pooled across seeds. The successful-only AUC is undefined for configurations/seeds with zero attacks (2/5 seeds in each EfficientSU2 cell). Averaging only nonmissing successful-only AUC values is subject to strong selection and small-n uncertainty; do not infer quantum superiority from those conditional means.

## 6. Limitations to disclose

1. This is a targeted **4-qubit × three-architecture** Phase 4 sensitivity analysis, not a repeat of every one of the 120 configurations.
2. Attacks involve 12 predetermined random directions rather than strong adaptive gradient-based or globally optimized attacks. Robustness means lower attack success **under this specific attack protocol**, not certified or general adversarial robustness.
3. Perturbation magnitude ε is measured in PCA coordinates, with no built-in guarantee that perturbed points correspond to physically valid original diagnostic feature vectors.
4. Exactly 30 cases per model/seed are sampled from the intersection of clean-correct examples. Cohorts are often class-imbalanced: some RealAmplitudes samples include only **1 malignant case in 30**. Therefore do not interpret these successes as prevalence-adjusted performance across the full WDBC test set.
5. The 95th-percentile calibration threshold does not guarantee a 5% false-positive rate on independent test observations. At ε=0.05 and 20 references, all-test clean FPR averages approximately **6.14% (quantum)** and **6.32% (RBF)** across the 15 architecture–seed cells.
6. Seed-level confidence intervals have only n=5 observations; model settings, perturbation magnitudes and reference sizes are multiple related comparisons. Avoid pooling all cases as independent experimental replicates.
7. Qiskit exact Statevector inference is noiseless and differs from the original finite-shot protocol; present Phase 4 as a supplementary deterministic sensitivity experiment.
8. The work evaluates conventional randomized adversarial perturbations against quantum ML classifiers. It does not evaluate quantum-computer-generated adversarial attacks, quantum hardware or quantum advantage.

## 7. Manuscript-ready results paragraph (draft)

> To address potential bias in checkpoint selection and adversarial evaluation, we conducted an additional deterministic statevector sensitivity study on three four-qubit architectures over five prespecified seeds. Classifier checkpoint selection was restricted to a validation-tuning subset (n=57), disjoint from the clean validation-calibration subset (n=57) used for detector thresholds. For the depth-one and depth-three EfficientSU2 classifiers, the mean attack-success rate at ε=0.05 decreased from 26.0% to 2.0% and from 32.7% to 6.7%, respectively, when comparing training-objective-best weights under caps of 40 and 200 evaluations on a shared clean-correct test cohort. The paired five-seed reductions were 24.0 and 26.0 percentage points, respectively; this effect was not reproduced for depth-three RealAmplitudes. Despite these susceptibility differences, independently calibrated quantum fidelity and RBF anomaly detectors performed similarly on attempted attacks, with ROC-AUC values between 0.516 and 0.526 at 20 references, and low threshold-based recall. The robustness results are specific to 12-query random perturbations in PCA feature coordinates on 30 common-correct cases per seed, and do not imply certified resistance to adaptive attacks or quantum advantage.

## 8. Reviewer response paragraph (draft)

> We thank the reviewer for highlighting risks of checkpoint-selection leakage and non-comparable adversarial cohorts. We implemented an additional, independently calibrated, paired-evaluation sensitivity study using frozen optimizer snapshots from the full 120-configuration experiment, rather than retraining the VQCs. Checkpoints were selected only on a stratified validation-tuning half, whereas detector thresholds were calibrated on a disjoint validation-calibration half. We then assessed three prespecified four-qubit architectures across five seeds using identical candidate perturbations on a common clean-correct test cohort for 40- versus maximum-200-evaluation checkpoints. We also corrected the binary VQC measurement mapping to Qiskit’s default integer-outcome-modulo-two rule and audited all 45 reconstructed accuracy checkpoints against the original finite-shot results (maximum absolute difference, 2.63 percentage points). The expanded experiment provides evidence of lower random-query attack success after optimization for EfficientSU2 under the evaluated conditions, but it finds no reliable advantage for the quantum detector over the matched classical RBF comparator. We have explicitly narrowed the manuscript’s claims to the evaluated protocol and reported the limitations of the selected attack population and finite-shot versus exact inference.

## 9. Evidence supplied

- `classification_five_seed_checkpoint_summary.csv`
- `paired_attacks_five_seed_ci.csv`
- `detector_paired_quantum_minus_rbf_ci.csv`
- `figures/paired_attack_success_change_by_epsilon.png`
- `figures/independently_calibrated_detector_auc.png`

No additional runs were performed here; this is a numerical and program-logic audit of the uploaded corrected results.