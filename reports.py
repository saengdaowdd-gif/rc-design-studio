"""Fixed-layout A4 design reports: never more than two pages per case.
All numbers are generated from the exact saved Model, never copied from the UI.
Separate test PDF intentionally has no two-page design-summary cap.
"""
from io import BytesIO
from pathlib import Path
from datetime import date
from math import isfinite
from itertools import chain
import hashlib
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from core import analyze, preset, interaction, to_json, sensitivity, BAR_DIAMETERS, ASSIGNMENT_DIAMETERS

BASE=Path(__file__).resolve().parent
pdfmetrics.registerFont(TTFont('DVS',str(BASE/'assets/DejaVuSans.ttf')))
pdfmetrics.registerFont(TTFont('DVS-B',str(BASE/'assets/DejaVuSans-Bold.ttf')))
PW,PH=A4
L=32; R=PW-32; WIDTH=R-L
NAVY='#19384B'; TEAL='#087E85'; INK='#253F4D'; MUTED='#5B707F'; LINE='#CAD8E0'; LIGHT='#F0F5F7'; GREEN='#19734F'; RED='#A43D3D'; AMBER='#9B6013'

def f(v,d=2):
    if v is None: return '—'
    if isinstance(v,bool):return 'Yes' if v else 'No'
    if isinstance(v,(int,float)):return f'{v:,.{d}f}' if isfinite(v) else '—'
    return str(v)
def fmt_pct(v):return f(v*100,1)+'%' if v is not None else '—'
def key(m):return hashlib.sha256(to_json(m).encode()).hexdigest()[:10].upper()
def section_name(m):return f'{m.b:g} × {m.h:g} mm | {m.bars}–DB{m.db:g}'
def status(m,a):
    if not a['pass_']:return 'REVISE',RED
    if not m.drift_current:return 'SCREENED / DRIFT REVIEW',AMBER
    return 'SCREENED PASS',GREEN
def worst(a):
    return max(a['results'],key=lambda r: float('inf') if r['utilization'] is None else r['utilization'])
def max_util(a):
    u=[r['utilization'] for r in a['results']]
    return max(u) if all(v is not None for v in u) else None
def wrap(s,font,size,width):
    lines=[]; line=''
    for w in str(s).split():
        proposal=(line+' '+w).strip()
        if pdfmetrics.stringWidth(proposal,font,size)>width and line: lines.append(line);line=w
        else:line=proposal
    if line:lines.append(line)
    return lines

