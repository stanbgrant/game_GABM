"""Render saved Task 3 data with current plotting conventions; no simulation or ODE solve."""
import argparse, hashlib, json, os, sys
from pathlib import Path
from paths import ABM_ROOT, TASK3_DIR, CACHE_DIR
from minimal_abm import ROOT
import numpy as np
os.environ.setdefault('MPLCONFIGDIR',str(CACHE_DIR/'matplotlib'))
import matplotlib
matplotlib.use('Agg')
from task3_plotting import figures, MODES, NAMES
from shared.plotting.style import apply_paper_style

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,default=TASK3_DIR)
    parser.add_argument('--output',type=Path,default=TASK3_DIR/'style_preview')
    args=parser.parse_args();source=args.input.resolve();out=args.output.resolve()
    # Existing historical task directories and their scientific subfolders are protected.
    if out==source or any(out==source/p or (source/p) in out.parents for p in ['data','figures','tables','validation','metadata']):
        parser.error('Use a separate preview directory, not a historical artifact directory.')
    inputs=[source/'metadata/manifest.json']
    manifest=json.loads(inputs[0].read_text(encoding='utf-8'));groups={}
    for case in 'abcd':
        for mode in MODES:
            key=f'{case}_{mode}';cfg=manifest['configs'][key]
            files=sorted((source/'data/runs'/key).glob('rep_[0-9][0-9][0-9].npz'))
            assert len(files)==cfg['run']['replicates']
            arrays=[]
            for p in files:
                with np.load(p,allow_pickle=False) as d:
                    meta=json.loads(str(d['meta']))
                    assert meta['config']==cfg and meta['engine_sha256']==manifest['engine_sha256']
                    arrays.append(d['counts']/cfg['population']['n'])
            inputs.extend(files)
            q=np.stack(arrays);h=cfg['run']['horizon'];w=cfg['run']['terminal_window']
            table=source/'tables/paths'/f'paths_{key}.csv';inputs.append(table)
            curve=np.genfromtxt(table,delimiter=',',names=True)
            ode=np.column_stack([curve['ode_'+n] for n in NAMES]);terminal=q[:,h-w:h];means=terminal.mean(axis=1)
            assert len(ode)==q.shape[1]
            for k,n in enumerate(NAMES):np.testing.assert_allclose(q.mean(axis=0)[:,k],curve['mean_'+n],rtol=1e-12,atol=1e-14)
            groups[key]={'q':q,'ode':ode,'terminal':terminal,'means':means,'se':means.std(axis=0,ddof=1)/np.sqrt(len(q)),
                         'alive':(q[:,-1,0]>0)&(q[:,-1,1]>0),'cfg':cfg}
    before={str(p.relative_to(source)):sha(p) for p in inputs}
    out.mkdir(parents=True,exist_ok=True)
    font=apply_paper_style();figures(out,groups)
    assert before=={str(p.relative_to(source)):sha(p) for p in inputs}
    historical=json.loads((source/'metadata/migration_record.json').read_text(encoding='utf-8'))
    retained=0
    for entry in historical['files']:
        p=ROOT/entry['new']
        if p.is_relative_to(source) and p.suffix not in ['.md','.py']:
            assert sha(p)==entry['sha256_before'],p
            retained+=1
    from PIL import Image
    dimensions={}
    for p in (out/'figures').glob('*.png'):
        with Image.open(p) as im:dimensions[p.name]={'pixels':im.size,'dpi':im.info.get('dpi')}
    record={'purpose':'paper style preview from historical results','simulations_rerun':0,'ode_resolved':False,
            'font_file':font,'math_font':'STIX','input_hashes':before,'historical_artifacts_unchanged':retained,
            'source_hashes':{str(p.relative_to(ABM_ROOT)):sha(p) for p in [Path(__file__),ABM_ROOT/'code/task3_plotting.py',*sorted((ABM_ROOT/'shared/plotting').glob('*.py'))]},
            'outputs':{p.name:sha(p) for p in (out/'figures').glob('*')},'png_dimensions':dimensions}
    (out/'preview_manifest.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
    (out/'README.md').write_text('# 统一论文绘图风格预览\n\n基于历史 Task 3 数据重绘，未重跑 ABM 或 ODE。原始图表及记录保留。\n\n[完整图注](captions.md) · [绘图规范](../../shared/plotting/README.md)\n\n![时间路径](figures/time_paths.png)\n\n![末期窗口](figures/terminal_distributions.png)\n\n![案例 b](figures/case_b_quasi_stationary.png)\n\n每张图同时提供 PNG、SVG 和 PDF；来源哈希、实际字体与导出信息见 preview_manifest.json。\n',encoding='utf-8')
    print(json.dumps({'output':str(out),'font':font,'historical_artifacts_unchanged':retained,'figures':len(record['outputs']),'png_dimensions':dimensions},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
