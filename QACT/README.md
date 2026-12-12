# Q-ACT — Independent cross-layer adversarial-security research

**Working title:** Beyond Input Perturbations: A Paired Cross-Layer Benchmark of Attack Attribution and Risk-Calibrated Defense for Variational Quantum Classifiers.

**Research status:** Design and development scaffolding (12 December 2026). This is a NEW study, not QKAAD's publication results and not yet a validated Q-ACT paper.

**Local Windows research root:** `E:\PHD\CYBERSECURITY\QACT_Cross_Layer_Research_2026`.
**Branch:** `qact-cross-layer-security-2026-12` in this repository. Work ONLY under `QACT/`; do not alter QKAAD's submitted numerical-release branch.

The comprehensive research package (supplied separately in the ChatGPT session) contains:
- A full prespecified methods protocol and 30-row reviewer-prevention matrix;
- A machine-readable design, execution gates, statistical analysis and ablation plans;
- Existing *development-only* pilot code and a tested metric/partition utility;
- Windows setup, separate experimental output folders, and paper/supplement placeholders.

The central research question is whether attacks on classical inputs, VQC parameters/gates/readout, and combinations can be distinguished under realistic defender observability and mitigated at matched clean false-positive rates and clean coverage.

## Must-pass gates
- G0: independent Qiskit equivalence and split-leakage tests.
- G1: strong verified attacks with declared success denominators and paired 2x2 cases.
- G2: equal-information classical/quantum controls, clean-only calibration, held-out attack-family attribution.
- G3: detector-aware attacks; risk/coverage/latency analysis; independent domain validation.
- G4: full per-seed statistical evidence, clean-environment reproduction, public artifact provenance.

Never attribute quantum-specific benefit to a trusted cryptographic integrity hash. Never call a gate/parameter editing simulator an attack on physical quantum hardware. Avoid original QKAAD reviewer issues: weak optimizer, fixed unmatched RBF, only 20 references, biased comparison populations, false convergence claims, test-selected thresholds, and absent artifacts.

**Related work:** https://github.com/WeyoriJoshua/QKAAD/tree/reviewer2-reproducibility-2026-12 (unpublished distinct QKAAD manuscript). Follow publication ethics for overlapping software/dataset use.
