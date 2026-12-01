"""Independent NumPy M1 reference, plus exact count-law performance kernel."""
from minimal_abm import np, awareness


def settle(strategy, p, rng):
    counts = np.bincount(strategy, minlength=3)
    alpha = awareness(counts / len(strategy), p.beta)
    theta = max(alpha-p.nu, 0.)
    detected = (strategy == 1) & (rng.random(len(strategy)) < theta)
    pay = p.phi * np.choose(strategy, [1+p.sigma-p.c+p.g, 1+p.sigma-p.mu, 1.])
    pay[detected] = p.phi*(1-p.rho)
    return pay, detected, alpha, theta


def choose(strategy, pay, uniform):
    maximum = pay.max()
    winners = np.unique(strategy[pay == maximum])
    probability = np.zeros(len(strategy))
    new = strategy.copy()
    if len(winners) == 1:
        probability = np.where(strategy != winners[0], 1-pay/maximum, 0.)
        new[uniform < probability] = winners[0]
    return new, probability


def step(strategy, p, rng):
    pay, detected, alpha, theta = settle(strategy, p, rng)
    new, prob = choose(strategy, pay, rng.random(len(strategy)))
    return new, {'payoff': pay, 'detected': detected, 'alpha': alpha, 'theta': theta,
                 'probability': prob, 'transition': np.bincount(3*strategy+new, minlength=9).reshape(3,3)}


def count_step(counts, p, rng, rule='ille_best'):
    """Exact conditional-binomial transitions, one row per independent run.

    This aggregates realized payoff classes, not expected payoffs. M0 option
    preserves lambda=.1 and original range-normalized proportional imitation.
    Returns off-diagonal transition counts so switching is observed, not inferred.
    """
    counts = np.asarray(counts)
    n = counts.sum(axis=1)
    x, y, z = counts.T
    # Stable power on ratios, handling the no-claimant state explicitly.
    mx = np.maximum(x,y)
    xp = np.divide(x,mx,out=np.zeros_like(x,dtype=float),where=mx>0)**p.beta
    yp = np.divide(y,mx,out=np.zeros_like(y,dtype=float),where=mx>0)**p.beta
    alpha = np.divide(yp,xp+yp,out=np.zeros_like(yp),where=xp+yp>0)
    det = rng.binomial(y, np.maximum(alpha-p.nu, 0))
    sizes = np.stack([x, y-det, det, z], axis=1)
    strategies = np.array([0,1,1,2])
    pay = p.phi*np.array([1+p.sigma-p.c+p.g,1+p.sigma-p.mu,1-p.rho,1.])
    maximum = np.max(np.where(sizes>0,pay,-np.inf),axis=1)
    winners = (sizes>0)&(pay == maximum[:,None])
    winning_strategies = np.stack([winners[:,strategies==s].any(axis=1) for s in range(3)],axis=1)
    unique = winning_strategies.sum(axis=1)==1
    target = winning_strategies.argmax(axis=1)
    result = counts.copy()
    switches = np.zeros(len(counts),dtype=np.int64)
    for k, source in enumerate(strategies):
        targets = [s for s in range(3) if s != source]
        probs = []
        for dest in targets:
            if rule == 'ille_best':
                prob = np.where(unique & (target == dest), np.maximum(1-pay[k]/maximum,0),0)
            elif rule == 'pairwise':
                prob = .1/(pay.max()-pay.min()) * np.sum(sizes[:,strategies==dest]*np.maximum(pay[strategies==dest]-pay[k],0),axis=1)/n
            else:
                raise ValueError('Unknown rule')
            probs.append(prob)
        a = rng.binomial(sizes[:,k],probs[0])
        b = rng.binomial(sizes[:,k]-a,probs[1]/(1-probs[0]))
        result[:,source] -= a+b
        result[:,targets[0]] += a
        result[:,targets[1]] += b
        switches += a+b
    return result, switches, det
