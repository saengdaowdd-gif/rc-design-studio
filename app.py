"""Streamlit front end. Calculation engine lives in core.py."""
from dataclasses import replace,asdict
from pathlib import Path
import math, json
import streamlit as st
import pandas as pd
import altair as alt
from core import *
from validation import run_tests,render_report
from reports import design_pdf,validation_pdf,manual_comparison,MANUAL_METRICS,key as report_key,section_name,max_util,worst,fmt_pct

st.set_page_config(page_title="RC Design Studio V4.1",page_icon="🏗️",layout="wide")
from ui_helpers import CSS, hero, dashboard, display_status, status
from input_safety import import_model, validate_ui_model
from help_pages import render_guide, render_method
st.markdown(CSS, unsafe_allow_html=True)
from workspace_pro import render_workspace, render_exports
from pro_model import options_for
with st.sidebar:
    workspace=st.radio("พื้นที่ทำงาน",["งานกลุ่ม 1–4 (Assignment)","งานทั่วไป (General V4)"],key="workspace_v4")
if workspace.startswith("งานทั่วไป"):
    render_workspace()
    st.stop()


labels={1:"01 · A-NS | เสาภายใน / Non-sway",2:"02 · A-S | เสาภายใน / Sway",
        3:"03 · B-NS | เสาริม / Non-sway",4:"04 · B-S | เสาริม / Sway"}
with st.sidebar:
    st.markdown('<div class="rc-sidebar-brand"><span class="rc-logo">RC</span><div><div class="rc-brand-title">Design Studio</div><div class="rc-brand-sub">ADV DSGN OF RC STRUCTURES</div></div></div>',unsafe_allow_html=True)
    g=st.selectbox("กลุ่ม / Project",list(labels),index=2,format_func=labels.get,key="group")
    if st.session_state.get('last_group')!=g:
        st.session_state['last_group']=g
        st.session_state['model']=preset(g)
        st.session_state['input_epoch']=st.session_state.get('input_epoch',0)+1
    st.caption("เมื่อเปลี่ยนกลุ่มจะเริ่มจาก trial ตามโจทย์ กรุณาส่งออก JSON หากต้องการเก็บแบบที่แก้ไข")
    if st.button("คืนค่าตามโจทย์",width="stretch"):
        st.session_state['model']=preset(g)
        st.session_state['input_epoch']+=1
        st.rerun()
    upload=st.file_uploader("นำเข้าข้อมูล JSON",type=["json"])
    if upload and st.button("ใช้ข้อมูลที่นำเข้า",width="stretch"):
        try:
            imported=import_model(upload.getvalue().decode('utf-8-sig'))
            if imported.group!=g: st.error("เลือกกลุ่มให้ตรงกับ JSON ก่อน")
            else:
                st.session_state['model']=imported
                st.session_state['input_epoch']+=1
                st.rerun()
        except (ValueError,TypeError,KeyError,OverflowError,ZeroDivisionError,AttributeError) as e: st.error(f'ไม่สามารถนำเข้า: {e}')
    st.divider()
    st.markdown("**มาตรฐาน** ACI 318-19 (SI)")
    st.caption("เฉพาะเสาปลอกเดี่ยว เหล็กสองด้าน ดัดแกนเดียว เครื่องมือการศึกษา ไม่ใช่การรับรองแบบก่อสร้าง")
    st.caption("เปิดแท็บคู่มือการใช้งานและวิธีการคำนวณด้านบนเพื่อดูขั้นตอนและสูตร")
    st.download_button("ดาวน์โหลดคู่มือ README",Path(__file__).with_name("README.md").read_bytes(),"README.md","text/markdown",width="stretch")

hero()
st.caption("V4: เลือกงานทั่วไป (General V4) ใน Sidebar เพื่อใช้หน่วย US, เหล็กรอบหน้าตัด, ชุดแรงกำหนดเอง และรายงานหลายรูปแบบ")
m=st.session_state['model']; prefix=f"e{st.session_state['input_epoch']}_"
tabs=st.tabs(["ภาพรวม","ข้อมูลนำเข้า","ผลคำนวณ","P–M Diagram","ออกแบบซ้ำ","Sensitivity","T1–T5 & Compare","รายงาน 2 หน้า","Live test","คู่มือการใช้งาน","วิธีการคำนวณ"])
def fmt(v,d=3):
    if v is None: return "—"
    if isinstance(v,bool): return "PASS" if v else "FAIL"
    if isinstance(v,(int,float)): return f"{v:,.{d}f}"
    return str(v)
def numeric(label,key,value,minimum=None,step=1.0,help=None):
    opts=dict(label=label,value=float(value),step=float(step),key=prefix+key,help=help)
    if minimum is not None: opts['min_value']=float(minimum)
    return st.number_input(**opts)
def integer(label,key,value,minimum=0,step=1):
    return st.number_input(label,min_value=minimum,value=int(value),step=step,key=prefix+key)

