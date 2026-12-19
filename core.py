"""Educational uniaxial tied-column moment magnification, ACI 318M-19 (SI). Optional V4 perimeter and external inputs.
All force inputs kN, moments kN m, geometry mm, stresses MPa.
The legacy US classroom benchmark is isolated in validation.py.
"""
from dataclasses import dataclass, replace, asdict
from math import pi, sqrt, sin, cos, tan, isfinite
from typing import Optional
import json

BAR_DIAMETERS = (10, 12, 16, 20, 22, 25, 28, 32, 36, 40)
ASSIGNMENT_DIAMETERS = (20, 25)

@dataclass(frozen=True)
class Load:
    P: float
    top: float
    bot: float

@dataclass(frozen=True)
class Model:
    group: int
    name: str
    sway_expected: bool
    b: float
    h: float
    db: float
    bars: int
    fc: float
    fy: float
    Es: float
    cover: float
    tie: float
    agg: float
    lc: float
    lu: float
    upper: float
    lower: float
    beam_b: float
    beam_h: float
    beam_L: float
    beam_count_top: int
    beam_count_bot: int
    psi_top_override: Optional[float]
    psi_bot_override: Optional[float]
    D: Load
    L: Load
    W: Load
    sustained_L: float
    n: int
    PD: float
    PL: float
    PW: float
    V: float
    drift: float
    beta_ds: float = 0.
    ei_method: str = "b"
    Ieff_ratio: float = .35
    r_method: str = "0.3h"
    drift_current: bool = True
    sway_method: str = "SigmaPc"
    area_override: Optional[float] = None
    layer_offset: Optional[float] = None
    transverse_load: bool = False

def preset(group):
    if group not in range(1,5): raise ValueError("group 1–4 only")
    a=group<=2; sway=group in (2,4)
    return Model(group, ("A" if a else "B")+("-S" if sway else "-NS"), sway,
        400 if a else 450,400 if a else 450,20 if a else 25,8,32,390,200000,40,10,20,
        5000 if a else 7000,4450 if a else 6300,5000 if a else 4000,5000 if a else 0,
        300 if a else 350,550 if a else 700,8500 if a else 9500,2 if a else 1,2 if a else 0,
        None,None if a else 1.0,
        Load(1250,24,52) if a else Load(1350,105,-22),
        Load(430,28,44) if a else Load(450,62,-12),
        (Load(35,80,-92) if a else Load(160,-118,150)) if sway else Load(0,0,0),
        0 if a else .25,24 if a else 30,26400 if a else 30500,9200 if a else 10200,0,
        950 if a else 1450, (24.1 if sway else 3.5) if a else (49.4 if sway else 7.5))
def from_json(s):
    d=json.loads(s)
    for k in ('D','L','W'): d[k]=Load(**d[k])
    m=Model(**d); validate(m); return m
def to_json(m): return json.dumps(asdict(m),ensure_ascii=False,indent=2,allow_nan=False)

def validate(m):
    for key,val in asdict(m).items():
        if isinstance(val,(int,float)) and not isfinite(val): raise ValueError(f"Invalid {key}")
    for l in (m.D,m.L,m.W):
        if not all(isfinite(x) for x in (l.P,l.top,l.bot)): raise ValueError("Non-finite load")
    if any(v<=0 for v in (m.b,m.h,m.db,m.fc,m.fy,m.Es,m.lc,m.lu,m.beam_b,m.beam_h,m.beam_L,m.V,m.n)):
        raise ValueError("Section, materials, lengths, V and n must be positive")
    if m.lu>m.lc or m.upper<0 or m.lower<0 or min(m.cover,m.tie,m.agg,m.PD,m.PL,m.drift)<0: raise ValueError("Invalid geometry/story data")
    if m.bars<4 or m.bars%2 or int(m.bars)!=m.bars or int(m.n)!=m.n: raise ValueError("Even steel count >=4; integer n")
    if not (0<=m.sustained_L<=1 and 0<=m.beta_ds<=1 and 0<m.Ieff_ratio<=1): raise ValueError("Invalid sustained ratio or Ieff ratio")
    if m.ei_method not in ('a','b','c') or m.r_method not in ('0.3h','sqrt(I/A)') or m.sway_method not in ('SigmaPc','Q'): raise ValueError("Invalid method")
    if m.fc<17 or m.fy>550: raise ValueError("Scope: normalweight concrete fc>=17 MPa, longitudinal fy<=550 MPa")
    if any(x is not None and (not isfinite(x) or x<0) for x in (m.psi_top_override,m.psi_bot_override)): raise ValueError("Invalid psi override")
    if m.area_override is not None and m.area_override<=0: raise ValueError("Invalid bar area")
    if m.layer_offset is not None and m.layer_offset<m.cover+m.tie+m.db/2-1e-9: raise ValueError("Layer offset cannot violate cover")
    if m.layer_offset is not None and not isfinite(m.layer_offset): raise ValueError("Invalid layer offset")
    if min(m.beam_count_top,m.beam_count_bot)<0: raise ValueError("Invalid beam count")
    if m.D.P<0 or m.L.P<0: raise ValueError("Gravity axial loads must be compression-positive")

