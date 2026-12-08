# QKAAD Reviewer 2 — reproducible release plan

This branch prepares the research-code and numerical-artifact release for manuscript 7559033. The existing `main` branch reference implementation remains unchanged until review.

## Validated evidence inventory

| Study phase | Experimental scope | Integrity status |
|---|---|---|
| Phase 2 | Five seeds × four qubit counts (2,4,6,8) × three ansatz repetitions × two ansätze = **120 runs** | Audit reports 120 valid configurations; nominal COBYLA cap 200, though some optimizers terminate earlier |
| Phase 3 | Retune quantum and classical anomaly kernels; replay archived attacks over 120 configurations | 7,680 detector records; maximum difference from original measured detector metrics **1.78 × 10⁻¹⁵** |
| Phase 4, **corrected** | Three selected four-qubit architectures × five seeds = **15 runs** | Independent validation tuning/calibration; 1,440 detector rows; corrected Qiskit binary outcome readout |

**Not eligible for publication:** the original uncorrected Phase 4 data using Hamming-weight parity. The corrected Phase 4 implementation uses Qiskit VQC integer outcome modulo 2.

## Release acceptance gates

1. Publish exact source scripts and versioned dependency requirements, not just pseudocode or notebooks.
2. Publish the three frozen ZIPs and SHA-256 manifest, preferably as immutable GitHub release assets (or versioned repository files).
3. Publish Phase 2–4 summary tables, four-qubit paired-attack summaries, and figures.
4. Supply working commands for provenance verification, Phase 3 replay, and Phase 4 corrected preflight/smoke/full analysis.
5. Verify from a clean environment and capture OS, Python, Qiskit, Qiskit Machine Learning and package versions.
6. Review personal identifiers, machine-specific paths, third-party permissions and rights-holder-approved software license.
7. Create a tagged GitHub release; link a Zenodo DOI only after it actually exists.

## Scientific boundaries

The quantum fidelity anomaly detector has **not** shown consistent superiority over matched RBF. The attacks are randomized classical feature-space perturbations, not quantum-generated adversarial algorithms. Phase 4 uses a 30-case common-clean-correct sample and 12 attack queries, and its exact-statevector inference is not equivalent to the 1,024-shot Phase 2 model.

Do not describe the repository as a complete independent reproduction until the frozen inputs and execution tests above are publicly available.
