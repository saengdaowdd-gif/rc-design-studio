"""General RC workspace, canonical SI numerical model and rigorous display conversion.
The ACI 318M-19 educational core is retained; US units are a display/input conversion,
not a claim of an independently implemented 318-19 inch-pound code.
"""
from dataclasses import replace, asdict
from math import isfinite,pi
import json
from core import Model,Load,preset,analyze,combinations,from_json,capacity,interaction,pm_point
IN=25.4
KIP=4.4482216152605
KIPFT=KIP*.3048
KSI=6.894757293168
FACT={'length':IN,'area':IN**2,'inertia':IN**4,'stress':KSI,'force':KIP,'moment':KIPFT,'ei':KIP*1000*304.8**2}
LABEL={'length':('mm','in'),'area':('mm²','in²'),'inertia':('mm⁴','in⁴'),'stress':('MPa','ksi'),'force':('kN','kip'),'moment':('kN·m','kip·ft'),'ei':('N·mm²','kip·ft²'),'ratio':('','')}
BARS_US={f'#{k}':(d*IN,a*IN**2) for k,d,a in [(3,.375,.11),(4,.5,.20),(5,.625,.31),(6,.75,.44),(7,.875,.60),(8,1,.79),(9,1.128,1),(10,1.270,1.27),(11,1.410,1.56),(14,1.693,2.25),(18,2.257,4)]}
BARS_SI={f'DB{d}':(float(d),None) for d in (10,12,16,20,22,25,28,32,36,40)}
def unit(kind,u):return LABEL[kind][u=='US']
def out(v,kind,u):return None if v is None else v/(FACT.get(kind,1) if u=='US' else 1)
def inp(v,kind,u):return None if v is None else v*(FACT.get(kind,1) if u=='US' else 1)
def n(v,prec=4):
    if v is None:return 'N/A'
    if isinstance(v,bool):return 'Yes' if v else 'No'
    if abs(v)>=1e8 or 0<abs(v)<10**(-prec):return f'{v:.{prec}e}'
    return f'{v:,.{prec}f}'.rstrip('0').rstrip('.')
def disp(v,kind,u,prec=3):return f'{n(out(v,kind,u),prec)} {unit(kind,u)}'.strip()
def options_for(m,all_cases=True):
    return dict(layout=None,ec=None,kns=None,ks=None,sum_pc=None,frame='auto',q_all=all_cases,combos=combinations(True if all_cases else m.sway_expected))
def validate_options(m,o):
    if set(o)!=set(options_for(m)):raise ValueError('Unsupported options or incomplete project')
    for k in ('ec','kns','ks','sum_pc'):
        v=o[k]
        if v is not None and (type(v) not in (int,float) or not isfinite(v) or v<=0):raise ValueError(f'{k} must be positive finite')
    if o['kns'] is not None and o['kns']<.5:raise ValueError('k non-sway ≥ 0.5')
    if o['ks'] is not None and o['ks']<1:raise ValueError('k sway ≥ 1')
    if o['frame'] not in ('auto','non-sway','sway') or type(o['q_all']) is not bool:raise ValueError('Invalid frame option')
    if o['layout'] is not None and (not isinstance(o['layout'],(list,tuple)) or len(o['layout'])!=2):raise ValueError('Invalid rebar layout')
    cases=o['combos']
    if not isinstance(cases,(list,tuple)) or not 1<=len(cases)<=6:raise ValueError('1–6 load combinations are supported')
    names=set()
    for row in cases:
        if not isinstance(row,(list,tuple)) or len(row)!=4:raise ValueError('Combination needs name and D/L/W coefficients')
        name,d,l,w=row
        if not isinstance(name,str) or not name.strip() or len(name)>30 or name in names or any(ord(x)<32 for x in name):raise ValueError('Combination names must be unique, 1–30 chars')
        names.add(name)
        if any(type(x) not in (float,int) or not isfinite(x) or abs(x)>10 for x in (d,l,w)) or min(d,l)<0 or (d==l==w==0):raise ValueError('Invalid load factors')
    if m.bars>76 or not 1<=m.n<=2000 or not 0<=m.beam_count_top<=20 or not 0<=m.beam_count_bot<=20:raise ValueError('Counts outside supported range')
    if m.bars%2:raise ValueError('Even steel count required')
    if not(100<=m.b<=5000 and 100<=m.h<=5000 and m.db<=60 and m.lc<=50000):raise ValueError('Geometry outside study range (100–5000 mm section, db≤60 mm, lc≤50 m)')
    if m.fc>70:raise ValueError('General-study concrete limited to 17–70 MPa')
    if m.Es<100000 or m.fy<200 or m.tie<=0 or m.agg<=0:raise ValueError('Invalid steel or aggregate inputs')
    if m.area_override is not None and not (0.8*pi*m.db**2/4<=m.area_override<=1.2*pi*m.db**2/4):raise ValueError('Bar area must be consistent with physical diameter (within 20%)')
    return analyze(m,o)