def bisect(fn, lo, hi, tol=1e-12):
    a,b=lo,hi; fa,fb=fn(a),fn(b)
    if fa==0: return a
    if fb==0: return b
    if fa*fb>0: raise ValueError("Root not bracketed")
    for _ in range(160):
        c=(a+b)/2; fc=fn(c)
        if abs(b-a)<=tol*max(1,abs(c)) or fc==0: return c
        if fa*fc<=0: b=c;fb=fc
        else: a=c;fa=fc
    return (a+b)/2

def alignment_k(p,q,sway=False):
    """Jackson–Moreland eigen-equations; ACI R6.2.5.1 alignment charts.
    Solve directly, not approximated chart formula. x=pi/k.
    """
    if min(p,q)<0: raise ValueError("Negative psi")
    if p==q==0: return 1. if sway else .5
    if sway:
        # (pq*x²−36) sin(x)−6(p+q)x cos(x)=0; first nonzero root 0<x<pi
        f=lambda x:(p*q*x*x-36)*sin(x)-6*(p+q)*x*cos(x)
        x=bisect(f,1e-9,pi-1e-12)
        return pi/x
    f=lambda k:p*q/4*(pi/k)**2+(p+q)/2*(1-(pi/k)/tan(pi/k))+2*tan(pi/(2*k))/(pi/k)-1
    return bisect(f,.50000000001,.99999999999)

def section(m, ec_override=None, layout=None):
    validate(m)
    A=m.b*m.h; I=m.b*m.h**3/12; Ec=ec_override or 4700*sqrt(m.fc)
    ab=m.area_override or pi*m.db**2/4; As=m.bars*ab
    d0=m.layer_offset if m.layer_offset is not None else m.cover+m.tie+m.db/2
    if 2*d0>=min(m.b,m.h): raise ValueError("Reinforcement does not fit section")
    Ise=As*(m.h/2-d0)**2
    clear=(m.b-2*(m.cover+m.tie+m.db/2))/(m.bars/2-1)-m.db
    face_clear=m.h-2*d0-m.db
    layers=None; coords=None
    if layout is not None:
        nx,ny=layout
        if type(nx) is not int or type(ny) is not int or nx<2 or ny<2 or nx>20 or ny>20 or 2*nx+2*(ny-2)!=m.bars:
            raise ValueError("Perimeter layout: nx, ny 2–20; total = 2nx + 2(ny−2)")
        dx=m.cover+m.tie+m.db/2
        xs=[dx+(m.b-2*dx)*i/(nx-1) for i in range(nx)]
        ys=[d0+(m.h-2*d0)*i/(ny-1) for i in range(ny)]
        coords=[(x,y) for y in (ys[0],ys[-1]) for x in xs]+[(x,y) for y in ys[1:-1] for x in (xs[0],xs[-1])]
        layers=[(y,ab*(nx if i in (0,ny-1) else 2)) for i,y in enumerate(ys)]
        Ise=sum(ar*(m.h/2-y)**2 for y,ar in layers)
        clear=(m.b-2*dx)/(nx-1)-m.db
        face_clear=(m.h-2*d0)/(ny-1)-m.db
    minclear=max(40,1.5*m.db,4*m.agg/3) # 25.2.3 / 26.4
    # ACI 318M-19 25.7.2.2: conservative nominal metric tie diameter.
    tie_min=10 if m.db<=32 else 13
    tie_pass=m.tie>=tie_min
    beta1=max(.65,.85-.05*max(0,m.fc-28)/7) # 22.2.2.4.3
    Po=(.85*m.fc*(A-As)+m.fy*As)/1000 # 22.4.2.2
    pmax=.8*.65*Po # 22.4.2.1; tied column
    return dict(A=A,I=I,Ec=Ec,As=As,ab=ab,Ise=Ise,d0=d0,d=m.h-d0,rho=As/A,
        r=.3*m.h if m.r_method=="0.3h" else sqrt(I/A),clear=clear,face_clear=face_clear,minclear=minclear,
        beta1=beta1,Po=Po,pmax=pmax,pt=-.9*m.fy*As/1000,tie_min=tie_min,tie_pass=tie_pass,layers=layers,coords=coords,
        detail_pass=.01<=As/A<=.08 and min(clear,face_clear)>=minclear-1e-8 and tie_pass) # 10.6.1.1,25.2.3,25.7.2.2

