"""Predeclared Task 4 design, theory and finite-window classification."""
import json,hashlib
from pathlib import Path
from minimal_abm import np
from paths import ABM_ROOT

OUT=ABM_ROOT/'task4_g_nu_sweep'
CONFIG=ABM_ROOT/'configs/task4/g_nu_sweep.json'
REGIMES=('N','TW','T/TW','T','Unresolved','Critical')

def design():
    cfg=json.loads(CONFIG.read_text(encoding='utf-8'))
    assert cfg['economics']=={'phi':100,'sigma':.4,'c':.6,'mu':.15,'rho':.3,'beta':1,'noise':0},'This kernel is restricted to Task 4 fixed economics'
    assert cfg['intensity']==.1
    assert cfg['coarse_grid']=={'g':[0,.7,.02],'nu':[0,1,.025]},'Change the grid builder explicitly before changing this design'
    assert cfg['terminal_window']%2==0 and cfg['horizon']>=2*cfg['terminal_window']
    return cfg

def points(cfg):
    d={}
    def add(g,nu,tag):
        key=(round(float(g),8),round(float(nu),8))
        if 0<=key[0]<=.7 and 0<=key[1]<=1:d.setdefault(key,set()).add(tag)
    for g in np.linspace(0,.7,36):
        for nu in np.linspace(0,1,41):add(g,nu,'coarse')
    for nu in np.linspace(0,1,41):add(.45,nu,'critical')
    for g in np.linspace(0,.2,11):add(g,.3/.55,'critical')
    for g in np.linspace(.22,.44,12):add(g,(g+.1)/.55,'critical')
    for boundary in [.2,.45]:
        for nu in [.1,.3,.5,.7,.9]:
            for delta in [-.005,-.002,.002,.005]:add(boundary+delta,nu,'refined')
    for g in [0,.05,.1,.15,.19]:
        for delta in [-.0125,-.005,.005,.0125]:add(g,.3/.55+delta,'refined')
    for g in [.22,.26,.30,.34,.38,.42,.44]:
        for delta in [-.0125,-.005,.005,.0125]:add(g,(g+.1)/.55+delta,'refined')
    return [{'id':i,'g':g,'nu':nu,'tags':sorted(tags)} for i,((g,nu),tags) in enumerate(sorted(d.items()))]

def theory(g,nu,tol=1e-8):
    a=g-.2;b=.25;c=.55*nu-.3
    boundary=None
    if abs(a)<tol:boundary='A=0'
    elif abs(a-b)<tol:boundary='A=B'
    elif a<0 and abs(c)<tol:boundary='C=0'
    elif 0<a<b and abs(c-a)<tol:boundary='C=A'
    if boundary:return {'regime':'Critical','boundary':boundary,'shares':None}
    if a<0:regime='N' if c<0 else 'TW'
    elif a>b:regime='T'
    elif c>a:regime='TW'
    else:regime='T/TW'
    shares={'N':[0,0,1],'TW':[0,1,0],'T':[1,0,0]}.get(regime)
    if regime=='T/TW':
        x=(a-c)/.55;shares=[x,1-x,0]
    return {'regime':regime,'boundary':None,'shares':shares}

def classify(shares,epsilon=.01):
    """Codes N=0, TW=1, T/TW=2, T=3, unresolved=4; no theory input."""
    q=np.asarray(shares);r=np.full(q.shape[:-1],4,dtype=np.int8)
    r[(q[...,0]>=epsilon)&(q[...,1]>=epsilon)&(q[...,2]<=epsilon)]=2
    r[q[...,2]>=1-epsilon]=0;r[q[...,1]>=1-epsilon]=1;r[q[...,0]>=1-epsilon]=3
    return r

def boundary_distance(g,nu):
    """Euclidean distance to active segments in units of coarse grid cells."""
    p=np.array([g/.02,nu/.025])
    segments=[((.2,0),(.2,.3/.55)),((.45,0),(.45,1)),((0,.3/.55),(.2,.3/.55)),((.2,.3/.55),(.45,1))]
    values=[]
    for a,b in segments:
        a=np.array(a)/[.02,.025];b=np.array(b)/[.02,.025];v=b-a
        t=np.clip(np.dot(p-a,v)/np.dot(v,v),0,1);values.append(float(np.linalg.norm(p-a-t*v)))
    return min(values)

def source_hash():
    files=[Path(__file__),Path(__file__).with_name('task4_kernel.py'),Path(__file__).with_name('run_task4.py'),CONFIG]
    return hashlib.sha256(b''.join(p.read_bytes() for p in files)).hexdigest()
