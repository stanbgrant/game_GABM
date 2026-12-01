"""Task 5 production runner; independent Mesa paths and NumPy count benchmarks."""
import argparse, csv, json, hashlib, sys, time
from pathlib import Path
from dataclasses import asdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from minimal_abm import np, allocate
from m1_core import M1Core, CoreParameters, VERSION, mesa
from m1_numpy_reference import count_step
from paths import ABM_ROOT

OUT=ABM_ROOT/'task5_mesa_baseline'
BASE_SEED=20261005
POINTS=[('a',.1,.3),('b',.3,.4),('c',.3,.85),('d',.5,.5),
        ('edge_slow',.1,.55),('edge_small_T',.3,.725),('edge_extinction',.24,.6),('edge_strong_extinction',.36,.825)]


def save(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')


def signature():
    names=['code/m1_core.py','code/m1_numpy_reference.py','code/run_task5.py','tests/test_task5.py']
    return {name:hashlib.sha256((ABM_ROOT/name).read_bytes()).hexdigest() for name in names}


def design():
    specs=[]
    for j,(name,g,nu) in enumerate(POINTS):
        specs.append(dict(name=name,p=asdict(CoreParameters(g=g,nu=nu)),n=2700,H=10000,R=50,W=1000,cohort=j))
    for k,change in enumerate([{'name':'b_n1350','n':1350},{'name':'b_n5400','n':5400},
        {'name':'b_H20000','H':20000},{'name':'b_R100','R':100},
        {'name':'b_g029','g':.29},{'name':'b_nu041','nu':.41},{'name':'b_rho031','rho':.31}]):
        spec=dict(specs[1]);spec['p']=dict(spec['p']);spec['cohort']=100+k
        for key,value in change.items():
            if key in spec['p']:spec['p'][key]=value
            else:spec[key]=value
        specs.append(spec)
    return specs


def summarize_path(counts,switches,spec,engine,rep):
    n,h,w=spec['n'],spec['H'],spec['W']
    counts=np.asarray(counts); switches=np.asarray(switches)
    occupied=np.count_nonzero(counts,axis=1)
    fixed=np.where(occupied==1)[0]
    fixation=int(fixed[0]) if len(fixed) else -1
    terminal=counts[h-w:h]/n
    row={'scenario':spec['name'],'engine':engine,'replicate':rep,'n':n,'H':h,
         'fixation_time':fixation,'fixation_strategy':int(counts[-1].argmax()) if fixation>=0 else -1,
         'switching_all':float(switches.sum()/(n*h)),
         'switching_terminal':float(switches[h-w:h].sum()/(n*w)),
         'switching_before_absorption':float(switches[:fixation if fixation>=0 else h].mean()/n),
         'restricted_absorption_time':fixation if fixation>=0 else h}
    for k,label in enumerate(['T','TW','N']):
        zero=np.where(counts[:,k]==0)[0]
        row.update({f'mean_{label}':float(terminal[:,k].mean()),f'final_{label}':float(counts[-1,k]/n),
                    f'extinction_{label}':int(zero[0]) if len(zero) else -1,
                    f'variance_{label}':float(terminal[:,k].var()),
                    f'window_change_{label}':float(terminal[w//2:,k].mean()-terminal[:w//2,k].mean())})
    return row


def mesa_worker(job):
    spec,rep,sig=job
    path=OUT/'data/mesa'/spec['name']/f'rep_{rep:03d}.npz'
    if path.exists():
        with np.load(path) as d:
            if str(d['signature'])!=sig:raise RuntimeError('Stale outputs; use a fresh output directory')
            return json.loads(str(d['row']))
    n,h=spec['n'],spec['H']
    s=np.repeat(np.arange(3),allocate(n,[.04,.03,.93]))
    seed=int(np.random.SeedSequence([BASE_SEED,spec['cohort'],0,rep]).generate_state(1)[0])
    m=M1Core(s,CoreParameters(**spec['p']),seed)
    counts=np.empty((h+1,3),dtype=np.int32);counts[0]=m.counts()
    switches=np.zeros(h,dtype=np.int32)
    for t in range(h):
        if np.count_nonzero(counts[t])==1:
            counts[t+1:]=counts[t];break
        m.step();counts[t+1]=m.counts();switches[t]=m.last['switch_count']
    row=summarize_path(counts,switches,spec,'Mesa_M1',rep)
    path.parent.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(path,counts=counts,switches=switches,row=json.dumps(row),signature=sig,
        detection_rng=repr(m.detection_rng.getstate()),choice_rng=repr(m.choice_rng.getstate()))
    return row


def numpy_batch(spec,rule,sig):
    engine='NumPy_M1' if rule=='ille_best' else 'NumPy_M0_supplement'
    path=OUT/'data'/engine/(spec['name']+'.npz')
    if path.exists():
        with np.load(path) as d:
            if str(d['signature'])!=sig:raise RuntimeError('Stale NumPy output')
            return json.loads(str(d['rows']))
    n,h,r=spec['n'],spec['H'],spec['R']
    rng=np.random.default_rng(np.random.SeedSequence([BASE_SEED,spec['cohort'],1 if rule=='ille_best' else 2]))
    counts=np.empty((h+1,r,3),dtype=np.int32)
    counts[0]=allocate(n,[.04,.03,.93]);sw=np.zeros((h,r),dtype=np.int32)
    p=CoreParameters(**spec['p'])
    for t in range(h):
        active=np.count_nonzero(counts[t],axis=1)>1
        counts[t+1]=counts[t]
        if not active.any():counts[t+1:]=counts[t];break
        counts[t+1,active],sw[t,active],_=count_step(counts[t,active],p,rng,rule)
    rows=[summarize_path(counts[:,j],sw[:,j],spec,engine,j) for j in range(r)]
    path.parent.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(path,counts=counts,switches=sw,rows=json.dumps(rows),signature=sig,rng_final=json.dumps(rng.bit_generator.state))
    return rows


def historical(specs):
    rows=[]
    for spec in specs[:4]:
        folder=ABM_ROOT/'task3_benchmark/data/runs'/f"{spec['name']}_M0_realized"
        for rep in range(50):
            with np.load(folder/f'rep_{rep:03d}.npz') as d:
                rows.append(summarize_path(d['counts'],d['switches'],spec,'Historical_M0',rep))
    manifest=json.loads((ABM_ROOT/'task4_g_nu_sweep/metadata/manifest.json').read_text(encoding='utf-8'))
    for spec in specs[4:8]:
        point=next(p for p in manifest['points'] if abs(p['g']-spec['p']['g'])<1e-8 and abs(p['nu']-spec['p']['nu'])<1e-8)
        for rep in range(50):
            with np.load(ABM_ROOT/f'task4_g_nu_sweep/data/seeds/M0_realized_seed_{rep:03d}.npz') as d:
                i=int(np.where(d['point_ids']==point['id'])[0][0]);fix=int(d['fixation_time'][i]);h=spec['H']
                row={'scenario':spec['name'],'engine':'Historical_M0','replicate':rep,'n':spec['n'],'H':h,
                     'fixation_time':fix,'fixation_strategy':int(d['final_counts'][i].argmax()) if fix>=0 else -1,
                     'switching_all':None,'switching_terminal':None,'switching_before_absorption':None,
                     'restricted_absorption_time':fix if fix>=0 else h}
                for k,label in enumerate(['T','TW','N']):
                    mean=float(d['terminal_sum'][i,k]/(spec['n']*spec['W']))
                    row.update({f'mean_{label}':mean,f'final_{label}':float(d['final_counts'][i,k]/spec['n']),
                        f'extinction_{label}':int(d['extinction_times'][i,k]),
                        f'variance_{label}':float(d['terminal_squares'][i,k]/(spec['W']*spec['n']**2)-mean**2),
                        f'window_change_{label}':float((d['late_sum'][i,k]-d['early_sum'][i,k])/(spec['n']*spec['W']/2))})
                rows.append(row)
    return rows


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--workers',type=int,default=4);args=ap.parse_args()
    gate=json.loads((OUT/'validation/validation.json').read_text(encoding='utf-8'))
    if not gate['passed']:raise RuntimeError('Validation has not passed')
    specs=design();hashes=signature();sig=hashlib.sha256(json.dumps([specs,hashes],sort_keys=True).encode()).hexdigest()
    if any(hashes[k]!=v for k,v in gate['source_hashes'].items()):raise RuntimeError('Validation source signature is stale')
    save(OUT/'metadata/manifest.json',{'version':VERSION,'source_hashes':hashes,'signature':sig,'scenarios':specs,
         'seed':BASE_SEED,'numpy':np.__version__,'mesa':mesa.__version__,'python':sys.version,
         'initial_shares':[.04,.03,.93],'terminal_states':'s[H-W:H]; switches are updates t=H-W,...,H-1',
         'pure_absorption':'Extend counts exactly to H; omitted detection events are not estimated after absorption',
         'historical':'Task3/4 artifacts read only. Four boundary M0 supplements recover switching not stored by Task4.',
         'scope':'Validation and lightweight robustness only; no formal parameter sensitivity or calibration'})
    started=time.monotonic();rows=historical(specs)
    jobs=[(spec,r,sig) for spec in specs for r in range(spec['R'])]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures=[pool.submit(mesa_worker,j) for j in jobs]
        for i,f in enumerate(as_completed(futures),1):
            rows.append(f.result())
            if i%25==0:print(f'Mesa {i}/{len(jobs)} elapsed={time.monotonic()-started:.1f}s',flush=True)
    for spec in specs:
        rows.extend(numpy_batch(spec,'ille_best',sig))
        if spec not in specs[:4]:rows.extend(numpy_batch(spec,'pairwise',sig))
        print(f"NumPy completed {spec['name']} elapsed={time.monotonic()-started:.1f}s",flush=True)
    target=OUT/'tables/replicates.csv';target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    save(OUT/'metadata/complete.json',{'runs':len(rows),'mesa_runs':len(jobs),'elapsed_seconds':time.monotonic()-started,'signature':sig})


if __name__=='__main__':main()