def joint(m,s):
    # Table 6.6.3.1.1(a), equal Ec in members, identical adjacent column sections.
    Ib=m.beam_b*m.beam_h**3/12
    def psi(adj,count,override):
        if override is not None: return override
        if count<=0: raise ValueError("Zero beams requires specified psi")
        return .7*s["I"]*(1/m.lc+(1/adj if adj>0 else 0))/(count*.35*Ib/m.beam_L)
    a=psi(m.upper,m.beam_count_top,m.psi_top_override); b=psi(m.lower,m.beam_count_bot,m.psi_bot_override)
    return dict(Ib=Ib,psiA=a,psiB=b,kns=alignment_k(a,b),ks=alignment_k(a,b,True))

def pm_point(m,s,c,legacy=False,layers=None):
    # ACI 22.2, 22.4; 21.2.2 Table, tied column; two symmetric steel layers
    a=min(m.h,s["beta1"]*c)
    C=.85*m.fc*m.b*a
    # General layer list is used only for the separate ShortCol benchmark.
    layers=layers or s.get("layers") or [(s["d0"],s["As"]/2),(s["d"],s["As"]/2)]
    ys=[y for y,_ in layers]; areas=[a for _,a in layers]
    strains=[.003*(c-y)/c for y in ys]
    fs=[max(-m.fy,min(m.fy,m.Es*e)) for e in strains]
    F=[ar*(f-(.85*m.fc if y<=a else 0)) for f,y,ar in zip(fs,ys,areas)]
    P=(C+sum(F))/1000
    M=(C*(m.h/2-a/2)+sum(f*(m.h/2-y) for f,y in zip(F,ys)))/1e6
    et=-min(strains); ey=m.fy/m.Es
    phi=.65+.25*max(0,min(1,(et-ey)/((.005-ey) if legacy else .003)))
    return dict(c=c,a=a,Cc=C/1000,fs=fs,F=[f/1000 for f in F],et=et,phi=phi,Pn=P,Mn=M,P=phi*P,M=abs(phi*M))

def capacity(m,s,Pu,legacy=False,layers=None):
    if Pu>s["pmax"]+1e-8 or Pu<s["pt"]-1e-8: return None
    if abs(Pu-s["pt"])<1e-8: return dict(P=Pu,M=0.,phi=.9)
    c=bisect(lambda c:pm_point(m,s,c,legacy,layers)["P"]-Pu, m.h*1e-8,m.h*1e4)
    p=pm_point(m,s,c,legacy,layers)
    # Point-bar concrete replacement creates small jumps at a=layer center.
    # Reject a non-equilibrium solution rather than silently invent a capacity.
    if abs(p['P']-Pu)>max(.01,abs(Pu)*1e-5):
        # interpolate across the point-bar block crossing (partial bar overlap approximation).
        left=pm_point(m,s,c*(1-1e-8),legacy,layers); right=pm_point(m,s,c*(1+1e-8),legacy,layers)
        if min(left['P'],right['P'])<=Pu<=max(left['P'],right['P']):
            p['M']=min(left['M'],right['M']);p['approx']=True
        else: return None
    return p

def interaction(m,s,points=400):
    out=[(s["pt"],0.)]
    for i in range(points):
        c=m.h*10**(-3+5*i/(points-1)); p=pm_point(m,s,c)
        if p["P"]<=s["pmax"]: out.append((p["P"],p["M"]))
    cap=capacity(m,s,s["pmax"])
    if cap: out.append((s["pmax"],cap["M"]))
    out.append((s["pmax"],0.))
    return sorted(out,key=lambda point:point[0])

def combinations(sway):
    return [("1.4D",1.4,0,0),("1.2D+1.6L",1.2,1.6,0)]+(
      [("1.2D+L+W",1.2,1,1),("1.2D+L-W",1.2,1,-1),("0.9D+W",.9,0,1),("0.9D-W",.9,0,-1)] if sway else [])
