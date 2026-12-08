#!/usr/bin/env python3
"""Reviewer 2, QKAAD 7559033: preregistered quantum-classical extension.

This is an execution harness, NOT a claim that new quantum runs are complete.
Install the pinned Qiskit stack from requirements_reviewer2.txt and run
`python reviewer2_new_experiments.py --preflight` before the full experiment.

It implements:
 (1) 2,4,6,8 PCA components/qubits x 1,2,3 ansatz repetitions;
 (2) RealAmplitudes and EfficientSU2 VQC, COBYLA up to 200 objective evaluations;
 (3) objective and full train/validation accuracy curves at every evaluation;
 (4) fair 40/80/100/200 budgets from a single optimizer path with checkpoint
     selection by best training objective WITHIN each budget, then validation
     accuracy selection and unmodified test evaluation;
 (5) matched RBF gamma and quantum ZZ-map input-scaling alignment tuning using
     clean diagnostic labels in a held-out validation TUNING subset only;
 (6) calibration using a disjoint clean validation CALIBRATION subset;
 (7) paired clean/attacked metrics at 20,50,100,200 reference counts;
 (8) re-attacks for the baseline 40-budget and selected better-trained VQCs;
 (9) per-run persisted JSON, CSV, arrays and hashes; runs resume by key.

WARNING: the complete grid is computation-intensive.  No fabricated placeholder
outputs are ever written.  Inference here uses simulator statevectors and
finite-shot QNN as implemented by Qiskit's StatevectorSampler.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, math, os, sys, time, traceback
from dataclasses import asdict, dataclass
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler
from sklearn.decomposition import PCA
from sklearn.metrics import accuracy_score, balanced_accuracy_score, roc_auc_score, average_precision_score
from sklearn.metrics.pairwise import rbf_kernel

SEEDS=(123,321,456,789,2026)
QUBITS=(2,4,6,8)
DEPTHS=(1,2,3)
ANSATZE=('RealAmplitudes','EfficientSU2')
BUDGETS=(40,80,100,200)
EPSILONS=(0.01,0.03,0.05,0.10)
REFERENCES=(20,50,100,200)
GAMMAS=(0.01,0.03,0.1,0.25,0.5,1.,2.,4.,8.)
SCALES=(0.25,0.5,0.75,1.,1.5,2.,3.)


def parse_csv_int(s):
    return tuple(int(x) for x in s.split(',') if x.strip())


def load_dataset():
    raw=load_breast_cancer()
    X=np.asarray(raw.data[:,:10],np.float64)
    y=1-np.asarray(raw.target,dtype=int)  # malignant positive
    assert X.shape==(569,10) and int(y.sum())==212
    return X,y,hashlib.sha256(np.ascontiguousarray(X).tobytes()).hexdigest()


def prepare(seed,n_qubits):
    X,y,sha=load_dataset()
    idx=np.arange(len(y))
    tr,other=train_test_split(idx,test_size=.4,stratify=y,random_state=seed)
    va,te=train_test_split(other,test_size=.5,stratify=y[other],random_state=seed+100000)
    scaler=MinMaxScaler().fit(X[tr]); st=scaler.transform(X[tr])
    pca=PCA(n_components=n_qubits,svd_solver='full').fit(st)
    transformed={k:pca.transform(scaler.transform(X[v])) for k,v in [('train',tr),('val',va),('test',te)]}
    ysets={'train':y[tr],'val':y[va],'test':y[te]}
    va_t,va_c=train_test_split(np.arange(len(va)),test_size=.5,stratify=ysets['val'],random_state=seed+700000)
    return transformed,ysets,{'train':tr,'val':va,'test':te},va_t,va_c,pca,sha


def sample_std(a):
    return float(np.std(a,ddof=1)) if len(a)>1 else float('nan')


def centered_alignment(K,y):
    """Clean-label kernel alignment. No attack or test information."""
    K=np.asarray(K,dtype=np.float64)
    yy=2*np.asarray(y,dtype=float)-1
    T=np.outer(yy,yy)
    def center(M): return M-M.mean(axis=0,keepdims=True)-M.mean(axis=1,keepdims=True)+M.mean()
    A=center(K);B=center(T)
    denom=float(np.linalg.norm(A)*np.linalg.norm(B))
    return float(np.sum(A*B)/denom) if denom>1e-12 else -1.


def qiskit_bindings():
    try:
        from qiskit import __version__ as qv
        from qiskit.circuit.library import ZZFeatureMap, RealAmplitudes, EfficientSU2
        from qiskit.primitives import StatevectorSampler
        from qiskit.quantum_info import Statevector
        from qiskit_machine_learning.algorithms.classifiers import VQC
        from qiskit_machine_learning.kernels import FidelityQuantumKernel
        from qiskit_algorithms.optimizers import COBYLA
    except ImportError as exc:
        raise RuntimeError('Qiskit stack missing. Install requirements_reviewer2.txt in the SAME Python environment.') from exc
    return dict(ZZFeatureMap=ZZFeatureMap,RealAmplitudes=RealAmplitudes,EfficientSU2=EfficientSU2,
                StatevectorSampler=StatevectorSampler,Statevector=Statevector,VQC=VQC,
                FidelityQuantumKernel=FidelityQuantumKernel,COBYLA=COBYLA,qiskit_version=qv)


def feature_states(B,n,X,scale):
    """Statevector construction of the exact ZZFeatureMap, with scaled inputs."""
    X=np.asarray(X,dtype=float)
    zz=B['ZZFeatureMap'](feature_dimension=n,reps=1,entanglement='full')
    return np.stack([B['Statevector'].from_instruction(zz.assign_parameters((scale*x).tolist())).data for x in X])


def quantum_matrix(qstate,rstate):
    return np.square(np.abs(np.asarray(qstate).conj()@np.asarray(rstate).T))


def verify_state_kernel(B,X):
    """Must pass before using cached statevectors instead of FidelityQuantumKernel."""
    X=np.asarray(X[:min(4,len(X))],dtype=float)
    n=X.shape[1]
    zz=B['ZZFeatureMap'](feature_dimension=n,reps=1,entanglement='full')
    kernel=B['FidelityQuantumKernel'](feature_map=zz)
    expected=np.asarray(kernel.evaluate(x_vec=X,y_vec=X),dtype=float)
    psi=feature_states(B,n,X,1.)
    actual=quantum_matrix(psi,psi)
    err=float(np.max(np.abs(expected-actual)))
    if err>1e-7: raise RuntimeError(f'Statevector fidelity kernel disagrees with Qiskit: max |Δ|={err}')
    return err


def tune_clean_kernels(B,X_t,y_t):
    """Validation clean target alignment. Never uses adversarial data."""
    gamma_scores={float(g):centered_alignment(rbf_kernel(X_t,X_t,gamma=g),y_t) for g in GAMMAS}
    scale_scores={float(a):centered_alignment(quantum_matrix(
        feature_states(B,X_t.shape[1],X_t,a),feature_states(B,X_t.shape[1],X_t,a)),y_t) for a in SCALES}
    gamma=max(GAMMAS,key=lambda g:(gamma_scores[float(g)],-g))
    scale=max(SCALES,key=lambda a:(scale_scores[float(a)],-a))
    return float(gamma),float(scale),{'rbf_gamma_alignments':gamma_scores,'quantum_scale_alignments':scale_scores,
                                    'criterion':'centered clean-label kernel-target alignment on validation tuning subset only'}


def quantum_predict(net,X,weights):
    probs=np.asarray(net.forward(np.asarray(X,dtype=float),np.asarray(weights,dtype=float)),dtype=float)
    assert probs.ndim==2 and probs.shape[1]==2 and np.isfinite(probs).all()
    return np.argmax(probs,axis=1).astype(int)


def attack(X,y,predict,eps,seed,limit=30,queries=12):
    rng=np.random.default_rng(seed)
    eligible=np.flatnonzero(predict(X)==y)
    if len(eligible)>limit: eligible=np.sort(rng.choice(eligible,limit,replace=False))
    base=X[eligible]
    if len(base)==0: return eligible,base,np.zeros(0,dtype=bool)
    direction=rng.normal(size=(len(base),queries,X.shape[1]))
    direction/=np.maximum(np.max(np.abs(direction),axis=2,keepdims=True),1e-12)
    direction[:,::2,:]=np.sign(direction[:,::2,:])
    candidates=base[:,None,:]+eps*direction
    guessed=predict(candidates.reshape(-1,X.shape[1])).reshape(len(base),queries)
    changed=guessed!=y[eligible,None]
    chosen=np.where(changed.any(axis=1),changed.argmax(axis=1),0)
    adv=candidates[np.arange(len(base)),chosen]
    success=predict(adv)!=y[eligible]
    assert float(np.max(np.abs(adv-base)))<=eps+1e-10
    return eligible,adv,success


def score_and_metrics(Xcal,Xtest,Xadv,index,reference,kernel_kind,n,scale,gamma,B):
    assert len(index)==len(Xadv)
    if kernel_kind=='quantum':
        ref=feature_states(B,n,reference,scale)
        def similarities(X):return quantum_matrix(feature_states(B,n,X,scale),ref)
    else:
        def similarities(X):return rbf_kernel(X,reference,gamma=gamma)
    cal=1-similarities(Xcal).mean(axis=1)
    threshold=float(np.percentile(cal,95,method='linear'))
    clean=1-similarities(Xtest).mean(axis=1)
    adv=1-similarities(Xadv).mean(axis=1)
    base=clean[index]
    labels=np.r_[np.zeros(len(index),int),np.ones(len(index),int)]
    values=np.r_[base,adv]
    dif=adv-base
    if len(index)==0:return dict(n_pairs=0)
    return {'n_pairs':int(len(index)),'threshold':threshold,
            'matched_auc':float(roc_auc_score(labels,values)),
            'matched_average_precision':float(average_precision_score(labels,values)),
            'paired_concordance':float(np.mean((dif>0)+.5*(dif==0))),
            'matched_clean_fpr':float(np.mean(base>threshold)),
            'attack_recall':float(np.mean(adv>threshold)),
            'mean_score_change':float(dif.mean())}


def run_one(B,seed,n,depth,ansatz_name,maxeval,output,accuracy_every=1,attack_enabled=True):
    key=f'seed{seed}_q{n}_depth{depth}_{ansatz_name}'
    target=output/'runs'/key
    done=target/'DONE.json'
    if done.exists():
        print('SKIP completed:',key,flush=True);return
    target.mkdir(parents=True,exist_ok=True)
    X,y,idx,it,ic,pca,sha=prepare(seed,n)
    meta={'experiment':key,'seed':seed,'qubits':n,'depth':depth,'ansatz':ansatz_name,
          'objective_budget_max':maxeval,'data_sha256':sha,
          'explained_variance_ratio':pca.explained_variance_ratio_.tolist(),
          'n_train':len(idx['train']),'n_validation_tuning':len(it),'n_validation_calibration':len(ic),'n_test':len(idx['test']),
          'qubit_feature_dimension':n,'feature_map_reps':1,'feature_map_entanglement':'full',
          'ansatz_entanglement':'reverse_linear','shot_count':1024,'optimizer':'COBYLA',
          'accuracy_stride':accuracy_every,'baseline_majority_accuracy':float(max(np.mean(y['test']==0),np.mean(y['test']==1))),
          'protocol':'single 200-evaluation optimization trajectory; best objective snapshot within each 40/80/100/200 budget',
          'test_labels_never_used_for_model_or_gamma_or_scale_selection':True}
    (target/'configuration.json').write_text(json.dumps(meta,indent=2))
    qmap=B['ZZFeatureMap'](feature_dimension=n,reps=1,entanglement='full')
    ansatz=B[ansatz_name](num_qubits=n,reps=depth,entanglement='reverse_linear')
    snapshots=[];history=[]
    model=B['VQC'](sampler=B['StatevectorSampler'](default_shots=1024,seed=seed+(0 if ansatz_name=='RealAmplitudes' else 1)),
                   feature_map=qmap,ansatz=ansatz,optimizer=B['COBYLA'](maxiter=maxeval),
                   callback=lambda weights,loss:snapshots.append((np.array(weights,dtype=float).copy(),float(loss))))
    t0=time.perf_counter()
    # Callback stores only immutable snapshots; compute full train/val curves afterwards.
    model.fit(X['train'],y['train'])
    meta['fit_seconds']=time.perf_counter()-t0
    net=model.neural_network
    if not snapshots:raise RuntimeError('No objective callback history; cannot verify optimizer convergence')
    w_history=np.stack([p[0] for p in snapshots]); losses=np.array([p[1] for p in snapshots])
    np.savez_compressed(target/'objective_snapshots.npz',weights=w_history,losses=losses)
    for itera,(w,loss) in enumerate(snapshots,start=1):
        row={'iteration':itera,'objective':loss}
        if itera==1 or itera%accuracy_every==0 or itera in BUDGETS or itera==len(snapshots):
            row['train_acc']=float(accuracy_score(y['train'],quantum_predict(net,X['train'],w)))
            row['val_acc']=float(accuracy_score(y['val'],quantum_predict(net,X['val'],w)))
            row['val_balanced_acc']=float(balanced_accuracy_score(y['val'],quantum_predict(net,X['val'],w)))
        history.append(row)
    hist=pd.DataFrame(history)
    hist.to_csv(target/'per_iteration_training_curve.csv',index=False)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(9,4.5));ax.plot(hist.iteration,hist.objective);ax.set(xlabel='COBYLA objective evaluation',ylabel='Cross-entropy objective',title=key);fig.tight_layout();fig.savefig(target/'objective_curve.png',dpi=150);plt.close(fig)
    fig,ax=plt.subplots(figsize=(9,4.5));ax.plot(hist.iteration,hist.train_acc,label='Train');ax.plot(hist.iteration,hist.val_acc,label='Validation');ax.set(xlabel='COBYLA objective evaluation',ylabel='Accuracy',title=key);ax.legend();fig.tight_layout();fig.savefig(target/'accuracy_curve.png',dpi=150);plt.close(fig)
    checkpoint_rows=[]
    available=[b for b in BUDGETS if b<=len(snapshots)]
    for budget in available:
        best=int(np.argmin(losses[:budget]))
        w=w_history[best]
        p_tr=quantum_predict(net,X['train'],w)
        p_val=quantum_predict(net,X['val'],w)
        p_tst=quantum_predict(net,X['test'],w)
        checkpoint_rows.append({'budget':budget,'best_objective_eval':best+1,'best_training_loss':float(losses[best]),
              'training_accuracy':float(accuracy_score(y['train'],p_tr)),
              'validation_accuracy':float(accuracy_score(y['val'],p_val)),
              'validation_balanced_accuracy':float(balanced_accuracy_score(y['val'],p_val)),
              'test_accuracy_descriptive_not_selection':float(accuracy_score(y['test'],p_tst)),
              'test_balanced_accuracy_descriptive_not_selection':float(balanced_accuracy_score(y['test'],p_tst))})
        np.save(target/f'checkpoint_budget_{budget}.npy',w)
    pd.DataFrame(checkpoint_rows).to_csv(target/'iteration_budget_comparison.csv',index=False)
    checkpoint_best=max(checkpoint_rows,key=lambda r:(r['validation_balanced_accuracy'],-r['budget']))
    selected=checkpoint_best['budget']
    meta['selected_budget_on_clean_validation_only']=int(selected)
    meta['optimizer_evaluations_observed']=len(snapshots)
    # Quantum and RBF kernel hyperparameters tuned using validation TUNING half;
    # calibrate thresholds using DISJOINT validation CALIBRATION half.
    kernel_err=verify_state_kernel(B,X['val'][it[:4]])
    gamma,scale,klog=tune_clean_kernels(B,X['val'][it],y['val'][it])
    (target/'kernel_validation_tuning.json').write_text(json.dumps({'gamma':gamma,'quantum_scale':scale,
          'fidelity_implementation_max_delta':kernel_err,**klog},indent=2))
    meta.update({'rbf_gamma_tuned_clean':gamma,'q_input_scale_tuned_clean':scale})
    if attack_enabled:
        # At minimum evaluate 40 budget AND the best validation-selected checkpoint.
        compared=sorted({40,int(selected)}&{r['budget'] for r in checkpoint_rows})
        results=[]
        for budget in compared:
            w=np.load(target/f'checkpoint_budget_{budget}.npy')
            predict=lambda xx:quantum_predict(net,xx,w)
            for eps_idx,eps in enumerate(EPSILONS):
                eligible,adv,success=attack(X['test'],y['test'],predict,eps,
                         seed=seed+1009*eps_idx+13*n+19*depth+(0 if ansatz_name=='RealAmplitudes' else 10000))
                apath=target/f'budget{budget}_eps{eps}_attack_arrays.npz'
                np.savez_compressed(apath,eligible_index=eligible,adv_features=adv,successful=success)
                for references in REFERENCES:
                    for kernel in ['quantum','rbf']:
                        metric=score_and_metrics(X['val'][ic],X['test'],adv,eligible,
                              X['train'][:references],kernel,n,scale,gamma,B)
                        results.append({'seed':seed,'qubits':n,'depth':depth,'ansatz':ansatz_name,
                              'optimization_budget':budget,'epsilon':eps,'reference_n':references,
                              'kernel':kernel,'gamma':gamma,'quantum_input_scale':scale,
                              'n_successful_attacks':int(success.sum()),**metric})
        pd.DataFrame(results).to_csv(target/'matched_attack_detection_by_reference.csv',index=False)
    (target/'DONE.json').write_text(json.dumps({'complete':True,**meta},indent=2))
    print('COMPLETE:',key,'evals',len(snapshots),'best val budget',selected,'gamma',gamma,'scale',scale,flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--preflight',action='store_true',help='Only check dataset, split/variance invariants; no Qiskit needed')
    parser.add_argument('--smoke',action='store_true',help='One seed, 2 qubits, one depth, RealAmplitudes, max 40 iterations')
    parser.add_argument('--seeds',default='123,321,456,789,2026')
    parser.add_argument('--qubits',default='2,4,6,8')
    parser.add_argument('--depths',default='1,2,3')
    parser.add_argument('--ansatze',default='RealAmplitudes,EfficientSU2')
    parser.add_argument('--maxeval',type=int,default=200)
    parser.add_argument('--accuracy-every',type=int,default=1)
    parser.add_argument('--skip-attacks',action='store_true')
    parser.add_argument('--output',default='reviewer2_quantum_outputs')
    args=parser.parse_args()
    X,y,sha=load_dataset()
    expected='0a924b352d985cd26e8e644e5b11d0a6ad81821910d96b58e461d0cc172fd299'
    print('Original source-data SHA256:',sha,'archive hash matches:',sha==expected)
    if sha!=expected:raise RuntimeError('Dataset raw data mismatch with original Batch 6!')
    for n in (2,4,6,8):
        XX,yy,idx,it,ic,pca,_=prepare(123,n)
        print('PCA n',n,'variance',round(float(pca.explained_variance_ratio_.sum()),6),
              'split',tuple(len(idx[k]) for k in ('train','val','test')))
    if args.preflight:return
    B=qiskit_bindings()
    print('Qiskit version:',B['qiskit_version'])
    seeds=(123,) if args.smoke else parse_csv_int(args.seeds)
    qubits=(2,) if args.smoke else parse_csv_int(args.qubits)
    depths=(1,) if args.smoke else parse_csv_int(args.depths)
    ansatze=('RealAmplitudes',) if args.smoke else tuple(s.strip() for s in args.ansatze.split(','))
    for n in qubits:assert n in QUBITS
    for d in depths:assert d in DEPTHS
    for a in ansatze:assert a in ANSATZE
    output=Path(args.output);output.mkdir(exist_ok=True,parents=True)
    config=vars(args);config['source_sha256']=sha
    (output/'experiment_run_settings.json').write_text(json.dumps(config,indent=2))
    total=len(seeds)*len(qubits)*len(depths)*len(ansatze)
    print('New VQC training configurations:',total,'(full nominal design: 120)')
    failed=[]
    for seed in seeds:
        for n in qubits:
            for depth in depths:
                for ansatz in ansatze:
                    try:run_one(B,seed,n,depth,ansatz,40 if args.smoke else args.maxeval,output,
                                accuracy_every=args.accuracy_every,attack_enabled=not args.skip_attacks)
                    except Exception as exc:
                        failed.append({'seed':seed,'qubits':n,'depth':depth,'ansatz':ansatz,'error':repr(exc)})
                        print('FAILED',failed[-1]);traceback.print_exc()
                        (output/'failures.json').write_text(json.dumps(failed,indent=2))
    if failed:raise SystemExit(f'{len(failed)} actual runs failed; inspect failures.json. Do not report them as complete.')

if __name__=='__main__': main()
