"""Repeatable T1–T5; output CSV/Markdown, nonzero exit on failure.
T1–T3 benchmark uses Wk 1 instructor assumptions; production always ACI 318-19 SI.
"""
from core import *
import csv, sys
from pathlib import Path

IN=25.4; KIP=4.4482216152605; KIPFT=KIP*.3048; KSI=6.894757293168
def us_benchmark():
    m=replace(preset(1),b=18*IN,h=18*IN,db=.75*IN,bars=16,fc=6*KSI,fy=60*KSI,Es=29000*KSI,
      cover=IN,tie=.375*IN,area_override=.44*IN**2,layer_offset=2.25*IN,
      lc=188*IN,lu=180*IN,upper=188*IN,lower=188*IN,beam_b=24*IN,beam_h=20*IN,beam_L=336*IN,
      r_method='sqrt(I/A)',D=Load(642*KIP,16.5*KIPFT,43*KIPFT),L=Load(116*KIP,21.3*KIPFT,33*KIPFT))
    return m,section(m,4695.9*KSI) # teacher's wc-based Ec in US, not 4700sqrt(fc)

def run_tests():
    rows=[]
    def check(t,metric,actual,ref,tol=.02,note='',mode='relative'):
        err=abs(actual-ref)/max(abs(ref),1e-12)*100 if isinstance(ref,(float,int)) and not isinstance(ref,bool) else None
        passed=(actual==ref if mode=='exact' else (abs(actual-ref)<=tol if mode=='abs' else err<=tol*100))
        rows.append(dict(test=t,metric=metric,actual=actual,reference=ref,error_pct=err,pass_=passed,note=note))
    m,s=us_benchmark()
    # Wk1 pp.6–8 rounded classroom input psi=2.00; also compute exact geometry
    psi=joint(m,s)['psiA']; k=alignment_k(2,2); kc=.855
    check('T1','psi from dimensions',psi,2,.03,'Wk1 rounds to 2.00')
    check('T1','k numerical',k,kc,.02)
    klu=kc*m.lu/s['r']; check('T1','k lu/r',klu,29.6)
    P=956*KIP; beta=770.4/956; E=ei(m,s,beta); Pc=pc(E,kc,m.lu)
    ratio,_=ratio_aci(53.9,104.4); Cm=.6-.4*ratio
    delta,_=magnifier(P,Pc,Cm)
    check('T1','Pc kip',Pc/KIP,4042)
    check('T1','delta_ns',delta,1.18)
    check('T1','Mc kip-ft',delta*104.4,123.2)
    check('T1','ACI19 ratio (single curvature)',ratio,-53.9/104.4,note='Old lecture +0.516; converted to ACI19 minus')
    # Wk1 pp.10–12: 10 identical columns; no sustained sway P-delta.
    ks=alignment_k(2,2,True); Pcs=pc(ei(m,s,0),1.6,m.lu); dsc,_=magnifier(10*P,10*Pcs)
    Pcs_num=pc(ei(m,s,0),ks,m.lu); dsn,_=magnifier(10*P,10*Pcs_num)
    check('T2','k numerical',ks,1.6,.02,'Instructor graph k=1.6; direct solver')
    check('T2','Pc chart kip',Pcs/KIP,2084.4)
    check('T2','delta_s chart',dsc,2.57)
    check('T2','Pc numerical kip',Pcs_num/KIP,2084.4,.03,'Numerical k changes Pc')
    check('T2','delta_s numerical',dsn,2.57,.03,'Compare rather than forcing chart k')
    # Wk1 pp.3–5: 8 #6 on each of 2 faces, area 3.52 in²/face.
    cp=capacity(m,s,956*KIP,True); cp960=capacity(m,s,960*KIP,True)
    check('T3','phiPnmax kip',s['pmax']/KIP,1057,.02,'Small difference from material/bar/rounding assumptions')
    check('T3','phiMn kip-ft at Pu=956 kip',cp['M']/KIPFT,208.5,.02,'956 kip is the actual lecture case, approx 960; reference range 207–210')
    check('T3','phiMn kip-ft at Pu=960 kip',cp960['M']/KIPFT,207,.02,'Explicit rounded Pu; ~206.23, 0.37% below 207')
    # Instructor's attached Shortcol141_demo.pdf: DIFFERENT steel layout (perimeter).
    # 16 #6, 5+2+2+2+5 bars at y=2,5.5,9,12.5,16 inches, 0.44 in²/bar.
    demo=replace(m,layer_offset=2*IN)
    sd=section(demo)
    layers=[(y*IN,n*.44*IN**2) for y,n in [(2,5),(5.5,2),(9,2),(12.5,2),(16,5)]]
    cd=capacity(demo,sd,956*KIP,legacy=True,layers=layers)
    check('Demo','ShortCol phiPnmax kip',sd['pmax']/KIP,1060,.02,'Shortcol141_demo.pdf; separate from original T3 two-face fixture')
    check('Demo','ShortCol phiMn kip-ft at Pu=956',cd['M']/KIPFT,197,.02,'Perimeter layout from attached PDF, not group layout')
    check('Demo','ShortCol demand/capacity %',210/(cd['M']/KIPFT)*100,106,.02,'PDF reports 106% at Pu=956 kip, Mu=210 kip-ft')
    # T4: reference from Group_3_BNS_Calculation.docx / existing hand-form calculation.
    # Do not derive references from current executable functions.
    a=analyze(preset(3)); r=a['results'][1]
    refs={'Pu':2340,'ratio':.2024866785,'limit':36.42984014,'beta_dns':.7692307692,
          'EI_ns':2.1992677e13,'Pc_ns':8052.25,'Cm':.5190053,'Mmin':66.69,
          'delta_ns':1.,'Mc':225.2,'phiMn':301.1377,'utilization':.74783}
    check('T4','psi_C',a['joint']['psiA'],2.549624)
    check('T4','k_NS',a['joint']['kns'],.82411855)
    check('T4','k lu/r',r['lambda_'],38.4589)
    check('T4','Q wind screening',a['classification']['Q'],.03458128)
    for key,ref in refs.items(): check('T4',key,r[key],ref,.02,'Prior Group 3 calculation; member must independently verify')
    # T5 boundary; no negative magnification.
    for label,value in [('at threshold',.75),('above threshold',.80)]:
        ds,den=magnifier(value*1000,1000)
        check('T5',label+' returns None',ds is None,True,mode='exact')
        check('T5',label+' denominator <=0',den<=0,True,mode='exact')
    bad=analyze(replace(preset(3),D=Load(20000,105,-22)))
    check('T5','member instability warning',any('Member instability' in e for r in bad['results'] for e in r['blocking']),True,mode='exact')
    bad=analyze(replace(preset(4),PD=200000))
    check('T5','story instability warning',any('Story instability' in e for r in bad['results'] for e in r['blocking']),True,mode='exact')
    # Regression tests beyond T1–T5
    for g in range(1,5):
        a=analyze(preset(g))
        check('Extra',f'G{g} classification',a['classification']['sway'],g in (2,4),mode='exact')
        check('Extra',f'G{g} combination count',len(a['results']),6 if g in (2,4) else 2,mode='exact')
    check('Extra','single ratio',ratio_aci(50,100)[0],-.5)
    check('Extra','double ratio',ratio_aci(-50,100)[0],.5)
    a=analyze(preset(4))['results']
    check('Extra','reverse wind P',a[2]['Pu']-a[3]['Pu'],320)
    check('Extra','reverse wind Mtop',a[2]['Wtop'],-a[3]['Wtop'])
    stale=analyze(replace(preset(4),drift_current=False,sway_method='Q'))
    check('Extra','stale drift disables Q',all(not r['Q_valid'] for r in stale['results']),True,mode='exact')
    bigQ=analyze(replace(preset(4),drift=100,sway_method='Q'))
    check('Extra','Q magnifier >1.5 not permitted',not bigQ['results'][2]['Q_valid'],True,mode='exact')
    check('Extra','fixed-fixed k NS',alignment_k(0,0),.5)
    check('Extra','fixed-fixed k S',alignment_k(0,0,True),1.)
    return rows

