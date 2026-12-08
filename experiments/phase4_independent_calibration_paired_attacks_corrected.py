#!/usr/bin/env python3
"""QKAAD Reviewer 2 Phase 4: independent checkpoint selection & paired attacks.

This is a new *confirmatory, deterministic statevector* sensitivity experiment,
NOT a regeneration of the original shot-based VQC scores. It reads the frozen
200-cap QKAAD ZIP and Phase 3 verified results. It never fits/retrains a VQC.

Scientific safeguards:
  - Checkpoint selection uses validation-TUNING ONLY; thresholds use disjoint
    validation-CALIBRATION; test is evaluation only.
  - All models compared for attack success are clean-correct on a COMMON
    evaluation subset, with identical per-example candidate attack directions.
  - An attack succeeds iff an eligible clean-correct input is misclassified.
  - Evaluation cap 200 means max 200, not necessarily 200 actual calls.
  - Detecting classical adversarial perturbations is NOT a quantum-generated attack.
  - Binary readout exactly matches Qiskit VQC 0.9.1's `x % 2`, not
    Hamming-weight parity. Archived shot-based checkpoint accuracy is audited.
  - Exact statevector inference is noiseless; original training uses 1024-shot
    StatevectorSampler. Treat as a specified sensitivity analysis, not direct
    replication of stochastic archived measurements.

Requires Qiskit 2.x on the local workstation for circuit inference; preflight
requires only numpy, pandas, scikit-learn and the two ZIP archives.
"""
from __future__ import annotations
import argparse, csv, hashlib, io, json, re, sys, warnings, zipfile
from pathlib import Path
from math import comb
import numpy as np
import pandas as pd
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler
from sklearn.decomposition import PCA
from sklearn.metrics import (accuracy_score,balanced_accuracy_score,roc_auc_score,
                             average_precision_score)
from sklearn.metrics.pairwise import rbf_kernel

SEEDS=(123,321,456,789,2026)
BUDGETS=(40,80,100,200)
REFS=(20,50,100,200)
EPS=(0.01,0.03,0.05,0.1)
DEFAULT_CELLS=((4,1,'EfficientSU2'),(4,3,'EfficientSU2'),(4,3,'RealAmplitudes'))
EXPECTED_DATA_SHA='0a924b352d985cd26e8e644e5b11d0a6ad81821910d96b58e461d0cc172fd299'
PHASE4_REVISION='v2_qiskit_vqc_default_integer_modulo_two_readout'


def zip_member(z,key):
    desired=re.sub(r'[/\\]+','/',key).strip('/').casefold()
    matched=[m for m in z.namelist() if re.sub(r'[/\\]+','/',m).strip('/').casefold()==desired]
    if not matched:
        matched=[m for m in z.namelist() if re.sub(r'[/\\]+','/',m).strip('/').casefold().endswith('/'+desired)]
    if len(matched)!=1:
        raise KeyError(f'ZIP entry {key!r}, found {len(matched)} matching entries; examples {matched[:3]}')
    return matched[0]


def zip_read(z,key):return z.read(zip_member(z,key))
def zip_json(z,key):return json.loads(zip_read(z,key).decode('utf8'))
def zip_npz(z,key):return np.load(io.BytesIO(zip_read(z,key)))
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def dataset(seed,n):
    raw=load_breast_cancer()
    original=np.asarray(raw.data[:,:10],dtype=np.float64)
    y=1-np.asarray(raw.target,dtype=int)
    actual=hashlib.sha256(np.ascontiguousarray(original).tobytes()).hexdigest()
    if actual!=EXPECTED_DATA_SHA:raise RuntimeError('Original WDBC features SHA mismatch: '+actual)
    indices=np.arange(len(y))
    train,other=train_test_split(indices,test_size=.4,stratify=y,random_state=seed)
    val,test=train_test_split(other,test_size=.5,stratify=y[other],random_state=seed+100000)
    scaler=MinMaxScaler().fit(original[train])
    pca=PCA(n_components=n,svd_solver='full').fit(scaler.transform(original[train]))
    X={kind:pca.transform(scaler.transform(original[idx])) for kind,idx in
       [('train',train),('val',val),('test',test)]}
    Y={kind:y[idx] for kind,idx in [('train',train),('val',val),('test',test)]}
    vt,vc=train_test_split(np.arange(len(val)),test_size=.5,
                           stratify=Y['val'],random_state=seed+700000)
    assert len(vt)==57 and len(vc)==57 and not set(vt).intersection(vc)
    return X,Y,vt,vc,pca


