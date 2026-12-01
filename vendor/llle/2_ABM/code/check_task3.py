"""Read-only integrity checks for stored Task 3 results."""
import json
from pathlib import Path
from minimal_abm import Engine
from paths import artifact
import numpy as np

def check(out):
    out=Path(out)
    manifest=json.loads(artifact(out,'manifest.json').read_text(encoding='utf-8'))
    total=0
    for key,cfg in manifest['configs'].items():
        files=sorted((artifact(out,'runs')/key).glob('rep_[0-9][0-9][0-9].npz'))
        assert len(files)==cfg['run']['replicates'],key
        for p in files:
            with np.load(p,allow_pickle=False) as d:
                meta=json.loads(str(d['meta'])); counts=d['counts']; trans=d['transitions']
                assert meta['config']==cfg and meta['engine_sha256']==manifest['engine_sha256']
                assert counts.shape==(cfg['run']['horizon']+1,3)
                assert np.all(counts>=0) and np.all(counts.sum(axis=1)==cfg['population']['n'])
                assert np.array_equal(trans.sum(axis=2),counts[:-1])
                assert np.array_equal(trans.sum(axis=1),counts[1:])
                cp=out/'data/checkpoints'/key/(p.stem+'_checkpoint.npz')
                engine=Engine.load(cp)
                assert engine.t==cfg['run']['horizon']
                assert np.array_equal(np.bincount(engine.strategy,minlength=3),counts[-1])
            total+=1
    return {'passed':True,'groups':len(manifest['configs']),'runs':total,'checkpoints':total,
            'checks':['historical provenance','population conservation','transition rows and columns','checkpoint restoration'],
            'simulations_rerun':0}