def ratio_aci(top,bot):
    # ACI 318-19 6.2.5.1 and 6.6.4.5.3:
    # user input same sign = single curvature; ACI negative single, positive double.
    small,large=sorted((top,bot),key=abs)
    return (-small/large if large!=0 else 0.),abs(large)

def ei(m,s,beta):
    # 6.6.4.4.4(a,b,c): beta_dns for local; beta_ds for global sway.
    num={'a':.4*s['Ec']*s['I'],'b':.2*s['Ec']*s['I']+m.Es*s['Ise'],
         'c':s['Ec']*s['I']*m.Ieff_ratio}[m.ei_method]
    return num/(1+max(0,beta))
def pc(EI,k,lu): return pi*pi*EI/(k*lu)**2/1000 # 6.6.4.4.2, kN
def magnifier(P,Pc,Cm=1.):
    den=1-P/(.75*Pc)
    return (None if den<=0 else max(1,Cm/den)),den

def q_index(P,V,drift,lc): return P*drift/(V*lc) # 6.6.4.4.1
def screen(m):
    # Drift and shear provided at 1.0W. Gravity-only Q shown as screening, not
    # an independently analyzed gravity-load drift. Story net wind axial is input.
    qcases=[(name,q_index(d*m.PD+l*m.PL+w*m.PW,m.V,m.drift,m.lc))
      for name,d,l,w in [("1.2D+L+W",1.2,1,1),("1.2D+L-W",1.2,1,-1),("0.9D+W",.9,0,1),("0.9D-W",.9,0,-1)]]
    ref=max(q for _,q in qcases)
    # 6.6.4.3 Q<=0.05 qualifies non-sway; when stale retain baseline
    # classification, show explicit review; sway resizing via SigmaPc.
    return dict(Q=ref,Qcases=qcases,sway=ref>.05,drift_current=m.drift_current)

