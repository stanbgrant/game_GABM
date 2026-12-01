"""M2: Mesa implementation of the heterogeneous, local Ille learning core.

The model deliberately contains no aggregate transition kernel.  A firm's cost
is immutable; copying a neighbour copies only that neighbour's strategy.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from pathlib import Path
import sys

# Mesa is installed in the repository's isolated dependency directory.
sys.path.append(str(Path(__file__).resolve().parents[3] / ".python_packages"))
import mesa
import numpy as np

T, TW, N = 0, 1, 2
STRATEGY_NAMES = ("T", "TW", "N")


@dataclass(frozen=True)
class Parameters:
    sigma: float = 0.35
    g: float = 0.70
    mu: float = 0.07
    rho: float = 0.30
    nu: float = 0.40
    beta: float = 1.0
    zeta: float = 0.08
    memory: int = 8
    phi: float = 1.0

    def __post_init__(self):
        numeric = (self.sigma, self.g, self.mu, self.rho, self.nu, self.beta, self.zeta, self.phi)
        if not np.isfinite(numeric).all() or min(self.sigma, self.g, self.mu, self.rho, self.zeta) < 0:
            raise ValueError("Economic parameters must be finite and non-negative")
        if not 0 <= self.nu <= 1 or self.beta <= 0 or self.memory < 1 or self.phi <= 0:
            raise ValueError("Invalid probability, memory, or profit-base parameter")


def detection_probability(state: np.ndarray, p: Parameters) -> tuple[float, float]:
    """Return public suspicion alpha and fixed-efficiency detection theta."""
    x, y = int((state == T).sum()), int((state == TW).sum())
    if x + y == 0:
        return 0.0, 0.0
    scale = max(x, y)
    alpha = (y / scale) ** p.beta / ((x / scale) ** p.beta + (y / scale) ** p.beta)
    return float(alpha), float(np.clip(alpha - p.nu, 0.0, 1.0))


class Firm(mesa.Agent):
    def __init__(self, model: "M2IlleHeterogeneousCore", index: int, cost: float, strategy: int):
        super().__init__(model)
        self.index, self.cost, self.strategy = index, float(cost), int(strategy)
        self.next_strategy = self.strategy
        self.payoff = 0.0
        self.detected = False
        # The initial common-profit history is an explicit implementation convention.
        self.profit_history: deque[float] = deque([model.p.phi] * model.p.memory, maxlen=model.p.memory)

    @property
    def mean_profit(self) -> float:
        return float(np.mean(self.profit_history))

    def settle(self) -> None:
        p = self.model.p
        self.detected = self.strategy == TW and self.model.detection_draw[self.index] < self.model.theta
        if self.strategy == T:
            self.payoff = (1 + p.sigma - self.cost + p.g) * p.phi
        elif self.strategy == N:
            self.payoff = p.phi
        elif self.detected:
            self.payoff = (1 - p.rho) * p.phi
        else:
            self.payoff = (1 + p.sigma - p.mu) * p.phi
        self.profit_history.append(self.payoff)
        self.model.payoff[self.index] = self.payoff
        self.model.mean_profit[self.index] = self.mean_profit

    def choose(self) -> None:
        m, i = self.model, self.index
        visible = m.visible[i]
        best = m.mean_profit[visible].max()
        if best <= 0:
            raise RuntimeError("Ille ratio is undefined: local best historical profit is non-positive")
        winners = visible[np.isclose(m.mean_profit[visible], best, rtol=0.0, atol=1e-12)]
        best_strategies = np.unique(m.old_state[winners])
        # A cross-strategy tie is deliberately not broken randomly (Task1 §4.5).
        if len(best_strategies) != 1:
            self.next_strategy = self.strategy
            return
        target = int(best_strategies[0])
        if target == self.strategy:
            self.next_strategy = self.strategy
            return
        omega = 1.0 - m.mean_profit[i] / best
        threshold = omega - m.p.zeta
        # Peer washing pressure is intentionally disabled in the M2 core.
        self.next_strategy = target if threshold > m.choice_draw[i] else self.strategy

    def commit(self) -> None:
        self.strategy = self.next_strategy
        self.model.state[self.index] = self.strategy


class M2IlleHeterogeneousCore(mesa.Model):
    """Fixed-network M2 model with a synchronous settle/choose/commit schedule."""
    def __init__(self, costs, strategies, neighbors, p: Parameters | None = None, seed: int = 0):
        super().__init__(rng=seed)
        self.p = p or Parameters()
        costs, strategies = np.asarray(costs, float), np.asarray(strategies, int)
        if len(costs) < 2 or costs.shape != strategies.shape or not np.isfinite(costs).all() or (costs < 0).any():
            raise ValueError("Costs must be a finite, non-negative population of at least two firms")
        if not np.isin(strategies, (T, TW, N)).all():
            raise ValueError("Strategies must use codes T=0, TW=1, N=2")
        self.n, self.costs, self.state = len(costs), costs.copy(), strategies.copy()
        self.costs.flags.writeable = False
        self.neighbors = self._validate_neighbors(neighbors)
        self.visible = tuple(np.unique(np.r_[i, self.neighbors[i]]) for i in range(self.n))
        self.payoff, self.mean_profit = np.zeros(self.n), np.zeros(self.n)
        for i, (cost, strategy) in enumerate(zip(self.costs, self.state)):
            Firm(self, i, cost, strategy)
        self.alpha = self.theta = 0.0
        self.last: dict = {}

    def _validate_neighbors(self, neighbors) -> tuple[np.ndarray, ...]:
        if len(neighbors) != self.n:
            raise ValueError("neighbors must contain one index collection per firm")
        result = []
        for i, row in enumerate(neighbors):
            a = np.asarray(row, dtype=int)
            if a.ndim != 1 or (a < 0).any() or (a >= self.n).any() or np.any(a == i):
                raise ValueError("Neighbor indices must be one-dimensional valid non-self indices")
            result.append(np.unique(a))
        return tuple(result)

    def step(self) -> None:
        self.old_state = self.state.copy()
        self.alpha, self.theta = detection_probability(self.old_state, self.p)
        injected = getattr(self, "injected_draws", None)
        self.injected_draws = None
        if injected is None:
            self.detection_draw, self.choice_draw = self.rng.random(self.n), self.rng.random(self.n)
        else:
            self.detection_draw, self.choice_draw = (np.asarray(x, float).copy() for x in injected)
            if self.detection_draw.shape != (self.n,) or self.choice_draw.shape != (self.n,):
                raise ValueError("Injected draws must each have length n")
        self.agents.do("settle")
        self.agents.do("choose")
        self.agents.do("commit")
        transition = np.bincount(3 * self.old_state + self.state, minlength=9).reshape(3, 3)
        self.last = {"transition": transition, "switching": float((self.state != self.old_state).mean()),
                     "detected": int(sum(a.detected for a in self.agents)), "TW_before": int((self.old_state == TW).sum()),
                     "alpha": self.alpha, "theta": self.theta, "mean_profit": self.mean_profit.copy()}

    def counts(self) -> np.ndarray:
        return np.bincount(self.state, minlength=3)


def ring_network(n: int, degree: int = 8) -> tuple[np.ndarray, ...]:
    """Undirected fixed ring lattice; degree must be even and smaller than n."""
    if n < 3 or degree < 0 or degree >= n or degree % 2:
        raise ValueError("n >= 3 and degree must be an even integer in [0, n)")
    half = degree // 2
    return tuple(np.array([(i + d) % n for d in range(-half, half + 1) if d], dtype=int) for i in range(n))


def allocate(n: int, shares) -> np.ndarray:
    weights = np.asarray(shares, float) * n
    if len(weights) != 3 or (weights < 0).any() or not np.isclose(weights.sum(), n):
        raise ValueError("shares must be three non-negative values summing to one")
    counts = np.floor(weights).astype(int)
    counts[np.argsort(-(weights - counts))[: n - counts.sum()]] += 1
    return np.repeat(np.arange(3), counts)
