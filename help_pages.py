"""In-app Thai guide and read-only numerical trace of the existing V3 engine."""
from pathlib import Path
import math
import streamlit as st
import pandas as pd
from core import preset, analyze, combinations, ratio_aci

def num(x, digits=4):
    if x is None:
        return "N/A"
    if isinstance(x, bool):
        return "PASS" if x else "FAIL"
    if not math.isfinite(x):
        return "N/A"
    if x != 0 and (abs(x) >= 1e9 or abs(x)<10**(-digits)):
        return f"{x:.{digits}e}"
    return f"{x:,.{digits}f}".rstrip("0").rstrip(".")

def line(label, value, unit=""):
    return f"- **{label}** = {num(value)}{' '+unit if unit else ''}"

def method_trace(m,a,r):
    """Return ordered (heading, markdown) pairs; values read from core, not an independent solution."""
    s,j,cl=a['section'],a['joint'],a['classification']
    case=r['case']; _,d,l,w=next(c for c in combinations(True) if c[0]==case)
    n=num
    sw=cl['sway']; k=j['ks' if sw else 'kns']
    f=lambda *args: line(*args)
    sections=[]
    def add(heading,*parts):
        sections.append((heading,"\n\n".join(parts)))
    add("1. ข้อมูลและสมบัติหน้าตัด (Section properties)",
        f"หน้าตัด {n(m.b)} × {n(m.h)} mm; {m.bars}–DB{n(m.db)}; f′c = {n(m.fc)} MPa, fy = {n(m.fy)} MPa, Es = {n(m.Es)} MPa; cover {n(m.cover)} mm; ปลอก {n(m.tie)} mm.",
        r"$$A_g=bh,\quad I_g=\frac{bh^3}{12},\quad E_c=4700\sqrt{f'_c}$$",
        f"- Ag = {n(m.b)} × {n(m.h)} = **{n(s['A'])} mm²**\n- Ig = {n(m.b)} × {n(m.h)}³ / 12 = **{n(s['I'])} mm⁴**\n- Ec = 4700√{n(m.fc)} = **{n(s['Ec'])} MPa**",
        r"$$A_b=\pi d_b^2/4,\quad A_s=n_b A_b,\quad I_{se}=A_s(h/2-d_0)^2$$",
        f"- Ab = {n(s['ab'])} mm² ({'พื้นที่ที่ผู้ใช้ระบุ' if m.area_override is not None else 'πdb²/4'})\n- As = {m.bars} × {n(s['ab'])} = **{n(s['As'])} mm²**\n- d₀ = {n(s['d0'])} mm ({'ระบุเอง' if m.layer_offset is not None else 'cover + tie + db/2'}), d = {n(s['d'])} mm\n- Ise = {n(s['As'])} × ({n(m.h)}/2 − {n(s['d0'])})² = **{n(s['Ise'])} mm⁴**\n- ρ = As/Ag = {n(100*s['rho'])}%")
    jt=[]
    for name,adj,count,ov,val in [('A',m.upper,m.beam_count_top,m.psi_top_override,j['psiA']),('B',m.lower,m.beam_count_bot,m.psi_bot_override,j['psiB'])]:
        if ov is not None: jt.append(f"- ψ{name} = **{n(val)}** (ค่า override ตามข้อมูลนำเข้า)")
        else:
            adjstr= f"1/{n(adj)}" if adj>0 else "0"
            jt.append(f"- ψ{name} = [0.7 × {n(s['I'])} × (1/{n(m.lc)} + {adjstr})] / [{count} × 0.35 × {n(j['Ib'])}/{n(m.beam_L)}] = **{n(val)}**")
    add("2. ความแข็งจุดต่อและความยาวประสิทธิผล (ψ, k)",
        r"$$\psi=\frac{\sum (0.70 I_g/L)_{col}}{\sum(0.35 I_g/L)_{beam}},\quad I_b=b_bh_b^3/12$$",
        f"Ib = {n(m.beam_b)} × {n(m.beam_h)}³/12 = {n(j['Ib'])} mm⁴. สมมติ Ec เท่ากันและเสาข้างเคียงหน้าตัดเดียวกัน.\n"+ "\n".join(jt),
        "หา k จากรากสมการ Jackson–Moreland (ไม่อ่านค่าจากกราฟด้วยสายตา) โดย x = π/k:",
        r"$$\frac{\psi_A\psi_Bx^2}{4}+\frac{\psi_A+\psi_B}{2}(1-x/\tan x)+\frac{2\tan(x/2)}{x}-1=0\quad (NS)$$",
        r"$$ (\psi_A\psi_Bx^2-36)\sin x-6(\psi_A+\psi_B)x\cos x=0\quad (S)$$",
        f"- k non-sway = **{n(j['kns'])}**\n- k sway = **{n(j['ks'])}**\n- k ที่ใช้จำแนกความชะลูด = **{n(k)}** ตามผล Q ในขั้นถัดไป (ACI R6.2.5.1).")
    qrows="| ชุดแรงด้านข้าง | ΣPu (kN) | Q |\n|---|---:|---:|\n"
    for c,q in cl['Qcases']:
        _,qd,ql,qw=next(row for row in combinations(True) if row[0]==c)
        stp=qd*m.PD+ql*m.PL+qw*m.PW
        qrows+=f"| {c} | {n(stp)} | {n(q,6)} |\n"
    qc,_=max(cl['Qcases'],key=lambda row:row[1])
    _,qd,ql,qw=next(row for row in combinations(True) if row[0]==qc)
    qmax_p=qd*m.PD+ql*m.PL+qw*m.PW
    add("3. จำแนก Non-sway / Sway ด้วย Stability index Q",
        r"$$Q=\frac{(\sum P_u)\Delta_o}{V_{us}l_c}$$",
        f"ข้อมูลชั้น: ΣPD = {n(m.PD)} kN; ΣPL = {n(m.PL)} kN; ΣPW = {n(m.PW)} kN; Vus = {n(m.V)} kN; Δo = {n(m.drift)} mm; lc = {n(m.lc)} mm.",
        qrows,
        f"ชุดที่ควบคุม Q: {qc} → ΣPu = ({n(qd)})({n(m.PD)}) + ({n(ql)})({n(m.PL)}) + ({n(qw)})({n(m.PW)}) = {n(qmax_p)} kN. ดังนั้น Q = {n(qmax_p)}×{n(m.drift)}/({n(m.V)}×{n(m.lc)}) = {n(cl['Q'],6)}.",
        f"Q สูงสุด = **{n(cl['Q'],6)}** → **{'Sway (Q > 0.05)' if sw else 'Non-sway (Q ≤ 0.05)'}** ตามการคัดกรองของแบบจำลอง. {'Δo เป็นข้อมูลที่ระบุว่าใช้ได้' if m.drift_current else 'คำเตือน: Δo ยังเป็นค่าฐานเดิม ต้องวิเคราะห์ใหม่'}. Q ในชุดแรงที่เลือกขั้น 4 อาจไม่เท่ากับ Q สูงสุด; Q ของชุดแรงแนวดิ่งเป็นค่า screening จาก drift ลม ไม่ใช่ drift ที่วิเคราะห์แยก.")
    add("4. รวมแรงระดับกำลัง (Load combination)",
        f"ชุดที่เลือก: **{case}** → γD={n(d)}, γL={n(l)}, γW={n(w)}.\n\nD และ L เป็นแรงระดับใช้งาน; W เป็นแรงระดับกำลังตามโจทย์.",
        r"$$P_u=\gamma_D P_D+\gamma_LP_L+\gamma_WP_W$$",
        f"- Pu = ({n(d)})({n(m.D.P)}) + ({n(l)})({n(m.L.P)}) + ({n(w)})({n(m.W.P)}) = **{n(r['Pu'])} kN**\n- Mtop,1 = ({n(d)})({n(m.D.top)}) + ({n(l)})({n(m.L.top)}) + ({n(w)})({n(m.W.top)}) = **{n(r['Mtop1'])} kN·m**\n- Mbot,1 = ({n(d)})({n(m.D.bot)}) + ({n(l)})({n(m.L.bot)}) + ({n(w)})({n(m.W.bot)}) = **{n(r['Mbot1'])} kN·m**\n- ΣPu ชั้น = ({n(d)})({n(m.PD)}) + ({n(l)})({n(m.PL)}) + ({n(w)})({n(m.PW)}) = {n(r['storyPu'])} kN\n- Q ชุดนี้ = {n(r['storyPu'])} × {n(m.drift)} / ({n(m.V)} × {n(m.lc)}) = {n(r['Q'],6)}")
    small,large=sorted((r['Mtop1'],r['Mbot1']),key=abs)
    add("5. ตรวจความชะลูด (Slenderness)",
        "กำหนด M1 เป็นปลายที่มีขนาดโมเมนต์น้อยกว่า M2; โปรแกรมแปลงเครื่องหมายตาม ACI โดยใช้ −Msmall/Mlarge (single curvature เป็นลบ). ถ้าทั้งคู่เป็นศูนย์ให้ ratio = 0.",
        f"- Msmall = {n(small)}, Mlarge = {n(large)} kN·m; M1/M2 = {n(r['ratio1'])}\n- r = {'0.3 × '+n(m.h) if m.r_method=='0.3h' else '√(Ig/Ag)'} = **{n(s['r'])} mm**",
        r"$$\lambda=\frac{kl_u}{r},\quad \lambda_{lim}=\min(40,34+12M_1/M_2)\;(NS),\quad 22\;(S)$$",
        f"- klu/r = {n(k)} × {n(m.lu)} / {n(s['r'])} = **{n(r['lambda_'])}**\n- เกณฑ์ = {'22' if sw else 'min(40, 34 + 12×'+n(r['ratio1'])+') = '+n(r['limit'])}\n- ผล: **{'Slender — ต้องตรวจผลอันดับสอง' if r['slender'] else 'อยู่ในเกณฑ์ยกเว้นความชะลูดของขั้นนี้'}** (ยังต้องตรวจขั้นต่อไป).")
    numerator={'a':.4*s['Ec']*s['I'],'b':.2*s['Ec']*s['I']+m.Es*s['Ise'],'c':s['Ec']*s['I']*m.Ieff_ratio}[m.ei_method]
    expr={'a':r'0.4E_cI_g','b':r'0.2E_cI_g+E_sI_{se}','c':r'E_c I_g (I_{eff}/I_g)'}[m.ei_method]
    add("6. ความแข็งประสิทธิผลและแรงวิกฤต (EI, Pc)",
        r"$$\beta_{dns}=\frac{\gamma_DP_D+\gamma_L\alpha_L P_L}{P_u}$$",
        f"αL = {n(m.sustained_L)} (สัดส่วน L คงค้าง); βdns = ({n(d)}×{n(m.D.P)} + {n(l)}×{n(m.sustained_L)}×{n(m.L.P)})/{n(r['Pu'])} = **{n(r['beta_dns'])}**" if r['Pu']>0 else "Pu ≤ 0: โปรแกรมให้ βdns = 0.",
        "$$EI=\\frac{"+expr+"}{1+\\max(0,\\beta)}$$",
        f"วิธี EI ({m.ei_method}); ตัวเศษ = {n(numerator)} N·mm²"+(f"; Ieff/Ig ที่ผู้ใช้ป้อน = {n(m.Ieff_ratio)}" if m.ei_method=='c' else "")+".",
        f"- EI_ns = {n(numerator)} / (1+{n(max(0,r['beta_dns']))}) = **{n(r['EI_ns'])} N·mm²**\n- EI_s = {n(numerator)} / (1+{n(max(0,r['beta_ds']))}) = **{n(r['EI_s'])} N·mm²**",
        r"$$P_c=\frac{\pi^2EI}{(kl_u)^2}\times\frac1{1000}\quad(kN)$$",
        f"- Pc_ns = π² × {n(r['EI_ns'])}/({n(j['kns'])}×{n(m.lu)})² / 1000 = {n(r['Pc_ns'])} kN\n- Pc_s = π² × {n(r['EI_s'])}/({n(j['ks'])}×{n(m.lu)})² / 1000 = {n(r['Pc_s'])} kN\n- ΣPc = {m.n} × {n(r['Pc_s'])} = {n(r['sumPc'])} kN\n- Pc local (k = {n(r['local_k'])}) = **{n(r['Pc_local'])} kN**")
    add("7. ขยายโมเมนต์ระดับชั้น (δs)",
        r"$$\delta_{s,Q}=\max(1,1/(1-Q)),\quad \delta_{s,P}=\max\left(1,\frac1{1-\sum P_u/(0.75\sum P_c)}\right)$$",
        f"- δs,Q = {n(r['delta_s_Q'])} (ใช้ได้เมื่อเป็นชุดแรงลม, drift ยังใช้ได้ และ δs,Q ≤ 1.5)\n- ตัวส่วน ΣPc = 1 − {n(r['storyPu'])}/(0.75 × {n(r['sumPc'])}) = {n(r['den_s'])}\n- δs,ΣPc = {n(r['delta_s_P'])}\n- วิธีที่ตั้งไว้ = {m.sway_method}; **δs ที่ใช้จริง = {n(r['delta_s'])}**",
        ("Non-sway: ไม่ขยายโมเมนต์ระดับชั้น (δs=1)." if not sw else ("ชุดแรงไม่มี W; δs=1." if w==0 else "Sway: ใช้ค่า δs ตามผลตรวจเงื่อนไข วิธี Q ที่ไม่เข้าเกณฑ์จะเปลี่ยนเป็น ΣPc; ถ้าตัวส่วนไม่เป็นบวกจะรายงาน instability.")),
        f"- Mtop = Gtop + δs·Wtop = {n(r['Gtop'])} + {n(r['delta_s'])}×({n(r['Wtop'])}) = **{n(r['top'])} kN·m**\n- Mbot = Gbot + δs·Wbot = {n(r['Gbot'])} + {n(r['delta_s'])}×({n(r['Wbot'])}) = **{n(r['bot'])} kN·m**")
    add("8. ขยายโมเมนต์เฉพาะเสา (δns, Mc)",
        f"ตรวจเฉพาะเสาด้วย k local = {n(r['local_k'])}; λlocal = {n(r['local_lambda'])}, λlimit = {n(r['local_limit'])}; {'ชะลูด' if r['local_slender'] else 'ไม่ชะลูดในขั้นนี้'}. อัตราส่วนโมเมนต์หลังขยายระดับชั้น = {n(r['ratio'])}.",
        r"$$C_m=0.6-0.4(M_1/M_2),\quad M_{min}=\max(P_u,0)(15+0.03h)/1000$$",
        f"- Cm = {n(r['Cm'])} (ถ้ามีแรงตามขวางหรือ M2=0 ใช้ 1; กรณีแรงตามขวางต้องตรวจ envelope เพิ่ม)\n- M2 = {n(r['M2'])} kN·m\n- Mmin = max({n(r['Pu'])}, 0) × (15 + 0.03×{n(m.h)})/1000 = {n(r['Mmin'])} kN·m",
        r"$$\delta_{ns}=\max\left(1,\frac{C_m}{1-P_u/(0.75P_{c,local})}\right),\quad M_c=\delta_{ns}\max(M_2,M_{min})$$",
        f"- ตัวส่วน = 1 − {n(r['Pu'])}/(0.75×{n(r['Pc_local'])}) = {n(r['den_ns'])}\n- δns = **{n(r['delta_ns'])}** (ถ้าไม่ชะลูดใช้ 1 เมื่อผ่าน stability; ตัวส่วนไม่เป็นบวก = N/A)\n- Mc = {n(r['delta_ns'])} × max({n(r['M2'])}, {n(r['Mmin'])}) = **{n(r['Mc'])} kN·m**")
    pm=r['pm']
    detail="Pu อยู่นอกขอบเขตกำลังหรือหา equilibrium ไม่ได้ → ไม่มี φMn ที่ยืนยันได้." if pm is None else "จุดปลายแรงดึงของกราฟ: φMn = 0." if 'c' not in pm else (
        f"- c = {n(pm['c'])} mm; a = {n(pm['a'])} mm; β1 = {n(s['beta1'])}\n- y1 = {n(s['d0'])}, y2 = {n(s['d'])} mm; พื้นที่แต่ละชั้น = {n(s['As']/2)} mm²\n- fs1 = {n(pm['fs'][0])}, fs2 = {n(pm['fs'][1])} MPa\n- Cc = {n(pm['Cc'])} kN; F1 = {n(pm['F'][0])}, F2 = {n(pm['F'][1])} kN\n- εt = {n(pm['et'],7)}, εy = {n(m.fy/m.Es,7)}; φ = {n(pm['phi'])}\n- Pn = {n(pm['Pn'])} kN; Mn = {n(pm['Mn'])} kN·m\n- φPn = {n(pm['P'])} kN; φMn ที่ใช้ = **{n(r['phiMn'])} kN·m**"+("\n- ใช้ค่า moment แบบอนุรักษ์นิยมที่ช่วงรอยต่อ stress block; ไม่ใช่รากสมดุลต่อเนื่องตรงจุด." if pm.get('approx') else ""))
    add("9. กำลังหน้าตัดและ P–M interaction",
        r"$$P_o=[0.85f'_c(A_g-A_s)+f_yA_s]/1000,\qquad \phi P_{n,max}=0.80(0.65)P_o$$",
        f"- Po = [0.85×{n(m.fc)}×({n(s['A'])} − {n(s['As'])}) + {n(m.fy)}×{n(s['As'])}]/1000 = **{n(s['Po'])} kN**\n- φPn,max = 0.80 × 0.65 × {n(s['Po'])} = **{n(s['pmax'])} kN**; เป็นเพดานแรงอัดของเสาปลอก ไม่ใช่กำลังโมเมนต์ ณ Pu.",
        r"$$\beta_1=\max[0.65,0.85-0.05\max(0,f'_c-28)/7]$$",
        r"$$a=\min(h,\beta_1c),\quad\epsilon_{si}=0.003(c-y_i)/c,\quad f_{si}=\operatorname{clip}(E_s\epsilon_{si},-f_y,f_y)$$",
        r"$$C_c=0.85f'_cba,\quad F_i=A_{si}(f_{si}-0.85f'_c)\;\;(y_i\le a)$$",
        "ถ้าเหล็กอยู่นอก stress block ไม่หัก 0.85f′c. ใช้สมดุลแรงและโมเมนต์รอบกึ่งกลางหน้าตัด; คำนวณ Cc, Fi ใน N ก่อนแปลงหน่วย.",
        r"$$P_n=(C_c+\sum F_i)/1000,\quad M_n=[C_c(h/2-a/2)+\sum F_i(h/2-y_i)]/10^6$$",
        r"$$\epsilon_y=f_y/E_s,\quad\phi=0.65+0.25\operatorname{clip}[(\epsilon_t-\epsilon_y)/0.003,0,1]$$",
        "วนหาราก c เพื่อให้ φPn = Pu แล้วหา |φMn| ที่ Pu ของชุดแรง ไม่ใช้ φPn,max แทน φMn.",
        detail)
    _,first_M=ratio_aci(r['Mtop1'],r['Mbot1'])
    add("10. ตรวจผลและสรุปแบบ (Checks)",
        r"$$U=M_c/(\phi M_n),\quad R=M_c/\max(|M_{top,1}|,|M_{bot,1}|)$$",
        f"- U = {n(r['Mc'])}/{n(r['phiMn'])} = **{n(r['utilization'])}** (เกณฑ์ ≤ 1)\n- R = {n(r['Mc'])}/{n(first_M)} = {n(r['ratio14'])}; เกณฑ์ 1.4: {'ผ่านการตรวจ' if r['check14'] else 'ไม่ผ่าน'}"+(" (ไม่ใช้เกณฑ์นี้ในชุดที่ไม่ sway และไม่ slender)" if not sw and not r['slender'] else ""),
        f"- ρ = {n(s['rho']*100)}% (ช่วง 1–8%)\n- ระยะห่างเหล็กสุทธิขั้นต่ำที่คำนวณได้ = {n(min(s['clear'],s['face_clear']))} mm; ต้อง ≥ max(40, 1.5db, 4agg/3) = {n(s['minclear'])} mm\n- ปลอก {n(m.tie)} mm; ขั้นต่ำที่เครื่องมือใช้ {n(s['tie_min'])} mm; {'ผ่าน' if s['tie_pass'] else 'ไม่ผ่าน'}",
        f"**สถานะชุดแรง {case}: {'PASS* — ผ่านการคัดกรอง' if r['pass_'] else 'REVISE — ต้องตรวจแก้'}**. {'ทุก combination ผ่านการคัดกรอง' if a['pass_'] else 'ยังมี combination ที่ต้องตรวจแก้'}.",
        "\n".join("- "+v for v in (r['blocking']+r['notes'])) or "ไม่มีคำเตือนเพิ่มเติมในชุดแรงนี้.",
        "ผลนี้เป็นการตรวจตามแบบจำลองการศึกษา ไม่ใช่การรับรองแบบ; ตรวจแรง/Δo ใหม่ รายละเอียดปลอกและเหล็ก การดัดสองแกน แรงเฉือน และข้อกำหนดเพิ่มเติมแยกต่างหาก.")
    return sections

