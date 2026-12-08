#!/usr/bin/env python3
"""Audit QKAAD Reviewer 2 architecture-grid results before resuming.

Read-only by default.  `--quarantine` MOVES incomplete and incorrectly
marked-done directories into a timestamped sibling folder; it never deletes
research outputs.  No Python packages besides the standard library required.
"""
from __future__ import annotations
import argparse
import csv
import datetime as dt
import hashlib
import json
import re
import shutil
from collections import Counter
from pathlib import Path

SEEDS=(123,321,456,789,2026)
QUBITS=(2,4,6,8)
DEPTHS=(1,2,3)
ANSATZE=('RealAmplitudes','EfficientSU2')
BUDGETS=(40,80,100,200)
REFERENCES=(20,50,100,200)
EPSILONS=(0.01,0.03,0.05,0.10)
ORIGINAL_SHA='0a924b352d985cd26e8e644e5b11d0a6ad81821910d96b58e461d0cc172fd299'


def inspect_run(folder: Path, seed: int, n: int, depth: int, ansatz: str, min_budget: int):
    if not folder.exists():
        return 'missing','no run directory',None
    done=folder/'DONE.json'
    if not done.is_file():
        return 'incomplete','no DONE.json',None
    try:
        d=json.loads(done.read_text(encoding='utf-8'))
        cfg=json.loads((folder/'configuration.json').read_text(encoding='utf-8'))
    except (OSError,ValueError) as exc:
        return 'invalid_metadata',f'invalid JSON or missing config: {exc}',None
    if d.get('complete') is not True:
        return 'invalid_metadata','DONE.json complete is not true',d
    expected={'seed':seed,'qubits':n,'depth':depth,'ansatz':ansatz}
    for name,value in expected.items():
        if d.get(name)!=value or cfg.get(name)!=value:
            return 'invalid_metadata',f'{name} mismatch',d
    if d.get('data_sha256')!=ORIGINAL_SHA or cfg.get('data_sha256')!=ORIGINAL_SHA:
        return 'invalid_metadata','source SHA256 mismatch',d
    if not isinstance(d.get('objective_budget_max'),int) or d['objective_budget_max']<min_budget:
        return 'short_cap',f"objective budget cap={d.get('objective_budget_max')}; need {min_budget}",d
    if cfg.get('objective_budget_max')!=d.get('objective_budget_max'):
        return 'invalid_metadata','config and DONE budget caps disagree',d
    num=d.get('optimizer_evaluations_observed')
    if not isinstance(num,int) or num<1 or num>d['objective_budget_max']:
        return 'invalid_metadata','invalid observed optimizer evaluations',d
    filenames=['iteration_budget_comparison.csv','per_iteration_training_curve.csv',
        'objective_snapshots.npz','matched_attack_detection_by_reference.csv',
        'kernel_validation_tuning.json','initial_weights.npy','objective_curve.png','accuracy_curve.png']
    absent=[f for f in filenames if not (folder/f).is_file() or (folder/f).stat().st_size==0]
    if absent:
        return 'incomplete_output',f"missing/empty: {', '.join(absent)}",d
    for budget in BUDGETS:
        if not (folder/f'checkpoint_budget_{budget}.npy').is_file():
            return 'incomplete_output',f'missing checkpoint_budget_{budget}.npy',d
    try:
        with (folder/'iteration_budget_comparison.csv').open(newline='',encoding='utf-8') as fh:
            rows=list(csv.DictReader(fh))
        got={int(row['budget']) for row in rows}
        if got!=set(BUDGETS):
            return 'incomplete_output',f'checkpoint budgets {sorted(got)} do not equal {BUDGETS}',d
        with (folder/'per_iteration_training_curve.csv').open(newline='',encoding='utf-8') as fh:
            curve=list(csv.DictReader(fh))
        if len(curve)!=num:
            return 'incomplete_output',f'curve rows {len(curve)} vs optimizer evaluations {num}',d
        with (folder/'matched_attack_detection_by_reference.csv').open(newline='',encoding='utf-8') as fh:
            detections=list(csv.DictReader(fh))
        selected=d.get('selected_budget_on_clean_validation_only')
        compared={40,int(selected)}
        expected_detections=len(compared)*len(EPSILONS)*len(REFERENCES)*2
        if len(detections)!=expected_detections:
            return 'incomplete_output',f'detection rows {len(detections)} expected {expected_detections}',d
        for r in detections:
            if int(r['reference_n']) not in REFERENCES or r['kernel'] not in ('quantum','rbf'):
                return 'incomplete_output','invalid reference-count/detector fields',d
        for b in compared:
            for epsilon in EPSILONS:
                if not (folder/f'budget{b}_eps{epsilon}_attack_arrays.npz').is_file():
                    return 'incomplete_output',f'missing attack arrays budget {b} eps={epsilon}',d
    except (KeyError,ValueError,OSError,TypeError) as exc:
        return 'incomplete_output',f'CSV or result-file parse failed: {exc}',d
    return 'valid',f'cap {d["objective_budget_max"]}, observed {num}, {len(detections)} detector rows',d


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',required=True,help='experiment result root containing runs/ subdirectory')
    ap.add_argument('--quarantine',action='store_true',help='preserve+move invalid run directories so reruns cannot skip them')
    ap.add_argument('--min-budget',type=int,default=200)
    ap.add_argument('--report-dir',default=None)
    args=ap.parse_args()
    out=Path(args.output).resolve()
    runs=out/'runs'
    report=Path(args.report_dir).resolve() if args.report_dir else out/'audit_reports'
    report.mkdir(parents=True,exist_ok=True)
    stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    quarantine_root=out/f'_quarantined_nonfinal_{stamp}'
    records=[]
    for n in QUBITS:
        for seed in SEEDS:
            for depth in DEPTHS:
                for ansatz in ANSATZE:
                    key=f'seed{seed}_q{n}_depth{depth}_{ansatz}'
                    folder=runs/key
                    status,reason,meta=inspect_run(folder,seed,n,depth,ansatz,args.min_budget)
                    record={'run_key':key,'qubits':n,'seed':seed,'depth':depth,'ansatz':ansatz,
                            'status':status,'reason':reason,
                            'observed_evals':meta.get('optimizer_evaluations_observed','') if meta else '',
                            'cap':meta.get('objective_budget_max','') if meta else '',
                            'quarantined_path':''}
                    if args.quarantine and status not in ('valid','missing') and folder.exists():
                        quarantine_root.mkdir(parents=True,exist_ok=True)
                        dest=quarantine_root/key
                        if dest.exists():
                            raise RuntimeError(f'Quarantine collision: {dest}')
                        shutil.move(str(folder),str(dest))
                        record['quarantined_path']=str(dest)
                        record['reason']+='; moved to quarantine (preserved)'
                    records.append(record)
    fields=list(records[0])
    csvpath=report/'grid_audit.csv'
    with csvpath.open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(records)
    counts=Counter(r['status'] for r in records)
    summary={'required':len(records),'valid':counts['valid'],
             'needs_execution':len(records)-counts['valid'],
             'by_status':dict(counts),'source_expected_sha256':ORIGINAL_SHA,
             'min_objective_budget_cap':args.min_budget,
             'quarantine_enabled':args.quarantine,'quarantine_location':str(quarantine_root) if quarantine_root.exists() else None,
             'per_qubit':{str(n):{'valid':sum(r['status']=='valid' and r['qubits']==n for r in records),
                 'remaining':sum(r['status']!='valid' and r['qubits']==n for r in records)} for n in QUBITS}}
    (report/'grid_status.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    pending=[r['run_key'] for r in records if r['status']!='valid']
    (report/'pending_runs.txt').write_text('\n'.join(pending)+'\n' if pending else '',encoding='utf-8')
    print('AUDIT RESULTS:',json.dumps(summary,indent=2),flush=True)
    print('Detailed report:',csvpath,flush=True)
    if args.quarantine and quarantine_root.exists():
        print('Preserved incomplete or short-budget folders at:',quarantine_root,flush=True)


if __name__=='__main__':main()
