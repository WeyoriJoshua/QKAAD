# Q-ACT prospective reviewer-gated methodology

**Status: protocol, NOT executed results.** The full local source package contains the 30-row traceability matrix.

## Key experimental structure
1. Datasets: WDBC methodology benchmark plus UNSW-NB15 primary cybersecurity external domain; ToN-IoT extension if reproducible. For WDBC, compare ten selected mean nuclear features against all 30; fit PCA on training only; show 2/4/6/8-component explained variance and dimension-matched controls.
2. Split: independent seeds, training / tuning / clean calibration / test. Use group/time partitioning for traffic as available; persist exact sample identifiers and split-overlap tests. Target ten independent refits; pilot results are not confirmation.
3. VQC baselines: four-qubit ZZFeatureMap, RealAmplitudes and EfficientSU2, one/three ansatz repetitions in primary. Separate sensitivity for 2/4/6/8 qubits, 1/2/3 ansatz repetitions, 1/2 encoder repetitions. Do not conflate encoder depth and ansatz depth.
4. Training: COBYLA checkpoints 40/80/100/up to 200 observed evaluations; genuine per-evaluation training objective, train accuracy, tuning accuracy; checkpoint selected without test outcomes. Statevector versus 1024/4096-shot and noise simulations are separate protocols. Never infer a barren plateau without gradient evidence.
5. Attack families: bounded feasible input evasion, parameter tampering, gate edits, readout manipulation, combined (fixed and detector-aware adaptive). Include random and benign-noise controls; query strengths {16,64,256}; clearly distinguish attempted and verified successful compromises and count eligibility.
6. Paired 2x2 evaluation C00 clean/verified, C10 attacked input/verified, C01 clean/tampered circuit, C11 attacked/tampered. Same cases and matched attack budgets; estimate difference-in-differences on proper loss.
7. Fair detectors: quantum fidelity vs tuned RBF with identical reference cases, score aggregation and calibration. Reference sizes {20,50,100,200}. Add classical-only, disagreement, canary behavioral, signed-integrity upper-bound and full-fusion controls with equal observability.
8. Observability regimes: output-only, secret authorized canary probes, signed trusted telemetry. Do not reveal attack labels through metadata.
9. Calibration: choose gamma/scale and models on tuning only, threshold on disjoint CLEAN validation calibration (target 5% upper-tail FPR). Report realized full-test and matched-subset clean FPR separately.
10. Outcomes: undetected breach rate among initially correct eligible examples; source-attribution macro-F1 on unseen attack families; clean coverage; success rate; AUROC, AP, F1, recall at fixed FPR, successful-only recall, risk-coverage curve, cost, transpiled depth, gates, shots, CPU/RAM.
11. Statistics: refit/seed or traffic recording session is the independent unit; paired repeated measures; paired seed-level intervals, clustering and Holm correction for two co-primary hypotheses. Do not treat attack rows as independent refits.
12. Ablation: no quantum features, no classical features, no disagreement, no canaries, no uncertainty, binary detection only, no attribution-guided action, no calibration, integrity-only, matched classical fusion, benign noise, fixed vs adaptive combined.
13. Reproducibility: deterministic code, exact configurations, source hashes (in repository/supplement ONLY), complete event outcomes, seed-wise metrics, clean-environment numerical checks. Present main manuscript as a research paper, NOT a project log.

## Stop conditions
Stop and report rather than embellish when simulator differs from Qiskit, attacks are too weak for success-only inference, test/calibration overlap occurs, any comparator has different information or thresholds, any attack family leaks its ID into features, or a requested effect has inadequate confidence precision.

## Key sources
- Nowmi et al., IEEE S&P 2026 SoK on QML adversarial robustness: https://ieeexplore.ieee.org/abstract/document/11573597
- QML adversarial attacks review (2026): https://link.springer.com/article/10.1007/s10462-026-11578-7
- Tramer et al., adaptive-attack testing, NeurIPS 2020: https://proceedings.neurips.cc/paper/2020/hash/11f38f8ecd71867b42433548d1078e38-Abstract.html
- Conformal Risk Control, ICLR 2024: https://proceedings.iclr.cc/paper_files/paper/2024/hash/f3549ef9b5ff520a7e41ff3cc306ab2b-Abstract-Conference.html
- UNSW-NB15: https://research.unsw.edu.au/projects/unsw-nb15-dataset
- ToN-IoT: https://research.unsw.edu.au/projects/toniot-datasets