def header(m,mode,case):
    return f"# รายการอธิบายการคำนวณ | Group {m.group} · {m.name}\n\nข้อมูล: {mode}; Combination: {case}\n\nค่าที่แสดงอ่านจากผลของ core.py (ปัดเศษเพื่ออ่าน); ไม่ใช่รายการคำนวณมืออิสระ T4.\n"

def render_guide():
    st.subheader("คู่มือการใช้งาน")
    st.caption("เปิดดูได้ในโปรแกรม ไม่ต้องค้นหาไฟล์ README · ภาษาไทย")
    guide=Path(__file__).with_name("USER_GUIDE_TH.md")
    st.download_button("ดาวน์โหลดคู่มือภาษาไทย (Markdown)", guide.read_bytes(), guide.name, "text/markdown",key="guide_download",width="stretch")
    cols=st.columns(4)
    for col,(step,desc) in zip(cols,[("1 · เลือกกลุ่ม","เปิด trial"),("2 · กรอกข้อมูล","คำนวณ"),("3 · ตรวจผล","ปรับหน้าตัด"),("4 · ส่งงาน","PDF + T1–T5")]):
        with col: st.markdown(f"**{step}**\n\n{desc}")
    contents=guide.read_text(encoding="utf-8").split("\n## ")
    for i,chapter in enumerate(contents[1:]):
        title,_,body=chapter.partition("\n")
        with st.expander(title,expanded=i<2): st.markdown(body)
    st.markdown("### ตัวอย่างการกรอก Group 3 (B-NS)")
    g=preset(3)
    rows=[("หน้าตัด",f"{g.b:g} × {g.h:g} mm"),("เหล็กยืน",f"{g.bars}–DB{g.db:g}"),("วัสดุ",f"f′c = {g.fc} MPa, fy = {g.fy} MPa"),("lc / lu",f"{g.lc} / {g.lu} mm"),("D (P, MA, MB)",f"{g.D.P}, {g.D.top}, {g.D.bot}"),("L (P, MA, MB)",f"{g.L.P}, {g.L.top}, {g.L.bot}"),("W (P, MA, MB)","0, 0, 0"),("ψ B",str(g.psi_bot_override)),("L คงค้าง",f"{g.sustained_L*100:g}%"),("n / V / Δo",f"{g.n} เสา / {g.V} kN / {g.drift} mm")]
    st.dataframe(pd.DataFrame(rows,columns=["ช่องกรอก","ค่า trial"]),hide_index=True,width="stretch")
    st.info("เลือก Group 3 ใน Sidebar → ข้อมูลข้างต้นโหลดให้อัตโนมัติ → กดคำนวณเมื่อแก้ค่า → เปิดวิธีการคำนวณ เลือก Trial และ 1.2D+1.6L เพื่อตรวจการแทนค่าทีละขั้น")