with tabs[1]:
    st.subheader("ข้อมูลหน้าตัดและโครงสร้าง")
    st.info(f"กลุ่ม {g}: {m.name} · กรอกค่าในแต่ละหัวข้อ แล้วกดคำนวณด้านล่าง ผลจะแสดงเฉพาะข้อมูลที่บันทึกสำเร็จ")
    if st.session_state.pop("saved_notice",False): st.success("บันทึกข้อมูลและคำนวณแล้ว · ดูผลในแท็บภาพรวม")
    with st.form("input_form"+prefix):
        with st.expander("หน้าตัด วัสดุ และเหล็กเสริม", expanded=True):
            st.markdown("**หน้าตัด / วัสดุ**")
            c=st.columns(4)
            with c[0]:
                b=numeric("b (mm)","b",m.b,100,50); h=numeric("h (mm), ด้านดัด","h",m.h,100,50)
                bar_options=list(BAR_DIAMETERS)+([m.db] if m.db not in BAR_DIAMETERS else [])+['custom']
                bar_choice=st.selectbox("ขนาดเหล็กยืน / DB (mm)",bar_options,index=bar_options.index(m.db),format_func=lambda d:f"DB{d:g}" if d!='custom' else "กำหนดเอง",key=prefix+"bar_choice")
                custom_db=numeric("Ø กำหนดเอง (mm) — ใช้เมื่อเลือกกำหนดเอง","db",m.db,10,1)
                db=custom_db if bar_choice=='custom' else float(bar_choice)
                bars=integer("เหล็กยืนรวม (จำนวนคู่)", "bars",m.bars,4,2)
                st.caption("DB10–DB40; ขนาดเกิน DB32 ต้องตรวจเส้นผ่านศูนย์กลางปลอกอย่างน้อย 13 mm")
            with c[1]:
                fc=numeric("f′c (MPa)","fc",m.fc,17,1); fy=numeric("fy (MPa)","fy",m.fy,200,10)
                Es=numeric("Es (MPa)","Es",m.Es,100000,1000)
                agg=numeric("มวลรวมหยาบสูงสุด (mm)","agg",m.agg,1,1)
            with c[2]:
                cover=numeric("Cover ถึงปลอก (mm)","cover",m.cover,0,5); tie=numeric("ปลอก (mm)","tie",m.tie,6,1)
                area=numeric("พื้นที่เหล็กต่อเส้น (mm²), 0=πdb²/4","area",m.area_override or 0,0,1)
                layer=numeric("ระยะศูนย์กลางชั้นเหล็กถึงขอบ h (mm), 0=อัตโนมัติ","layer",m.layer_offset or 0,0,1)
            with c[3]:
                em=st.selectbox("EIeff (§6.6.4.4.4)",['b','a','c'],index=['b','a','c'].index(m.ei_method),key=prefix+'ei',
                    format_func=lambda v:{'b':'(b) 0.2EcIg + EsIse','a':'(a) 0.4EcIg','c':'(c) EcI (กำหนด I)'}[v])
                ir=numeric("I / Ig สำหรับสมการ (c)","ir",m.Ieff_ratio,.01,.05)
                rm=st.selectbox("รัศมีไจเรชัน",["0.3h","sqrt(I/A)"],index=["0.3h","sqrt(I/A)"].index(m.r_method),key=prefix+"r")
                transverse=st.checkbox("มีแรงขวางระหว่างปลาย (ต้องวิเคราะห์เพิ่มเติม)",value=m.transverse_load,key=prefix+"tr")
        with st.expander("เรขาคณิตและจุดต่อ", expanded=False):
            st.markdown("**เรขาคณิตและจุดต่อ**")
            c=st.columns(4)
            with c[0]:
                lc=numeric("lc (mm)","lc",m.lc,1,100); lu=numeric("lu (mm)","lu",m.lu,1,100)
                upper=numeric("เสาเหนือจุดต่อ (mm)","upper",m.upper,0,100); lower=numeric("เสาใต้จุดต่อ (mm)","lower",m.lower,0,100)
            with c[1]:
                bb=numeric("คาน b (mm)","bb",m.beam_b,1,50); bh=numeric("คาน h (mm)","bh",m.beam_h,1,50); bl=numeric("ช่วงคาน (mm)","bl",m.beam_L,1,100)
            with c[2]:
                nt=integer("คานที่จุดบน","nt",m.beam_count_top); nb=integer("คานที่จุดล่าง","nb",m.beam_count_bot)
                pa=numeric("ψ บน (-1=คำนวณ)","pa",m.psi_top_override if m.psi_top_override is not None else -1,-1,.1)
                pb=numeric("ψ ล่าง (-1=คำนวณ)","pb",m.psi_bot_override if m.psi_bot_override is not None else -1,-1,.1)
            with c[3]:
                st.markdown("**สมมติฐานจุดต่อ**")
                st.caption("คานทุกช่วงที่ปลายเดียวกันใช้ขนาดเท่ากัน เสาข้างเคียงมีหน้าตัดเดียวกัน; ถ้าต่างกันให้คำนวณ ψ ภายนอกแล้วป้อน override")
        with st.expander("น้ำหนักบรรทุก D / L / W (+X)", expanded=True):
            st.markdown("D และ L ระดับใช้งาน · W ระดับกำลัง (ตัวคูณ 1.0W) · โปรแกรมกลับเครื่องหมาย W ทุกองค์ประกอบสำหรับ −X")
            st.caption("แรงอัดเป็นบวก; โมเมนต์เครื่องหมายเดียวกัน = single curvature")
            c=st.columns([1,1,1,1])
            for col,lab in zip(c,["Case","P (kN)","Mtop (kN·m)","Mbot (kN·m)"]): col.markdown("**"+lab+"**")
            loads={}
            for lab,L in (("D",m.D),("L",m.L),("W +X",m.W)):
                c=st.columns([1,1,1,1]);c[0].markdown("**"+lab+"**")
                vals=[]
                for col,key,value in zip(c[1:],('P','top','bot'),(L.P,L.top,L.bot)):
                    with col: vals.append(st.number_input(lab+" "+key,value=float(value),step=1.,key=prefix+lab+key,label_visibility="collapsed",disabled=(lab=="W +X" and g in (1,3))))
                loads[lab]=Load(*vals)
        with st.expander("ข้อมูลชั้นและแรงคงค้าง", expanded=False):
            st.markdown("**ข้อมูลชั้นและแรงคงค้าง**")
            c=st.columns(4)
            with c[0]:
                n=integer("จำนวนเสา n","n",m.n,1); PD=numeric("ΣPD (kN)","PD",m.PD,0,100);PL=numeric("ΣPL (kN)","PL",m.PL,0,100)
            with c[1]:
                PW=numeric("ΣPW (kN), สุทธิทั้งชั้น","PW",m.PW,None,10); V=numeric("Vus จาก 1.0W (kN)","V",m.V,1,10); drift=numeric("Δo จาก 1.0W (mm)","drift",m.drift,0,.1)
            with c[2]:
                fL=st.number_input("สัดส่วน L คงค้าง (0–1)",min_value=0.,max_value=1.,value=float(m.sustained_L),step=.05,key=prefix+"FL")
                bds=st.number_input("βds (0–1)",min_value=0.,max_value=1.,value=float(m.beta_ds),step=.05,key=prefix+"bds")
                sm=st.selectbox("วิธี δs สำหรับ Sway",["SigmaPc","Q"],index=["SigmaPc","Q"].index(m.sway_method),key=prefix+"sm")
            with c[3]:
                fresh=st.checkbox("ยืนยันว่ามี Δo ใหม่จาก first-order analysis หลังแก้ข้อมูล",value=False,key=prefix+"fresh",
                  help="ไม่ต้องติ๊กสำหรับ preset เดิม หากเปลี่ยนหน้าตัด/วัสดุ/เรขาคณิต/แรง ให้เลือกเมื่อมีผลวิเคราะห์ใหม่จริง")
                st.caption("ถ้าแก้ข้อมูลแต่ยังใช้ Δo เดิม โปรแกรมจะไม่อนุญาตวิธี Q สำหรับ δs")
        submit=st.form_submit_button("คำนวณ / Calculate",type="primary",width="stretch")
        if submit:
            candidate=replace(m,b=b,h=h,db=db,bars=bars,fc=fc,fy=fy,Es=Es,agg=agg,cover=cover,tie=tie,
                area_override=area or None,layer_offset=layer or None,ei_method=em,Ieff_ratio=ir,r_method=rm,transverse_load=transverse,
                lc=lc,lu=lu,upper=upper,lower=lower,beam_b=bb,beam_h=bh,beam_L=bl,beam_count_top=nt,beam_count_bot=nb,
                psi_top_override=None if pa<0 else pa,psi_bot_override=None if pb<0 else pb,D=loads["D"],L=loads["L"],W=loads["W +X"],
                n=n,PD=PD,PL=PL,PW=PW,V=V,drift=drift,sustained_L=fL,beta_ds=bds,sway_method=sm)
            # Any model change potentially changes first-order drift; never silently reuse.
            old=asdict(preset(g)); new=asdict(candidate)
            irrelevant={'sway_method','ei_method','Ieff_ratio','r_method','beta_ds','drift_current','sustained_L'}
            same=all(old[k]==new[k] for k in old if k not in irrelevant)
            prior=asdict(m)
            unchanged=all(prior[k]==new[k] for k in prior if k not in irrelevant)
            candidate=replace(candidate,drift_current=bool(same or fresh or (m.drift_current and unchanged)))
            try:
                validate_ui_model(candidate)
                st.session_state['model']=candidate
                st.session_state['input_epoch']+=1
                st.session_state['saved_notice']=True
                st.rerun()
            except (ValueError,OverflowError,ZeroDivisionError) as e: st.error(f"ข้อมูลไม่ถูกต้อง: {e}")
    st.download_button("Export inputs JSON",to_json(m),f"group_{g}_input.json","application/json")
