# Verified QKAAD artifact provenance (December 2026)

Three local frozen research archives were independently audited against their recorded manifests. The complete file-level machine-readable `docs/PROVENANCE.json` will be added when the source/results release bundle is pushed to this branch.

| Archived artifact | SHA-256 |
|---|---|
| Phase 2 complete 120 runs (`phase2_complete_120.zip`) | `fff82cd620815cbfb107e70796ea9110e19312997d5c921590ff5d684f0e4d2a` |
| Phase 3 locally verified (`phase3_verified.zip`) | `bcb48ff07559bb30e244bbeb8877acdd876ecb7de04d7e9d7ce789544b573517` |
| Phase 4 corrected (`phase4_corrected.zip`) | `2f050b7e25ed2c9af97a687b4dbbbd4185634ae520137a75d36d6dbfd1dae566` |

Original WDBC source-data SHA-256: `0a924b352d985cd26e8e644e5b11d0a6ad81821910d96b58e461d0cc172fd299`.

**Expected audit checks:** 120 unique Phase 2 `DONE.json` markers, 7,680 Phase 3 recomputed detector records, 15 corrected Phase 4 completion markers and 1,440 Phase 4 detector-result records. The corrected Phase 4 program SHA-256 is `dd32f25fa10960066ba4ffa981ee19f73609d42541aaa2f5f4386002189d229e`.

This manifest does not imply that Phase 4 uses the original 1,024-shot VQC inference, and does not certify a fresh third-party clean-environment reproduction. Do **not** publish uncorrected Phase 4 output as valid findings.
