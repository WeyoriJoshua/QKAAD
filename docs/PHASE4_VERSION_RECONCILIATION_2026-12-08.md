# Phase 4 version reconciliation — 2026-12-08

## Scope and disposition

This audit compares **(A) user-uploaded full-replay Phase 4 CSVs and provenance**, supplied in the manuscript review conversation, with **(B) the SHA-verified frozen GitHub revision release** at `results/phase4_corrected/`. The comparison is an audit of recorded artifacts; the uploaded CSVs were not committed to the repository. The authoritative publication candidate is the frozen release **B**. A subsequent exact-source fresh-environment replay has now reproduced its four tested CSV tables within numeric tolerance.

**Conclusion: A and B are distinct experimental outputs, despite matching dataset/Phase 2/Phase 3 archive hashes and identical nominal phase dimensions. They must not be pooled or described as exact reproductions.** The exact code difference responsible has not been proven; a binary-readout correction is a plausible explanation because B specifies the Qiskit default integer outcome modulo 2 and A's provenance lacks that declaration. A source diff of the script that generated A is required to attribute causality.

## Provenance evidence

| Field | Uploaded full replay (A) | Frozen release (B) |
|---|---|---|
| Original Phase 2 archive SHA-256 | `fff82cd620815cbfb107e70796ea9110e19312997d5c921590ff5d684f0e4d2a` | Same |
| Phase 3 archive SHA-256 | `bcb48ff07559bb30e244bbeb8877acdd876ecb7de04d7e9d7ce789544b573517` | Same |
| WDBC source SHA-256 | `0a924b352d985cd26e8e644e5b11d0a6ad81821910d96b58e461d0cc172fd299` | Same |
| Phase 4 analysis-script SHA-256 | `c68d0fcda37f3a4d2648cb3746d31037f3ee38cd3a8577563ba91bb29166aaff` | `dd32f25fa10960066ba4ffa981ee19f73609d42541aaa2f5f4386002189d229e` |
| Binary classifier readout declaration | Not recorded in uploaded provenance | `v2_qiskit_vqc_default_integer_modulo_two_readout` |
| Seeds / cells / epsilon levels | 5 / 3 / 4 | 5 / 3 / 4 |
| Detector metric rows | 1,440 | 1,440 |
| Per-architecture-and-epsilon attack summary rows | 12 | 12 |

The checked-out source file was independently hashed in PowerShell by the author and matched **B**. `scripts/verify_release.py` subsequently passed all frozen archive/source/count/provenance checks at commit `04cbb66`. The uploaded replay's `c68d...` analysis script is not the released `dd32...` script.

## Numerical comparison

Values below are descriptive averages across corresponding published rows; there is no assumption that the cohorts are identical.

| Quantity | A: uploaded replay | B: frozen release |
|---|---:|---:|
| Mean eligible clean-correct cohort per architecture/epsilon | 28.0 | 30.0 |
| Mean success rate, 40-call policy, across 12 architecture/epsilon summary rows | 50.508% | 22.944% |
| Mean success rate, max-200 policy, across 12 rows | 50.715% | 8.222% |
| Mean exact test accuracy, 40-call policy, 15 models | 45.906% | 75.965% |
| Mean exact test accuracy, max-200 policy, 15 models | 43.743% | 82.573% |
| Mean exact test accuracy, tuning-selected policy, 15 models | 45.906% | 80.526% |
| Mean attempted-attack AUROC, quantum detector, 720 rows | 0.520289 | 0.525921 |
| Mean attempted-attack AUROC, classical RBF detector, 720 rows | 0.522822 | 0.528682 |

**Concrete matched-key example:** Four qubits, depth/repetitions 1, EfficientSU2, `epsilon=0.05`: A records 40-call success `0.6697493734`, max-200 `0.5801253133`, mean eligible `27.4`; B records `0.26`, `0.02`, and `30.0`, respectively.

These differences are too large to treat as normal floating-point tolerance or shot variability. The classifier and cohort disagreement particularly affect attack-success interpretation. Both sets, considered separately, still show no quantum detector superiority on the descriptive mean attempted-attack AUROC metric.

## Implications and boundaries

