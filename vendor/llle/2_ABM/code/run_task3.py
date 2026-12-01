"""Reproducible Task 3 validation and experiments. Run --phase validate first.

python code/run_task3.py --phase validate --output task3_benchmark/reproductions/run_001
python code/run_task3.py --phase experiments --workers 4 --output task3_benchmark/reproductions/run_001
python code/analyze_task3.py --output task3_benchmark/reproductions/run_001
"""
from paths import CODE_DIR, TEST_DIR, TASK3_DIR, CACHE_DIR, artifact, prepare, require_writable_run
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from statistics import NormalDist
import argparse
import csv
import hashlib
import json
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone, timedelta

from minimal_abm import (ROOT, CONFIG_PATH, Parameters, allocate, settle, imitate,
                         theory_drift, make_streams, resolve_config, run_replicate)
import numpy as np

OUTPUT = TASK3_DIR


def engine_hash():
    return hashlib.sha256((CODE_DIR / "minimal_abm.py").read_bytes()).hexdigest()


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")


def drift_validation(out, draws=20000):
    # Predeclared 19 conditions x 3 coordinates, familywise alpha=.01.
    conditions = []
    for mode in ("M0_expected", "M0_realized"):
        for case in "abcd":
            for name, q in [("interior", [.2,.3,.5]), ("initial", [.04,.03,.93])]:
                conditions.append((mode, case, name, q, 300, 0.0))
        conditions.append((mode, "b", "coexistence", [18/55,37/55,0], 550, 0.0))
    conditions.append(("M0_realized", "b", "interior_noise", [.2,.3,.5], 300, .05))
    zcrit = NormalDist().inv_cdf(1 - .01 / (2 * 3 * len(conditions)))
    rows=[]
    for index, (mode, case, name, q, n, noise) in enumerate(conditions):
        cfg=resolve_config(mode,case,{"population":{"n":n,"initial_shares":q,"require_interior":False},"economics":{"noise_halfwidth":noise}})
        p=Parameters.from_config(cfg)
        s=np.repeat(np.arange(3,dtype=np.uint8),allocate(n,q))
        actual_q=np.bincount(s,minlength=3)/n
        rng=make_streams(930031,index)
        delta=np.empty((draws,3))
        for r in range(draws):
            noise_u=rng["profit_noise"].random(n); detect_u=rng["detection"].random(n)
            refs=rng["strategy_update"].integers(0,n,n); switch_u=rng["strategy_update"].random(n)
            payoff,*_=settle(s,p,noise_u,detect_u)
            nxt,_=imitate(s,payoff,refs,switch_u,p)
            delta[r]=np.bincount(nxt,minlength=3)/n-actual_q
        target=theory_drift(actual_q,p)
        means=delta.mean(axis=0); se=delta.std(axis=0,ddof=1)/np.sqrt(draws)
        for k in range(3):
            error=abs(means[k]-target[k])
            passed=bool(error<=zcrit*se[k]+1e-12)
            rows.append({"mode":mode,"case":case,"state":name,"coordinate":["T","TW","N"][k],"n":n,"draws":draws,
                         "target":float(target[k]),"mc_mean":float(means[k]),"mc_se":float(se[k]),
                         "z":None if se[k]==0 else float((means[k]-target[k])/se[k]),"passed":passed})
        print(f"Drift {index+1}/{len(conditions)} {mode}/{case}/{name}: {'PASS' if all(r['passed'] for r in rows[-3:]) else 'FAIL'}",flush=True)
    with (artifact(out, "drift_test.csv")).open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    report={"engine_sha256":engine_hash(),"conditions":len(conditions),"coordinates":len(rows),"draws_per_condition":draws,
            "familywise_alpha":.01,"bonferroni_normal_critical_z":zcrit,"seed":930031,
            "criterion":"abs(mean-target) <= zcrit * empirical_standard_error + 1e-12; normal approximation",
            "all_passed":all(r["passed"] for r in rows),"max_abs_z":max(abs(r["z"]) for r in rows if r["z"] is not None),"rows":rows}
    save_json(artifact(out, "drift_test.json"),report)
    if not report["all_passed"]:
        raise RuntimeError("Drift test failed. Do not run production experiments.")