try:
    a=analyze(m)
except (ValueError,OverflowError,ZeroDivisionError) as e:
    st.error(str(e)); st.stop()
s=a['section'];j=a['joint'];cl=a['classification']; rr=a['results']
current_rates=st.session_state.get('report_costs',{}).get(report_key(m),(2500.,30.))
def current_pdf(project='',author=''):
    return design_pdf(m,project,author,concrete_cost=current_rates[0],steel_cost=current_rates[1])
with tabs[0]:
    dashboard(m,a)
    st.download_button('ดาวน์โหลด PDF เดิม (English, 2 หน้า A4)',current_pdf(),f'G{g}_{m.name}_Summary.pdf','application/pdf',key='dashboard_pdf',type='primary',width='stretch')
def df_results(rows):
    return pd.DataFrame([{'Combination':r['case'],'Pu (kN)':r['Pu'],'Mtop 1°':r['Mtop1'],'Mbot 1°':r['Mbot1'],
        'M1/M2':r['ratio1'],'k lu/r':r['lambda_'],'Limit':r['limit'],'Slender?':"Yes" if r['slender'] else "No",
        'Q (ref)':r['Q'],'βdns':r['beta_dns'],'EI (N mm²)':r['EI_ns'],'Pc local (kN)':r['Pc_local'],
        'Cm':r['Cm'],'M2,min':r['Mmin'],'δs Q (ref)':r['delta_s_Q'],'Q allowed':r['Q_valid'],
        'δs ΣPc':r['delta_s_P'],'δs used':r['delta_s'],'δns':r['delta_ns'],'Mc (kNm)':r['Mc'],
        'φMn (kNm)':r['phiMn'],'Utilization':r['utilization'],'M2nd/M1st':r['ratio14'],
        'Result':('REVIEW Δo' if not m.drift_current else 'PASS*') if r['pass_'] else 'REVISE','Reason':'; '.join(r['blocking']+r['notes'])} for r in rows])

