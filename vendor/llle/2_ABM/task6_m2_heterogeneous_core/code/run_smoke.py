"""Small reproducible Task-6 run; production experiment design is intentionally not pre-run."""
from __future__ import annotations
import argparse
from pathlib import Path
import sys
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
from model import M2IlleHeterogeneousCore, Parameters, allocate, ring_network

TASK = Path(__file__).resolve().parents[1]
SOURCE = TASK.parents[0] / "task13_empirical_parameterization" / "part2" / "processed" / "cost_population_train.csv"

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=300); ap.add_argument("--steps", type=int, default=100); ap.add_argument("--seed", type=int, default=20261015)
    args = ap.parse_args(); rng = np.random.default_rng(args.seed)
    costs = rng.choice(pd.read_csv(SOURCE).cost.to_numpy(), args.n, replace=True)
    states = allocate(args.n, (.04, .03, .93)); rng.shuffle(states)
    model = M2IlleHeterogeneousCore(costs, states, ring_network(args.n), Parameters(), seed=args.seed + 1)
    path = np.empty((args.steps + 1, 3), int); path[0] = model.counts()
    for t in range(args.steps): model.step(); path[t + 1] = model.counts()
    out = TASK / "data" / "smoke"; out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / f"seed_{args.seed}.npz", path=path, costs=costs, final_states=model.state, parameters=np.array([repr(model.p)]))
    print({"final_counts": dict(zip(("T", "TW", "N"), path[-1].tolist())), "output": str(out)})
if __name__ == "__main__": main()