def zz_states(X,scale):
    """Phase-3 parity controlled, exact Qiskit full ZZFeatureMap rep=1."""
    A=np.asarray(X,dtype=float)*float(scale)
    n=A.shape[1]
    bits=((np.arange(1<<n)[:,None]>>np.arange(n))&1).astype(float)
    phase=2*A@bits.T
    for i in range(n):
        for j in range(i+1,n):
            phase+=2*((np.pi-A[:,i])*(np.pi-A[:,j]))[:,None]*(bits[:,i]!=bits[:,j])[None,:]
    return np.exp(1j*phase)/np.sqrt(1<<n)


def fidelity(A,B):return np.abs(A.conj()@B.T)**2


def verify_qiskit_fidelity_against_phase3(n,points,scale):
    """Runtime check for feature-map parameter ordering and exact-state fidelity."""
    from qiskit.circuit.library import ZZFeatureMap
    from qiskit.quantum_info import Statevector
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',DeprecationWarning)
        fm=ZZFeatureMap(feature_dimension=n,reps=1,entanglement='full')
    params=list(fm.parameters)
    sample=np.asarray(points,dtype=float)[:3]
    states=[Statevector.from_instruction(fm.assign_parameters(dict(zip(params,scale*x)))).data for x in sample]
    direct=np.abs(np.asarray(states).conj()@np.asarray(states).T)**2
    fast=fidelity(zz_states(sample,scale),zz_states(sample,scale))
    err=float(np.max(np.abs(direct-fast)))
    if err>1e-8:raise RuntimeError(f'Independent Qiskit/Phase3 ZZ fidelity mismatch: {err}')
    return err


def qiskit_predictor(n,depth,ansatz):
    """Exact statevector evaluation of the frozen VQC feature map + ansatz.

    Weight order follows the Qiskit circuit's ParameterView canonical sort,
    which is the order of VQC/SamplerQNN weight parameters.
    """
    try:
        from qiskit.circuit.library import ZZFeatureMap, RealAmplitudes, EfficientSU2
        from qiskit.quantum_info import Statevector
        from qiskit import __version__ as qiskit_version
    except ImportError as err:
        raise RuntimeError('Qiskit 2.x required for Phase 4 exact-statevector inference. '+
                           'Use the existing .venv_qkaad Python environment.') from err
    if ansatz not in ('RealAmplitudes','EfficientSU2'):
        raise ValueError('Unknown ansatz '+ansatz)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',DeprecationWarning)
        fm=ZZFeatureMap(feature_dimension=n,reps=1,entanglement='full')
        va=(RealAmplitudes if ansatz=='RealAmplitudes' else EfficientSU2)(
            num_qubits=n,reps=depth,entanglement='reverse_linear')
    circuit=fm.compose(va)
    inputs=list(fm.parameters)
    weights=list(va.parameters)
    # Qiskit ML VQC 0.9.1's default `interpret` for two classes is
    # integer_outcome % 2, not Hamming-weight parity (bit_count % 2).
    # It therefore measures the least-significant computational-basis bit.
    # See VQC._get_interpret: `return x % num_classes`.
    odd=np.array([(i % 2)==1 for i in range(1<<n)],dtype=bool)
    def infer(X,w):
        X=np.atleast_2d(np.asarray(X,dtype=float))
        w=np.asarray(w,dtype=float).ravel()
        if len(w)!=len(weights):raise RuntimeError(f'Weight width mismatch {len(w)} != {len(weights)} for {(n,depth,ansatz)}')
        out=np.zeros(len(X),dtype=float)
        wvals=dict(zip(weights,w))
        for i,x in enumerate(X):
            bindings=wvals.copy()
            bindings.update(zip(inputs,x))
            state=Statevector.from_instruction(circuit.assign_parameters(bindings))
            out[i]=float(np.sum(state.probabilities()[odd]))
        return (out>=0.5).astype(int)
    return infer,{'qubits':n,'depth':depth,'ansatz':ansatz,'input_parameters':[str(v) for v in inputs],
                  'weight_parameters':[str(v) for v in weights],
                  'qiskit_version':qiskit_version,'execution':'exact_statevector_vqc_binary_outcome_mod2_probability_0.5_threshold'}


