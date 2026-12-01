"""Sequential reproducible scale validation with automatic audit and analysis."""
import json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
    record=ROOT/'results/scale_validation_status.json'
    if record.exists(): raise FileExistsError(record)
    status={'state':'running','completed':[]}
    def save(): record.write_text(json.dumps(status,indent=2),encoding='utf8')
    save()
    try:
        for side in [20,30]:
            cfg=json.loads((ROOT/'configs/horizon_pilot.json').read_text(encoding='utf8')); cfg.update(side=side,replicates=20,version='M2-scale-validation-1')
            config=ROOT/f'configs/scale_validation_{side}.json'; config.write_text(json.dumps(cfg,indent=2),encoding='utf8'); out=ROOT/f'results/scale_validation_{side}'
            status['current']=str(out); save()
            for script,args in [('code/paper_experiment.py',['--config',str(config),'--out',str(out)]),('analysis/audit_runs.py',[str(out)]),('analysis/summarize.py',[str(out)])]:
                subprocess.run([sys.executable,str(ROOT/script),*args],check=True)
            audit=json.loads((out/'audit/audit.json').read_text())
            if audit['problems']: raise RuntimeError(audit['problems'])
            status['completed'].append(str(out)); save()
        status['state']='complete'; save()
    except Exception as exc:
        status['state']='failed'; status['error']=repr(exc); save(); raise
if __name__=='__main__': main()