def report(m,a):
    s=a['section']; j=a['joint']; cl=a['classification']; rr=a['results']
    lines=[f"RC Slender Column Design | Group {m.group} {m.name}","ACI 318-19 SI | Educational screening",
      f"Section {m.b} x {m.h} mm | {m.bars} DB{m.db} | fc={m.fc} MPa | fy={m.fy} MPa",
      f"Ag={s['A']:.3f}; Ig={s['I']:.6g}; Ast={s['As']:.3f}; Ise={s['Ise']:.6g}; Ec={s['Ec']:.3f}; r={s['r']:.3f}",
      f"psi_top={j['psiA']:.6f}; psi_bot={j['psiB']:.6f}; k_NS={j['kns']:.6f}; k_S={j['ks']:.6f}",
      f"Q={cl['Q']:.6f} | {'Sway' if cl['sway'] else 'Non-sway'} | drift_current={m.drift_current}",
      "WARNING: drift must be independently reanalyzed/confirmed before using modified model results." if not m.drift_current else "Drift corresponds to preset or is user-confirmed; independent verification required.",
      f"phiPnmax={s['pmax']:.3f} kN; rho={s['rho']:.5f}; clear={s['clear']:.3f} mm; required={s['minclear']:.3f} mm",
      "Q [6.6.4.4.1] = ΣPu Δo/(Vus lc); k via numerical Jackson-Moreland; r [6.2.5.2]",
      "All raw moments use same sign = single curvature; M1/M2 ACI = -raw smaller/larger."]
    for r in rr:
        n,d,l,w=next(c for c in combinations(cl['sway'] or m.sway_expected) if c[0]==r['case'])
        lines+=["",f"=== {n} ===",
          f"Pu = {d}*{m.D.P}+{l}*{m.L.P}+({w})*{m.W.P} = {r['Pu']:.4f} kN",
          f"Top first = {d}*{m.D.top}+{l}*{m.L.top}+({w})*{m.W.top} = {r['Mtop1']:.4f}; bottom first = {r['Mbot1']:.4f}",
          f"ΣPu={r['storyPu']:.4f}; Q={r['Q']:.6f}; lambda={r['lambda_']:.6f}; limit={r['limit']:.6f}",
          f"βdns = ({d}*{m.D.P}+{l}*{m.sustained_L}*{m.L.P})/{r['Pu']} = {r['beta_dns']:.6f}; βds={r['beta_ds']}",
          f"EI ({m.ei_method})={r['EI_ns']:.8g}; Pc_NS=π²EI/(k lu)² = {r['Pc_ns']:.5f}; Pc_S={r['Pc_s']:.5f}; ΣPc={r['sumPc']:.5f}",
          f"δs_Q={fmt(r['delta_s_Q'],6)} (allowed={r['Q_valid']}); δs_ΣPc={fmt(r['delta_s_P'],6)}; used={fmt(r['delta_s'],6)}",
          f"Magnified ends: top={fmt(r['top'],6)}, bot={fmt(r['bot'],6)}; local k={r['local_k']:.6f}",
          f"local lambda={r['local_lambda']:.6f}; limit={fmt(r['local_limit'],6)}; M1/M2={fmt(r['ratio'],6)}; Cm={fmt(r['Cm'],6)}",
          f"M2,min = Pu(15+0.03h)/1000 = {r['Mmin']:.6f}; denominator 1-Pu/(.75Pc_local)={r['den_ns']:.6f}",
          f"δns={fmt(r['delta_ns'],6)}; Mc={fmt(r['Mc'],6)}; phiMn={fmt(r['phiMn'],6)}; U={fmt(r['utilization'],6)}; second/first={fmt(r['ratio14'],6)}",
          f"Result={('SCREENED - drift review required' if not m.drift_current else 'PASS (scope only)') if r['pass_'] else 'REVISE'}; {'; '.join(r['blocking']+r['notes'])}"]
        if r['pm']: lines.append("P-M strain compatibility: "+str(r['pm']))
    return "\n".join(lines)
with tabs[2]:
    st.subheader("ผลวิเคราะห์ทุก Load Combination")
    display_status(m,a)
    c=st.columns(5)
    c[0].metric("Q อ้างอิง",fmt(cl['Q'],4)); c[1].metric("จำแนก","Sway" if cl['sway'] else "Non-sway")
    c[2].metric("k ที่ใช้",fmt(j['ks'] if cl['sway'] else j['kns'],4))
    c[3].metric("φPn,max (kN)",fmt(s['pmax'],1)); c[4].metric("ชุดแรงที่ผ่าน",f"{sum(r['pass_'] for r in rr)}/{len(rr)}")
    if not m.drift_current: st.warning("Δo เดิมยังไม่ได้ยืนยันหลังปรับข้อมูล: Q ใช้เป็นค่าอ้างอิงเท่านั้น และ δs ใช้ ΣPc. ต้องวิเคราะห์โครงสร้างซ้ำก่อนสรุปจริง.")
    if a['pass_'] and m.drift_current: st.success("ผ่านเฉพาะเกณฑ์ที่โปรแกรมตรวจ — ต้องตรวจรายละเอียดเหล็กปลอก การยึดรั้ง แรงเฉือน และแบบโครงสร้างแยกต่างหาก")
    elif not a['pass_']: st.error("มีอย่างน้อยหนึ่ง combination ไม่ผ่าน กรุณาดูเหตุผลในตาราง")
    c=st.columns(4);c[0].metric("ψ บน",fmt(j['psiA'],4));c[1].metric("ψ ล่าง",fmt(j['psiB'],4));c[2].metric("k Non-sway",fmt(j['kns'],4));c[3].metric("k Sway",fmt(j['ks'],4))
    st.caption("Q จำแนกจากค่า ΣPu สูงสุดของชุดที่มีแรงด้านข้าง. Q ใน gravity-only เป็น screening จาก drift อ้างอิง ไม่ใช่ Q ของผลวิเคราะห์ gravity-only.")
    st.dataframe(pd.DataFrame(cl['Qcases'],columns=['Lateral combination','Q']),hide_index=True,width="stretch")
    df=df_results(rr)
    summary=df[["Combination","Pu (kN)","Mc (kNm)","φMn (kNm)","Utilization","Result"]].copy()
    summary["Utilization (%)"]=summary.pop("Utilization")*100
    st.dataframe(summary.round(3),hide_index=True,width="stretch",column_config={
        "Utilization (%)":st.column_config.NumberColumn(format="%.2f%%"),
        "Result":st.column_config.TextColumn("ผลคัดกรอง"),
    })
    with st.expander("ตารางตัวแปรทั้งหมดและเหตุผล"):
        st.dataframe(df.round(5),hide_index=True,width="stretch")
    c=st.columns(2); c[0].download_button("Export combination CSV",df.to_csv(index=False).encode("utf-8-sig"),f"G{g}_combinations.csv","text/csv")
    c[1].download_button("ดาวน์โหลดรายการคำนวณ TXT",report(m,a),f"G{g}_calculation.txt","text/plain")
    st.markdown("#### รายละเอียดการแทนค่า")
    sel=st.selectbox("เลือก combination",range(len(rr)),index=min(1,len(rr)-1),format_func=lambda i:rr[i]['case'],key=prefix+"result_case")
    r=rr[sel]
    for msg in r['blocking']: st.error(msg)
    for msg in r['notes']: st.warning(msg)
    st.latex(r"Q=\frac{\sum P_u\Delta_o}{V_{us}l_c}="+fmt(r['Q'],5))
    st.latex(r"\frac{kl_u}{r}="+fmt(r['lambda_'],4)+r"\quad (limit="+fmt(r['limit'],4)+")")
    st.latex(r"\beta_{dns}="+fmt(r['beta_dns'],5)+r",\quad (EI)_{eff}="+f"{r['EI_ns']:.4e}"+r"\;\mathrm{N\,mm^2}")
    st.latex(r"P_c=\frac{\pi^2 EI}{(kl_u)^2}="+fmt(r['Pc_local'],3)+r"\;\mathrm{kN}")
    st.latex(r"C_m="+fmt(r['Cm'],5)+r",\quad M_{2,min}=P_u(15+0.03h)/1000="+fmt(r['Mmin'],3))
    st.latex(r"\delta_{ns}=\max\left(1,\frac{C_m}{1-P_u/(0.75P_c)}\right)="+fmt(r['delta_ns'],5))
    st.latex(r"M_c=\delta_{ns}\max(M_2,M_{2,min})="+fmt(r['Mc'],3)+r"\;\mathrm{kN\,m}")
    st.caption("δns = 1 หากละเลย local slenderness ได้; หาก denominator ≤0 ให้หยุดและแจ้ง instability. สำหรับ Sway ใช้ปลาย magnified และ k local=1.")
    with st.expander("รายละเอียด strain compatibility ที่ Pu"):
        st.json(r['pm'] or {'warning':'No capacity at demand'})