class Page:
    def __init__(self,c):self.c=c
    def text(self,x,y,s,size=9,bold=False,color=INK,align='left',maxw=None):
        s=str(s); font='DVS-B' if bold else 'DVS'
        if maxw:
            while size>5.5 and pdfmetrics.stringWidth(s,font,size)>maxw:size-=.25
            if pdfmetrics.stringWidth(s,font,size)>maxw:
                while s and pdfmetrics.stringWidth(s+'…',font,size)>maxw:s=s[:-1]
                s+='…'
        self.c.setFillColor(HexColor(color));self.c.setFont(font,size)
        getattr(self.c,{'left':'drawString','right':'drawRightString','center':'drawCentredString'}[align])(x,PH-y,s)
    def rect(self,x,y,w,h,fill=LIGHT,stroke=None,r=0):
        self.c.setFillColor(HexColor(fill or '#FFFFFF'));self.c.setStrokeColor(HexColor(stroke or fill or '#FFFFFF'))
        if r:self.c.roundRect(x,PH-y-h,w,h,r,fill=int(fill is not None),stroke=int(stroke is not None))
        else:self.c.rect(x,PH-y-h,w,h,fill=int(fill is not None),stroke=int(stroke is not None))
    def line(self,x1,y1,x2,y2,color=LINE,width=.65):
        self.c.setStrokeColor(HexColor(color));self.c.setLineWidth(width);self.c.line(x1,PH-y1,x2,PH-y2)
    def circle(self,x,y,r,fill,stroke=None):
        self.c.setFillColor(HexColor(fill));self.c.setStrokeColor(HexColor(stroke or fill));self.c.circle(x,PH-y,r,fill=1,stroke=int(stroke is not None))
    def paragraph(self,x,y,s,size=8.1,color=MUTED,width=WIDTH,lines=3):
        for i,line in enumerate(wrap(s,'DVS',size,width)[:lines]):self.text(x,y+i*(size+3),line,size,color=color)
    def heading(self,y,num,title):
        self.text(L,y,num,9,True,TEAL)
        self.text(L+23,y,title,11,True,NAVY)
        self.line(L,y+7,R,y+7)
    def table(self,y,headers,rows,widths=None,rowh=19,fontsize=8,colors=None):
        widths=widths or [WIDTH/len(headers)]*len(headers)
        assert abs(sum(widths)-WIDTH)<1e-3,(sum(widths),WIDTH)
        self.rect(L,y,WIDTH,rowh,NAVY)
        x=L
        for i,(h,w) in enumerate(zip(headers,widths)):
            self.text(x+5 if i==0 else x+w/2,y+rowh*.68,h,fontsize,True,'#FFFFFF',align='left' if i==0 else 'center',maxw=w-8);x+=w
        for idx,row in enumerate(rows):
            yy=y+(idx+1)*rowh
            self.rect(L,yy,WIDTH,rowh,'#F2F6F8' if idx%2==0 else '#FFFFFF')
            x=L
            for i,(cell,w) in enumerate(zip(row,widths)):
                col=(colors[idx] if colors and i==len(row)-1 else INK)
                self.text(x+5 if i==0 else x+w/2,yy+rowh*.68,cell,fontsize,bold=(i==0 or (colors is not None and i==len(row)-1)),color=col,align='left' if i==0 else 'center',maxw=w-8);x+=w
            self.line(L,yy+rowh,R,yy+rowh)
        return y+(len(rows)+1)*rowh
    def header(self,title,subtitle,number,total,identity):
        self.rect(0,0,PW,77,NAVY)
        self.rect(L,19,4,40,TEAL)
        self.text(L+13,35,title,20,True,'#FFFFFF',maxw=WIDTH-16)
        self.text(L+13,56,subtitle,9,color='#C2E4E7',maxw=WIDTH-16)
        self.line(L,PH-35,R,PH-35)
        self.text(L,PH-22,'RC DESIGN STUDIO V4  |  ACI 318-19  |  SI unless noted',7.3,color=MUTED)
        self.text(R,PH-22,f'{identity}  •  {number}/{total}',7.3,color=MUTED,align='right')

