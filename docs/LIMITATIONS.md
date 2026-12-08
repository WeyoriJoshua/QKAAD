# Interpretation and publication limitations

- The adversarial perturbations are **classical** randomized, query-limited modifications of normalized PCA features. They are **not quantum-generated attacks** and not established as clinically feasible input changes.
- Training and kernel evaluations use **classical simulation**. No claims of quantum hardware advantage, production readiness, or therapeutic/diagnostic utility are supported.
- The Phase 2/3 pipeline used a full-validation-selected VQC checkpoint, which overlaps detector calibration data. The corrected independence protocol was evaluated only for the **15 Phase 4 four-qubit model–seed configurations**.
- The Phase 4 attack protocol is fixed at 12 candidate directions per sample; stronger adaptive white-box attacks were **not** evaluated. The 30-case common-correct cohort may be class-imbalanced and is conditional, not a population-wide performance guarantee.
- Phase 4 statevector results are a deterministic *sensitivity analysis*, not a direct replacement for the original 1,024-shot VQC observations.
- An optimizer cap of 200 does not imply it reached 200 calls. Report actual termination counts and do not invent missing checkpoint scores.
- Quantum scaling parameters often selected the bottom of the initial search grid (0.25). Phase 3 expands the search below 0.25 but **does not demonstrate a quantum detector advantage**.
- There are five seeds per architecture. Confidence intervals are exploratory and mostly unadjusted for multiplicity; seed-to-seed variation is not independent replication of study populations.
- The first (uncorrected) Phase 4 code accidentally used Hamming-weight parity for binary readout; its results are **scientifically invalid and excluded** from this release. The corrected script uses Qiskit integer outcome modulo two and validates accuracy against the archived 1,024-shot reference.
- Before an archival journal DOI claim, independently reproduce these steps in a clean installation, select the rights-holder-approved software license, create an immutable GitHub release and optionally link Zenodo.