def verify_saved_shot_checkpoint_accuracy(z, prefix, Xtest, ytest, predict, weights_by_checkpoint, tolerance=0.125):
    """Safety gate: reconstruct binary VQC predictions and compare to archived 1024-shot metrics.

    The native Qiskit VQC uses measured *integer outcome modulo 2*, not the
    Hamming parity.  This gate detects incompatible readouts and checkpoint
    parameter bindings before adversarial conclusions are generated.
    Some COBYLA runs terminate before 200 calls, so match available frozen
    checkpoint weights, rather than assuming a 200-call checkpoint exists.
    """
    original=pd.read_csv(io.BytesIO(zip_read(z,prefix+'iteration_budget_comparison.csv')))
    checks=[]
    for name, weights in weights_by_checkpoint.items():
        matching=[]
        for row in original.itertuples(index=False):
            archived=np.load(io.BytesIO(zip_read(z,prefix+f'checkpoint_budget_{int(row.budget)}.npy')))
            if np.array_equal(archived,weights) or np.allclose(archived,weights,rtol=0,atol=1e-12):
                matching.append(row)
        if not matching:
            # E.g. max200 after COBYLA stopped at 177, best snapshot at 140:
            # no archived 200-cap measurement exists. Still check the required 40.
            if name=='40':raise RuntimeError('No archived 40 checkpoint found')
            continue
        predicted=predict(Xtest,weights)
        acc=float(accuracy_score(ytest,predicted))
        for row in matching:
            shot=float(row.test_accuracy_descriptive_not_selection)
            delta=abs(acc-shot)
            check={'checkpoint':name,'archived_budget':int(row.budget),
                   'archived_shot_test_accuracy':shot,'exact_statevector_test_accuracy':acc,
                   'absolute_accuracy_gap':delta,'allowed_gap':tolerance}
            checks.append(check)
            if delta>tolerance:
                raise RuntimeError('FATAL: reconstructed VQC predictions disagree with '
                   f'original shot-based test accuracy: {prefix} {check}. '
                   'Check readout (Qiskit VQC uses outcome % 2), parameter binding, '
                   'and preprocessing. Do not publish Phase 4 numbers.')
    if not any(k['checkpoint']=='40' for k in checks):
        raise RuntimeError('Missing mandatory 40-budget shot-vs-statevector check for '+prefix)
    return checks


def select_weights(z,prefix,vt,Xval,yval,predict):
    with zip_npz(z,prefix+'objective_snapshots.npz') as ar:
        snap=ar['weights'].copy();loss=ar['losses'].copy()
    if not len(loss) or not np.isfinite(loss).all() or not np.isfinite(snap).all():
        raise RuntimeError('Bad objective snapshot array for '+prefix)
    options=[];cache={}
    for budget in BUDGETS:
        n=min(budget,len(loss));idx=int(np.argmin(loss[:n]));w=snap[idx]
        # Compare exact stored original checkpoint if the original runner wrote it.
        if n==budget:
            original=np.load(io.BytesIO(zip_read(z,prefix+f'checkpoint_budget_{budget}.npy')))
            if not np.allclose(original,w,rtol=0,atol=1e-12):
                raise RuntimeError('Stored checkpoint weights disagree with objective snapshots')
        if idx not in cache:cache[idx]=predict(Xval[vt],w)
        val_bal=float(balanced_accuracy_score(yval[vt],cache[idx]))
        options.append({'budget_limit':budget,'observed_evaluations':len(loss),
                        'best_eval':idx+1,'loss':float(loss[idx]),
                        'val_tune_balanced_accuracy':val_bal})
    selected=max(options,key=lambda row:(row['val_tune_balanced_accuracy'],-row['budget_limit']))
    w40=snap[int(np.argmin(loss[:min(40,len(loss))]))]
    w200=snap[int(np.argmin(loss[:min(200,len(loss))]))]
    ws=snap[selected['best_eval']-1]
    return {'40':w40,'max200':w200,'selected_tune_only':ws},options,selected