def draw_section(p,m,s,x,y,w,h):
    p.rect(x,y,w,h,'#F7FAFB',LINE,6)
    p.text(x+10,y+17,'Section • two-face idealization',8.3,True,NAVY)
    scale=min((w-52)/m.b,(h-52)/m.h)
    ww=m.b*scale;hh=m.h*scale; xx=x+w/2-ww/2; yy=y+25+(h-48-hh)/2
    p.rect(xx,yy,ww,hh,'#E6EDF0',NAVY)
    t=(m.cover+m.tie/2)*scale
    if 2*t<min(ww,hh):p.rect(xx+t,yy+t,ww-2*t,hh-2*t,None,TEAL,2)
    dx=(m.cover+m.tie+m.db/2)
    for z in (s['d0'],m.h-s['d0']):
        for i in range(m.bars//2):
            xp=dx+(m.b-2*dx)*i/(m.bars//2-1)
            p.circle(xx+xp*scale,yy+z*scale,max(1.8,m.db*scale/2),NAVY,'#FFFFFF')
    p.line(xx,yy+hh+8,xx+ww,yy+hh+8,MUTED)
    p.line(xx,yy+hh+5,xx,yy+hh+11,MUTED);p.line(xx+ww,yy+hh+5,xx+ww,yy+hh+11,MUTED)
    p.text(xx+ww/2,yy+hh+19,f'b = {m.b:g}',7.5,align='center')
    p.line(xx-8,yy,xx-8,yy+hh,MUTED)
    p.line(xx-11,yy,xx-5,yy,MUTED);p.line(xx-11,yy+hh,xx-5,yy+hh,MUTED)
    p.text(xx-12,yy+hh/2,f'{m.h:g}',7.2,align='right')

def pm_chart(p,m,a,x,y,w,h):
    s=a['section']; rr=a['results']; curve=interaction(m,s,600)
    # axes in numerical units; use symmetrical M and include demands.
    xmax=max([abs(M) for P,M in curve]+[abs(r['Mc']) for r in rr if r['Mc'] is not None]+[1])*1.18
    lo=min(s['pt'],min(r['Pu'] for r in rr),0)*1.10; hi=max(s['pmax'],max(r['Pu'] for r in rr),1)*1.10
    xx=x+51;yy=y+17;ww=w-66;hh=h-65
    X=lambda M:xx+(M+xmax)/(2*xmax)*ww
    Y=lambda P:yy+(hi-P)/(hi-lo)*hh
    for i in range(5):
        mv=xmax*(-1+i*.5); pos=X(mv)
        p.line(pos,yy,pos,yy+hh,'#DDE7EB')
        p.text(pos,yy+hh+13,f(mv,0),7,color=MUTED,align='center')
    for i in range(5):
        pv=lo+(hi-lo)*i/4;pos=Y(pv)
        p.line(xx,pos,xx+ww,pos,'#DDE7EB')
        p.text(xx-5,pos+3,f(pv,0),7,color=MUTED,align='right')
    p.line(X(0),yy,X(0),yy+hh,MUTED);p.line(xx,Y(0),xx+ww,Y(0),MUTED)
    p.text(xx+ww/2,yy+hh+27,'φMn / |Mc| (kN·m)',8.3,align='center')
    p.text(xx,yy-5,'φPn / Pu (kN)',8.3)
    for sign in (-1,1):
        path=p.c.beginPath()
        for i,(P,M) in enumerate(curve):
            (path.moveTo if i==0 else path.lineTo)(X(sign*M),PH-Y(P))
        p.c.setStrokeColor(HexColor(TEAL));p.c.setLineWidth(1.7);p.c.drawPath(path)
    # use leader lines and collision-aware label offsets. C# matches summary table.
    occupied=[]
    for i,r in enumerate(rr,1):
        if r['Mc'] is None: continue
        xp,yp=X(r['Mc']),Y(r['Pu']);col=GREEN if r['pass_'] else RED
        p.circle(xp,yp,3.2,col,'#FFFFFF')
        for dx,dy in [(9,-9),(-13,-9),(10,11),(-13,11),(14,-22),(-20,22),(24,18),(-27,-18)]:
            cx,cy=xp+dx,yp+dy
            if xx+8<cx<xx+ww-8 and yy+5<cy<yy+hh-5 and all(abs(cx-a0)>15 or abs(cy-b0)>10 for a0,b0 in occupied):
                occupied.append((cx,cy));p.line(xp,yp,cx,cy-2,col,.45);p.rect(cx-8,cy-8,16,10,'#FFFFFF',None,2);p.text(cx,cy,f'C{i}',6.8,True,col,'center');break
    p.circle(x+12,y+h-5,3,GREEN);p.text(x+19,y+h-2,'screen pass',7.2,color=MUTED)
    p.circle(x+110,y+h-5,3,RED);p.text(x+117,y+h-2,'revise',7.2,color=MUTED)
    p.line(x+178,y+h-5,x+195,y+h-5,TEAL,1.7);p.text(x+200,y+h-2,'section capacity',7.2,color=MUTED)

def sensitivity_chart(p,data,kind,metric,x,y,w,h):
    vals=[(d[kind],d[metric]) for d in data if d[metric] is not None]
    if not vals:return
    x0,x1=data[0][kind],data[-1][kind];y0=min(v for _,v in vals);y1=max(v for _,v in vals)
    if abs(y1-y0)<1e-8:y0-=.05*max(1,abs(y0));y1+=.05*max(1,abs(y1))
    else:pad=(y1-y0)*.12;y0-=pad;y1+=pad
    px=x+40;py=y+17;ww=w-48;hh=h-39
    X=lambda v:px+(v-x0)/(x1-x0)*ww
    Y=lambda v:py+(y1-v)/(y1-y0)*hh
    p.text(px,y+10,'δns' if metric=='delta_ns' else 'Mc (kN·m)',7.6,True,TEAL)
    for i in range(3):
        v=x0+(x1-x0)*i/2;p.line(X(v),py,X(v),py+hh,'#DEE8EB');p.text(X(v),py+hh+10,f(v,1),6.8,align='center')
        v=y0+(y1-y0)*i/2;p.line(px,Y(v),px+ww,Y(v),'#DEE8EB');p.text(px-4,Y(v)+2,f(v,2 if metric=='delta_ns' else 0),6.8,align='right')
    p.text(px+ww/2,py+hh+21,'lu (m)' if kind=='lu' else 'M1/M2 (ACI)',7,align='center')
    old=None
    for d in data:
        if d[metric] is None:old=None;continue
        point=(X(d[kind]),Y(d[metric]))
        if old:p.line(old[0],old[1],point[0],point[1],TEAL,1.5)
        old=point

def fail_codes(r):
    codes=[]
    for reason in r['blocking']:
        for token,code in [('classification','Q'),('Story instability','S'),('Story Q','S'),('Member instability','P'),('Slenderness','L'),('Second/first','R'),('Steel ratio','D'),('Tie diameter','D'),('Axial capacity','A'),('P–M strength','M'),('Transverse','X')]:
            if token in reason:
                if code not in codes:codes.append(code)
                break
        else:codes.append('!')
    return '/'.join(codes) or '—'

def design_pdf(m,project='',engineer='',source='Current saved model',concrete_cost=2500.,steel_cost=30.):
    a=analyze(m);s=a['section'];j=a['joint'];cl=a['classification'];rows=a['results']
    trial=preset(m.group); ta=analyze(trial); ts=ta['section'];ident=key(m)
    out=BytesIO();c=canvas.Canvas(out,pagesize=A4,pageCompression=1);c.setTitle(f'RC Design Summary G{m.group} {m.name}')
    p=Page(c)
    p.header('Slender column • Design summary',f'GROUP {m.group} / {m.name}  |  {source}  |  {date.today().isoformat()}',1,2,ident)
    stat,col=status(m,a)
    p.rect(L,89,WIDTH,48,'#F0F5F7',LINE,5)
    p.text(L+9,106,section_name(m),13,True,NAVY,maxw=WIDTH*.62)
    p.text(R-9,106,stat,9,True,col,'right',maxw=WIDTH*.32)
    p.text(L+9,126,f'Q = {f(cl["Q"],5)} ({ "Sway" if cl["sway"] else "Non-sway"})  |  {"current/preset drift" if m.drift_current else "reference drift ONLY"}  |  {sum(r["pass_"] for r in rows)}/{len(rows)} cases pass',8.5,maxw=WIDTH-18)
    p.heading(157,'01','Trial compared with reported section')
    widths=[WIDTH*.29,WIDTH*.355,WIDTH*.355]
    cost=lambda z:concrete_cost*(z['A']-z['As'])/1e6+steel_cost*z['As']*7850/1e6
    end=p.table(170,['Item','Assignment trial','Reported section'],[
        ('Section / steel',section_name(trial),section_name(m)),
        ('Max. U / result',fmt_pct(max_util(ta))+' / '+status(trial,ta)[0],fmt_pct(max_util(a))+' / '+stat),
        ('Steel area / ρ',f(ts['As'],1)+' / '+f(ts['rho']*100,2)+'%',f(s['As'],1)+' / '+f(s['rho']*100,2)+'%'),
        ('Material cost* (THB/m)',f(cost(ts),2),f(cost(s),2)),
    ],widths,rowh=15,fontsize=8)
    p.heading(260,'02','Cross-section and model parameters')
    draw_section(p,m,s,L,272,205,157)
    x=L+217
    pairs=[
      ('Concrete / steel',f"f′c {m.fc:g}, fy {m.fy:g} MPa"),
      ('Ag / Ig',f"{s['A']:,.0f} mm² / {s['I']:.4e} mm⁴"),
      ('Ast / ρ',f"{s['As']:,.1f} mm² / {s['rho']*100:.2f}%"),
      ('Cover / tie / d′',f"{m.cover:g} / {m.tie:g} / {s['d0']:g} mm"),
      ('Clear / min / tie min',f"{min(s['clear'],s['face_clear']):.1f} / {s['minclear']:.1f} / {s['tie_min']:g} mm"),
      ('lc / lu / r',f"{m.lc:g} / {m.lu:g} / {s['r']:.1f} mm"),
      ('Ec / Es',f"{s['Ec']:,.0f} / {m.Es:,.0f} MPa"),
      ('φPn,max',f"{s['pmax']:,.1f} kN"),
    ]
    for i,(label,val) in enumerate(pairs):
        yy=285+i*18;p.text(x,yy,label,7.8,color=MUTED,maxw=104);p.text(R,yy,val,8.1,True,align='right',maxw=R-x-107);p.line(x,yy+5,R,yy+5)
    p.heading(447,'03','P–M interaction diagram • reported section')
    pm_chart(p,m,a,L,462,WIDTH,247)
    gov=worst(a)
    p.rect(L,718,WIDTH,54,'#EAF3F3',LINE,5)
    p.text(L+9,734,'Governing strength case',8.5,True,TEAL)
    p.text(R-9,734,f"{gov['case']}  |  U = {fmt_pct(gov['utilization'])}",9.5,True,align='right',maxw=WIDTH*.55)
    rgov=max(rows,key=lambda r: float('inf') if r['ratio14'] is None else r['ratio14'])
    p.text(L+9,750,f"Pu {f(gov['Pu'],1)} kN  |  Mc {f(gov['Mc'],1)} kN·m  |  φMn {f(gov['phiMn'],1)} kN·m  |  Rmax {f(rgov['ratio14'],3)} ({rgov['case']})",8.2,maxw=WIDTH-18)
    p.text(L+9,765,f"Project: {project or 'Course assignment'}  |  Prepared by: {engineer or '—'}",7.6,color=MUTED,maxw=WIDTH-18)
    p.paragraph(L,786,f'* Material proxy: concrete {concrete_cost:g} THB/m³, steel {steel_cost:g} THB/kg; excludes ties, formwork and labour. Educational screening only; verify shear, detailing, joints and structure analysis separately.',7.4,width=WIDTH,lines=2)
    c.showPage()
    p=Page(c);p.header('Calculation checks • all combinations',f'GROUP {m.group} / {m.name}  |  {section_name(m)}',2,2,ident)
    k=j['ks'] if cl['sway'] else j['kns']
    p.rect(L,89,WIDTH,67,'#EAF3F3',LINE,5)
    p.text(L+9,105,f"ψtop = {j['psiA']:.5f}  |  ψbot = {j['psiB']:.5f}  |  kNS = {j['kns']:.5f}  |  kS = {j['ks']:.5f}",9.1,True,maxw=WIDTH-18)
    p.text(L+9,124,f"kframe = {k:.5f}  |  klu/r = {rows[0]['lambda_']:.4f}  |  Qmax,lateral = {cl['Q']:.6f}  |  EI option ({m.ei_method})",8.8,maxw=WIDTH-18)
    p.text(L+9,143,f"Story Vus = {m.V:g} kN  |  Δo = {m.drift:g} mm  |  n = {m.n}  |  ΣPD/ΣPL = {m.PD:g}/{m.PL:g} kN",8.2,maxw=WIDTH-18)
    p.heading(177,'04','First-order load combinations and local slenderness')
    # Tables use case IDs so labels do not overflow. The first table supplies the full names.
    w=[WIDTH*.20,WIDTH*.105,WIDTH*.105,WIDTH*.105,WIDTH*.105,WIDTH*.105,WIDTH*.09,WIDTH*.09,WIDTH*.095]
    # sum percentages 1.00
    end=p.table(189,['Combo','Pu kN','Mtop¹','Mbot¹','Q*','M1/M2²','λlocal','Limit','βdns'],[
        (f"C{i} {r['case']}",f(r['Pu'],1),f(r['Mtop1'],1),f(r['Mbot1'],1),f(r['Q'],4),f(r['ratio'],3),f(r['local_lambda'],2),f(r['local_limit'],2),f(r['beta_dns'],3))
        for i,r in enumerate(rows,1)],w,rowh=18,fontsize=7.8)
    p.text(L,end+12,'¹ First-order end moments (kN·m); ² ACI ratio after story magnification. Q* uses wind drift; classification uses lateral combinations only.',7.2,color=MUTED,maxw=WIDTH)
    h2=end+36;p.heading(h2,'05','Moment magnifiers and member stiffness')
    w=[WIDTH*.08,WIDTH*.115,WIDTH*.12,WIDTH*.09,WIDTH*.11,WIDTH*.10,WIDTH*.10,WIDTH*.10,WIDTH*.085,WIDTH*.10]
    end=p.table(h2+12,['ID','EI/10¹²','Pc kN','Cm','M2,min','δs,Q*','δs,ΣPc','δs use','δns','Dlocal'],[
        (f"C{i}",f(r['EI_ns']/1e12,3),f(r['Pc_local'],1),f(r['Cm'],3),f(r['Mmin'],1),
         f(r['delta_s_Q'],3) if 'W' in r['case'] else '—',f(r['delta_s_P'],3) if cl['sway'] else '—',f(r['delta_s'],3),f(r['delta_ns'],3),f(r['den_ns'],3)) for i,r in enumerate(rows,1)],w,rowh=18,fontsize=7.7)
    p.text(L,end+12,'EI in N·mm²; M2,min in kN·m; Dlocal = 1 − Pu/(0.75Pc); δs,Q* is usable only if current drift and ≤ 1.5.',7.1,color=MUTED,maxw=WIDTH)
    if cl['sway']:
        p.text(L,end+23,f"EI_s/10¹² = {rows[0]['EI_s']/1e12:.3f} N·mm²  |  Pc,s = {rows[0]['Pc_s']:,.1f} kN  |  ΣPc = {rows[0]['sumPc']:,.1f} kN  |  βds = {m.beta_ds:g}",7.5,color=MUTED,maxw=WIDTH)
    h3=end+43;p.heading(h3,'06','Strength, stability and detailing checks')
    w=[WIDTH*.10,WIDTH*.12,WIDTH*.13,WIDTH*.13,WIDTH*.12,WIDTH*.12,WIDTH*.14,WIDTH*.14]
    end=p.table(h3+12,['ID','Mc kN·m','φMn kN·m','U (%)','R = 2°/1°','Dstory','Failure','Result'],[
        (f"C{i}",f(r['Mc'],1),f(r['phiMn'],1),fmt_pct(r['utilization']),f(r['ratio14'],3),f(r['den_s'],3) if cl['sway'] else '—',fail_codes(r),'PASS*' if r['pass_'] else 'REVISE') for i,r in enumerate(rows,1)],w,rowh=18,fontsize=7.8,colors=[GREEN if r['pass_'] else RED for r in rows])
    # 6-case table: end 668; compact notes below; 2-case has space for sensitivity note.
    y=end+13
    p.paragraph(L,y,'Dstory = 1 − ΣPu/(0.75ΣPc). Failure: Q classification; S story instability; P member instability; L slenderness scope; R 1.4 limit; D steel/spacing/tie; A axial capacity; M P–M; X transverse load.',7.3,width=WIDTH,lines=2)
    y+=26
    if not m.drift_current:
        p.paragraph(L,y,'REVIEW: Q and first-order loads refer to supplied model. Reanalyze the modified story; verify actual drift and loads before finalizing. ΣPc used for resized sway candidates.',7.6,AMBER,lines=2);y+=23
    if m.db not in ASSIGNMENT_DIAMETERS:
        p.paragraph(L,y,'EXTENDED BAR SIZE: outside DB20/DB25 assignment search. Obtain instructor approval before submission.',7.5,AMBER,lines=2);y+=14
    if not cl['sway'] and y<640:
        # compact, group-specific sensitivity window (only if space).
        kind='lu' if m.group==1 else 'ratio'
        data=sensitivity(m,min(1,len(rows)-1),kind);valid=[d for d in data if d['delta_ns'] is not None]
        if valid:
            p.heading(y+5,'07','Local sensitivity • fixed Pu, EI, k and M2')
            minx,maxx=valid[0][kind],valid[-1][kind]; vals=[d['delta_ns'] for d in valid]
            p.text(L,y+23,f"{'lu (m)' if kind=='lu' else 'M1/M2'} {minx:.2f} to {maxx:.2f}  |  δns range {min(vals):.3f}–{max(vals):.3f}  |  Mc range {min(d['Mc'] for d in valid):.1f}–{max(d['Mc'] for d in valid):.1f} kN·m",8.0,maxw=WIDTH)
            plot_y=y+31
            sensitivity_chart(p,data,kind,'delta_ns',L,plot_y,WIDTH/2-6,135)
            sensitivity_chart(p,data,kind,'Mc',L+WIDTH/2+6,plot_y,WIDTH/2-6,135)
            y=plot_y+141
    p.paragraph(L,max(y+3,760),'ACI 318-19 §§6.2.5, 6.6.4.3–6.6.4.6, 10.6, 21.2, 22.2, 22.4, 25.2, 25.7. Numerical Jackson–Moreland k. R uses peak absolute total end moments; cancellation handled conservatively. PASS* is a screening result only.',7.15,width=WIDTH,lines=3)
    c.showPage();c.save()
    return out.getvalue()

MANUAL_METRICS=[('Pu','Pu (kN)'),('lambda_','k lu/r'),('beta_dns','βdns'),('EI_ns','EI (N·mm²)'),('Pc_local','Pc (kN)'),('Cm','Cm'),('delta_s','δs'),('delta_ns','δns'),('Mc','Mc (kN·m)'),('phiMn','φMn (kN·m)')]

def manual_comparison(m,case,values):
    a=analyze(m);r=next(z for z in a['results'] if z['case']==case)
    refs=[('psiA','ψtop',a['joint']['psiA']),('psiB','ψbot',a['joint']['psiB']),
          ('k','k frame',a['joint']['ks'] if a['classification']['sway'] else a['joint']['kns']),('Q','Q max',a['classification']['Q'])]+[(k,label,r[k]) for k,label in MANUAL_METRICS]
    out=[]
    for k,label,actual in refs:
        raw=values.get(k)
        try:manual=float(raw) if raw not in (None,'') else None
        except (TypeError,ValueError):manual=None
        if manual is not None and not isfinite(manual):manual=None
        err=abs(manual-actual)/abs(manual)*100 if manual is not None and actual is not None and abs(manual)>1e-12 else (0. if actual==manual==0 else None)
        verdict='PENDING' if manual is None else 'REVIEW' if actual is None else ('PASS' if (err is not None and err<=2+1e-9) else 'FAIL')
        out.append(dict(metric=label,actual=actual,manual=manual,error_pct=err,result=verdict))
    return out

def validation_pdf(tests,group=3,case='1.2D+1.6L',manual=None):
    manual=manual or []
    packs=[tests[i:i+22] for i in range(0,len(tests),22)]
    total=len(packs)+1;out=BytesIO();c=canvas.Canvas(out,pagesize=A4,pageCompression=1);c.setTitle('RC Design Studio V4 | T1–T5 validation')
    def val(x):
        if isinstance(x,bool):return str(x)
        if isinstance(x,(float,int)):return f'{x:.6g}'
        return str(x)
    for pi,rows in enumerate(packs,1):
        p=Page(c);p.header('Verification • T1–T5',f'Automated benchmark and regression checks  |  {sum(t["pass_"] for t in tests)}/{len(tests)} assertions',pi,total,'VALIDATION')
        p.paragraph(L,97,'T1/T2 use classroom US assumptions. Tolerance 2%, except T1 ψ and graph-based T2 checks (3%). T3 uses two faces; Demo uses perimeter layout. T4-ref = prior G3 reference, not a student hand check.',8.4,lines=3)
        w=[WIDTH*.08,WIDTH*.40,WIDTH*.15,WIDTH*.15,WIDTH*.11,WIDTH*.11]
        p.table(133,['Test','Metric','Calculated','Reference','Error %','Result'],[('T4-ref' if r['test']=='T4' else r['test'],r['metric'],val(r['actual']),val(r['reference']),f(r['error_pct'],3),'PASS' if r['pass_'] else 'FAIL') for r in rows],w,rowh=25,fontsize=8.1,colors=[GREEN if r['pass_'] else RED for r in rows])
        p.paragraph(L,745,'T2 numerical k ≈1.5895 differs from graph k=1.6; δs ≈2.522 vs 2.574. The original benchmark is not forced to match rounded classroom results.',8,lines=3)
        c.showPage()
    p=Page(c);p.header('T4 • independent manual comparison',f'GROUP {group}  |  {case}  |  trial per assignment',total,total,'VALIDATION')
    if not manual:manual=manual_comparison(preset(group),case,{})
    verified=all(r['result']=='PASS' for r in manual)
    p.rect(L,92,WIDTH,38,LIGHT,LINE,4)
    p.text(L+9,115,'MANUAL CHECK COMPLETE' if verified else 'PENDING / NEEDS STUDENT INPUT',10,True,GREEN if verified else AMBER)
    p.text(R-9,115,'Tolerance ≤ 2%',8.5,align='right')
    w=[WIDTH*.34,WIDTH*.20,WIDTH*.20,WIDTH*.14,WIDTH*.12]
    end=p.table(146,['Metric','Program','Independent hand','Error %','Result'],
      [(r['metric'],val(r['actual']),val(r['manual']) if r['manual'] is not None else '—',f(r['error_pct'],3),r['result']) for r in manual],w,rowh=24,fontsize=8.2,colors=[GREEN if r['result']=='PASS' else RED if r['result']=='FAIL' else AMBER for r in manual])
    p.paragraph(L,end+20,'Enter independently hand-calculated values in the T1–T5 tab, then regenerate this PDF. A blank value is not a pass. The program cannot attest who produced the manual values.',8.5,lines=3)
    p.line(L,end+85,L+230,end+85);p.text(L,end+99,'Student / checker signature',8.1,color=MUTED)
    p.paragraph(L,746,'Shortcol141_demo.pdf: 18×18 in, 16 bars ×0.44 in² at 5 elevations. Displayed φMn 197 kip-ft at Pu=956 kip, consistent with separate perimeter-layout calculation; production remains two-face uniaxial.',8.0,lines=3)
    c.showPage();c.save();return out.getvalue()
