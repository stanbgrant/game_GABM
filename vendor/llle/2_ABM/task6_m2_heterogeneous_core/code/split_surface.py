"""Create disjoint scenario shards and desktop transfer package; retain originals."""
from pathlib import Path
import hashlib,json,shutil,zipfile
ROOT=Path(__file__).resolve().parents[1]; ABM=ROOT.parent; source=ROOT/'results/formal_surface'; m=json.loads((source/'manifest.json').read_text()); items=m['scenarios']; split=(len(items)+1)//2
parts={'local':items[:split],'desktop':items[split:]}; print('scenario counts',[(k,len(v)) for k,v in parts.items()])
for name,scenes in parts.items():
    out=ROOT/'results'/f'formal_surface_{name}'; out.mkdir(exist_ok=False); raw=out/'raw'; raw.mkdir()
    cfg=dict(m['config']); cfg['include_scenarios']=[s['name'] for s in scenes]; config=ROOT/'configs'/f'formal_surface_{name}.json'; config.write_text(json.dumps(cfg,indent=2),encoding='utf8')
    manifest=dict(m); manifest.update(config=cfg,scenarios=scenes,status='running'); (out/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
    copied=0
    for s in scenes:
        for rep in range(cfg['replicates']):
            p=source/'raw'/f"{s['name']}__{rep:03d}.npz"
            if p.exists(): shutil.copy2(p,raw/p.name); copied+=1
    print(name,'existing runs copied',copied)
archive=ROOT/'M2台式机分片任务.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,allowZip64=True) as z:
    for folder in ['code','analysis','plotting','configs']:
        for p in (ROOT/folder).rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts: z.write(p,p.relative_to(ABM.parent))
    for p in (ROOT/'results/formal_surface_desktop').rglob('*'):
        if p.is_file(): z.write(p,p.relative_to(ABM.parent))
    p=ABM/'task13_empirical_parameterization/part2/processed/cost_population_train.csv'; z.write(p,p.relative_to(ABM.parent))
    p=ABM/'requirements.txt'; z.write(p,p.relative_to(ABM.parent))
    z.writestr('任务说明.txt','在桌面机器解压后使用 Codex。保留代码、配置、成本文件和随机数规则。为 formal_surface_desktop 独立执行，逐运行保存，输出目录保持分开。环境可能与原机器不同，禁止修改经济机制，保留环境和哈希。完成后打包整个 formal_surface_desktop 目录及环境信息以供合并。\n')
print('package',archive)