def direction_bank(seed,n,depth,ansatz,epsilon,ncases,queries):
    seed2=int(seed+1009*int(round(epsilon*1000))+13*n+19*depth+
              (10000 if ansatz=='EfficientSU2' else 0))
    rng=np.random.default_rng(seed2)
    dirs=rng.normal(size=(ncases,queries,n))
    dirs/=np.maximum(np.max(np.abs(dirs),axis=2,keepdims=True),1e-12)
    dirs[:,::2,:]=np.sign(dirs[:,::2,:])
    assert np.max(np.abs(dirs))<=1+1e-10
    return dirs,seed2


def paired_attacks(base,labels,predict,w,directions,epsilon):
    num,cnt,n=directions.shape
    candidates=base[:,None,:]+epsilon*directions
    pred=predict(candidates.reshape(-1,n),w).reshape(num,cnt)
    mis=(pred!=labels[:,None])
    chosen=np.where(mis.any(axis=1),mis.argmax(axis=1),0)
    adv=candidates[np.arange(num),chosen]
    success=mis[np.arange(num),chosen]
    return adv,success,chosen


def detection_scores(train,cal,test,adv,scale,gamma,reference_n,kernel,all_clean_test=None):
    ref=train[:reference_n]
    if kernel=='quantum':
        R=zz_states(ref,scale)
        calc=lambda x:1-fidelity(zz_states(x,scale),R).mean(axis=1)
    else:
        calc=lambda x:1-rbf_kernel(x,ref,gamma=gamma).mean(axis=1)
    threshold=float(np.percentile(calc(cal),95,method='linear'))
    full_fpr=(float(np.mean(calc(all_clean_test)>threshold)) if all_clean_test is not None else float('nan'))
    return threshold,calc(test),calc(adv),full_fpr


def detector_metrics(clean,adv,success,threshold):
    clean=np.asarray(clean);adv=np.asarray(adv);success=np.asarray(success,bool)
    if not len(clean):return {'attempted_n':0}
    label=np.r_[np.zeros(len(clean)),np.ones(len(adv))]
    values=np.r_[clean,adv]
    out={'attempted_n':int(len(clean)),'successful_n':int(success.sum()),
         'attempted_auc':float(roc_auc_score(label,values)),
         'attempted_ap':float(average_precision_score(label,values)),
         'attempted_recall':float(np.mean(adv>threshold)),
         'matched_clean_fpr':float(np.mean(clean>threshold)),
         'paired_concordance':float(np.mean((adv>clean)+0.5*(adv==clean)))}
    if success.any():
        c=clean[success];a=adv[success]
        out.update(success_only_auc=float(roc_auc_score(np.r_[np.zeros(len(c)),np.ones(len(a))],np.r_[c,a])),
                   success_only_recall=float(np.mean(a>threshold)),
                   success_only_matched_clean_fpr=float(np.mean(c>threshold)),
                   success_only_paired_concordance=float(np.mean((a>c)+0.5*(a==c))))
    else:
        out.update({k:float('nan') for k in ['success_only_auc','success_only_recall',
                      'success_only_matched_clean_fpr','success_only_paired_concordance']})
    return out


def parse_cells(raw):
    arr=[]
    for item in raw.split(','):
        q,d,a=item.strip().split(':')
        q=int(q);d=int(d)
        if q not in (2,4,6,8) or d not in (1,2,3) or a not in ('RealAmplitudes','EfficientSU2'):
            raise ValueError('Invalid cell '+item)
        arr.append((q,d,a))
    if len(set(arr))!=len(arr):raise ValueError('Duplicated architecture cell')
    return arr


