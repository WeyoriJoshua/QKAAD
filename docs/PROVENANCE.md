# Audit provenance and SHA-256 checksums

Run `python scripts/verify_release.py` from this repository root. The canonical machine-readable paths and hashes are in [`PROVENANCE.json`](PROVENANCE.json).

Phase 2 source archive SHA-256: `fff82cd620815cbfb107e70796ea9110e19312997d5c921590ff5d684f0e4d2a`
Phase 3 verified archive SHA-256: `bcb48ff07559bb30e244bbeb8877acdd876ecb7de04d7e9d7ce789544b573517`
Corrected Phase 4 archive SHA-256: `2f050b7e25ed2c9af97a687b4dbbbd4185634ae520137a75d36d6dbfd1dae566`
Phase 4 corrected analysis code SHA-256: `dd32f25fa10960066ba4ffa981ee19f73609d42541aaa2f5f4386002189d229e`
Data source SHA-256 (original WDBC source): `0a924b352d985cd26e8e644e5b11d0a6ad81821910d96b58e461d0cc172fd299`.

The Phase 2 ZIP contains Windows separator member names. Archive-member normalization is handled by the corrected Phase 3/4 analysis scripts; keep the archive byte-identical to preserve the published hash.

The corrected Phase 4 source SHA is the one recorded in `phase4_provenance.json`. The old invalid Phase 4 data and the associated readout bug should not enter final publication tables. The audit table `analysis/phase4_audit/` contains the corrected five-seed summaries.
