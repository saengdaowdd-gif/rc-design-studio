"""Presentation-only helpers. Numeric values come directly from the analysis engine."""
import math
import html
import pandas as pd
import altair as alt
import streamlit as st

PALETTE = {"ink":"#182D3D","teal":"#087F8C","gold":"#BC790B","red":"#B63E42","green":"#24785A","muted":"#526878"}

CSS = """
<style>
:root {--rc-ink:#182d3d;--rc-blue:#087f8c;--rc-line:#dce5eb;}
.block-container {padding-top:1.4rem;padding-bottom:3rem;max-width:1440px;}
[data-testid="stSidebar"] {border-right:1px solid #dce5eb;}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {gap:.75rem}
[data-testid="stMetric"] {background:#fff;border:1px solid #dae5ea;border-radius:14px;padding:14px 17px;box-shadow:0 2px 5px #152d3c07}
[data-testid="stMetricLabel"] {color:#506a7c;font-size:.86rem}
[data-testid="stMetricValue"] {font-variant-numeric:tabular-nums;letter-spacing:-.045em}
[data-testid="stForm"],[data-testid="stExpander"] {border-radius:12px;border-color:#dce5eb;background:#fff}
[data-testid="stDataFrame"] {border-radius:10px;overflow:hidden}
[data-testid="stTabs"] [data-baseweb="tab-list"] {gap:7px;flex-wrap:wrap;margin-bottom:8px}
[data-testid="stTabs"] [data-baseweb="tab"] {height:46px;padding:0 12px;font-weight:600}
[data-testid="stTabs"] [aria-selected="true"] {color:#087f8c}
h1,h2,h3 {letter-spacing:-.025em;color:#182d3d}
.rc-hero {background:linear-gradient(112deg,#102c3b 0%,#16495a 70%,#146e73 100%);color:#fff;padding:24px 28px;border-radius:17px;display:flex;justify-content:space-between;align-items:center;gap:20px;box-shadow:0 5px 18px #102c3b16;margin-bottom:4px}
.rc-hero h1 {color:#fff!important;margin:0 0 6px;font-size:clamp(1.65rem,3vw,2.45rem);line-height:1.17;padding:0}
.rc-hero p {margin:0;color:#d4e8eb;font-size:.91rem}
.rc-hero-right {text-align:right;min-width:132px;color:#daf4f1;font-size:.87rem}
.rc-hero-right strong {display:block;color:#fff;font-size:1.05rem}
.rc-status {border:1px solid #dce5eb;background:#fff;border-radius:13px;padding:15px 18px;margin:1px 0 6px;display:flex;align-items:center;justify-content:space-between;gap:10px}
.rc-status strong {font-size:.98rem;color:#18303f}
.rc-pill {border-radius:999px;padding:7px 12px;font-size:.84rem;font-weight:700;white-space:normal;text-align:center}
.rc-pass {background:#e2f3eb;color:#176745}
.rc-review {background:#fff0d7;color:#8b5000}
.rc-fail {background:#fbe4e4;color:#aa272d}
.rc-sidebar-brand {display:flex;align-items:center;gap:10px;margin:4px 0 8px}
.rc-logo {background:#087f8c;color:#fff;width:41px;height:41px;border-radius:9px;display:grid;place-items:center;font-weight:800;font-size:16px}
.rc-brand-title {font-size:1.18rem;font-weight:760;line-height:1.1}
.rc-brand-sub {font-size:.78rem;color:#5c7483;margin-top:5px}
.rc-legend {font-size:.8rem;color:#526878}
@media(max-width:700px){.rc-hero{padding:18px;display:block}.rc-hero-right{text-align:left;margin-top:12px}.rc-status{align-items:flex-start;flex-direction:column}}
</style>
"""

def fmt(value, d=3):
    if value is None or not isinstance(value,(int,float)) or not math.isfinite(value):
        return "—"
    return f"{value:,.{d}f}"

