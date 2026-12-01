"""Independent-seed local g validation; run in visible terminal."""
import json,subprocess,sys,time,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--large',action='store_true'); args=parser.parse_args()
    record=ROOT/('results/large_scale_status.json' if args.large else 'results/local_scale_status.json')
    if record.exists(): raise FileExistsError(record)
    status={'state':'running','completed':[],'seed':2026110102}; log=ROOT/('results/large_scale.log' if args.large else 'results/local_scale.log')
    def save(): record.write_text(json.dumps(status,indent=2),encoding='utf8')
    save()
    try:
        for side in ([50] if args.large else [20,30]):
            cfg=json.loads((ROOT/'configs/scale_validation_20.json').read_text()); cfg.update(side=side,seed=2026110102,version='M2-local-scale-1',g_grid=[.3,.4,.5],replicates=20,include_scenarios=['baseline','g0.30_nu0.40','g0.40_nu0.40','g0.50_nu0.40'])
            config=ROOT/f'configs/local_scale_{side}.json'; config.write_text(json.dumps(cfg,indent=2),encoding='utf8'); out=ROOT/f'results/local_scale_{side}'; status['current']=str(out); save()
            for script,args in [('code/paper_experiment.py',['--config',str(config),'--out',str(out)]),('analysis/audit_runs.py',[str(out)]),('analysis/summarize.py',[str(out)])]:
                with log.open('a',encoding='utf8') as f:
                    proc=subprocess.Popen([sys.executable,'-u',str(ROOT/script),*args],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace')
                    for line in proc.stdout: print(line,end='',flush=True); f.write(line); f.flush()
                    if proc.wait(): raise RuntimeError(f'{script} failed')
            audit=json.loads((out/'audit/audit.json').read_text())
            if audit['problems']: raise RuntimeError(audit['problems'])
            status['completed'].append(str(out)); save()
        status['state']='complete'; save(); print('All runs and audits complete.',flush=True)
    except Exception as exc: status['state']='failed'; status['error']=repr(exc); save(); raise
if __name__=='__main__': main()