def analyze(m, options=None):
    opt=options or {}
    s=section(m,opt.get('ec'),opt.get('layout')); j=joint(m,s); scr=screen(m)
    if opt.get('kns') is not None: j['kns']=opt['kns']
    if opt.get('ks') is not None: j['ks']=opt['ks']
    if opt:
        cases=opt.get('combos') or combinations(True)
        if opt.get('q_all',True):
            scr['Qcases']=[(name,q_index(d*m.PD+l*m.PL+w*m.PW,m.V,m.drift,m.lc)) for name,d,l,w in cases]
            scr['Q']=max(q for _,q in scr['Qcases'])
        scr['auto_sway']=scr['Q']>.05
        scr['sway']=scr['auto_sway'] if opt.get('frame','auto')=='auto' else opt['frame']=='sway'
        mismatch=not scr['sway'] and scr['auto_sway']
    else:
        cases=combinations(scr['sway'] or m.sway_expected)
        mismatch=scr['sway']!=m.sway_expected
    sway=scr['sway']
    results=[]
    for name,d,l,w in cases:
        P=d*m.D.P+l*m.L.P+w*m.W.P
        Gt=d*m.D.top+l*m.L.top; Gb=d*m.D.bot+l*m.L.bot
        Wt=w*m.W.top; Wb=w*m.W.bot
        t=Gt+Wt; b=Gb+Wb
        story=d*m.PD+l*m.PL+w*m.PW
        Q=q_index(story,m.V,m.drift,m.lc)
        beta=(d*m.D.P+l*m.sustained_L*m.L.P)/P if P>0 else 0
        EIn=ei(m,s,beta); EIs=ei(m,s,m.beta_ds)
        Pcn=pc(EIn,j['kns'],m.lu); Pcs=pc(EIs,j['ks'],m.lu)
        Pcl=pc(EIn,1.,m.lu)
        sumPc=opt.get("sum_pc") or m.n*Pcs
        dsP,denS=magnifier(story,sumPc)
        dsQ=max(1.,1/(1-Q)) if Q<1 else None
        q_valid=bool(w and m.drift_current and dsQ is not None and 1<=dsQ<=1.5)
        ds=1.; notes=[]; blocking=[]
        if opt.get("kns") is not None or opt.get("ks") is not None: notes.append("Effective length factor supplied by user; verify externally")
        if opt.get("sum_pc") is not None: notes.append("Story sumPc supplied by user; re-evaluate after geometry changes")
        if mismatch: blocking.append("Q classification differs from assigned frame; verify load decomposition/model")
        if not m.drift_current: notes.append("Q is baseline only; drift must be reanalyzed before final design")
        if beta>1: notes.append("beta_dns>1 from net axial unloading; conservative uncapped ratio")
        if sway:
            if dsP is None: blocking.append("Story instability: ΣPu ≥ 0.75ΣPc")
            if w and m.drift_current and Q>=1: blocking.append("Story Q≥1: instability / reanalysis required")
            if w:
                if m.sway_method=='Q' and q_valid: ds=dsQ
                elif m.sway_method=='Q' and m.drift_current:
                    ds=dsP; notes.append("Q method not permitted; switched to ΣPc")
                else: ds=dsP
            # gravity combinations have zero sway moments under supplied decomposition
        top=Gt+ds*Wt if ds is not None else None
        bot=Gb+ds*Wb if ds is not None else None
        lam=(j['ks'] if sway else j['kns'])*m.lu/s['r']
        first_ratio,first_M=ratio_aci(t,b)
        limit=22 if sway else min(40,34+12*first_ratio)
        slender=lam>limit # 6.2.5.1
        ratio,M2=ratio_aci(top,bot) if top is not None else (None,None)
        local_k=1. if sway else j['kns']
        local_lam=local_k*m.lu/s['r']
        local_limit=min(40,34+12*ratio) if ratio is not None else None
        local_slender=local_lam>local_limit if local_limit is not None else True
        Cm=(1. if m.transverse_load or M2==0 else .6-.4*ratio) if ratio is not None else None
        Mmin=max(P,0)*(15+.03*m.h)/1000 # 6.6.4.5.4
        # 6.6.4.6.4: use magnified ends in 6.6.4.5; k=1 conservative local.
        localPc=Pcl if sway else Pcn
        raw,den=magnifier(P,localPc,Cm if Cm is not None else 1.)
        if raw is None: blocking.append("Member instability: Pu ≥ 0.75Pc (local)")
        # Always trace story / local stability, even if slenderness exempt.
        delta=(raw if local_slender else 1.) if raw is not None else None
        Mc=delta*max(M2,Mmin) if delta is not None and M2 is not None else None
        if lam>100 or local_lam>100:
            notes.append("k lu/r >100: review applicability / direct second-order analysis")
            blocking.append("Slenderness outside educational magnifier range")
        cap=capacity(m,s,P)
        M_cap=cap['M'] if cap else None
        util=Mc/M_cap if Mc is not None and M_cap is not None and M_cap>0 else None
        if cap and cap.get('approx'): notes.append("Point-bar stress-block crossing: conservative capacity interpolation")
        ratio14=Mc/first_M if Mc is not None and first_M>1e-8 else None
        # ACI 6.2.5.3: conservative maximum |total demand| relative to
        # maximum |first-order total end|; cancellation never masks failure.
        check14=(Mc is not None and (ratio14<=1.4+1e-9 if ratio14 is not None else Mc<=1e-8)) if (sway or slender) else True
        if not check14: blocking.append("Second/first-order moment exceeds 1.4, or undefined cancellation")
        if not .01<=s["rho"]<=.08 or min(s["clear"],s["face_clear"])<s["minclear"]-1e-8: blocking.append("Steel ratio or minimum clear spacing fails")
        if not s["tie_pass"]: blocking.append(f"Tie diameter below {s['tie_min']} mm (ACI 25.7.2.2)")
        if cap is None: blocking.append("Axial capacity / P–M equilibrium fails")
        elif util is None or util>1+1e-8: blocking.append("P–M strength fails or undefined")
        if m.transverse_load: blocking.append("Transverse member load requires interior first-order moment envelope (not supplied)")
        if mismatch or (not opt and sway and not m.sway_expected): notes.append("Review missing lateral load cases")
        results.append(dict(case=name,Pu=P,storyPu=story,Mtop1=t,Mbot1=b,Gtop=Gt,Gbot=Gb,Wtop=Wt,Wbot=Wb,
          Q=Q,Q_valid=q_valid,ratio1=first_ratio,lambda_=lam,limit=limit,slender=slender,
          beta_dns=beta,beta_ds=m.beta_ds,EI_ns=EIn,EI_s=EIs,Pc_ns=Pcn,Pc_s=Pcs,
          sumPc=sumPc,delta_s_Q=dsQ,delta_s_P=dsP,den_s=denS,delta_s=ds,
          top=top,bot=bot,ratio=ratio,M2=M2,local_k=local_k,local_lambda=local_lam,
          local_limit=local_limit,local_slender=local_slender,Cm=Cm,Mmin=Mmin,Pc_local=localPc,
          den_ns=den,delta_ns=delta,Mc=Mc,phiMn=M_cap,phiPnmax=s['pmax'],pm=cap,
          utilization=util,ratio14=ratio14,check14=check14,pass_=not blocking,
          notes=notes,blocking=blocking))
    return dict(section=s,joint=j,classification=scr,results=results,pass_=all(r["pass_"] for r in results))

