"""Exact count-state transition law for homogeneous, zero-noise M0.

Conditional on current counts and (realized mode) the number detected, agents
within each payoff class have independent reference and switching draws.
Multinomial sampling therefore has exactly the individual engine's count law.
This preserves distributions, not individual-engine seedwise sample paths.
"""
from minimal_abm import np

def probabilities(counts, g, nu, mode, detected=None):
    counts=np.asarray(counts); n=counts.sum(axis=-1)
    g=np.broadcast_to(g,n.shape);nu=np.broadcast_to(nu,n.shape)
    x,y,z=np.moveaxis(counts,-1,0)
    alpha=np.divide(y,x+y,out=np.zeros_like(g,dtype=float),where=(x+y)>0)
    theta=np.maximum(alpha-nu,0)
    a=g-.2; b=.25; loss=.3; scale=.1/(np.maximum(a,b)+loss)
    if mode=='M0_expected':
        sizes=counts
        pay=np.stack([a,b-.55*theta,np.zeros_like(a)],axis=-1)
        strategies=np.array([0,1,2])
    elif mode=='M0_realized':
        if detected is None:raise ValueError('Detected class count is required')
        sizes=np.stack([x,y-detected,detected,z],axis=-1)
        pay=np.stack([a,np.full_like(a,b),np.full_like(a,-loss),np.zeros_like(a)],axis=-1)
        strategies=np.array([0,1,1,2])
    else:raise ValueError('Only M0 modes')
    return sizes,pay,strategies,scale,theta

def step(counts,g,nu,mode,rng):
    """Vectorized exact counts update; shape (replicates,3)."""
    x,y,z=counts.T; total=x+y+z
    alpha=np.divide(y,x+y,out=np.zeros(len(y)),where=x+y>0)
    theta=np.maximum(alpha-nu,0)
    det=rng.binomial(y,theta) if mode=='M0_realized' else None
    sizes,pay,strategies,scale,_=probabilities(counts,g,nu,mode,det)
    result=counts.copy()
    for origin in range(len(strategies)):
        source=int(strategies[origin]); targets=[k for k in range(3) if k!=source]
        probs=[]
        for target in targets:
            mask=strategies==target
            probs.append(scale*np.sum(sizes[:,mask]*np.maximum(pay[:,mask]-pay[:,origin,None],0),axis=1)/total)
        p,q=probs
        moved1=rng.binomial(sizes[:,origin],p)
        moved2=rng.binomial(sizes[:,origin]-moved1,q/(1-p))
        result[:,source]-=moved1+moved2
        result[:,targets[0]]+=moved1;result[:,targets[1]]+=moved2
    return result
