"""Exploratory follow-up of four boundary points selected after the main sweep."""
import argparse
from analyze_task4 import load,csvwrite
from run_task4 import execute,save
from task4_design import OUT,theory,REGIMES
from minimal_abm import np

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--workers',type=int,default=6);args=parser.parse_args()
    manifest,base=load(OUT)
    pairs={(.1,.55):'slow TW/N transient',(.3,.725):'sub-threshold deterministic coexistence',
           (.24,.6):'realized extinction near the coexistence boundary',(.36,.825):'strong realized extinction above the 1% resolution threshold'}
    pts=[p for p in manifest['points'] if (p['g'],p['nu']) in pairs]
    assert len(pts)==4
    save(OUT/'metadata/exploratory_selection.json',{'predeclared':False,'purpose':'Explain observed boundary deviations, not an independent confirmatory test',
        'points':[{**p,'reason':pairs[(p['g'],p['nu'])]} for p in pts]})
    rows=[]
    for cohort,label,n,h in [(3,'edge_longer_horizon',2700,20000),(4,'edge_larger_population',5400,10000)]:
        cfg=dict(manifest['config']);cfg.update(population=n,horizon=h)
        out=OUT/'diagnostics'/label;execute(cfg,pts,out,args.workers,cohort)
        _,groups=load(out)
        for mode,d in groups.items():
            for j,p in enumerate(pts):
                code=REGIMES.index(theory(p['g'],p['nu'])['regime']);i=p['id'];b=base[mode]
                row={'cohort':label,'mode':mode,'g':p['g'],'nu':p['nu'],'n':n,'horizon':h,
                     'base_mismatch':float(np.mean(b['classes'][:,i]!=code)),'followup_mismatch':float(np.mean(d['classes'][:,j]!=code)),
                     'base_fixation':float(np.mean(b['fixation_time'][:,i]>=0)),'followup_fixation':float(np.mean(d['fixation_time'][:,j]>=0))}
                for k,name in enumerate(['T','TW','N']):row['mean_'+name]=float(d['means'][:,j,k].mean())
                rows.append(row)
    csvwrite(OUT/'tables/exploratory_boundary_diagnostics.csv',rows)
    print('Exploratory boundary diagnostics complete.',flush=True)

if __name__=='__main__':main()