def serialize(m,o):
    return json.dumps({'schema':'rc-studio-v4','units_internal':'SI','model':asdict(m),'options':o},ensure_ascii=False,indent=2,allow_nan=False)
def deserialize(raw):
    d=json.loads(raw)
    if not isinstance(d,dict) or d.get('schema')!='rc-studio-v4' or d.get('units_internal')!='SI':raise ValueError('Use V4 general JSON; for older JSON use assignment workspace')
    data=d['model'];template=asdict(preset(3))
    if not isinstance(data,dict) or set(data)!=set(template):raise ValueError('Invalid model fields')
    for k,v in data.items():
        ref=template[k]
        if k in ('D','L','W'):
            if not isinstance(v,dict) or set(v)!={'P','top','bot'} or any(type(x) not in (int,float) or not isfinite(x) for x in v.values()):raise ValueError('Invalid load')
        elif k in ('group','bars','n','beam_count_top','beam_count_bot'):
            if type(v) is not int:raise ValueError('Invalid count')
        elif type(ref) is bool:
            if type(v) is not bool:raise ValueError('Invalid logical value')
        elif type(ref) is str:
            if type(v) is not str:raise ValueError('Invalid text')
        elif k in ('psi_top_override','psi_bot_override','area_override','layer_offset') and v is None:pass
        elif type(v) not in (int,float) or not isfinite(v):raise ValueError('Invalid numeric input')
    m=from_json(json.dumps(data))
    # Imports must re-confirm structural analysis before final reporting.
    m=replace(m,drift_current=False)
    o=d['options'];validate_options(m,o);return m,o
def fixture(key):
    if key.startswith('G'):
        m=preset(int(key[1]));return m,options_for(m,False)
    if key=='NEW':
        m=replace(preset(3),group=0,name='Custom column',D=Load(0,0,0),L=Load(0,0,0),W=Load(0,0,0),PD=0,PL=0,PW=0,drift=0,drift_current=False)
        return m,options_for(m)
    if key=='T5':
        m=replace(preset(3),name='T5 instability study',D=Load(20000,105,-22));return m,options_for(m,False)
    if key in ('T1','T2','T3'):
        from validation import us_benchmark
        m,s=us_benchmark()
        m=replace(m,group=0,name=key+' Wk1 study (SI engine)',drift_current=False,cover=1*IN,tie=.375*IN)
        o=options_for(m);o['ec']=s['Ec'];o['combos']=[('1.2D+1.6L',1.2,1.6,0)]
        o['kns']=.855
        # The material/geometry fixture is illustrative, not a substitute for legacy benchmark.
        if key=='T2':
            m=replace(m,W=Load(0,20*KIPFT,20*KIPFT),n=10,PD=6420*KIP,PL=1160*KIP,PW=0,drift=25,V=950,sway_expected=True)
            o['ks']=1.6;o['frame']='sway';o['combos']=[('1.2D+1.6L+W study',1.2,1.6,1)]
        if key=='T3':
            o['combos']=[('Pu 956 kip study',1,0,0)]
            m=replace(m,D=Load(956*KIP,210*KIPFT,-210*KIPFT),L=Load(0,0,0),drift=0)
        return m,o
    raise ValueError('Unknown case')
