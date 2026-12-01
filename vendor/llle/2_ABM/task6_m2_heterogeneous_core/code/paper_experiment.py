"""Reproducible M2 experiments. Analysis and plotting are separate processes."""
from __future__ import annotations
import argparse, hashlib, json, platform, sys, time, shutil
from pathlib import Path
import numpy as np
import pandas as pd
from model import M2IlleHeterogeneousCore, Parameters, allocate, ring_network

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT.parent / 'task13_empirical_parameterization/part2/processed/cost_population_train.csv'

def grid(side):
    if side < 3: raise ValueError('side must be at least 3')
    return tuple(np.array([((r+dr)%side)*side+(c+dc)%side for dr in (-1,0,1) for dc in (-1,0,1) if dr or dc], dtype=int) for r in range(side) for c in range(side))

def scenarios(cfg):
    base = cfg['parameters']
    yield 'baseline', 'baseline', dict(base), 'grid', False
    yield 'homogeneous_cost', 'mechanism', dict(base), 'grid', True
    yield 'no_inertia', 'mechanism', dict(base, zeta=0.0), 'grid', False
    yield 'ring', 'network', dict(base), 'ring', False
    for g in cfg['g_grid']:
        for nu in cfg['nu_grid']:
            yield f'g{g:.2f}_nu{nu:.2f}', 'sweep', dict(base, g=g, nu=nu), 'grid', False

def rng(seed, rep, stream):
    return np.random.default_rng(np.random.SeedSequence([seed, rep, stream]))

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--config', type=Path, default=ROOT/'configs/paper.json'); ap.add_argument('--out', type=Path, required=True); ap.add_argument('--limit', type=int); ap.add_argument('--replicates', type=int); ap.add_argument('--horizon', type=int)
    ap.add_argument('--resume',action='store_true')
    args=ap.parse_args(); cfg=json.loads(args.config.read_text(encoding='utf8'))
    if args.replicates is not None: cfg['replicates']=args.replicates
    if args.horizon is not None: cfg['horizon']=args.horizon; cfg['snapshot_periods']=[0, cfg['horizon']//2, cfg['horizon']]
    if args.limit is not None: cfg['scenario_limit']=args.limit
    out=args.out.resolve(); out.mkdir(parents=True, exist_ok=args.resume); raw=out/'raw'; raw.mkdir(exist_ok=args.resume)
    costs_all=pd.read_csv(SOURCE).cost.to_numpy(float); n=cfg['side']**2; h=cfg['horizon']; started=time.monotonic()
    chosen=list(scenarios(cfg))
    if 'include_scenarios' in cfg: chosen=[s for s in chosen if s[0] in cfg['include_scenarios']]
    chosen=chosen[:args.limit] if args.limit else chosen
    manifest={'config':cfg,'scenarios':[{'name':a,'group':b,'parameters':c,'network':d,'homogeneous':e} for a,b,c,d,e in chosen], 'cost_source':str(SOURCE), 'cost_sha256':digest(SOURCE), 'model_sha256':digest(ROOT/'code/model.py'), 'runner_sha256':digest(Path(__file__)), 'python':platform.python_version(), 'numpy':np.__version__, 'random_streams':{'cost':0,'initial':1,'detection':2,'choice':3}, 'network': 'periodic square Moore-8; ring degree 8', 'snapshot_convention':'states after t updates; t=0 initial', 'status':'running'}
    if args.resume and (out/'manifest.json').exists():
        previous=json.loads((out/'manifest.json').read_text(encoding='utf8'))
        for key in ['config','scenarios','cost_sha256','model_sha256','runner_sha256','python','numpy']:
            if previous[key]!=manifest[key]: raise ValueError(f'Resume mismatch: {key}')
    frozen=out/'provenance'; frozen.mkdir(exist_ok=True)
    for source in [Path(__file__),ROOT/'code/model.py',SOURCE,args.config]:
        target=frozen/source.name
        if not target.exists(): shutil.copy2(source,target)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
    completed=0; executed=0; total=len(chosen)*cfg['replicates']
    for name,group,params,network,homogeneous in chosen:
        for rep in range(cfg['replicates']):
            target=raw/f'{name}__{rep:03d}.npz'
            if args.resume and target.exists():
                with np.load(target) as saved:
                    if saved['states'].shape!=(h+1,n) or saved['payoffs'].shape!=(h,n): raise ValueError(f'Incomplete saved run: {target}')
                    for key in saved.files: saved[key]  # force decompression / CRC validation
                completed+=1
                continue
            (out/'current_run.json').write_text(json.dumps({'scenario':name,'rep':rep,'completed':completed,'total':total}),encoding='utf8')
            costs=rng(cfg['seed'],rep,0).choice(costs_all,n,replace=True); initial=allocate(n,cfg['initial_shares']); rng(cfg['seed'],rep,1).shuffle(initial)
            if homogeneous: costs[:]=costs.mean()
            neighbors=grid(cfg['side']) if network=='grid' else ring_network(n,8)
            m=M2IlleHeterogeneousCore(costs,initial,neighbors,p=Parameters(**params),seed=0)
            dr=rng(cfg['seed'],rep,2); cr=rng(cfg['seed'],rep,3)
            counts=np.empty((h+1,3),int); counts[0]=m.counts(); transitions=np.zeros((h,3,3),int); detected=np.zeros(h,int); exposure=np.zeros(h,int); alpha=np.zeros(h); theta=np.zeros(h); same=np.empty(h+1)
            neighbor_matrix=np.stack(neighbors)
            def agreement(): return np.mean(m.state[neighbor_matrix]==m.state[:,None])
            same[0]=agreement(); snaps={0:initial.copy()}; states=np.empty((h+1,n),dtype=np.uint8); states[0]=initial
            payoffs=np.empty((h,n)); historical_payoffs=np.empty((h,n)); detected_agents=np.zeros((h,n),dtype=bool)
            for t in range(h):
                m.injected_draws=(dr.random(n),cr.random(n)); m.step(); counts[t+1]=m.counts(); transitions[t]=m.last['transition']; detected[t]=m.last['detected']; exposure[t]=m.last['TW_before']; alpha[t]=m.last['alpha']; theta[t]=m.last['theta']; same[t+1]=agreement()
                states[t+1]=m.state
                payoffs[t]=m.payoff; historical_payoffs[t]=m.mean_profit
                for agent in m.agents: detected_agents[t,agent.index]=agent.detected
                if t+1 in cfg['snapshot_periods']: snaps[t+1]=m.state.copy()
            temporary=target.with_suffix('.partial.npz')
            np.savez_compressed(temporary,agent_ids=np.arange(n),neighbors=neighbor_matrix,payoffs=payoffs,historical_payoffs=historical_payoffs,detected_agents=detected_agents,costs=costs,initial=initial,states=states,counts=counts,transitions=transitions,detected=detected,exposure=exposure,alpha=alpha,theta=theta,agreement=same, snapshot_times=np.array(sorted(snaps)),snapshots=np.stack([snaps[t] for t in sorted(snaps)]),final=m.state)
            temporary.replace(target); completed+=1; executed+=1
            elapsed=time.monotonic()-started
            print(f'{name} | replicate {rep+1}/{cfg["replicates"]} | {completed}/{total} | elapsed {elapsed:.0f}s | remaining ~{(total-completed)*elapsed/executed/60:.1f} min | saved',flush=True)
        print(name, flush=True)
    manifest['elapsed_seconds']=time.monotonic()-started; manifest['status']='complete'; (out/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')

if __name__=='__main__': main()
