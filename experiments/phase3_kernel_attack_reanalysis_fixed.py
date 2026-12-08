#!/usr/bin/env python3
"""QKAAD Reviewer 2: archive-only fidelity-kernel boundary and successful-attack audit.

No retraining, attacks, or Qiskit installation required. Reproduces the exact
one-repetition full-entanglement Qiskit ZZFeatureMap fidelity kernel in NumPy.
Fidelity implementation is checked numerically against the saved 120-run alignment
records and original detector metrics before any expanded-grid claims are made.

Inputs: QKAAD_R2_Complete_120_Results.zip and scikit-learn WDBC dataset.
Output: provenance, cleaned metrics, paired kernel comparisons, five-seed summaries.
Do NOT describe successful-only ROC-AUC when no successful attacks occurred.
Do NOT claim full calibration independence: saved checkpoint selection used all val.
"""
from __future__ import annotations
import argparse, hashlib, io, json, os, zipfile, re
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler
from sklearn.decomposition import PCA
from sklearn.metrics import roc_auc_score, average_precision_score
from sklearn.metrics.pairwise import rbf_kernel

SEEDS=(123,321,456,789,2026)
QUBITS=(2,4,6,8)
DEPTHS=(1,2,3)
ANSATZE=('RealAmplitudes','EfficientSU2')
EPS=(0.01,0.03,0.05,0.10)
REFS=(20,50,100,200)
ORIGINAL_SCALES=(0.25,0.5,0.75,1.,1.5,2.,3.)
ORIGINAL_GAMMAS=(0.01,0.03,0.1,0.25,0.5,1.,2.,4.,8.)
EXTENDED_SCALES=(0.025,0.05,0.075,0.1,0.125,0.15,0.175,0.2,0.225,0.25,0.3,0.4,0.5,0.75,1.,1.5,2.,3.)
EXTENDED_GAMMAS=(0.001,0.003,0.01,0.03,0.1,0.25,0.5,1.,2.,4.,8.,16.)
EXPECTED_SHA='0a924b352d985cd26e8e644e5b11d0a6ad81821910d96b58e461d0cc172fd299'


def dataset(seed,n):
    raw=load_breast_cancer()
    X=np.asarray(raw.data[:,:10],dtype=float)
    y=1-np.asarray(raw.target,dtype=int)
    rawsha=hashlib.sha256(np.ascontiguousarray(X).tobytes()).hexdigest()
    if rawsha!=EXPECTED_SHA:raise RuntimeError('WDBC source SHA-256 mismatch')
    idx=np.arange(len(y))
    tr,oth=train_test_split(idx,test_size=.4,stratify=y,random_state=seed)
    va,te=train_test_split(oth,test_size=.5,stratify=y[oth],random_state=seed+100000)
    scaler=MinMaxScaler().fit(X[tr]); pca=PCA(n_components=n,svd_solver='full').fit(scaler.transform(X[tr]))
    x={k:pca.transform(scaler.transform(X[v])) for k,v in [('train',tr),('val',va),('test',te)]}
    ys={k:y[v] for k,v in [('train',tr),('val',va),('test',te)]}
    tune,cal=train_test_split(np.arange(len(va)),test_size=.5,stratify=ys['val'],random_state=seed+700000)
    return x,ys,tune,cal


def zz_states(X,scale):
    """State amplitudes for H^n, P(2*x_i), CX-P(2*(pi-xi)*(pi-xj))-CX.

    Gate blocks are diagonal after H^n. Qiskit parity/XOR convention agrees with
    their CZ/ZZ feature-map statevector, up to physically irrelevant global phase.
    Direct numerical checks against archived Qiskit kernel alignments are required.
    """
    A=np.asarray(X,dtype=np.float64)*scale
    n=A.shape[1]
    bits=((np.arange(1<<n)[:,None]>>np.arange(n))&1).astype(float)
    phase=2*A@bits.T
    for i in range(n):
        for j in range(i+1,n):
            phase += 2*((np.pi-A[:,i])*(np.pi-A[:,j]))[:,None]*(bits[:,i]!=bits[:,j])[None,:]
    return np.exp(1j*phase)/np.sqrt(1<<n)


