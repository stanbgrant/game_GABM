"""Frozen-scope Mesa M1_core: realized settlement, global Ille imitation.

Independent agent implementation: no calls to NumPy reference mechanics.
Payoff is settled at t, choices are staged, then all strategies commit at once.
"""
from dataclasses import dataclass, asdict
import math
from pathlib import Path
import sys
import random

sys.path.append(str(Path(__file__).resolve().parents[2] / '.python_packages'))
import mesa

T, TW, N = 0, 1, 2
VERSION = 'M1_core-1.0.0'


@dataclass(frozen=True)
class CoreParameters:
    phi: float = 100.
    sigma: float = .4
    c: float = .6
    g: float = .3
    mu: float = .15
    rho: float = .3
    nu: float = .4
    beta: float = 1.

    def __post_init__(self):
        if not all(math.isfinite(v) for v in asdict(self).values()):
            raise ValueError('Parameters must be finite')
        if not (self.phi > 0 and 0 < self.c < 1 and self.sigma > 0 and self.g >= 0
                and 0 < self.mu < min(self.c, self.sigma) and 0 < self.rho < 1
                and 0 <= self.nu <= 1 and self.beta > 0):
            raise ValueError('Outside baseline economic domain')


class Firm(mesa.Agent):
    def __init__(self, model, strategy):
        super().__init__(model)
        self.strategy = int(strategy)
        self.next_strategy = self.strategy
        self.payoff = 0.
        self.detected = False
        self.switch_probability = 0.

    def settle(self):
        m = self.model
        self.detected = self.strategy == TW and m.detection_rng.random() < m.theta
        self.payoff = m.payoff_levels[3 if self.detected else self.strategy]

    def choose(self):
        m = self.model
        self.next_strategy = self.strategy
        self.switch_probability = 0.
        if m.best_strategy is not None and m.best_strategy != self.strategy:
            self.switch_probability = 1. - self.payoff / m.maximum
            if m.choice_rng.random() < self.switch_probability:
                self.next_strategy = m.best_strategy

    def commit(self):
        self.strategy = self.next_strategy


class M1Core(mesa.Model):
    """Strategies may be supplied explicitly, so arbitrary boundary states work.

    Structural switches are deliberately absent: m=1, zeta=0, no peer effect,
    no network, noise, scale feedback, history, mutation or persistent penalty.
    """
    def __init__(self, strategies, parameters=None, seed=0):
        super().__init__(rng=seed)
        strategies = list(strategies)
        if len(strategies) < 2 or any(s not in (T, TW, N) for s in strategies):
            raise ValueError('Need >=2 firms with strategies 0,1,2')
        self.p = parameters or CoreParameters()
        self.n = len(strategies)
        self.detection_rng = random.Random(f'{seed}:detection')
        self.choice_rng = random.Random(f'{seed}:choice')
        p = self.p
        # T, TW not detected, N, TW detected; exact floating equality for ties.
        self.payoff_levels = (p.phi*(1+p.sigma-p.c+p.g),
                              p.phi*(1+p.sigma-p.mu), p.phi, p.phi*(1-p.rho))
        for s in strategies:
            Firm(self, s)
        self.alpha = self.theta = 0.
        self.maximum = 0.
        self.best_strategy = None
        self.last = None

    def counts(self):
        result = [0, 0, 0]
        for agent in self.agents:
            result[agent.strategy] += 1
        return result

    def step(self):
        old_counts = self.counts()
        x, y = old_counts[:2]
        if y == 0:
            self.alpha = 0.
        elif x == 0:
            self.alpha = 1.
        else:
            # Stable ratio, independent of reference's log/logistic method.
            r = (min(x, y) / max(x, y)) ** self.p.beta
            self.alpha = 1/(1+r) if y >= x else r/(1+r)
        self.theta = max(self.alpha-self.p.nu, 0.)
        self.agents.do('settle')
        self.maximum = max(a.payoff for a in self.agents)
        best = {a.strategy for a in self.agents if a.payoff == self.maximum}
        self.best_strategy = next(iter(best)) if len(best) == 1 else None
        self.agents.do('choose')
        transition = [[0]*3 for _ in range(3)]
        detection_count = 0
        profit_sum = 0.
        for a in self.agents:
            transition[a.strategy][a.next_strategy] += 1
            detection_count += a.detected
            profit_sum += a.payoff
        self.last = {'counts': old_counts, 'alpha': self.alpha, 'theta': self.theta,
                     'transition': transition, 'detection_count': detection_count,
                     'mean_profit': profit_sum/self.n,
                     'switch_count': sum(transition[i][j] for i in range(3) for j in range(3) if i != j)}
        self.agents.do('commit')
        return self.last


if __name__ == '__main__':
    import argparse, json
    ap = argparse.ArgumentParser()
    ap.add_argument('--n', type=int, default=2700)
    ap.add_argument('--steps', type=int, default=1000)
    ap.add_argument('--seed', type=int, default=20261005)
    args = ap.parse_args()
    raw = [args.n*.04, args.n*.03, args.n*.93]
    counts = [int(v) for v in raw]
    for i in sorted(range(3), key=lambda i: -(raw[i]-counts[i]))[:args.n-sum(counts)]:
        counts[i] += 1
    model = M1Core([s for s, k in enumerate(counts) for _ in range(k)], seed=args.seed)
    for _ in range(args.steps):
        model.step()
    print(json.dumps({'version': VERSION, 'steps': model.steps, 'counts': model.counts()}))