1. **Do not overwrite or alter B's frozen archives or source hashes.** The historical uploaded output A should be segregated as noncanonical until its producing script is identified.
2. **Distinguish the two replays:** the earlier uploaded A run does not reproduce B, but the subsequent exact-source canonical full run **does reproduce B** under the tested keyed CSV comparisons.
3. Preserve the corrected integer-modulo-two readout and the release's clean calibration / paired-attack protocol when preparing manuscript results.
4. The corrected release B still does **not** show a quantum-over-classical anomaly detection advantage. Quantitatively, its quantum AUROC is slightly lower than RBF on the aggregate reported above.
5. The study evaluates **classical randomized attacks on VQCs**, not quantum-generated adversarial attacks or a physical quantum computer.

## Exact-release replay and reconciliation procedure (Windows PowerShell)

From the synchronized revision branch and a known clean Python 3.11 environment:

```powershell
git pull --ff-only origin reviewer2-reproducibility-2026-12
git status --short

# Canonical source identity must be checked before the run.
$script = 'experiments\phase4_independent_calibration_paired_attacks_corrected.py'
$expected = 'DD32F25FA10960066BA4FFA981EE19F73609D42541AAA2F5F4386002189D229E'
$observed = (Get-FileHash $script -Algorithm SHA256).Hash
if ($observed -ne $expected) { throw "Phase 4 source mismatch: $observed" }

& $python scripts\verify_release.py
if ($LASTEXITCODE -ne 0) { throw 'Frozen release verification failed' }

$output = Join-Path $env:TEMP 'qkaad_phase4_canonical_exact_replay'
if (Test-Path $output) { throw 'Choose a fresh output directory to preserve earlier evidence' }
& $python $script `
  --archive artifacts\phase2_complete_120.zip `
  --phase3 artifacts\phase3_verified.zip `
  --output $output
if ($LASTEXITCODE -ne 0) { throw 'Canonical Phase 4 replay failed' }

# Compare provenance identity first.
$provenance = Get-Content (Join-Path $output 'phase4_provenance.json') -Raw | ConvertFrom-Json
if ($provenance.analysis_script_sha256.ToUpperInvariant() -ne $expected) {
    throw "Replay provenance does not match canonical script"
}
```

Next, compare the replayed and frozen result CSVs **by explicit join keys**, preserving undefined metrics as missing values: attack summary keys `qubits,depth,ansatz,epsilon`; detector rows `run_key,seed,checkpoint,epsilon,reference_n,kernel`; classification rows `run_key,seed,checkpoint`. Check row/key equivalence, missingness equivalence and numeric absolute differences, and document the comparison tolerance. Do not substitute a SHA-256 file hash equality requirement for numeric comparisons when serialization differences are possible.

## Subsequent exact-source canonical reproduction (author-supplied transcript, 2026-12-08)

The author verified the current Phase 4 script against the frozen source hash `dd32f25fa10960066ba4ffa981ee19f73609d42541aaa2f5f4386002189d229e`, executed all 15 model–seed configurations using the canonical source, and ran a keyed comparison of newly generated CSVs against `results/phase4_corrected/`. The comparison script used `math.isclose` with `rel_tol=1e-9` and `abs_tol=1e-10` and accepted matched NaN values. Reported results:

| CSV | Compared rows | Max numeric difference | Result |
|---|---:|---:|---|
| `phase4_five_seed_attack_summary.csv` | 12 | `0.000e+00` | PASS |
| `phase4_five_seed_detector_summary.csv` | 288 | `1.110e-16` | PASS |
| `phase4_independent_checkpoint_classification.csv` | 45 | `1.110e-16` | PASS |
| `phase4_detector_metrics_all.csv` | 1,440 | `8.327e-17` | PASS |

**Total compared: 1,785 rows; all four tests passed.** This resolves the **canonical-release numerical reproduction** acceptance criterion. It does not identify the source-code change that generated historical A; A remains noncanonical. This is author-reported local reproducibility, not independent off-machine reproduction or proof of quantum advantage.

## Acceptance status

- Frozen artifact integrity: **PASS**
- Fresh-environment full canonical Phase 4 execution: **PASS**
- Canonical exact-script replay vs published B results (four keyed CSVs): **PASS — 1,785 rows**
- Earlier uploaded A vs B: **not equivalent; retain as historical noncanonical evidence**
- Root cause of A/B discrepancy: **unconfirmed without archived A source**
- Independent off-machine reproduction / immutable release DOI: **not completed**

Do not alter the frozen research archives or conflate historical A with the newly verified canonical replay.
