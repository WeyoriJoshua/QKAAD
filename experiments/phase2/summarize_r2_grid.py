#!/usr/bin/env python3
"""Summarize completed QKAAD Reviewer 2 grid runs without pooling non-independent records.

Uses 5 independent data/initialization seeds as replication units.  Reports
partial-grid records as exploratory only and labels final n=5 cells.  No claim
of hypothesis-test significance or general quantum benefit is made.
"""
import argparse,csv,math,statistics,json
from collections import defaultdict
from pathlib import Path
from audit_r2_grid import SEEDS,QUBITS,DEPTHS,ANSATZE,BUDGETS,REFERENCES,inspect_run


def read_csv(p):
    with p.open(newline='',encoding='utf-8') as f: return list(csv.DictReader(f))


def writerows(path,rows,fields):
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fields);w.writeheader();w.writerows(rows)


def aggregate_seed_values(rec):
    values=list(rec.values())
    return {'seed_n':len(values),'mean':statistics.mean(values) if values else math.nan,
        'sample_sd':statistics.stdev(values) if len(values)>1 else math.nan,
        'complete_five_seed_cell':len(values)==len(SEEDS)}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',required=True,help='directory containing runs/')
    ap.add_argument('--epsilon',type=float,default=.05)
    args=ap.parse_args()
    root=Path(args.output)
    rep=root/'summary_reports';rep.mkdir(parents=True,exist_ok=True)
    accuracies=defaultdict(dict)
    detector=defaultdict(dict)
    attacks=defaultdict(dict)
    retained=[]
    for n in QUBITS:
        for depth in DEPTHS:
            for ansatz in ANSATZE:
                for seed in SEEDS:
                    rd=root/'runs'/f'seed{seed}_q{n}_depth{depth}_{ansatz}'
                    status,reason,done=inspect_run(rd,seed,n,depth,ansatz,200)
                    if status!='valid':continue
                    retained.append(rd.name)
                    checkpoints=read_csv(rd/'iteration_budget_comparison.csv')
                    for r in checkpoints:
                        budget=int(r['budget'])
                        for metric in ('training_accuracy','validation_accuracy','validation_balanced_accuracy',
                                       'test_accuracy_descriptive_not_selection','test_balanced_accuracy_descriptive_not_selection',
                                       'best_training_loss'):
                            accuracies[(n,depth,ansatz,budget,metric)][seed]=float(r[metric])
                    chosen=done['selected_budget_on_clean_validation_only']
                    for r in read_csv(rd/'matched_attack_detection_by_reference.csv'):
                        if int(r['optimization_budget'])!=chosen or abs(float(r['epsilon'])-args.epsilon)>1e-9:continue
                        refs=int(r['reference_n']);kind=r['kernel']
                        for metric in ('matched_auc','matched_average_precision','paired_concordance',
                                      'matched_clean_fpr','attack_recall','mean_score_change'):
                            detector[(n,depth,ansatz,refs,kind,metric)][seed]=float(r[metric])
                        if refs==20 and kind=='quantum':
                            attacks[(n,depth,ansatz)][seed]=(int(r['n_successful_attacks']),int(r['n_pairs']))
    acc=[]
    for (n,d,a,b,m),byseed in sorted(accuracies.items()):
        acc.append(dict(qubits=n,depth=d,ansatz=a,budget=b,metric=m,**aggregate_seed_values(byseed)))
    det=[]
    for (n,d,a,refs,kind,m),byseed in sorted(detector.items()):
        det.append(dict(qubits=n,depth=d,ansatz=a,reference_n=refs,kernel=kind,epsilon=args.epsilon,
                        metric=m,**aggregate_seed_values(byseed)))
    asr=[]
    for (n,d,a),byseed in sorted(attacks.items()):
        eligible=sum(count for success,count in byseed.values())
        successes=sum(success for success,count in byseed.values())
        asr.append(dict(qubits=n,depth=d,ansatz=a,epsilon=args.epsilon,seed_n=len(byseed),
                        successes=successes,eligible_cases=eligible,
                        pooled_success_rate=successes/eligible if eligible else math.nan,
                        complete_five_seed_cell=len(byseed)==len(SEEDS)))
    writerows(rep/'checkpoint_accuracy_by_budget.csv',acc,
              ['qubits','depth','ansatz','budget','metric','seed_n','mean','sample_sd','complete_five_seed_cell'])
    writerows(rep/'selected_checkpoint_detector_reference.csv',det,
              ['qubits','depth','ansatz','reference_n','kernel','epsilon','metric',
               'seed_n','mean','sample_sd','complete_five_seed_cell'])
    writerows(rep/'selected_checkpoint_attack_success.csv',asr,
              ['qubits','depth','ansatz','epsilon','seed_n','successes','eligible_cases',
               'pooled_success_rate','complete_five_seed_cell'])
    status={'completed_valid_runs':len(retained),'required':120,
            'completed_five_seed_architectures':len(set((r['qubits'],r['depth'],r['ansatz'])
                        for r in asr if r['complete_five_seed_cell'])),
            'matched_detection_epsilon':args.epsilon,
            'note':'Five-seed cells reflect independent seed-level means and sample SD, not independent attack events.',
            'incomplete_cells_for_exploration_only':True,
            'remaining_selection_dependency': 'Model checkpoint uses entire clean validation set, which also contains threshold-calibration half. State this limitation.'}
    (rep/'summary_status.json').write_text(json.dumps(status,indent=2),encoding='utf-8')
    print('Results synthesized:',json.dumps(status,indent=2))
    print('Outputs:',rep)

if __name__=='__main__':main()