def audit_inputs(z,phase,seedlist,cells):
    prov=zip_json(phase,'provenance.json')
    if prov['runs']!=120 or prov['data_sha256']!=EXPECTED_DATA_SHA:
        raise RuntimeError('Phase 3 provenance inconsistent')
    cfg=pd.read_csv(io.BytesIO(zip_read(phase,'scale_and_gamma_tuning_by_seed_qubits.csv')))
    if len(cfg)!=20 or cfg[['seed','qubits']].duplicated().any():
        raise RuntimeError('Phase 3 tuning provenance must have exactly 20 seed-qubit groups')
    if set(cfg.seed.astype(int))!=set(SEEDS):raise RuntimeError('Unexpected Phase 3 seeds')
    for seed in seedlist:
        for q,d,ansatz in cells:
            key=f'seed{seed}_q{q}_depth{d}_{ansatz}'
            prefix=f'runs/{key}/'
            done=zip_json(z,prefix+'DONE.json')
            if not done.get('complete') or done.get('objective_budget_max')!=200 or done.get('data_sha256')!=EXPECTED_DATA_SHA:
                raise RuntimeError('Invalid experiment: '+key)
            with zip_npz(z,prefix+'objective_snapshots.npz') as arr:
                if arr['weights'].shape[0]!=arr['losses'].size:
                    raise RuntimeError('Incomplete snapshot history: '+key)
    return prov,cfg


