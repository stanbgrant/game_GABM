"""TW-ABM-1.0 M0 only. T=0, TW=1, N=2; settle before synchronous imitation.

No optional M1 mechanism is implemented. Disabled historical counters are
diagnostics only; all payoffs depend exclusively on the current strategy mix.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
import json
import math
import sys

from paths import PROJECT_ROOT as ROOT, CONFIG_PATH
sys.path.append(str(ROOT / ".python_packages"))
import numpy as np


STREAM_NAMES = ("graph", "initial_strategy", "initial_history", "profit_noise", "detection", "strategy_update")
T, TW, N = 0, 1, 2


def merge(base, overrides):
    out = deepcopy(base)
    for key, value in overrides.items():
        if key not in out:
            raise ValueError(f"Unknown configuration key: {key}")
        out[key] = merge(out[key], value) if isinstance(value, dict) else deepcopy(value)
    return out


def resolve_config(preset="M0_expected", case="b", overrides=None):
    bundle = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    cfg = merge(merge(bundle["base"], bundle["presets"][preset]), bundle["cases"][case]["overrides"])
    if overrides:
        cfg = merge(cfg, overrides)
    validate_config(cfg)
    return cfg


def allocate(n, shares):
    raw = n * np.asarray(shares, dtype=float)
    counts = np.floor(raw).astype(np.int64)
    order = np.argsort(-(raw - counts), kind="stable")
    counts[order[:n - int(counts.sum())]] += 1
    return counts


def validate_config(cfg):
    template = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))["base"]

    def structure(value, ref, path=""):
        if isinstance(ref, dict):
            if not isinstance(value, dict) or set(value) != set(ref):
                raise ValueError(f"Missing/unknown keys: {path}")
            for k in ref:
                structure(value[k], ref[k], path + "." + k)
        elif isinstance(value, float) and not math.isfinite(value):
            raise ValueError(f"Nonfinite field: {path}")

    structure(cfg, template)

    def require(ok, message):
        if not ok:
            raise ValueError(message)

    def integer(v, minimum):
        return type(v) is int and v >= minimum

    e, l, p, r = cfg["economics"], cfg["learning"], cfg["population"], cfg["run"]
    require(cfg["mode"] in ("M0_expected", "M0_realized"), "Only M0 modes are implemented")
    require(all(type(v) is bool and not v for v in cfg["mechanisms"].values()), "All M0 mechanisms must be false")
    require(integer(p["n"], 2), "n must be an integer >= 2")
    q = np.asarray(p["initial_shares"], dtype=float)
    require(q.shape == (3,) and np.all(np.isfinite(q)) and np.all(q >= 0) and abs(q.sum() - 1) < 1e-12, "Invalid shares")
    require(type(p["require_interior"]) is bool, "require_interior must be bool")
    require(not p["require_interior"] or np.all(allocate(p["n"], q) > 0), "Rounded initialization loses a strategy")
    require(all(type(v) in (int, float) and math.isfinite(v) for v in e.values()), "Invalid economic scalar")
    require(e["phi0"] > 0 and 0 < e["c0"] < 1 and e["sigma"] > 0 and e["g"] >= 0, "Invalid economics")
    require(0 < e["mu"] < min(e["c0"], e["sigma"]) and 0 < e["rho"] < 1, "Invalid costs/loss")
    require(0 <= e["nu0"] <= 1 and e["beta"] > 0, "Invalid detection parameters")
    b = [1 + e["sigma"] - e["c0"] + e["g"], 1, 1 + e["sigma"] - e["mu"], 1 - e["rho"]]
    require(0 <= e["noise_halfwidth"] < min(b), "Nonpositive profit domain")
    require(cfg["mode"] != "M0_expected" or e["noise_halfwidth"] == 0, "Expected mode requires zero noise")
    require(l["rule"] == "pairwise" and type(l["profit_window"]) is int and l["profit_window"] == 1 and type(l["peer_window"]) is int and l["peer_window"] == 1, "M0 has no memory updating")
    require(l["inertia"] == 0 and 0 < l["pair_intensity"] <= 1, "Invalid M0 learning")
    require(l["tie_policy"] == "exact_cross_strategy_stay", "Unknown tie policy")
    require(cfg["network"]["kind"] == "global", "M0 has no network")
    require(cfg["punishment"] == {"duration": 1, "policy": "tw_state_calendar", "redetect_during_penalty": False}, "M0 requires one-period punishment")
    require(integer(r["horizon"], 1) and integer(r["replicates"], 1) and integer(r["base_seed"], 0), "Invalid run integers")
    require(integer(r["terminal_window"], 1) and r["terminal_window"] <= r["horizon"], "Invalid terminal window")
    require(integer(r["burn_in"], 0) and r["burn_in"] <= r["horizon"] - r["terminal_window"], "Invalid burn-in")
    require(r["early_stop"] is False, "Early stopping is disabled")
    require(cfg["timing"] == "settle_then_synchronous_update", "Wrong timing")
    require(cfg["random"] == {"generator": "PCG64", "streams": list(STREAM_NAMES)}, "Wrong random stream contract")
    init = cfg["initialization"]
    require(init["allocation"] == "largest_remainder_T_TW_N" and 0 <= init["history_noise_halfwidth"] < 1, "Invalid initialization")


@dataclass(frozen=True)
class Parameters:
    n: int
    expected: bool
    phi: float
    sigma: float
    cost: float
    gain: float
    mu: float
    rho: float
    nu: float
    beta: float
    noise: float
    intensity: float
    bound: float

    @classmethod
    def from_config(cls, cfg):
        validate_config(cfg)
        e = cfg["economics"]
        b = [1 + e["sigma"] - e["c0"] + e["g"], 1, 1 + e["sigma"] - e["mu"], 1 - e["rho"]]
        return cls(cfg["population"]["n"], cfg["mode"] == "M0_expected", e["phi0"], e["sigma"], e["c0"], e["g"], e["mu"], e["rho"], e["nu0"], e["beta"], e["noise_halfwidth"], cfg["learning"]["pair_intensity"], e["phi0"] * (max(b) - min(b) + 2 * e["noise_halfwidth"]))


def awareness(q, beta=1.0):
    x, y = q[:2]
    if y <= 0:
        return 0.0
    if x <= 0:
        return 1.0
    z = beta * (math.log(y) - math.log(x))
    if z >= 0:
        return 1 / (1 + math.exp(-z))
    ez = math.exp(z)
    return ez / (1 + ez)


def expected_payoffs(q, p):
    theta = max(awareness(q, p.beta) - p.nu, 0.0)
    return np.array([p.phi * (1 + p.sigma - p.cost + p.gain),
                     p.phi * (1 + p.sigma - p.mu - theta * (p.sigma - p.mu + p.rho)),
                     p.phi], dtype=float)


def theory_drift(q, p):
    u = expected_payoffs(q, p)
    return p.intensity / p.bound * np.asarray(q) * (u - np.dot(q, u))


def settle(strategy, p, noise_uniform, detection_uniform):
    q = np.bincount(strategy, minlength=3) / p.n
    alpha = awareness(q, p.beta)
    theta = max(alpha - p.nu, 0.0)
    if p.expected:
        payoff = expected_payoffs(q, p)[strategy]
        detected = None
    else:
        detected = (strategy == TW) & (detection_uniform < theta)
        coef = np.array([1 + p.sigma - p.cost + p.gain, 1 + p.sigma - p.mu, 1.0])
        payoff = coef[strategy].copy()
        payoff[detected] = 1 - p.rho
        payoff = p.phi * (payoff + p.noise * (2 * noise_uniform - 1))
    if not np.all(np.isfinite(payoff)) or np.any(payoff <= 0):
        raise FloatingPointError("Invalid realized/expected profit")
    return payoff, detected, q, alpha, theta


def imitate(strategy, payoff, references, uniform, p):
    probability = p.intensity / p.bound * np.maximum(payoff[references] - payoff, 0)
    if np.any(probability > 1 + 1e-14) or not np.all(np.isfinite(probability)):
        raise FloatingPointError("TW27 probability out of bounds")
    # No mutation, no in-place updates, and no clipping of payoff differences.
    next_strategy = np.where(uniform < probability, strategy[references], strategy).astype(np.uint8)
    return next_strategy, probability


def make_streams(seed, replicate):
    return {name: np.random.Generator(np.random.PCG64(child)) for name, child in
            zip(STREAM_NAMES, np.random.SeedSequence([seed, replicate]).spawn(6))}


class Engine:
    def __init__(self, cfg, replicate=0):
        self.cfg = deepcopy(cfg)
        self.p = Parameters.from_config(cfg)
        self.replicate = replicate
        self.streams = make_streams(cfg["run"]["base_seed"], replicate)
        counts = allocate(self.p.n, cfg["population"]["initial_shares"])
        self.strategy = np.repeat(np.arange(3, dtype=np.uint8), counts)
        self.streams["initial_strategy"].shuffle(self.strategy)
        u = self.streams["initial_history"].random(self.p.n)
        self.profit_history = self.p.phi * (1 + cfg["initialization"]["history_noise_halfwidth"] * (2 * u - 1))
        self.tech_periods = np.zeros(self.p.n, dtype=np.int64)
        self.nontech_periods = np.zeros(self.p.n, dtype=np.int64)
        self.report_count = np.zeros(self.p.n, dtype=np.int64)
        self.last_detected = np.full(self.p.n, -1, dtype=np.int64)
        self.t = 0

    def draw(self):
        n = self.p.n
        return (self.streams["profit_noise"].random(n), self.streams["detection"].random(n),
                self.streams["strategy_update"].integers(0, n, n), self.streams["strategy_update"].random(n))

    def step(self, draws=None):
        noise, detection, references, uniform = self.draw() if draws is None else draws
        old = self.strategy
        payoff, event, q, alpha, theta = settle(old, self.p, noise, detection)
        new, probability = imitate(old, payoff, references, uniform, self.p)
        transition = np.bincount(3 * old + new, minlength=9).reshape(3, 3)
        self.tech_periods += old == T
        self.nontech_periods += old != T
        if event is not None:
            self.report_count += event
            self.last_detected[event] = self.t
        self.profit_history = payoff
        self.strategy = new
        self.t += 1
        return {"shares": q, "alpha": alpha, "theta": theta, "transition": transition,
                "switch_count": int(np.count_nonzero(new != old)),
                "detection_count": None if event is None else int(event.sum()),
                "mean_profit": float(payoff.mean())}

    def save(self, path):
        meta = {"config": self.cfg, "replicate": self.replicate, "t": self.t, "numpy_version": np.__version__,
                "rng": {k: v.bit_generator.state for k, v in self.streams.items()},
                "disabled_state": {"peer_history": 0, "penalty_remaining": 0, "gain_stock": 0},
                "last_detected_null_sentinel": -1}
        np.savez_compressed(path, meta=np.array(json.dumps(meta, allow_nan=False)), strategy=self.strategy,
                            profit_history=self.profit_history, tech_periods=self.tech_periods,
                            nontech_periods=self.nontech_periods, report_count=self.report_count, last_detected=self.last_detected)

    @classmethod
    def load(cls, path):
        with np.load(path, allow_pickle=False) as d:
            meta = json.loads(str(d["meta"]))
            if meta["numpy_version"] != np.__version__:
                raise ValueError("Checkpoint NumPy version differs")
            eng = cls(meta["config"], meta["replicate"])
            eng.t = meta["t"]
            for name in ("strategy", "profit_history", "tech_periods", "nontech_periods", "report_count", "last_detected"):
                setattr(eng, name, d[name].copy())
            for name, rng_state in meta["rng"].items():
                eng.streams[name].bit_generator.state = rng_state
        return eng


def run_replicate(cfg, replicate, checkpoint=None):
    eng = Engine(cfg, replicate)
    h, n = cfg["run"]["horizon"], eng.p.n
    counts = np.empty((h + 1, 3), dtype=np.int32)
    counts[0] = np.bincount(eng.strategy, minlength=3)
    switches = np.empty(h, dtype=np.int32)
    detections = None if eng.p.expected else np.empty(h, dtype=np.int32)
    mean_profit = np.empty(h)
    transitions = np.empty((h, 3, 3), dtype=np.int32)
    extinction = [0 if c == 0 else None for c in counts[0]]
    fixation_time, fixation_strategy = None, None
    for t in range(h):
        info = eng.step()
        counts[t + 1] = np.bincount(eng.strategy, minlength=3)
        transitions[t] = info["transition"]
        switches[t] = info["switch_count"]
        mean_profit[t] = info["mean_profit"]
        if detections is not None:
            detections[t] = info["detection_count"]
        for k in range(3):
            if extinction[k] is None and counts[t + 1, k] == 0:
                extinction[k] = t + 1
        if fixation_time is None and np.count_nonzero(counts[t + 1]) == 1:
            fixation_time = t + 1
            fixation_strategy = int(np.argmax(counts[t + 1]))
    if checkpoint:
        eng.save(checkpoint)
    return {"counts": counts, "switches": switches, "detections": detections, "mean_profit": mean_profit,
            "transitions": transitions, "extinction_times": extinction,
            "fixation_time": fixation_time, "fixation_strategy": fixation_strategy}