def render_method(m,a):
    st.subheader("วิธีการคำนวณ")
    st.caption("อธิบายสมการและตัวเลขจากผลคำนวณชุดที่เลือก · ACI 318-19 (SI) ตามสมมติฐานใน README")
    mode=st.radio("ข้อมูลสำหรับอธิบาย",["ข้อมูลปัจจุบันที่บันทึกแล้ว","Trial ตามโจทย์"],horizontal=True,key=f"method_mode_{m.group}")
    mm,aa=(m,a) if mode.startswith("ข้อมูล") else (preset(m.group),None)
    if aa is None: aa=analyze(mm)
    allcases=[r['case'] for r in aa['results']]
    case=st.selectbox("Load combination สำหรับดูวิธีคำนวณ",allcases,index=min(1,len(allcases)-1),key=f"method_case_{m.group}_{mode}")
    r=next(r for r in aa['results'] if r['case']==case)
    cl,j=aa['classification'],aa['joint']
    values=[("Q สูงสุด",num(cl['Q'],6)),("k frame",num(j['ks' if cl['sway'] else 'kns'])),("Pu (kN)",num(r['Pu'],2)),("Mc (kN·m)",num(r['Mc'],2)),("U (%)",num(r['utilization']*100,2) if r['utilization'] is not None else "N/A")]
    for col,(label,value) in zip(st.columns(5),values): col.metric(label,value)
    if not mm.drift_current: st.warning("Δo ยังไม่ได้ยืนยันหลังแก้ข้อมูล — ผลที่เห็นเป็นการคัดกรองเท่านั้น")
    if r['blocking']: st.warning("ชุดแรงนี้มีเงื่อนไขที่ต้องแก้ไข ดูรายละเอียดขั้นที่ 10")
    sections=method_trace(mm,aa,r)
    st.info("คลิกแต่ละขั้นเพื่อดูสูตร การแทนค่า และคำอธิบาย หน่วยเป็น mm, MPa, kN และ kN·m ตามหัวข้อ; N/A หมายถึงค่าที่หาไม่ได้หรือไม่ใช้")
    for i,(title,body) in enumerate(sections):
        with st.expander(title,expanded=i<2): st.markdown(body)
    md=header(mm,mode,case)+"\n"+"\n\n".join("## "+t+"\n\n"+b for t,b in sections)
    st.download_button("ดาวน์โหลดรายการอธิบายวิธีคำนวณ (Markdown)",md.encode("utf-8"),f"G{mm.group}_{case.replace('+','_plus_').replace('-','_minus_')}_Calculation_Method.md","text/markdown",key="method_download",width="stretch")
    st.caption("ไฟล์นี้ใช้ศึกษาแยกจาก PDF สรุป 2 หน้า ไม่ใช้ยืนยัน T4 แทนการคำนวณมือ")