def governing(a):
    return max(a['results'],key=lambda r:float('inf') if r['utilization'] is None else r['utilization'])
def status(m,a):
    if not a['pass_']:return 'REVISE'
    if not m.drift_current:return 'SCREENED / VERIFY DRIFT'
    if all(abs(r['Pu'])<1e-10 and abs(r['Mtop1'])<1e-10 and abs(r['Mbot1'])<1e-10 for r in a['results']):return 'NO DEMAND / ENTER LOADS'
    return 'SCREENED PASS'
def result_rows(a,u):
    rows=[]
    fields=[('Pu','force'),('Mtop1','moment'),('Mbot1','moment'),('Q','ratio'),('ratio1','ratio'),('lambda_','ratio'),('limit','ratio'),('beta_dns','ratio'),('EI_ns','ei'),('Pc_local','force'),('sumPc','force'),('Cm','ratio'),('Mmin','moment'),('delta_s','ratio'),('delta_ns','ratio'),('Mc','moment'),('phiMn','moment'),('phiPnmax','force'),('utilization','ratio'),('ratio14','ratio')]
    for r in a['results']:
        row={'Combination':r['case']}
        for field,kind in fields:row[field+(f' ({unit(kind,u)})' if unit(kind,u) else '')]=out(r[field],kind,u)
        row['Check']='SCREENED PASS' if r['pass_'] else 'REVISE'
        row['Warnings']='; '.join(r['blocking']+r['notes']);rows.append(row)
    return rows