def optimize(m,lo=300,hi=750,step=50,bar_counts=(4,6,8,10,12,14,16),diameters=(20,25),concrete_cost=2500.,steel_cost=30.):
    # Cost proxy THB/m = concrete volume/m * price + steel mass/m * price.
    # Does not include formwork, ties or foundations. Only square sections.
    if step<=0 or hi<lo or (hi-lo)/step>60: raise ValueError("Invalid search range")
    if not diameters or not bar_counts or any(not isfinite(d) or d<=0 for d in diameters) or any(n<4 or n%2 or int(n)!=n for n in bar_counts): raise ValueError("Invalid rebar search range")
    if min(concrete_cost,steel_cost)<0: raise ValueError("Costs must be nonnegative")
    if ((hi-lo)//step+1)*len(diameters)*len(bar_counts)>7000: raise ValueError("Search limited to 7,000 variants; narrow the range")
    rows=[]
    for h in range(lo,hi+1,step):
        for db in diameters:
            for nb in bar_counts:
                candidate=replace(m,b=h,h=h,db=db,bars=nb,area_override=None,layer_offset=None,
                    drift_current=m.drift_current and (h,h,db,nb)==(m.b,m.h,m.db,m.bars) and m.area_override is None and m.layer_offset is None,sway_method='SigmaPc')
                try:
                    res=analyze(candidate); s=res['section']; j=res['joint']
                    us=[r['utilization'] for r in res['results']]
                    u=max(us) if all(x is not None for x in us) else None
                    gov=max(res['results'],key=lambda x:x['utilization'] if x['utilization'] is not None else float('inf'))
                    cost=concrete_cost*(s['A']-s['As'])/1e6+steel_cost*s['As']*7850/1e6
                    rows.append(dict(h=h,b=h,db=db,bars=nb,rho_pct=100*s['rho'],clear=s['clear'],
                         psiA=j['psiA'],psiB=j['psiB'],k=j['ks'] if res['classification']['sway'] else j['kns'],
                         utilization=u,cost=cost,case=gov['case'],max_ratio14=max((r['ratio14'] for r in res['results'] if r['ratio14'] is not None),default=None),pass_=res['pass_'],
                         drift_current=candidate.drift_current,
                         failure='; '.join(sorted({m for r in res['results'] for m in r['blocking']}))))
                except ValueError as ex:
                    rows.append(dict(h=h,b=h,db=db,bars=nb,pass_=False,failure=str(ex),cost=float('inf')))
    return sorted(rows,key=lambda x:(not x['pass_'],x['cost']))

def sensitivity(m,combo_idx=1,kind='lu'):
    base=analyze(m); name,d,l,w=combinations(base['classification']['sway'] or m.sway_expected)[combo_idx]
    out=[]
    if kind=='lu':
        r=base['results'][combo_idx]
        for lu in range(3500,6001,100):
            # Isolate unsupported length: fixed joint stiffness, load and lc.
            P=r['Pu']; Pc=pc(r['EI_ns'],r['local_k'],lu)
            ratio=r['ratio']; M=r['M2']
            raw,_=magnifier(P,Pc,r['Cm'] if r['Cm'] is not None else 1.)
            lam=r['local_k']*lu/base['section']['r']
            delta=(raw if lam>r['local_limit'] else 1.) if raw is not None and r['local_limit'] is not None else None
            out.append(dict(lu=lu/1000,delta_ns=delta,Mc=delta*max(M,r['Mmin']) if delta is not None and M is not None else None))
    else:
        r=base['results'][combo_idx]; P=r['Pu']; M=r['M2']; Pc=r['Pc_local']
        for i in range(81):
            rat=-1+i/40
            Cm=1. if m.transverse_load else .6-.4*rat
            lim=min(40,34+12*rat); raw,_=magnifier(P,Pc,Cm)
            delta=(raw if r['local_lambda']>lim else 1.) if raw is not None else None
            out.append(dict(ratio=rat,delta_ns=delta,Mc=delta*max(M,r['Mmin']) if delta is not None and M is not None else None))
    return out