def execute(archive,phase_archive,out,seeds,cells,eps,refs,max_cases,queries,preflight=False):
    if archive.resolve()==phase_archive.resolve():raise ValueError('Need separate Phase 3 and 120-run archives')
    z=zipfile.ZipFile(archive);p=zipfile.ZipFile(phase_archive)
    prov,cfg=audit_inputs(z,p,seeds,cells)
    srcsha=sha(archive)
    if srcsha!=prov['input_archive_sha256']:
        raise RuntimeError('Phase 3 results refer to a DIFFERENT 120-run archive. Cannot continue.')
    for seed in seeds:
        for n in sorted({c[0] for c in cells}):dataset(seed,n)
    print('PREFLIGHT PASS',len(seeds),'seeds x',len(cells),'cells',
          '| Phase 3 source archive SHA verified',srcsha,flush=True)
    if preflight:return
    out.mkdir(parents=True,exist_ok=True)
    meta={'original_results_archive_sha256':srcsha,'phase3_zip_sha256':sha(phase_archive),
          'dataset_sha256':EXPECTED_DATA_SHA,'seeds':list(seeds),'cells':[list(v) for v in cells],
          'epsilons':list(eps),'references':list(refs),'max_common_cases':max_cases,
          'queries_per_case':queries,'inference':'deterministic exact Qiskit Statevector, not original 1024-shot SamplerQNN',
          'checkpoint_selection':'validation tuning half ONLY; calibration half excluded',
          'checkpoint_definitions':'best training objective within 40 and within max 200 observed calls',
          'attack_definition':'random fixed candidate directions shared across checkpoints; L_inf in PCA feature units',
          'eligible_population':'intersection of clean-correct cases under all three evaluated checkpoints',
          'threshold':'95th percentile of clean validation CALIBRATION scores; separately for each detector',
          'fidelity_parameters':'expanded Phase 3 clean-tuning alignment parameters',
          'no_vqc_retraining':True,
          'phase4_protocol_revision':PHASE4_REVISION,
          'classifier_readout':'Qiskit VQC default integer outcome % 2, not Hamming-weight parity',
          'archived_shot_accuracy_tolerance':0.125,
          'python_version':sys.version,
          'numpy_version':np.__version__,
          'sklearn_version':__import__('sklearn').__version__,
          'analysis_script_sha256':sha(Path(__file__))}
    (out/'phase4_provenance.json').write_text(json.dumps(meta,indent=2))
    all_metrics=[];cases=[];checkpoints=[];done=[]
    for seed in seeds:
        for n,depth,ansatz in cells:
            key=f'seed{seed}_q{n}_depth{depth}_{ansatz}'
            target=out/'by_run'/key
            marker=target/'COMPLETE.json'
            if marker.exists():
                d=json.loads(marker.read_text())
                if d.get('phase4_protocol_revision')!=PHASE4_REVISION or d.get('analysis_script_sha256')!=meta['analysis_script_sha256'] or \
                   d.get('original_results_archive_sha256')!=srcsha or d.get('phase3_zip_sha256')!=meta['phase3_zip_sha256'] or \
                   d.get('epsilons')!=list(eps) or d.get('references')!=list(refs) or \
                   d.get('max_common_cases')!=max_cases or d.get('queries_per_case')!=queries:
                    raise RuntimeError('Existing run marker does not match requested protocol: '+key)
                print('RESUME SKIP',key,flush=True)
            else:
                target.mkdir(parents=True,exist_ok=True)
                X,Y,tune,cal,pca=dataset(seed,n)
                row=cfg[(cfg.seed==seed)&(cfg.qubits==n)].iloc[0]
                scale=float(row.new_quantum_scale);gamma=float(row.new_gamma)
                predict,binding=qiskit_predictor(n,depth,ansatz)
                map_error=verify_qiskit_fidelity_against_phase3(n,X['val'][tune],scale)
                binding['phase3_qiskit_fidelity_parity_max_error']=map_error
                prefix=f'runs/{key}/'
                ws,opts,selected=select_weights(z,prefix,tune,X['val'],Y['val'],predict)
                shot_audit=verify_saved_shot_checkpoint_accuracy(z,prefix,X['test'],Y['test'],predict,ws)
                pd.DataFrame(shot_audit).to_csv(target/'archived_shot_vs_exact_audit.csv',index=False)
                (target/'parameter_binding.json').write_text(json.dumps(binding,indent=2))
                (target/'checkpoint_tuning_selection.json').write_text(json.dumps({'candidate_checkpoints':opts,'selected':selected},indent=2))
                for chk,w in ws.items():
                    valpred=predict(X['val'][cal],w); testpred=predict(X['test'],w)
                    checkpoints.append({'run_key':key,'seed':seed,'qubits':n,'depth':depth,'ansatz':ansatz,
                        'checkpoint':chk,'tune_selected_budget':selected['budget_limit'],
                        'val_cal_balanced_accuracy':float(balanced_accuracy_score(Y['val'][cal],valpred)),
                        'test_accuracy_exact':float(accuracy_score(Y['test'],testpred)),
                        'test_balanced_accuracy_exact':float(balanced_accuracy_score(Y['test'],testpred))})
                pred={name:predict(X['test'],w) for name,w in ws.items()}
                eligible=np.where(np.logical_and.reduce([pred[c]==Y['test'] for c in ('40','max200','selected_tune_only')]))[0]
                sample_seed=int(seed+37*n+43*depth+(100003 if ansatz=='EfficientSU2' else 0))
                rng=np.random.default_rng(sample_seed)
                if len(eligible)>max_cases:eligible=np.sort(rng.choice(eligible,size=max_cases,replace=False))
                else:eligible=np.sort(eligible)
                if not len(eligible):raise RuntimeError('No common clean-correct cases: '+key)
                base=X['test'][eligible];lab=Y['test'][eligible]
                (target/'common_cohort.json').write_text(json.dumps({
                    'total_test_n':len(Y['test']), 'common_clean_correct_n':len(eligible),
                    'common_malignant_n':int(np.sum(lab==1)),
                    'common_benign_n':int(np.sum(lab==0)),
                    'sampled_test_indices':eligible.tolist(),
                    'description':'Intersection of clean-correct test cases under 40, max200 and tuning-only-selected checkpoints, sampled before attacks'},indent=2))
                for e in eps:
                    dirs,attackseed=direction_bank(seed,n,depth,ansatz,e,len(eligible),queries)
                    for chk,w in ws.items():
                        adv,success,chosen=paired_attacks(base,lab,predict,w,dirs,e)
                        for i,idx in enumerate(eligible):
                            cases.append({'run_key':key,'seed':seed,'qubits':n,'depth':depth,'ansatz':ansatz,
                                          'epsilon':e,'case_index':int(idx),'checkpoint':chk,
                                          'success':int(success[i]),'chosen_candidate':int(chosen[i]),
                                          'candidate_rng_seed':attackseed,'queries':queries})
                        for reference_n in refs:
                            for kind in ('quantum','rbf'):
                                threshold,clean_test,adv_scores,full_fpr=detection_scores(
                                    X['train'],X['val'][cal],base,adv,scale,gamma,reference_n,kind,
                                    all_clean_test=X['test'])
                                metric=detector_metrics(clean_test,adv_scores,success,threshold)
                                all_metrics.append({'run_key':key,'seed':seed,'qubits':n,'depth':depth,'ansatz':ansatz,
                                                    'checkpoint':chk,'epsilon':e,'reference_n':reference_n,
                                                    'kernel':kind,'tune_selected_budget':selected['budget_limit'],
                                                    'quantum_scale':scale,'rbf_gamma':gamma,
                                                    'eligible_common_n':len(eligible),
                                                    'attack_success_rate':float(np.mean(success)),
                                                    'clean_test_fpr_all':full_fpr,
                                                    'threshold':threshold,**metric})
                # Write per-run records first; restart can reconstruct global tables deterministically.
                pd.DataFrame([r for r in checkpoints if r['run_key']==key]).to_csv(target/'checkpoint_classification.csv',index=False)
                pd.DataFrame([r for r in cases if r['run_key']==key]).to_csv(target/'paired_case_outcomes.csv',index=False)
                pd.DataFrame([r for r in all_metrics if r['run_key']==key]).to_csv(target/'paired_detector_results.csv',index=False)
                marker.write_text(json.dumps({'run_key':key,'original_results_archive_sha256':srcsha,
                              'phase3_zip_sha256':meta['phase3_zip_sha256'],'epsilons':list(eps),
                              'references':list(refs),'max_common_cases':max_cases,'queries_per_case':queries,
                              'common_cohort_n':len(eligible),'selected_budget':selected['budget_limit'],
                              'phase4_protocol_revision':PHASE4_REVISION,
                              'analysis_script_sha256':meta['analysis_script_sha256']},indent=2))
                print('COMPLETE',key,'common clean-correct n',len(eligible),'independent checkpoint',
                      selected['budget_limit'],flush=True)
            done.append(key)
    # Reconstitute previous per-run outputs, including resume-skipped runs.
    all_metrics=[];cases=[];checkpoints=[];readout_audits=[]
    for key in done:
        loc=out/'by_run'/key
        ar=pd.read_csv(loc/'archived_shot_vs_exact_audit.csv')
        ar.insert(0,'run_key',key)
        readout_audits.append(ar)
        for into,fname in [(all_metrics,'paired_detector_results.csv'),(cases,'paired_case_outcomes.csv'),
                           (checkpoints,'checkpoint_classification.csv')]:
            into.extend(pd.read_csv(loc/fname).to_dict('records'))
    pd.concat(readout_audits,ignore_index=True).to_csv(out/'phase4_readout_replication_audit.csv',index=False)
    measured=pd.DataFrame(all_metrics); cdf=pd.DataFrame(cases); cls=pd.DataFrame(checkpoints)
    measured.to_csv(out/'phase4_detector_metrics_all.csv',index=False)
    cdf.to_csv(out/'phase4_paired_case_outcomes_all.csv',index=False)
    cls.to_csv(out/'phase4_independent_checkpoint_classification.csv',index=False)
    # Paired observations are compared WITHIN run and case. Summary maintains seed as replicate.
    pivot=cdf.pivot(index=['run_key','seed','qubits','depth','ansatz','epsilon','case_index'],
                    columns='checkpoint',values='success').reset_index()
    pivot['max200_minus_40_success']=pivot['max200']-pivot['40']
    pivot['success_40_only']=(pivot['40'].eq(1)&pivot['max200'].eq(0)).astype(int)
    pivot['success_max200_only']=(pivot['40'].eq(0)&pivot['max200'].eq(1)).astype(int)
    pivot.to_csv(out/'phase4_paired_attack_success.csv',index=False)
    agg=pivot.groupby(['seed','qubits','depth','ansatz','epsilon'],as_index=False).agg(
        eligible_n=('case_index','count'),
        success_40=('40','mean'),success_max200=('max200','mean'),
        success_selected=('selected_tune_only','mean'),
        success_40_only_n=('success_40_only','sum'),
        success_max200_only_n=('success_max200_only','sum'),
        paired_max200_minus_40=('max200_minus_40_success','mean'))
    agg.to_csv(out/'phase4_per_seed_paired_attack_summary.csv',index=False)
    a=agg.groupby(['qubits','depth','ansatz','epsilon']).agg(
        paired_mean=('paired_max200_minus_40','mean'),
        paired_seed_sd=('paired_max200_minus_40','std'),
        mean_success_40=('success_40','mean'),
        mean_success_max200=('success_max200','mean'),
        mean_success_selected=('success_selected','mean'),
        mean_common_cases=('eligible_n','mean'),
        sum_success_40_only=('success_40_only_n','sum'),
        sum_success_max200_only=('success_max200_only_n','sum'),
        seed_n=('seed','count')).reset_index()
    a.to_csv(out/'phase4_five_seed_attack_summary.csv',index=False)
    # Detector summary first one run/seed for each meaningful architecture comparison.
    det=measured.groupby(['qubits','depth','ansatz','checkpoint','epsilon','reference_n','kernel']).agg(
        attempted_auc_mean=('attempted_auc','mean'),attempted_auc_seed_sd=('attempted_auc','std'),
        successful_only_auc_mean=('success_only_auc','mean'),successful_only_auc_seed_sd=('success_only_auc','std'),
        attempted_recall_mean=('attempted_recall','mean'),
        successful_only_recall_mean=('success_only_recall','mean'),
        mean_success_n=('successful_n','mean'),mean_eligible_n=('eligible_common_n','mean'),
        full_test_clean_fpr_mean=('clean_test_fpr_all','mean'),
        seed_n=('seed','count')).reset_index()
    det.to_csv(out/'phase4_five_seed_detector_summary.csv',index=False)
    print('PHASE4 COMPLETE','models',len(done),'case rows',len(cdf),'detector rows',len(measured),
          'summary:',str(out/'phase4_five_seed_attack_summary.csv'),flush=True)


