"""Reproducible Task 4 sweep. Validation is required before production."""
import argparse,json,time,hashlib,sys,os,subprocess
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
from datetime import datetime,timezone
from minimal_abm import np,allocate
from paths import ABM_ROOT
from task4_design import OUT,design,points,source_hash,CONFIG
from task4_kernel import step

def save(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')

def worker(job):
    mode,rep,cfg,pts,cohort,folder,signature=job
    path=Path(folder)/f'{mode}_seed_{rep:03d}.npz'
    if path.exists():
        with np.load(path,allow_pickle=False) as d:
            assert str(d['signature'])==signature,'Stale output: use a fresh directory'
        return 'cached'
    rng=np.random.default_rng(np.random.SeedSequence([cfg['base_seed'],cohort,0 if mode=='M0_expected' else 1,rep]))
    n=cfg['population'];h=cfg['horizon'];w=cfg['terminal_window'];m=len(pts)
    counts=np.tile(allocate(n,cfg['initial_shares']),(m,1));g=np.array([p['g'] for p in pts]);nu=np.array([p['nu'] for p in pts])
    sums=np.zeros((m,3),dtype=np.int64);early=sums.copy();late=sums.copy();previous=sums.copy();squares=np.zeros((m,3))
    fixes=np.full(m,-1,dtype=np.int32);extinct=np.full((m,3),-1,dtype=np.int32)
    times=np.unique([0,100,500,1000,2000,h//2,h-2*w,h-w,h-w//2,h]);times=times[(times>=0)&(times<=h)]
    snapshots=[];started=time.perf_counter()
    for t in range(h+1):
        if t in times:snapshots.append(counts.copy())
        if h-2*w<=t<h-w:previous+=counts
        if h-w<=t<h:
            sums+=counts;squares+=counts.astype(float)**2
            if t<h-w//2:early+=counts
            else:late+=counts
        if t==h:break
        active=np.count_nonzero(counts,axis=1)>1
        if np.any(active):counts[active]=step(counts[active],g[active],nu[active],mode,rng)
        newfix=(fixes<0)&(np.count_nonzero(counts,axis=1)==1);fixes[newfix]=t+1
        extinct[(extinct<0)&(counts==0)]=t+1
    assert np.all(counts>=0) and np.all(counts.sum(axis=1)==n)
    path.parent.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(path,signature=np.array(signature),point_ids=np.array([p['id'] for p in pts]),
        terminal_sum=sums,terminal_squares=squares,early_sum=early,late_sum=late,previous_sum=previous,
        final_counts=counts,fixation_time=fixes,extinction_times=extinct,snapshot_times=times,snapshots=np.stack(snapshots),
        rng_final=np.array(json.dumps(rng.bit_generator.state)),elapsed_seconds=time.perf_counter()-started)
    return round(time.perf_counter()-started,2)

def execute(cfg,pts,out,workers,cohort=0):
    signature=hashlib.sha256((source_hash()+json.dumps(cfg,sort_keys=True)+json.dumps(pts,sort_keys=True)+str(cohort)).encode()).hexdigest()
    manifest=out/'metadata/manifest.json'
    if manifest.exists():assert json.loads(manifest.read_text(encoding='utf-8'))['signature']==signature,'Existing run differs'
    save(manifest,{'config':cfg,'points':pts,'signature':signature,'source_hash':source_hash(),'cohort':cohort,
        'python':sys.version,'numpy':np.__version__,'workers':workers,'created_utc':datetime.now(timezone.utc).isoformat(),
        'source_files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),Path(__file__).with_name('task4_kernel.py'),Path(__file__).with_name('task4_design.py'),CONFIG]},
        'absorption_handling':'Pure states extended exactly to H with unchanged counts; no truncation of statistics. Mixed states never prematurely stopped.'})
    jobs=[(mode,r,cfg,pts,cohort,str(out/'data/seeds'),signature) for mode in cfg['modes'] for r in range(cfg['replicates'])]
    start=time.monotonic()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures={pool.submit(worker,j):j[:2] for j in jobs}
        for i,f in enumerate(as_completed(futures),1):
            result=f.result()
            save(out/'metadata/progress.json',{'completed_seed_batches':i,'total_seed_batches':len(jobs),'elapsed_seconds':time.monotonic()-start})
            print(f'{i}/{len(jobs)} {futures[f]} {result}s elapsed={time.monotonic()-start:.1f}s',flush=True)
    save(out/'metadata/complete.json',{'seed_batches':len(jobs),'point_mode_replicate_runs':len(pts)*len(jobs),'elapsed_seconds':time.monotonic()-start,'signature':signature})

def main():
    p=argparse.ArgumentParser();p.add_argument('--phase',choices=['validate','sweep','all'],default='all');p.add_argument('--workers',type=int,default=6);p.add_argument('--output',type=Path,default=OUT)
    args=p.parse_args();out=args.output
    if args.phase in ['validate','all']:
        cp=subprocess.run([sys.executable,'-B',str(ABM_ROOT/'tests/test_task4.py')],capture_output=True,text=True,encoding='utf-8',errors='replace')
        (out/'validation').mkdir(parents=True,exist_ok=True);(out/'validation/tests.txt').write_text(cp.stdout+cp.stderr,encoding='utf-8')
        if cp.returncode:raise RuntimeError(cp.stdout+cp.stderr)
        save(out/'validation/gate.json',{'passed':True,'source_hash':source_hash()});print(cp.stdout+cp.stderr,flush=True)
    if args.phase in ['sweep','all']:
        gate=json.loads((out/'validation/gate.json').read_text(encoding='utf-8'));assert gate['passed'] and gate['source_hash']==source_hash()
        cfg=design();execute(cfg,points(cfg),out,args.workers)

if __name__=='__main__':main()
