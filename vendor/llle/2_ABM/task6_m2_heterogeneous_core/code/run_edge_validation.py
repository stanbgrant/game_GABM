"""Boundary pilot, automatic audit and summary; independent fixed seed family."""
import json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    cfg=json.loads((ROOT/'configs/scale_validation_30.json').read_text()); cfg.pop('include_scenarios',None)
    cfg.update(version='M2-edge-pilot-1',seed=2026110201,replicates=10,g_grid=[0,.4,.8],nu_grid=[.2,.8])
    cfg['include_scenarios']=['baseline']+[f'g{g:.2f}_nu{nu:.2f}' for g in cfg['g_grid'] for nu in cfg['nu_grid']]
    config=ROOT/'configs/edge_validation.json'; config.write_text(json.dumps(cfg,indent=2),encoding='utf8'); out=ROOT/'results/edge_validation'
    state=ROOT/'results/edge_validation_status.json'
    if state.exists(): raise FileExistsError(state)
    status={'state':'running'}; state.write_text(json.dumps(status),encoding='utf8')
    try:
        for script,args in [('code/paper_experiment.py',['--config',str(config),'--out',str(out)]),('analysis/audit_runs.py',[str(out)]),('analysis/summarize.py',[str(out)])]:
            with (ROOT/'results/edge_validation.log').open('a',encoding='utf8') as log:
                proc=subprocess.Popen([sys.executable,'-u',str(ROOT/script),*args],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace')
                for line in proc.stdout: print(line,end='',flush=True); log.write(line); log.flush()
                if proc.wait(): raise RuntimeError(script)
        audit=json.loads((out/'audit/audit.json').read_text())
        if audit['problems']: raise RuntimeError(audit['problems'])
        status['state']='complete'
    except Exception as exc: status.update(state='failed',error=repr(exc)); raise
    finally: state.write_text(json.dumps(status,indent=2),encoding='utf8')
if __name__=='__main__': main()