def main():
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--archive',type=Path,required=True,help='Original 120 VQC results ZIP')
    ap.add_argument('--phase3',type=Path,required=True,help='Locally verified Phase 3 results ZIP')
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--seeds',default='123,321,456,789,2026')
    ap.add_argument('--cells',default='4:1:EfficientSU2,4:3:EfficientSU2,4:3:RealAmplitudes')
    ap.add_argument('--eps',default='0.01,0.03,0.05,0.1')
    ap.add_argument('--references',default='20,50,100,200')
    ap.add_argument('--max-cases',type=int,default=30)
    ap.add_argument('--queries',type=int,default=12)
    ap.add_argument('--preflight',action='store_true')
    ap.add_argument('--smoke',action='store_true',help='One 4-qubit, depth-1 EfficientSU2, seed 123, epsilon 0.05, five cases, three queries')
    a=ap.parse_args()
    seeds=tuple(int(s) for s in a.seeds.split(',') if s.strip())
    cells=parse_cells(a.cells)
    eps=tuple(float(v) for v in a.eps.split(',') if v.strip())
    refs=tuple(int(v) for v in a.references.split(',') if v.strip())
    if any(s not in SEEDS for s in seeds):raise ValueError('Invalid seed')
    if any(v not in EPS for v in eps):raise ValueError('Invalid epsilon')
    if any(v not in REFS for v in refs):raise ValueError('Invalid reference size')
    if a.max_cases<=0 or a.queries<=0:raise ValueError('Cases and queries must be positive')
    if a.smoke:
        seeds=(123,);cells=[(4,1,'EfficientSU2')];eps=(0.05,);refs=(20,);a.max_cases=5;a.queries=3
    execute(a.archive,a.phase3,a.output,seeds,cells,eps,refs,a.max_cases,a.queries,a.preflight)

if __name__=='__main__':main()