def section_points(m,s):
    if s.get('coords'):return s['coords']
    d=m.cover+m.tie+m.db/2
    return [(d+(m.b-2*d)*i/(m.bars//2-1),y) for y in (s['d0'],s['d']) for i in range(m.bars//2)]
def summary_rows(m,a,o,u):
    s,j,c=a['section'],a['joint'],a['classification'];r=governing(a)
    return [
      ('Status',status(m,a)),('Section',f'{disp(m.b,"length",u)} × {disp(m.h,"length",u)}'),('Reinforcement',f'{m.bars} × Ø{disp(m.db,"length",u)}; '+('perimeter' if o.get('layout') else 'two faces')),
      ("f'c / fy",f'{disp(m.fc,"stress",u)} / {disp(m.fy,"stress",u)}'),('Ec',disp(s['Ec'],'stress',u)),('Ag / As',f'{disp(s["A"],"area",u)} / {disp(s["As"],"area",u)}'),('ρg',n(s['rho']*100)+' %'),
      ('ψA / ψB',f'{n(j["psiA"])} / {n(j["psiB"])}'),('k NS / S',f'{n(j["kns"])} / {n(j["ks"])}'),('Q max (all)' if o.get('q_all') else 'Q max (lateral)',n(c['Q'],6)),('Frame','SWAY' if c['sway'] else 'NON-SWAY'),
      ('klu/r',n(r['lambda_'])),('Governing',r['case']),('Pu',disp(r['Pu'],'force',u)),('EI local',disp(r['EI_ns'],'ei',u)),('Pc local',disp(r['Pc_local'],'force',u)),('δs / δns',f'{n(r["delta_s"])} / {n(r["delta_ns"])}'),('Mc',disp(r['Mc'],'moment',u)),('φMn',disp(r['phiMn'],'moment',u)),('φPn,max',disp(s['pmax'],'force',u)),('U',n(r['utilization'])),('R',n(r['ratio14'])),('Clear / minimum',f'{disp(min(s["clear"],s["face_clear"]),"length",u)} / {disp(s["minclear"],"length",u)}'),('Drift verified','Yes' if m.drift_current else 'No')]
def trace_rows(m,a,o,r,u):
    s,j,c=a['section'],a['joint'],a['classification']
    _,d,l,w=next(x for x in o['combos'] if x[0]==r['case'])
    pm=r['pm'] or {}
    def q(x,k):return disp(x,k,u)
    return [
      ('1. Section', 'Ag = b×h; Ig = bh³/12; As = nb×Ab',f'Ag {q(s["A"],"area")}; Ig {q(s["I"],"inertia")}; As {q(s["As"],"area")}; Ise {q(s["Ise"],"inertia")}'),
      ('2. Joint stiffness', 'ψ = Σ(0.70Ig/L)col / Σ(0.35Ib/L)beam; Jackson–Moreland roots or user k',f'ψA {n(j["psiA"])}; ψB {n(j["psiB"])}; kNS {n(j["kns"])}; kS {n(j["ks"])}'),
      ('3. Stability Q','Q = ΣPu Δo / (Vus lc)',f'Qmax {n(c["Q"],6)}; Qcase {n(r["Q"],6)}; ΣPu {q(r["storyPu"],"force")}; Δo {q(m.drift,"length")}; Vus {q(m.V,"force")}'),
      ('4. Combination','Pu = γD×D + γL×L + γW×W; same factors for end moments',f'γD={d:g}, γL={l:g}, γW={w:g}; Pu = ({d:g})({q(m.D.P,"force")}) + ({l:g})({q(m.L.P,"force")}) + ({w:g})({q(m.W.P,"force")}) = {q(r["Pu"],"force")}; Mtop {q(r["Mtop1"],"moment")}; Mbot {q(r["Mbot1"],"moment")}'),
      ('5. Slenderness','r = 0.3h or sqrt(Ig/Ag); λ=klu/r; NS limit min(40,34+12M1/M2), S limit 22',f'r {q(s["r"],"length")}; lu {q(m.lu,"length")}; λ {n(r["lambda_"])}; limit {n(r["limit"])}; ratio {n(r["ratio1"])}'),
      ('6. EI and Pc','βdns = sustained factored axial / Pu; EI method (a/b/c); Pc = π²EI/(klu)²',f'βdns {n(r["beta_dns"])}; method {m.ei_method}; EI {q(r["EI_ns"],"ei")}; local Pc {q(r["Pc_local"],"force")}; ΣPc {q(r["sumPc"],"force")}'),
      ('7. Sway amplification','δs = max(1,1/(1-Q)) or max(1,1/(1-ΣPu/(0.75ΣPc)))',f'δs {n(r["delta_s"])}; denominator {n(r["den_s"])}; magnified ends {q(r["top"],"moment")} / {q(r["bot"],"moment")}'),
      ('8. Member amplification','Cm=0.6−0.4(M1/M2); δns=max(1,Cm/(1-Pu/(0.75Pc))); Mc=δns max(M2,Mmin)',f'Cm {n(r["Cm"])}; Mmin {q(r["Mmin"],"moment")}; δns {n(r["delta_ns"])}; Mc {q(r["Mc"],"moment")}'),
      ('9. P–M strength','εcu=.003; force equilibrium φPn=Pu; φ based on εt−εy; φPn,max=.80×.65Po',f'c {q(pm.get("c"),"length")}; a {q(pm.get("a"),"length")}; φ {n(pm.get("phi"))}; φMn {q(r["phiMn"],"moment")}; φPn,max {q(s["pmax"],"force")}'),
      ('10. Check','U=Mc/φMn; R=Mc/max(|M1st|); check steel ratio, spacing, ties and stability',f'U {n(r["utilization"])}; R {n(r["ratio14"])}; '+('; '.join(r["blocking"]+r["notes"]) or 'No additional case warning'))]