with tabs[3]:
    st.subheader("P–M Interaction Diagram")
    display_status(m,a)
    # Closed symmetric diagram about M=0. Use positive demand magnitudes.
    curve=interaction(m,s); dcur=pd.DataFrame([{'Moment (kN·m)':sign*M,'Axial (kN)':P,'side':str(sign),'order':i}
                for sign in [-1,1] for i,(P,M) in enumerate(curve)])
    line=alt.Chart(dcur).mark_line(color='#087f8c',strokeWidth=2.8).encode(x='Moment (kN·m):Q',y='Axial (kN):Q',detail='side:N',order='order:Q')
    dem=pd.DataFrame([{'Moment (kN·m)':r['Mc'],'Axial (kN)':r['Pu'],'Combination':r['case'],
                         'Result':'PASS' if r['pass_'] else 'REVISE'} for r in rr if r['Mc'] is not None],columns=['Moment (kN·m)','Axial (kN)','Combination','Result'])
    point=alt.Chart(dem).mark_circle(size=100,filled=True,stroke='white',strokeWidth=1.5).encode(x='Moment (kN·m):Q',y='Axial (kN):Q',color=alt.Color('Result:N',scale=alt.Scale(domain=['PASS','REVISE'],range=['#16855b','#c64738'])),tooltip=['Combination','Axial (kN)','Moment (kN·m)','Result'])
    st.altair_chart((line+point).properties(height=480).interactive(),width="stretch")
    st.caption("ออกแบบโดย strain compatibility: εcu=0.003; φ จาก εt; จำกัด φPn,max ของเสาปลอกเดี่ยว. แสดง |Mc| เพราะเหล็กสองชั้นสมมาตร.")
    c=st.columns(4);c[0].metric("As (mm²)",fmt(s['As'],1));c[1].metric("ρ (%)",fmt(s['rho']*100,3));c[2].metric("Clear (mm)",fmt(s['clear'],1));c[3].metric("ขั้นต่ำ (mm)",fmt(s['minclear'],1))
    st.download_button("Export P–M curve CSV",dcur.to_csv(index=False).encode("utf-8-sig"),f"G{g}_pm.csv","text/csv")