def render_report(rows):
    lines=['# ผลการทดสอบ T1–T5 / Validation','',
    'ค่าทดสอบอ้างอิงโจทย์งานกลุ่มและ Wk 1; T4 อ้างรายการคำนวณเดิมกลุ่ม 3 (ยังไม่ใช่การรับรองจากผู้ตรวจอิสระ).',
    'T1–T3 ใช้สมมติฐาน US ตามบทเรียน แยกจาก production SI. ใช้ความคลาดเคลื่อน 2% โดยทั่วไป; 3% เฉพาะ psi ที่ปัดและ T2 ที่อ่านกราฟ. T3 ใช้ช่วง 207–210 ที่ Pu จริง 956 kip (ประมาณ 960).','',
    '| Test | จำนวน | ผ่าน | ไม่ผ่าน |','|---|---:|---:|---:|']
    for test in ('T1','T2','T3','T4','T5','Demo','Extra'):
        rr=[r for r in rows if r['test']==test]; n=sum(r['pass_'] for r in rr)
        lines.append(f'| {test} | {len(rr)} | {n} | {len(rr)-n} |')
    lines+=['','| Test | Metric | Actual | Reference | Error (%) | Result |','|---|---|---:|---:|---:|---|']
    fmt=lambda v: f'{v:.6g}' if type(v) in (int,float) else str(v)
    for r in rows:
        lines.append(f"| {r['test']} | {r['metric']} | {fmt(r['actual'])} | {fmt(r['reference'])} | {fmt(r['error_pct']) if r['error_pct'] is not None else '—'} | {'PASS' if r['pass_'] else 'FAIL'} |")
    lines+=['','## คำอธิบาย','- T2: k จากสมการ = 1.589488 เทียบกราฟ 1.6; δs จากสมการ ≈ 2.522 เทียบ 2.574 (−2.02%). Pc เพิ่มเล็กน้อยเพราะ k ลด.','- T3: φPn,max ≈ 1060.23 kip เทียบ 1057 (ต่าง 0.31%); φMn ที่ Pu=956 ≈207.88 kip-ft. ที่ 960 ≈206.23 kip-ft จึงต้องเปิดเผยว่าต่ำกว่าขอบช่วง 207 เล็กน้อย. ไม่บังคับผลให้เท่าตาราง.','- Demo: Shortcol141_demo.pdf ใช้เหล็กรอบหน้าตัด 5+2+2+2+5 เส้น จึงได้ φMn ≈197.29 kip-ft ที่ Pu=956 kip แตกต่างจาก T3 แบบเหล็กสองด้าน. ไม่แทนที่ T3.\n- T4: กลุ่มต้องคำนวณด้วยมือต่างหากแล้วลงนามตรวจความต่าง ≤2%. ชุด assert นี้ตรึงค่าอ้างอิงจากรายการคำนวณเดิม ไม่ใช่การรับรองอิสระ.','- T5: คืนค่า None และแสดงคำเตือนทั้งรายต้นและทั้งชั้น; ไม่ใช้ค่า δ ติดลบ.','']
    return '\n'.join(lines)

if __name__=='__main__':
    rows=run_tests()
    with open('validation_results.csv','w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    Path('VALIDATION.md').write_text(render_report(rows),encoding='utf-8')
    for r in rows: print(f"{r['test']:5} {'PASS' if r['pass_'] else 'FAIL':4} {r['metric']}: {r['actual']}")
    print(f"{sum(r['pass_'] for r in rows)}/{len(rows)} assertions passed")
    sys.exit(0 if all(r['pass_'] for r in rows) else 1)
