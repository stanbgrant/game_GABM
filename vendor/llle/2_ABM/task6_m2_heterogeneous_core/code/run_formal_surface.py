"""Formal 221-point finite-horizon parameter surface; restart-safe launcher."""
import json,subprocess,sys,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    out=ROOT/'results/formal_surface'; config=ROOT/'configs/formal_surface.json'
    if not config.exists():
        cfg=json.loads((ROOT/'configs/scale_validation_30.json').read_text()); cfg.update(version='M2-formal-surface-1',seed=2026110203,replicates=20,g_grid=[round(i*.05,2) for i in range(17)],nu_grid=[round(.2+i*.05,2) for i in range(13)])
        cfg['include_scenarios']=['baseline']+[f'g{g:.2f}_nu{nu:.2f}' for g in cfg['g_grid'] for nu in cfg['nu_grid'] if (g,nu)!=(.7,.4)]
        config.write_text(json.dumps(cfg,indent=2),encoding='utf8')
    statusfile=ROOT/'results/formal_surface_status.json'; status={'state':'running','planned_runs':4420}; statusfile.write_text(json.dumps(status),encoding='utf8')
    try:
        for script,args in [('code/paper_experiment.py',['--config',str(config),'--out',str(out),'--resume']),('analysis/audit_runs.py',[str(out)]),('analysis/summarize.py',[str(out)])]:
            status['stage']=script; statusfile.write_text(json.dumps(status),encoding='utf8')
            with (ROOT/'results/formal_surface.log').open('a',encoding='utf8') as log:
                proc=subprocess.Popen([sys.executable,'-u',str(ROOT/script),*args],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace')
                for line in proc.stdout: print(line,end='',flush=True); log.write(line); log.flush()
                if proc.wait(): raise RuntimeError(f'{script} failed; see log and current_run.json')
            if 'audit_runs' in script:
                if json.loads((out/'audit/audit.json').read_text())['problems']: raise RuntimeError('Audit problems; analysis stopped')
        status['state']='complete'
    except Exception as exc:
        status.update(state='failed',error=repr(exc),traceback=traceback.format_exc()); raise
    finally: statusfile.write_text(json.dumps(status,indent=2),encoding='utf8')
if __name__=='__main__': main()