with tabs[4]:
    st.subheader("ค้นหาหน้าตัดที่ประหยัด (Optimization)")
    st.caption("ตัวเลือกที่ผ่านเป็นผลคัดกรองภายใต้สมมติฐานเท่านั้น ผลหลังปรับหน้าตัดต้องตรวจการวิเคราะห์โครงสร้างใหม่")
    st.caption("ค้นหาหน้าตัดสี่เหลี่ยมจัตุรัส เปลี่ยนทั้งชั้นตามโจทย์: คำนวณ ψ, k, EI, Pc ใหม่ทุกแบบ. เปรียบเทียบต้นทุนวัสดุต่อเมตรโดยประมาณ.")
    c=st.columns(4)
    lo=c[0].number_input("ขนาดต่ำสุด (mm)",min_value=200,max_value=1000,value=300,step=50,key="optlo")
    hi=c[1].number_input("ขนาดสูงสุด (mm)",min_value=200,max_value=1500,value=750,step=50,key="opthi")
    cc=c[2].number_input("คอนกรีต บาท/m³",min_value=0.,value=2500.,step=100.,key="cc")
    cs=c[3].number_input("เหล็ก บาท/kg",min_value=0.,value=30.,step=1.,key="cs")
    mode=st.radio("ขอบเขตการค้นหา",["assignment","extended"],horizontal=True,
        format_func=lambda v:"ตามโจทย์ · DB20/DB25" if v=="assignment" else "สำรวจเพิ่มเติม · DB10 ถึง DB40",key="search_mode")
    counts=st.multiselect("จำนวนเหล็กยืน (จำนวนคู่)",list(range(4,33,2)),default=[4,6,8,10,12,14,16],key="counts")
    sizes=list(ASSIGNMENT_DIAMETERS if mode=="assignment" else BAR_DIAMETERS)
    diam=st.multiselect("ขนาดเหล็กยืนที่ต้องการค้นหา",sizes,default=sizes,format_func=lambda d:f"DB{d}",key="diam_"+mode)
    if mode=="extended":
        st.info("ขนาดอื่นนอกเหนือจาก DB20/25 เป็นการศึกษาเพิ่มเติม ไม่ใช่ผลตามข้อกำหนดกลุ่ม 1 จนกว่าอาจารย์อนุญาต")
        st.caption("DB36/DB40 ถูกตรวจขนาดปลอกขั้นต่ำ 13 mm; ปลอก DB10 ตามโจทย์จะไม่ผ่าน ไม่เพิ่มขนาดปลอกโดยอัตโนมัติ")
    with st.expander("ตารางเหล็กและพื้นที่หน้าตัด"):
        st.dataframe(pd.DataFrame([{"ขนาด":f"DB{d}","db (mm)":d,"Ab (mm²)":math.pi*d*d/4,"kg/m":math.pi*d*d/4*7850/1e6} for d in BAR_DIAMETERS]).round(2),hide_index=True,width="stretch")
    cachekey=to_json(m)+str((mode,lo,hi,cc,cs,counts,diam))
    if st.button("ค้นหาหน้าตัดที่ผ่าน",type="primary"):
        if not counts or not diam or hi<lo: st.error("ตรวจช่วงค้นหาและเลือกเหล็ก")
        else:
            with st.spinner("กำลังตรวจทุก combination ของแต่ละหน้าตัด"):
                try: st.session_state['opt']=(cachekey,optimize(m,int(lo),int(hi),50,tuple(counts),tuple(diam),cc,cs))
                except ValueError as e: st.error(str(e))
    if st.session_state.get('opt',('',[]))[0]==cachekey:
        rows=st.session_state['opt'][1]; valid=[r for r in rows if r['pass_']]
        c=st.columns(3);c[0].metric("จำนวนแบบ",len(rows));c[1].metric("ผ่านเงื่อนไข",len(valid));c[2].metric("ต้นทุนต่ำสุด (บาท/m)",fmt(valid[0]['cost'],2) if valid else "—")
        if valid:
            v=valid[0]
            st.success(f"ตัวเลือกต้นทุนต่ำสุดในช่วงค้นหา: {v['h']} × {v['h']} mm · {v['bars']} DB{v['db']} · U={v['utilization']:.3f}")
            idx=st.selectbox("เลือกแบบที่ผ่านเพื่อใช้งานหรือออกรายงาน",list(range(len(valid))),
                format_func=lambda i:f"{i+1}. {valid[i]['h']:g} × {valid[i]['h']:g} | {valid[i]['bars']}–DB{valid[i]['db']:g} | U {100*valid[i]['utilization']:.1f}% | {valid[i]['cost']:,.0f} บาท/m",key='opt_pick_'+report_key(m)+str(len(valid)))
            v=valid[idx]
            selected=replace(m,b=v['h'],h=v['h'],bars=v['bars'],db=v['db'],area_override=None,layer_offset=None,drift_current=bool(v['drift_current']),sway_method='SigmaPc')
            if not selected.drift_current: st.warning("ตัวเลือกนี้ยังต้องยืนยัน drift และแรงจากผลวิเคราะห์ใหม่")
            c=st.columns(2)
            if c[0].button("นำตัวเลือกนี้ไปใช้เป็น Input"):
                st.session_state['model']=selected
                rates=dict(st.session_state.get('report_costs',{}));rates[report_key(selected)]=(cc,cs);st.session_state['report_costs']=rates
                st.session_state['input_epoch']+=1; st.rerun()
            c[1].download_button("PDF 2 หน้า ของตัวเลือกนี้",design_pdf(selected,source="Optimization candidate",concrete_cost=cc,steel_cost=cs),f"G{g}_Candidate_{v['h']}_{v['bars']}DB{v['db']}.pdf","application/pdf",key="candidate_pdf",width="stretch")
        else: st.warning("ไม่พบหน้าตัดที่ผ่านในช่วงค้นหา")
        d=pd.DataFrame(rows); st.dataframe(d.round(4),hide_index=True,width="stretch")
        st.download_button("Export search CSV",d.to_csv(index=False).encode("utf-8-sig"),f"G{g}_optimization.csv","text/csv")
    st.warning("ต้นทุน 2,500 บาท/m³ และ 30 บาท/kg เป็นสมมติฐานตัวอย่าง ไม่ใช่ราคาตลาด; ไม่รวมแบบหล่อ ปลอก ค่าแรง ฐานราก. ผลเป็นการคัดกรอง ไม่ใช่แบบสำเร็จ.")

with tabs[5]:
    st.subheader("Sensitivity · วิเคราะห์ความไว")
    if cl['sway']: st.caption("สำหรับ Sway กราฟนี้แยกเฉพาะ local P–δ โดยตรึงปลาย magnified เดิม; ไม่ใช่ผลวิเคราะห์ชั้นใหม่")
    i=st.selectbox("Load combination",range(len(rr)),index=min(1,len(rr)-1),format_func=lambda i:rr[i]['case'],key=prefix+"sensecase")
    kind=st.radio("ตัวแปร",["lu","ratio"],index=1 if g in (3,4) else 0,format_func=lambda k:"lu 3.5–6.0 m" if k=="lu" else "M1/M2 (ACI) −1 ถึง +1",horizontal=True,key=prefix+"sensekind")
    sd=pd.DataFrame(sensitivity(m,i,kind))
    x='lu' if kind=='lu' else 'ratio'
    for y,title in [('delta_ns','Moment magnifier δns'),('Mc','Mc (kN·m)')]:
        st.altair_chart(alt.Chart(sd).mark_line(point=False,color='#087F8C').encode(x=alt.X(x+':Q',title='lu (m)' if kind=='lu' else 'M1/M2 (ACI 318-19)'),y=alt.Y(y+':Q',title=title),tooltip=[x,y]).properties(height=240),width="stretch")
    st.caption("ตรึง k, EI, Pu และ M2; เปลี่ยนเฉพาะพารามิเตอร์ที่เลือก. ค่า lu เกินเรขาคณิตเดิมเป็น hypothetical sensitivity ไม่ใช่แบบจริง.")
    st.download_button("Export sensitivity CSV",sd.to_csv(index=False).encode("utf-8-sig"),f"G{g}_sensitivity.csv","text/csv")