def status(model, analysis):
    if not analysis["pass_"]:
        return "ต้องปรับปรุง", "rc-fail"
    if not model.drift_current:
        return "ผ่านคัดกรอง · รอยืนยัน Δo", "rc-review"
    return "ผ่านการคัดกรอง", "rc-pass"

def display_status(model, analysis):
    title,cls=status(model,analysis)
    label = "Sway" if analysis["classification"]["sway"] else "Non-sway"
    st.markdown(f'<div class="rc-status"><div><strong>กลุ่ม {model.group} · {html.escape(model.name)} / {label}</strong><br><span class="rc-legend">ข้อมูลที่บันทึกและคำนวณล่าสุด · หน่วย SI</span></div><span class="rc-pill {cls}">{title}</span></div>',unsafe_allow_html=True)

def hero():
    st.markdown('<div class="rc-hero"><div><h1>RC Slender Column Design</h1><p>วิเคราะห์เสาชะลูด · Moment Magnification Method</p></div><div class="rc-hero-right"><strong>ACI 318-19 (SI)</strong>RC Design Studio v4.1</div></div>',unsafe_allow_html=True)

def section_chart(m,s):
    # Draw the exact two-row idealization used by the engine, not a detailed reinforcement drawing.
    b,h=m.b,m.h
    dtop=s['d0']; dx=m.cover+m.tie+m.db/2; num=m.bars//2
    bars=[{'x':dx+(b-2*dx)*i/(num-1),'y':y,'row':"Top" if y==dtop else "Bottom"}
          for y in [dtop,h-dtop] for i in range(num)]
    def rect(x1,y1,x2,y2,color,outline,width):
        return alt.Chart(pd.DataFrame([dict(x1=x1,y1=y1,x2=x2,y2=y2)])).mark_rect(fill=color,stroke=outline,strokeWidth=width).encode(
            x=alt.X('x1:Q',scale=alt.Scale(domain=[0,b],nice=False),axis=alt.Axis(title='b (mm)',grid=False,tickCount=4)),
            x2='x2:Q',y=alt.Y('y1:Q',scale=alt.Scale(domain=[h,0],nice=False),axis=alt.Axis(title='h (mm)',grid=False,tickCount=4)),y2='y2:Q')
    concrete=rect(0,0,b,h,'#E6EDF0','#58717D',1.8)
    tie=m.cover+m.tie/2
    ties=rect(tie,tie,b-tie,h-tie,'#E6EDF0','#087F8C',2.2)
    circle=alt.Chart(pd.DataFrame(bars)).mark_circle(color='#183B4B',opacity=1,stroke='#FFFFFF',strokeWidth=1,
              size=max(32,min(160,(m.db/max(b,h)*260)**2))).encode(x='x:Q',y='y:Q',tooltip=[alt.Tooltip('x:Q',format='.1f'),alt.Tooltip('y:Q',format='.1f'),'row:N'])
    return (concrete+ties+circle).properties(height=235).configure_view(stroke=None)

def utilization_chart(rows):
    records=[dict(combination=r['case'],u=r['utilization']*100,check="ผ่านเกณฑ์ที่ตรวจ" if r['pass_'] else "ต้องปรับปรุง")
             for r in rows if r['utilization'] is not None]
    if not records:
        return None
    df=pd.DataFrame(records)
    upper=max(110,float(df.u.max())*1.16)
    base=alt.Chart(df).encode(y=alt.Y('combination:N',sort=[r['case'] for r in rows],title=None,axis=alt.Axis(labelLimit=200)),
        x=alt.X('u:Q',title='อัตราการใช้กำลังดัด (%)',scale=alt.Scale(domain=[0,upper])))
    bar=base.mark_bar(cornerRadiusEnd=5,size=19).encode(color=alt.Color('check:N',legend=None,
         scale=alt.Scale(domain=["ผ่านเกณฑ์ที่ตรวจ","ต้องปรับปรุง"],range=['#087F8C','#C24748'])),
         tooltip=['combination',alt.Tooltip('u:Q',format='.2f'),'check'])
    labels=base.mark_text(dx=5,align='left',color='#193444',fontSize=12).encode(text=alt.Text('u:Q',format='.1f'))
    limit=alt.Chart(pd.DataFrame({'limit':[100]})).mark_rule(color='#9D650C',strokeDash=[5,4],strokeWidth=1.8).encode(x='limit:Q')
    return (bar+labels+limit).properties(height=max(140,len(records)*34)).configure_view(stroke=None)

