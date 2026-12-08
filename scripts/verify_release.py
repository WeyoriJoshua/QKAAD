#!/usr/bin/env python3
"""QKAAD manuscript release: check integrity, archive counts, and provenance.

Usage: python scripts/verify_release.py [--root PATH]
Only stdlib modules needed; does not claim full re-execution of quantum training.
"""
import argparse, csv, hashlib, json, zipfile, sys
from pathlib import Path

def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):
            h.update(chunk)
    return h.hexdigest()

def check(ok, what):
    print(('PASS' if ok else 'FAIL')+' '+what)
    if not ok: raise AssertionError(what)

def main(root):
    prov=json.loads((root/'docs/PROVENANCE.json').read_text(encoding='utf-8'))
    for item in prov['frozen_archives']:
        path=root/item['path']
        check(path.is_file(), f'{item["path"]} exists')
        check(path.stat().st_size==item['bytes'], f'{item["path"]} size')
        check(digest(path)==item['sha256'], f'{item["path"]} SHA-256')
        check(zipfile.is_zipfile(path), f'{item["path"]} is ZIP')
    for name,expected in prov['scripts'].items():
        check(digest(root/name)==expected,f'{name} SHA-256')
    with zipfile.ZipFile(root/'artifacts/phase2_complete_120.zip') as z:
        files=[v.replace('\\','/') for v in z.namelist()]
        done=[v for v in files if v.startswith('runs/') and v.endswith('/DONE.json')]
        keys=set(v.split('/')[1] for v in done)
        check(len(keys)==120,'120 unique Phase 2 model DONE markers')
        check(len(done)==120,'no duplicate Phase 2 DONE markers')
    with zipfile.ZipFile(root/'artifacts/phase3_verified.zip') as z:
        check('provenance.json' in z.namelist(),'Phase 3 provenance')
        metadata=json.loads(z.read('provenance.json'))
        check(metadata['input_archive_sha256']==prov['frozen_archives'][0]['sha256'],'Phase 3 source points to Phase 2 hash')
        check(metadata['runs']==120,'Phase 3 covers 120 configurations')
        with z.open('all_recomputed_detector_rows.csv') as f:
            count=sum(1 for _ in f)-1
        check(count==7680,'Phase 3 has 7680 detector rows')
    with zipfile.ZipFile(root/'artifacts/phase4_corrected.zip') as z:
        metadata=json.loads(z.read('phase4_provenance.json'))
        check(metadata['original_results_archive_sha256']==prov['frozen_archives'][0]['sha256'],'Phase 4 Phase 2 provenance')
        check(metadata['phase3_zip_sha256']==prov['frozen_archives'][1]['sha256'],'Phase 4 Phase 3 provenance')
        check(metadata.get('phase4_protocol_revision')=='v2_qiskit_vqc_default_integer_modulo_two_readout','Phase 4 corrected integer-mod-2 readout')
        check(metadata.get('analysis_script_sha256')==prov['scripts']['experiments/phase4_independent_calibration_paired_attacks_corrected.py'],'Phase 4 source verified')
        done=[x for x in z.namelist() if x.replace('\\','/').startswith('by_run/') and x.endswith('COMPLETE.json')]
        check(len(done)==15,'Phase 4 has 15 COMPLETE run markers')
        with z.open('phase4_detector_metrics_all.csv') as f:
            count=sum(1 for _ in f)-1
        check(count==1440,'Phase 4 has 1440 detector rows')
    check(prov.get('invalid_phase4_v1_excluded') is True,'invalid Phase 4 v1 excluded by manifest')
    print('PASS QKAAD frozen research artifact audit. Not a substitute for full rerun.')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    a=parser.parse_args()
    try: main(a.root.resolve())
    except (AssertionError, OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        print('FAILED:',exc,file=sys.stderr);sys.exit(1)