with tabs[6]:
    st.subheader("Verification · T1–T5")
    tests=run_tests(); passed=sum(t['pass_'] for t in tests)
    tc=st.columns(7)
    for col,label in zip(tc,["T1","T2","T3","T4","T5","Demo","Extra"]):
        q=[t for t in tests if t["test"]==label]
        col.metric(label,f"{sum(t['pass_'] for t in q)}/{len(q)}")
    if passed==len(tests): st.success(f"ผ่าน benchmark/regression อัตโนมัติ {passed}/{len(tests)} รายการ — T4 แบบคำนวณมือยังต้องกรอกและตรวจแยก")
    else: st.error(f"ผ่านการทดสอบ {passed}/{len(tests)} รายการ — หยุดตรวจสอบก่อนใช้ผล")
    tdf=pd.DataFrame(tests)
    # Mixed numeric/boolean benchmark data is rendered as strings for Arrow compatibility.
    for col in ["actual","reference"]: tdf[col]=tdf[col].map(str)
    st.dataframe(tdf,hide_index=True,width="stretch")
    st.download_button("Validation report",render_report(tests),"VALIDATION.md","text/markdown")
    st.caption("T3 เดิมใช้สมมติฐานเหล็ก 2 ด้าน; Demo ใช้ตำแหน่งเหล็กจริงจาก Shortcol141_demo.pdf (รอบหน้าตัด 16 เส้น) ได้ φMn ≈197.29 kip-ft ที่ Pu=956 kip. แยกผลทั้งสองกรณี ไม่บังคับให้เท่ากัน")
    st.markdown("#### T4 · ตรวจรายการคำนวณมือของกลุ่มคุณ")
    st.caption("ใช้หน้าตัด trial ตามโจทย์ของกลุ่มที่เลือก ป้อนผลคำนวณมือเอง (ไม่เติมอัตโนมัติ); ความต่างจากค่าคำนวณมือไม่เกิน 2%")
    tm=preset(g); tr=analyze(tm)
    tcases=[r['case'] for r in tr['results']]
    tcase=st.selectbox("Combination สำหรับทดสอบ T4",tcases,index=min(1,len(tcases)-1),key=f"manual_case_g{g}")
    mk=f"manual_{g}_{tcases.index(tcase)}_"
    metrics=[('psiA','ψtop'),('psiB','ψbot'),('k','k frame'),('Q','Q max')]+MANUAL_METRICS
    with st.form(mk+"form"):
        mv={}
        cols=st.columns(3)
        for idx,(field,label) in enumerate(metrics):
            with cols[idx%3]:
                mv[field]=st.text_input(label,key=mk+field,placeholder="ผลคำนวณมือ")
        check_manual=st.form_submit_button("เปรียบเทียบผล T4",type="primary")
        if check_manual:
            st.session_state[mk+"values"]={k:v.replace(',','').strip() for k,v in mv.items()}
    mc=manual_comparison(tm,tcase,st.session_state.get(mk+"values",{}))
    st.dataframe(pd.DataFrame(mc).round(6),hide_index=True,width="stretch")
    if all(r['result']=='PASS' for r in mc):st.success("T4: ค่าที่กรอกทุกค่าต่างไม่เกิน 2% — ให้สมาชิกและผู้ตรวจยืนยันที่มาของค่าด้วย")
    else:st.warning("T4 ยังไม่สมบูรณ์: ต้องป้อนผลคำนวณมือทุกค่าและตรวจความต่าง")
    st.download_button("ดาวน์โหลดผล T1–T5 PDF (แยกจากสรุป 2 หน้า)",validation_pdf(tests,g,tcase,mc),f"G{g}_T1-T5_Validation.pdf","application/pdf",key="validation_pdf",width="stretch")
    st.markdown("#### เปรียบเทียบทั้ง 4 กลุ่ม — Trial ตามโจทย์")
    comp=[]
    for gg in range(1,5):
        mm=preset(gg); aa=analyze(mm); r=aa['results']
        comp.append(dict(Group=mm.name,Section=f"{mm.h}×{mm.h} · {mm.bars} DB{mm.db}",Q=aa['classification']['Q'],k=aa['joint']['ks'] if aa['classification']['sway'] else aa['joint']['kns'],
          utilization=max((z['utilization'] for z in r if z['utilization'] is not None),default=None),result='PASS*' if aa['pass_'] else 'REVISE'))
    st.dataframe(pd.DataFrame(comp).round(4),hide_index=True,width="stretch")
    st.markdown("#### ผลคัดกรองหน้าตัดประหยัดทั้ง 4 กลุ่ม (ค่าตั้งต้น)")
    op=Path(__file__).with_name("OPTIMIZATION_RESULTS.csv")
    if op.exists():
        od=pd.read_csv(op)
        st.dataframe(od[["name","h","bars","db","utilization","cost","max_ratio14","pass_"]].round(4),hide_index=True,width="stretch")
        st.caption("ค้นหาขนาด 300–750 mm ทีละ 50, DB20/25, 4–16 เส้น; ราคาสมมติ 2,500 บาท/m³ และ 30 บาท/kg. ผล conditional screening เท่านั้น; วิเคราะห์โครงสร้างซ้ำก่อนใช้งานจริง.")
    st.caption("ดู README และ VALIDATION.md สำหรับรายการมาตรฐาน สมมติฐาน การติดตั้ง และขอบเขตการตรวจ.")