def validation(out):
    require_writable_run(out)
    prepare(out)
    test=subprocess.run([sys.executable,str(TEST_DIR/"test_minimal_abm.py")],capture_output=True,text=True)
    (artifact(out, "unit_tests.txt")).write_text(test.stdout+test.stderr,encoding="utf-8")
    if test.returncode:
        raise RuntimeError(test.stdout+test.stderr)
    print("Deterministic unit tests passed",flush=True)
    drift_validation(out)
    save_json(artifact(out, "validation.json"),{"passed":True,"engine_sha256":engine_hash(),"unit_test_exit_code":0,
                                    "test_source_sha256":hashlib.sha256((TEST_DIR/"test_minimal_abm.py").read_bytes()).hexdigest()})


def worker(job):
    mode,case,rep,cfg,out_string=job
    out=Path(out_string); group=artifact(out, "runs")/f"{case}_{mode}"
    group.mkdir(parents=True,exist_ok=True)
    signature=hashlib.sha256((json.dumps(cfg,sort_keys=True)+engine_hash()).encode()).hexdigest()
    path=group/f"rep_{rep:03d}.npz"
    if path.exists():
        with np.load(path,allow_pickle=False) as d:
            meta=json.loads(str(d["meta"]))
            if meta["signature"]!=signature:
                raise ValueError(f"Stale output {path}; use a separate output directory")
        return mode,case,rep,"cached"
    start=time.monotonic()
    checkpoint=out/"data"/"checkpoints"/f"{case}_{mode}"/f"rep_{rep:03d}_checkpoint.npz"
    checkpoint.parent.mkdir(parents=True,exist_ok=True)
    try:
        result=run_replicate(cfg,rep,checkpoint)
    except Exception as exc:
        save_json(group/f"rep_{rep:03d}_failure.json",{"error":repr(exc),"config":cfg,"replicate":rep})
        raise
    meta={"mode":mode,"case":case,"replicate":rep,"config":cfg,"signature":signature,"engine_sha256":engine_hash(),
          "extinction_times":result["extinction_times"],"fixation_time":result["fixation_time"],
          "fixation_strategy":result["fixation_strategy"],"payoff_kind":"expected" if mode=="M0_expected" else "realized",
          "detection_count_is_null":result["detections"] is None,"elapsed_seconds":time.monotonic()-start}
    arrays={k:result[k] for k in ("counts","switches","mean_profit","transitions")}
    if result["detections"] is not None: arrays["detections"]=result["detections"]
    np.savez_compressed(path,meta=np.array(json.dumps(meta,allow_nan=False)),**arrays)
    return mode,case,rep,round(meta["elapsed_seconds"],2)


def experiments(out,workers):
    require_writable_run(out)
    validation_record=json.loads((artifact(out, "validation.json")).read_text(encoding="utf-8"))
    if not validation_record["passed"] or validation_record["engine_sha256"]!=engine_hash():
        raise RuntimeError("Missing/current validation gate")
    import scipy, matplotlib
    manifest={"spec":"TW-ABM-1.0","date":datetime.now(timezone(timedelta(hours=8))).date().isoformat(),"engine_sha256":engine_hash(),"python":sys.version,
              "numpy":np.__version__,"scipy":scipy.__version__,"matplotlib":matplotlib.__version__,"platform":platform.platform(),
              "config_source_sha256":hashlib.sha256(CONFIG_PATH.read_bytes()).hexdigest(),
              "workers":workers,"source_hashes":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in CODE_DIR.glob("*.py")},
              "note":"No early stopping; same seed/replicate across cases and modes for paired comparisons; independent replicate IDs within each group.","configs":{}}
    jobs=[]
    for case in "abcd":
        for mode in ("M0_expected","M0_realized"):
            cfg=resolve_config(mode,case)
            manifest["configs"][f"{case}_{mode}"]=cfg
            for rep in range(cfg["run"]["replicates"]):
                jobs.append((mode,case,rep,cfg,str(out)))
    save_json(artifact(out, "manifest.json"),manifest)
    start=time.monotonic()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        pending=[pool.submit(worker,job) for job in jobs]
        for i,future in enumerate(as_completed(pending),1):
            result=future.result()
            if i%5==0 or i==1:
                print(f"Completed {i}/{len(jobs)}, last={result}, elapsed={time.monotonic()-start:.1f}s",flush=True)
    save_json(artifact(out, "experiment_complete.json"),{"runs":len(jobs),"elapsed_seconds":time.monotonic()-start,"engine_sha256":engine_hash()})


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--phase",choices=["validate","experiments","all"],default="validate")
    parser.add_argument("--workers",type=int,default=4)
    parser.add_argument("--output",type=Path,default=OUTPUT)
    args=parser.parse_args()
    require_writable_run(args.output)
    prepare(args.output)
    if args.phase in ("validate","all"):validation(args.output)
    if args.phase in ("experiments","all"):experiments(args.output,args.workers)