def fidelity(S,T):
    return np.abs(S.conj()@T.T)**2


def kernel_alignment(K,y):
    labels=2*np.asarray(y,dtype=float)-1
    target=np.outer(labels,labels)
    def center(M):return M-M.mean(axis=0,keepdims=True)-M.mean(axis=1,keepdims=True)+M.mean()
    a=center(K);b=center(target);denom=np.linalg.norm(a)*np.linalg.norm(b)
    return float(np.sum(a*b)/denom) if denom>1e-12 else -1.


def zip_member(z, key):
    """Resolve a ZIP member across Windows/POSIX separators and optional root folder.

    ZIP member names vary between Compress-Archive/.NET and other ZIP writers.
    Avoid relying on the host OS and never silently accept ambiguous matches.
    """
    if key in z.NameToInfo:
        return key
    def norm(value):
        return re.sub(r"[/\\]+", "/", str(value)).strip("/").casefold()
    wanted = norm(key)
    names = z.namelist()
    exact = [name for name in names if norm(name) == wanted]
    if len(exact) == 1:
        return exact[0]
    if len(exact) > 1:
        raise RuntimeError(f"Ambiguous ZIP member: {key!r}; matches={exact!r}")
    suffix = [name for name in names if norm(name).endswith("/" + wanted)]
    if len(suffix) == 1:
        return suffix[0]
    if len(suffix) > 1:
        raise RuntimeError(f"Ambiguous rooted ZIP member: {key!r}; matches={suffix!r}")
    basename = wanted.rsplit("/", 1)[-1]
    similar = [name for name in names if norm(name).rsplit("/", 1)[-1] == basename][:8]
    raise KeyError(f"ZIP entry not found: {key!r}; members={len(names)}; similarly named examples={similar!r}")


def zip_read(z, key):
    return z.read(zip_member(z, key))


def readjson(z,key):
    return json.loads(zip_read(z,key).decode('utf8'))


def score_metrics(original,adversarial,successful,threshold):
    original=np.asarray(original);adversarial=np.asarray(adversarial)
    mask=np.asarray(successful,dtype=bool)
    out={'attempted_n':len(mask),'successful_n':int(mask.sum()),
         'attempted_auc':float(roc_auc_score(np.r_[np.zeros(len(mask)),np.ones(len(mask))],np.r_[original,adversarial])) if len(mask) else float('nan'),
         'attempted_ap':float(average_precision_score(np.r_[np.zeros(len(mask)),np.ones(len(mask))],np.r_[original,adversarial])) if len(mask) else float('nan'),
         'attempted_recall':float(np.mean(adversarial>threshold)) if len(mask) else float('nan'),
         'matched_clean_fpr_attempted':float(np.mean(original>threshold)) if len(mask) else float('nan'),
         'attempted_paired_concordance':float(np.mean((adversarial>original)+0.5*(adversarial==original))) if len(mask) else float('nan')}
    if mask.any():
        x=original[mask];v=adversarial[mask]
        out.update(success_only_auc=float(roc_auc_score(np.r_[np.zeros(len(x)),np.ones(len(x))],np.r_[x,v])),
                   success_only_ap=float(average_precision_score(np.r_[np.zeros(len(x)),np.ones(len(x))],np.r_[x,v])),
                   success_only_recall=float(np.mean(v>threshold)),
                   success_only_clean_fpr=float(np.mean(x>threshold)),
                   success_only_paired_concordance=float(np.mean((v>x)+0.5*(v==x))),
                   success_only_mean_score_change=float(np.mean(v-x)))
    else:
        out.update({k:float('nan') for k in ['success_only_auc','success_only_ap','success_only_recall','success_only_clean_fpr','success_only_paired_concordance','success_only_mean_score_change']})
    return out