with tabs[7]:
    st.subheader("รายงานสรุปการออกแบบ · 2 หน้า A4")
    st.info("V4.1: เปิดส่วนรายงานละเอียดด้านล่างเพื่อดูภาษาไทยพร้อมสมการและสร้าง PDF สรุปใหม่ 2 หน้า")
    st.caption("รูปแบบสรุปทางวิศวกรรมภาษาอังกฤษตามตัวอย่าง ShortCol ของอาจารย์; ค่าทั้งหมดคำนวณจาก Input ที่บันทึกล่าสุด")
    display_status(m,a)
    c=st.columns(3)
    c[0].metric("หน้าตัดรายงาน",f"{m.b:g} × {m.h:g} mm")
    c[1].metric("เหล็กยืน",f"{m.bars}–DB{m.db:g}")
    c[2].metric("Combination ควบคุม",worst(a)['case'])
    pc1,pc2=st.columns(2)
    project=pc1.text_input("Project / รหัสโครงการ (English)",value=f"Group {g} - {m.name}",max_chars=50,key=f"rep_project{g}")
    author=pc2.text_input("Engineer / ชื่อผู้จัดทำ (English)",max_chars=50,key=f"rep_author{g}")
    if any(ord(ch)>127 for ch in project+author):st.warning("ช่องชื่อในรายงานใช้ตัวอักษรอังกฤษเพื่อให้ฟอนต์ PDF แสดงผลถูกต้อง")
    proj="".join(ch for ch in project if ord(ch)<128); auth="".join(ch for ch in author if ord(ch)<128)
    st.markdown("**หน้า 1:** trial เทียบหน้าตัดที่รายงาน, สมบัติวัสดุ, รูปหน้าตัด, กราฟ P–M พร้อมจุดทุก combination")
    st.markdown("**หน้า 2:** ψ, k, klu/r, Q, βdns, EI, Pc, Cm, δs, δns, Mc, φMn, U, เกณฑ์ 1.4 และสถานะ")
    if not m.drift_current:st.warning("รายงานระบุ SCREENED / DRIFT REVIEW — ต้องวิเคราะห์โครงสร้างซ้ำและยืนยัน Δo ก่อนสรุปขั้นสุดท้าย")
    st.download_button("ดาวน์โหลดรายงานเดิม (English, 2 หน้า A4)",current_pdf(proj,auth),f"G{g}_{m.name}_Design_Summary.pdf","application/pdf",type="primary",width="stretch",key="final_pdf")
    st.caption(f"ต้นทุนวัสดุอ้างอิง: คอนกรีต {current_rates[0]:g} บาท/m³, เหล็ก {current_rates[1]:g} บาท/kg (ไม่รวมปลอก ค่าแรง แบบหล่อ) · ผล T1–T5 ให้ส่งแยก")
    st.dataframe(pd.DataFrame([{"Combination":r['case'],"Pu (kN)":r['Pu'],"Mc (kN·m)":r['Mc'],"φMn (kN·m)":r['phiMn'],"U (%)":r['utilization']*100 if r['utilization'] is not None else None,"Result":"PASS*" if r['pass_'] else "REVISE"} for r in rr]).round(2),hide_index=True,width="stretch")

    with st.expander("V4.1 · รายงานละเอียดภาษาไทย + PDF สรุป 2 หน้า / Word / HTML / Excel / CSV / JSON / PNG",expanded=True):
        from pro_model import options_for
        o_export=options_for(m,False)
        o_export["combos"]=combinations(a["classification"]["sway"] or m.sway_expected)
        render_exports(m,a,o_export,"SI",key="assignment_more")

with tabs[8]:
    st.subheader("Live test · เปรียบเทียบก่อนและหลัง")
    st.caption("กดบันทึกค่าฐานก่อน แล้วแก้ Input เช่น lu +10%, f′c = 28 MPa หรือ W +20%; กลับมาที่แท็บนี้เพื่ออธิบายผล")
    if st.button("บันทึกค่าปัจจุบันเป็นฐาน",type="primary",key="save_live"):
        st.session_state[f"baseline_{g}"]=m
    if st.button("ใช้หน้าตัด trial เป็นฐาน",key="trial_live"):
        st.session_state[f"baseline_{g}"]=preset(g)
    bm=st.session_state.get(f"baseline_{g}",preset(g));ba=analyze(bm)
    st.caption(f"ฐาน: {section_name(bm)} | ปัจจุบัน: {section_name(m)}")
    st.caption("ถ้าเปลี่ยนแรงลม ต้องปรับ P, Mtop, Mbot และ Vus/Δo/ΣPW ตามผลวิเคราะห์ที่สัมพันธ์กัน; ห้ามถือว่า drift คงเดิมโดยไม่ตรวจ")
    br=worst(ba);nr=worst(a)
    metrics=[("f′c (MPa)",bm.fc,m.fc),("lu (mm)",bm.lu,m.lu),("W axial (kN)",bm.W.P,m.W.P),("Q max",ba['classification']['Q'],cl['Q']),("k frame",ba['joint']['ks' if ba['classification']['sway'] else 'kns'],j['ks' if cl['sway'] else 'kns']),("Max U (%)",None if max_util(ba) is None else max_util(ba)*100,None if max_util(a) is None else max_util(a)*100)]
    # Compare same controlling current case whenever present at baseline.
    match=next((r for r in ba['results'] if r['case']==nr['case']),None)
    if match:
        st.markdown(f"**เปรียบเทียบชุดแรงเดียวกัน:** {nr['case']}")
        for name,k0 in [('EI (N·mm²)','EI_ns'),('Pc local (kN)','Pc_local'),('δs','delta_s'),('δns','delta_ns'),('Mc (kN·m)','Mc'),('φMn (kN·m)','phiMn')]:
            metrics.append((name,match[k0],nr[k0]))
    comp=pd.DataFrame([{"ตัวแปร":n,"ฐาน":x,"ปัจจุบัน":y,"เปลี่ยนแปลง (%)":(y-x)/abs(x)*100 if x not in (0,None) and y is not None else None} for n,x,y in metrics])
    st.dataframe(comp,hide_index=True,width="stretch")
    st.download_button("ส่งออกผลเปรียบเทียบ CSV",comp.to_csv(index=False).encode('utf-8-sig'),f"G{g}_Live_Test.csv","text/csv")
    st.caption("ความเปลี่ยนแปลงใช้ค่าจริงจากการคำนวณ; ถ้าฐานเป็นศูนย์หรือไม่สามารถหา capacity ได้ จะแสดงว่างแทนการหารศูนย์")


with tabs[9]:
    render_guide()

with tabs[10]:
    render_method(m,a)