def dashboard(m,a):
    display_status(m,a)
    s=a['section']; j=a['joint']; cl=a['classification']; rows=a['results']
    finite=[r for r in rows if r['utilization'] is not None]
    worst=max(finite,key=lambda r:r['utilization']) if finite else None
    all_defined=len(finite)==len(rows)
    c=st.columns(4)
    c[0].metric("หน้าตัด (mm)",f"{m.b:.0f} × {m.h:.0f}")
    c[1].metric("Q · Stability index",fmt(cl['Q'],4),help="ค่า Q สูงสุดของชุดแรงด้านข้างที่ใช้จำแนก")
    c[2].metric("Utilization สูงสุด", f"{worst['utilization']*100:.1f}%" if worst and all_defined else "ไม่ครบ",help="Mc / φMn ณ Pu เดียวกัน; หากมีค่าที่หาไม่ได้จะไม่สรุปเป็นตัวเลข")
    c[3].metric("Combination ที่ผ่าน",f"{sum(r['pass_'] for r in rows)} / {len(rows)}",help="ผ่านเฉพาะเกณฑ์ที่ตรวจในโปรแกรม")
    if not m.drift_current:
        st.warning("ข้อมูล Δo ยังไม่ได้รับการยืนยันหลังแก้แบบ — ผลเป็นการคัดกรองเท่านั้น")
    left,right=st.columns([1,1.65],gap="medium")
    with left:
        with st.container(border=True):
            st.markdown("#### หน้าตัดและเหล็กยืน")
            st.caption("แผนภาพสองชั้นตามสมมติฐานของแกนคำนวณ")
            st.altair_chart(section_chart(m,s),width="stretch")
            st.caption(f"{m.bars} DB{m.db:g} · f′c {m.fc:g} MPa · fy {m.fy:g} MPa · ρ {s['rho']*100:.2f}% · lu {m.lu/1000:g} m")
            st.caption("ไม่ใช่แบบรายละเอียดเหล็กปลอกหรือแบบก่อสร้าง")
    with right:
        with st.container(border=True):
            st.markdown("#### ผลตรวจตามชุดแรง")
            st.caption("เส้นประ = กำลังดัดที่ใช้ได้ 100% · สีแดง = มีเกณฑ์ไม่ผ่านอย่างน้อยหนึ่งข้อ")
            chart=utilization_chart(rows)
            if chart is not None:
                st.altair_chart(chart,width="stretch")
            else:
                st.warning("ไม่สามารถแสดง utilization ได้ ให้ตรวจเหตุผลในผลคำนวณ")
            if not all_defined:
                st.warning("มีชุดแรงที่ไม่สามารถคำนวณ utilization ได้ แสดงรายละเอียดได้ในแท็บผลคำนวณ")
            if worst: st.caption(f"ชุดแรงที่ใช้กำลังดัดสูงสุด (เฉพาะค่าที่คำนวณได้): {worst['case']} · Pu {fmt(worst['Pu'],1)} kN · Mc {fmt(worst['Mc'],1)} kN·m")
            if not a['pass_']:
                for r in rows:
                    if r['blocking']: st.markdown(f"**{r['case']}** — "+ "; ".join(r['blocking']))
    st.info("เริ่มโดยเลือกกลุ่ม → ตรวจหรือแก้ไขข้อมูล → กดคำนวณ → เปิดผลคำนวณและ P–M Diagram → ทดสอบ T1–T5")
    st.caption("เครื่องมือเพื่อการศึกษา · PASS ไม่ใช่การรับรองแบบก่อสร้าง · ต้องตรวจสอบด้วยรายการคำนวณมือและผู้รับผิดชอบวิชาชีพ")