def compute(input_zip,out):
    out.mkdir(parents=True,exist_ok=True)
    z=zipfile.ZipFile(input_zip)
    zipsha=hashlib.sha256(input_zip.read_bytes()).hexdigest()
    scales=[]; tune_rows=[];rows=[];audit=[]
    for seed in SEEDS:
        for n in QUBITS:
            X,y,tune,cal=dataset(seed,n)
            X_t=X['val'][tune];y_t=y['val'][tune]
            path=f'runs\\seed{seed}_q{n}_depth1_EfficientSU2\\kernel_validation_tuning.json'
            orig=readjson(z,path)
            qalign={s:kernel_alignment(fidelity(zz_states(X_t,s),zz_states(X_t,s)),y_t) for s in EXTENDED_SCALES}
            ralign={g:kernel_alignment(rbf_kernel(X_t,X_t,gamma=g),y_t) for g in EXTENDED_GAMMAS}
            # Exact consistency with the Qiskit-generated, archived alignment scores.
            for s in ORIGINAL_SCALES:
                if abs(qalign[s]-orig['quantum_scale_alignments'][str(s)])>1e-9:
                    raise RuntimeError(f'ZZ implementation mismatch: seed{seed} n{n} scale{s}')
            for g in ORIGINAL_GAMMAS:
                if abs(ralign[g]-orig['rbf_gamma_alignments'][str(g)])>1e-9:
                    raise RuntimeError(f'RBF implementation mismatch: seed{seed} n{n} gamma{g}')
            qscale=max(EXTENDED_SCALES,key=lambda a:(qalign[a],-a))
            gamma=max(EXTENDED_GAMMAS,key=lambda g:(ralign[g],-g))
            scales.append({'seed':seed,'qubits':n,'old_quantum_scale':orig['quantum_scale'],
                           'new_quantum_scale':qscale,'old_gamma':orig['gamma'],'new_gamma':gamma,
                           'old_q_alignment':orig['quantum_scale_alignments'][str(orig['quantum_scale'])],
                           'new_q_alignment':qalign[qscale],
                           'old_rbf_alignment':orig['rbf_gamma_alignments'][str(orig['gamma'])],
                           'new_rbf_alignment':ralign[gamma],
                           'new_q_at_lower_boundary':qscale==min(EXTENDED_SCALES)})
            for kernel,scores in [('quantum',qalign),('rbf',ralign)]:
                for p,val in scores.items():
                    tune_rows.append({'seed':seed,'qubits':n,'kernel':kernel,'parameter':p,'centered_alignment':val})
            print('TUNED',seed,n,'quantum',qscale,'RBF',gamma,flush=True)
            Xref=X['train'][:200]
            # Precompute full Nx200 kernel similarities for calibration/test for each tuning protocol.
            precomp={}
            for proto,params in [('original',{'quantum':orig['quantum_scale'],'rbf':orig['gamma']}),
                                 ('expanded',{'quantum':qscale,'rbf':gamma})]:
                for kind in ('quantum','rbf'):
                    par=params[kind]
                    if kind=='quantum':
                        R=zz_states(Xref,par)
                        cal_sim=fidelity(zz_states(X['val'][cal],par),R)
                        tst_sim=fidelity(zz_states(X['test'],par),R)
                    else:
                        R=None
                        cal_sim=rbf_kernel(X['val'][cal],Xref,gamma=par)
                        tst_sim=rbf_kernel(X['test'],Xref,gamma=par)
                    precomp[(proto,kind)]=(par,R,cal_sim,tst_sim)
            for depth in DEPTHS:
                for ansatz in ANSATZE:
                    key=f'seed{seed}_q{n}_depth{depth}_{ansatz}'
                    prefix=f'runs\\{key}\\'
                    done=readjson(z,prefix+'DONE.json')
                    if not done.get('complete') or done.get('objective_budget_max')!=200:raise RuntimeError('Invalid completion '+key)
                    selected=int(done['selected_budget_on_clean_validation_only'])
                    assert selected in (40,80,100,200)
                    if (selected==40):selected_name='budget40'
                    else:selected_name=f'budget{selected}'
                    archived=pd.read_csv(io.BytesIO(zip_read(z,prefix+'matched_attack_detection_by_reference.csv')))
                    for eps in EPS:
                        with np.load(io.BytesIO(zip_read(z,prefix+f'{selected_name}_eps{eps}_attack_arrays.npz'))) as ap:
                            index=ap['eligible_index'];Xadv=ap['adv_features'];success=ap['successful'].astype(bool)
                        if len(index)==0: continue
                        for proto in ('original','expanded'):
                            for kind in ('quantum','rbf'):
                                par,R,calsim,tstsim=precomp[(proto,kind)]
                                if kind=='quantum': adv_sim=fidelity(zz_states(Xadv,par),R)
                                else: adv_sim=rbf_kernel(Xadv,Xref,gamma=par)
                                for ref_n in REFS:
                                    cal_scores=1-calsim[:,:ref_n].mean(axis=1)
                                    test_scores=1-tstsim[:,:ref_n].mean(axis=1)
                                    adv_scores=1-adv_sim[:,:ref_n].mean(axis=1)
                                    threshold=float(np.percentile(cal_scores,95,method='linear'))
                                    met=score_metrics(test_scores[index],adv_scores,success,threshold)
                                    row={'seed':seed,'qubits':n,'depth':depth,'ansatz':ansatz,
                                         'run_key':key,'checkpoint_selected':selected,'epsilon':eps,
                                         'reference_n':ref_n,'tuning':proto,'kernel':kind,
                                         'kernel_parameter':par,'calibration_n':len(cal),
                                         'clean_test_fpr_all':float(np.mean(test_scores>threshold)),
                                         'threshold':threshold,'attack_success_rate':float(np.mean(success)),**met}
                                    rows.append(row)
                                    if proto=='original':
                                        old=archived[(archived.optimization_budget==selected)&
                                              (np.isclose(archived.epsilon,eps))&
                                              (archived.reference_n==ref_n)&(archived.kernel==kind)]
                                        if len(old)!=1:raise RuntimeError('Missing archived metric: '+key)
                                        a=old.iloc[0]
                                        for origkey,newkey in [('matched_auc','attempted_auc'),('attack_recall','attempted_recall'),
                                                               ('matched_clean_fpr','matched_clean_fpr_attempted'),('threshold','threshold')]:
                                            err=abs(float(a[origkey])-float(row[newkey]))
                                            audit.append({'run_key':key,'epsilon':eps,'reference_n':ref_n,
                                                          'kernel':kind,'measure':origkey,'max_abs_delta':err})
                                            if err>1e-8:
                                                raise RuntimeError(f'Original detector parity failed: {key} {eps} {ref_n} {kind} {origkey}: {err}')
            print('DONE',seed,n,flush=True)
    df=pd.DataFrame(rows);df.to_csv(out/'all_recomputed_detector_rows.csv',index=False)
    pd.DataFrame(scales).to_csv(out/'scale_and_gamma_tuning_by_seed_qubits.csv',index=False)
    pd.DataFrame(tune_rows).to_csv(out/'tuning_alignment_sweep.csv',index=False)
    pd.DataFrame(audit).to_csv(out/'original_metric_reproduction_audit.csv',index=False)
    # Focus on selected checkpoint, eps .05, reference 20 with two methods.
    focus=df[(df.epsilon==0.05)&(df.reference_n==20)].copy()
    focus.to_csv(out/'epsilon005_reference20_run_level.csv',index=False)
    def agg(grp,groupby,values):
        return grp.groupby(groupby,dropna=False)[values].agg(['mean','std','count']).reset_index().to_csv(out/'_ignore.csv',index=False)
    # Do not silently pool architecture-condition rows as independent seeds.
    gkeys=['qubits','depth','ansatz','tuning','kernel','epsilon','reference_n']
    metrics=['attempted_auc','attempted_recall','success_only_auc','success_only_recall','success_only_paired_concordance','attack_success_rate','successful_n','clean_test_fpr_all']
    five=df.groupby(gkeys,dropna=False)[metrics].agg(['mean','std','count'])
    five.columns=['_'.join(v) for v in five.columns.to_flat_index()]
    five.reset_index().to_csv(out/'architecture_five_seed_kernel_and_successful_detection.csv',index=False)
    # Each replicate is a seed: first average across 24 architecture cells within seed, then five-seed comparisons.
    byseed=df.groupby(['seed','tuning','kernel','epsilon','reference_n'],dropna=False)[metrics].mean().reset_index()
    byseed.to_csv(out/'per_seed_architecture_averages.csv',index=False)
    summary=byseed.groupby(['tuning','kernel','epsilon','reference_n'],dropna=False)[metrics].agg(['mean','std','count'])
    summary.columns=['_'.join(c) for c in summary.columns.to_flat_index()]
    summary.reset_index().to_csv(out/'five_seed_overall_descriptive_summary.csv',index=False)
    # Paired quantum-minus-RBF AUC differences per seed, on exactly same attacked samples.
    paired=byseed.pivot(index=['seed','tuning','epsilon','reference_n'],columns='kernel',values=['attempted_auc','success_only_auc','attempted_recall','success_only_recall'])
    paired.columns=['_'.join(c) for c in paired.columns.to_flat_index()]
    paired=paired.reset_index()
    for metric in ['attempted_auc','success_only_auc','attempted_recall','success_only_recall']:
        paired[f'{metric}_quantum_minus_rbf']=paired[f'{metric}_quantum']-paired[f'{metric}_rbf']
    paired.to_csv(out/'five_seed_paired_kernel_differences.csv',index=False)
    max_delta=max(x['max_abs_delta'] for x in audit)
    prov={'data_sha256':EXPECTED_SHA,'input_archive_sha256':zipsha,
          'runs':120,'unique_kernel_tuning_groups':len(scales),
          'retained_attack_provenance':'Archived attacks and classifier-selected weights unchanged; detector kernels and thresholds recomputed only',
          'original_metrics_reproduced_max_abs_delta':max_delta,
          'fidelity_map':'Exact Qiskit ZZFeatureMap(reps=1, full) parity-controlled phase representation, verified against archived Qiskit alignments',
          'new_scale_grid':list(EXTENDED_SCALES),'new_gamma_grid':list(EXTENDED_GAMMAS),
          'calibration':'95th percentile on clean validation calibration half; reused from original protocol',
          'known_limitation':'VQC checkpoint originally selected using full validation including calibration half; this posthoc kernel reanalysis does not resolve that dependency',
          'methodology':'Observed successful attacks are a subset of existing successful adversarial perturbations, not fresh attacks; no quantum attack algorithm is used',
          'seeds':list(SEEDS),'qubits':list(QUBITS),'depths':list(DEPTHS),'ansatze':list(ANSATZE)}
    (out/'provenance.json').write_text(json.dumps(prov,indent=2))
    print('ORIGINAL metric exact parity max error',max_delta)
    print('DATA',len(df),'alignment boundary selected',sum(x['new_q_at_lower_boundary'] for x in scales),'of',len(scales))
    focus_summary=summary.reset_index()
    a=focus_summary[(focus_summary.epsilon==0.05)&(focus_summary.reference_n==20)]
    print(a[['tuning','kernel','attempted_auc_mean','attempted_auc_std','success_only_auc_mean','success_only_recall_mean']].to_string(index=False))
    return df,prov

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--archive',required=True,type=Path)
    ap.add_argument('--output',required=True,type=Path)
    a=ap.parse_args()
    compute(a.archive,a.output)
