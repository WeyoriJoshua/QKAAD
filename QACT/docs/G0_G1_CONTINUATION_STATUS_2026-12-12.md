# Q-ACT G0/G1 continuation status — 12 December 2026

**Status: engineering development, NOT manuscript evidence.** This file records the current research continuation without modifying the separately submitted QKAAD study.

## Verified pre-existing branch and ZIP

At initial inspection, `qact-cross-layer-security-2026-12` was three commits ahead of `main` with three QACT files. Both uploaded v0.2 archives had the same SHA-256: `a9927f0f3c0d180768bdc6305fa3bfcb0425f074b5bbeadd66ec484102f0f599` (29 archive entries).

## Audit and new local work

- Existing v0.2 code is a **custom RY/CX statevector pilot**, not the preregistered Qiskit `RealAmplitudes`/`EfficientSU2` grid.
- Original candidate selection accepts ground-truth labels and is not a label-unaware black-box attack; the old development pilot was preserved unchanged, not promoted to results.
- New G0 gate-by-gate NumPy parity checked 36 cases spanning 2, 4, 6, and 8 qubits and depths 1, 2, and 3. Maximum errors: feature amplitude `6.9561e-15` (global-phase aligned) and classifier probability `5.4401e-15`. **G0 remains PARTIAL**: independent Qiskit parity did not run because Qiskit is not installed in the current sandbox.
- New local code implements official Qiskit circuit construction, exact statevector classification, genuine optimization histories/checkpoint selection, and matched-PCA classical learner scaffolds. These Qiskit-specific additions were not executed in the current sandbox.
- New local G1 development utilities remove test-label access from candidate generation, constrain perturbations in training-scaled original feature space, log query budgets, and simulate paired parameter, one-CX gate, and readout-inversion edits.
- A development smoke and expanded WDBC grid at seed 101 generated 2,160 paired development rows (40 eligible cases × 2 oracle modes × 3 epsilons × 3 budgets × 3 circuit surfaces). **These are not confirmatory findings.**
- Current tests: 24 collected, 21 passed, 3 Qiskit-dependent tests skipped. G0 and G1 are not accepted as completed publication gates.

## Remaining blockers

1. Execute independent Qiskit custom-circuit parity and official RealAmplitudes/EfficientSU2 vectorized-vs-Statevector checks on Windows Python 3.11.
2. Verify strong plausible input attacks, benign/shot-noise controls, complete parameter/gate/readout tamper models and frozen same-case 2×2 attack evaluation.
3. Build equal-information classical/quantum detection and attribution models with held-out algorithm families (G2).
4. Evaluate matched clean-coverage defense, detector-aware adaptive attacks, UBR and runtime/shot costs (G3).
5. Complete independent cybersecurity-domain confirmation, multi-seed inference, immutable artifacts and manuscript (G4).

The complete reviewed v0.3 local scaffold, Windows PowerShell setup/synchronization scripts, audit report and development-only results remain in the separately downloadable project package. Do **not** interpret this audit note as proof that the full local scaffold has been synchronized to GitHub. Synchronize reviewed files to `QACT/` on this branch only; preserve any existing differing files as explicit conflicts. No `main` or QKAAD reviewer-reproducibility branch changes are authorized.
