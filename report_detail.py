"""Thai report model for V4.1. Presentation only: never changes the design engine.
All value rows derive from the exact result dict and saved model; SI substitution
is intentional even when display is US. ACI refs are pointers, not compliance claims.
"""
from math import pi
from pro_model import *
from core import combinations

SCOPE='ผลเป็นการคัดกรองเพื่อการศึกษา ไม่ใช่การรับรองแบบก่อสร้าง: เสาสี่เหลี่ยมปลอกเดี่ยว ดัดแกนเดียว ต้องตรวจแรง/ดริฟต์จริง รายละเอียดปลอก แรงเฉือน การดัดสองแกน และข้อกำหนดอื่นแยกต่างหาก'
REFS=[
('เกณฑ์ความชะลูดและ Moment Magnification','https://structurepoint.org/pdfs/08_Concrete_Column_Slenderness%20Flowchart_Equations_ACI%20318-19.pdf'),
('กำลังหน้าตัดและ Strain compatibility','https://structurepoint.org/publication/pdf/Interaction-Diagram-Tied-Reinforced-Concrete-Column-Design-Strength-ACI-318-19.pdf'),
('ตัวคูณแปลงหน่วย NIST SP 811','https://www.nist.gov/pml/special-publication-811/nist-guide-si-appendix-b-conversion-factors/nist-guide-si-appendix-b9')]
TR={
'SCREENED PASS':'ผ่านการคัดกรอง','REVISE':'ต้องแก้ไข / ตรวจสอบ','SCREENED / VERIFY DRIFT':'ผ่านขั้นต้น แต่ต้องยืนยันดริฟต์','NO DEMAND / ENTER LOADS':'ยังไม่ได้กำหนดแรง',
'Q classification differs from assigned frame; verify load decomposition/model':'ประเภทโครงจาก Q ไม่ตรงกับที่กำหนด ต้องตรวจแบบจำลองและการแยกแรง',
'Q is baseline only; drift must be reanalyzed before final design':'Q ยังอ้างอิงข้อมูลเดิม ต้องวิเคราะห์ดริฟต์ใหม่',
'beta_dns>1 from net axial unloading; conservative uncapped ratio':'βdns มากกว่า 1 จากแรงแกนสุทธิลดลง โปรแกรมไม่จำกัดค่า',
'Story instability: ΣPu ≥ 0.75ΣPc':'ชั้นอาคารไม่เสถียร: ΣPu ≥ 0.75ΣPc',
'Story Q≥1: instability / reanalysis required':'Q ≥ 1 ต้องวิเคราะห์เสถียรภาพใหม่',
'Q method not permitted; switched to ΣPc':'วิธี Q ไม่เข้าเกณฑ์ โปรแกรมเปลี่ยนไปใช้ ΣPc',
'Member instability: Pu ≥ 0.75Pc (local)':'เสาไม่เสถียร: Pu ≥ 0.75Pc',
'k lu/r >100: review applicability / direct second-order analysis':'klu/r > 100 ต้องทบทวนวิธีและวิเคราะห์อันดับสองโดยตรง',
'Slenderness outside educational magnifier range':'เกินขอบเขตวิธีขยายโมเมนต์ของโปรแกรม',
'Point-bar stress-block crossing: conservative capacity interpolation':'จุดตัดบล็อกแรงอัดกับเหล็ก ใช้กำลังด้านอนุรักษนิยม',
'Second/first-order moment exceeds 1.4, or undefined cancellation':'อัตราส่วนโมเมนต์อันดับสองต่ออันดับหนึ่งเกิน 1.4 หรือคำนวณไม่ได้',
'Steel ratio or minimum clear spacing fails':'อัตราส่วนเหล็กหรือระยะห่างสุทธิไม่เข้าเกณฑ์',
'Axial capacity / P–M equilibrium fails':'แรงแกนเกินกำลังหรือไม่สามารถแก้สมดุล P–M',
'P–M strength fails or undefined':'กำลัง P–M ไม่พอหรือไม่สามารถระบุได้',
'Transverse member load requires interior first-order moment envelope (not supplied)':'มีแรงตามขวาง ต้องหา moment envelope ภายในช่วง (ยังไม่ได้ให้ข้อมูล)',
'Review missing lateral load cases':'ตรวจชุดแรงด้านข้างที่อาจยังไม่ครบ',
'Effective length factor supplied by user; verify externally':'k เป็นค่าที่กำหนดจากภายนอก ต้องตรวจสอบที่มา',
'Story sumPc supplied by user; re-evaluate after geometry changes':'ΣPc กำหนดจากภายนอก ต้องคำนวณใหม่เมื่อปรับหน้าตัด'
}
def thai_note(x):
    if x.startswith('Tie diameter below'):return 'ขนาดเหล็กปลอกต่ำกว่าเกณฑ์ที่โปรแกรมใช้: '+x
    return TR.get(x,x)
def case_status(r):return 'ผ่าน*' if r['pass_'] else 'ตรวจแก้'
def result_status(m,a):return TR[status(m,a)]
def compare(v,lim,tol=0):
    return 'ไม่สามารถตรวจได้' if v is None or lim is None else ('ผ่าน*' if v<=lim+tol else 'ไม่ผ่าน')
def fmt(v,k,u,p=3):
    return disp(v,k,u,p) if v is not None else 'N/A'
def converted(v,k,u):
    # substitute in SI; append selected-unit result only when different
    if v is None:return 'N/A'
    if k=='ei':base=f'{n(v/1e9,4)} kN·m²'
    else:base=fmt(v,k,'SI')
    return base if u=='SI' else base+' = '+fmt(v,k,u)
def q_source(o):return 'ทุกชุดแรงที่เลือก' if o.get('q_all') else 'ชุดแรงด้านข้างอ้างอิงของโจทย์'
def governing_and_flags(a):
    r=governing(a)
    bad=[x['case'] for x in a['results'] if not x['pass_']]
    rmax=max((x['ratio14'] for x in a['results'] if x['ratio14'] is not None),default=None)
    return r,bad,rmax
def detail_checks(m,a,u):
    s=a['section'];mn=min(s['clear'],s['face_clear']);floor=s['minclear']
    return [
      ('อัตราส่วนเหล็กยืน ρg','1.00–8.00%',n(s['rho']*100)+'%', 'ผ่าน*' if .01<=s['rho']<=.08 else 'ไม่ผ่าน','§10.6.1.1'),
      ('ช่องว่างสุทธิเหล็กยืน',fmt(floor,'length',u),fmt(mn,'length',u),'ผ่าน*' if mn>=floor-1e-8 else 'ไม่ผ่าน','§25.2.3'),
      ('เส้นผ่านศูนย์กลางเหล็กปลอก',fmt(s['tie_min'],'length',u)+' (เกณฑ์ SI อนุรักษนิยม)',fmt(m.tie,'length',u),'ผ่าน*' if s['tie_pass'] else 'ไม่ผ่าน','§25.7.2.2'),
      ('ดริฟต์และแรงจากการวิเคราะห์','ยืนยันสำหรับหน้าตัดล่าสุด','ยืนยันแล้ว' if m.drift_current else 'ยังไม่ยืนยัน','ข้อมูลยืนยัน' if m.drift_current else 'ต้องตรวจใหม่','§6.6.4.3–4'),
      ('ขอบเขตการคำนวณ','ไม่ตรวจปลอกครบทุกข้อ / แรงเฉือน / สองแกน','ดัดแกนเดียว','ตรวจแยก','ข้อจำกัด')]
def summary_table(m,a,o,u):
    s,j,c=a['section'],a['joint'],a['classification'];r,bad,rmax=governing_and_flags(a)
    return [
      ('หน้าตัด / เหล็กยืน',f'{fmt(m.b,"length",u)} × {fmt(m.h,"length",u)}; {m.bars} × Ø{fmt(m.db,"length",u)}'),
      ('ระบบโครงที่ใช้','SWAY' if c['sway'] else 'NON-SWAY'),
      ('ψA / ψB',n(j['psiA'])+' / '+n(j['psiB'])),('k NS / k S',n(j['kns'])+' / '+n(j['ks'])),
      ('Q สูงสุดจาก '+q_source(o),n(c['Q'],6)+'; '+', '.join(str(x) for x,v in c['Qcases'] if abs(v-c['Q'])<1e-10)),
      ('klu/r; เกณฑ์',n(r['lambda_'])+' / '+n(r['limit'])),('Combination ควบคุม U',r['case']),
      ('Pu / φPn,max',fmt(r['Pu'],'force',u)+' / '+fmt(s['pmax'],'force',u)),
      ('Mc / φMn ณ Pu',fmt(r['Mc'],'moment',u)+' / '+fmt(r['phiMn'],'moment',u)),('U = Mc/φMn',n(r['utilization'])),
      ('δs / δns',n(r['delta_s'])+' / '+n(r['delta_ns'])),('R สูงสุดที่คำนวณได้',n(rmax)),
      ('ชุดแรงที่ต้องตรวจแก้',', '.join(bad) if bad else 'ไม่มีในรายการตรวจ'),('สถานะ',result_status(m,a))]
def input_tables(m,a,o,u):
    s,j=a['section'],a['joint']; q=lambda v,k:fmt(v,k,u)
    materials=[
      ('มาตรฐานและหน่วย','ACI 318M-19 / '+u),('f′c / fy',q(m.fc,'stress')+' / '+q(m.fy,'stress')),('Es / Ec',q(m.Es,'stress')+' / '+q(s['Ec'],'stress')),
      ('Ec ที่ใช้','กำหนดเอง' if o.get('ec') else '4700√f′c (SI)'),('b × h',q(m.b,'length')+' × '+q(m.h,'length')),('Cover ถึงผิวปลอก',q(m.cover,'length')),
      ('เหล็กปลอก / มวลรวม',q(m.tie,'length')+' / '+q(m.agg,'length')),('จำนวน/ขนาดเหล็กยืน',f'{m.bars} × Ø{q(m.db,"length")}'),
      ('แบบการจัดเหล็ก','รอบหน้าตัด '+str(o['layout']) if o.get('layout') else 'สองด้านสมมาตร'),
      ('Ab / As / ρg',q(s['ab'],'area')+' / '+q(s['As'],'area')+' / '+n(s['rho']*100)+'%'),
      ('Ise',q(s['Ise'],'inertia')),('lu / lc',q(m.lu,'length')+' / '+q(m.lc,'length')),('r',m.r_method+' = '+q(s['r'],'length')),
      ('วิธี EI / βds',m.ei_method+' / '+n(m.beta_ds)),('Ieff/Ig สำหรับวิธี c',n(m.Ieff_ratio)),
      ('ประเภทโครงที่กำหนด',o.get('frame','auto')),('วิธี δs ที่ตั้งไว้',m.sway_method),
      ('ΣPc',q(o['sum_pc'],'force')+' (ผู้ใช้)' if o.get('sum_pc') else 'n × Pc ของเสาปัจจุบัน'),
      ('จำนวนเสา n / Δo',str(m.n)+' / '+q(m.drift,'length')),('Vus / lc',q(m.V,'force')+' / '+q(m.lc,'length')),
      ('ΣPD / ΣPL / ΣPW',q(m.PD,'force')+' / '+q(m.PL,'force')+' / '+q(m.PW,'force')),
      ('L คงค้าง',n(m.sustained_L*100)+'%'),('แรงตามขวางระหว่างปลาย','มี (ต้องตรวจ envelope เพิ่ม)' if m.transverse_load else 'ไม่มีตามข้อมูล')]
    layers=s.get('layers') or [(s['d0'],s['As']/2),(s['d'],s['As']/2)]
    lr=[(i+1,q(y,'length'),q(ar,'area')) for i,(y,ar) in enumerate(layers)]
    joints=[(nm,q(adj,'length') if adj>0 else 'ไม่มี',f'{count} × {q(m.beam_b,"length")} × {q(m.beam_h,"length")}; L={q(m.beam_L,"length")}',n(over) if over is not None else 'คำนวณ',n(j['psi'+nm])) for nm,adj,count,over in [('A',m.upper,m.beam_count_top,m.psi_top_override),('B',m.lower,m.beam_count_bot,m.psi_bot_override)]]
    loads=[(name,q(l.P,'force'),q(l.top,'moment'),q(l.bot,'moment'),n(st),q(p,'force')) for name,l,st,p in [('D',m.D,1,m.PD),('L',m.L,m.sustained_L,m.PL),('W +X',m.W,0,m.PW)]]
    comb=[(name,n(d),n(l),n(w)) for name,d,l,w in o['combos']]
    return [('วัสดุ หน้าตัด ความยาวและข้อมูลชั้น',['รายการ','ค่า'],materials),('ชั้นเหล็ก (วัดจากด้านอัด)',['ชั้น',f'd ({unit("length",u)})',f'As ({unit("area",u)})'],lr),('ข้อมูลจุดต่อ',['ปลาย','เสาต่อ','คาน: จำนวน × b × h; ช่วง L','ψ กำหนดเอง','ψ ที่ใช้'],joints),('แรงระดับใช้งาน D/L และแรง W ตามโจทย์',['Case','P','Mtop','Mbot','สัดส่วนคงค้าง','ΣP ชั้น'],loads),('ตัวคูณชุดแรง',['Combination','γD','γL','γW'],comb)]
def combo_tables(a,u):
    ei_label='kN·m²' if u=='SI' else 'kip·ft²'
    EI=lambda r:n(r['EI_ns']/1e9,3) if u=='SI' else n(out(r['EI_ns'],'ei',u),3)
    t1=[(i+1,r['case'],n(out(r['Pu'],'force',u)),n(r['ratio1']),n(r['Q'],6),n(r['lambda_']),n(r['limit']),n(r['beta_dns']),EI(r),n(out(r['Pc_local'],'force',u)),n(r['Cm'])) for i,r in enumerate(a['results'])]
    t2=[(i+1,r['case'],n(r['delta_s']),n(r['delta_ns']),n(out(r['Mmin'],'moment',u)),n(out(r['Mc'],'moment',u)),n(out(r['phiMn'],'moment',u)),n(r['utilization']),n(r['ratio14']),case_status(r)) for i,r in enumerate(a['results'])]
    return [('ความชะลูดและเสถียรภาพ',['#','Combination','Pu '+unit('force',u),'M1/M2','Q','klu/r','Limit','βdns','EI '+ei_label,'Pc '+unit('force',u),'Cm'],t1),('โมเมนต์ออกแบบและกำลังหน้าตัด',['#','Combination','δs','δns','Mmin '+unit('moment',u),'Mc '+unit('moment',u),'φMn '+unit('moment',u),'U','R','ผล'],t2)]
def calc_tables(m,a,o,r,u):
    s,j,cl=a['section'],a['joint'],a['classification'];pm=r['pm'] or {}
    _,d,l,w=next(x for x in o['combos'] if x[0]==r['case'])
    cv=lambda v,k:converted(v,k,u)
    def row(name,formula,sub,value,ref,why=''):
        return (name,formula,sub+' → '+value if sub else value,ref,why)
    def group(title,rows):return (title,['รายการ','สมการ/หลักเกณฑ์','แทนค่าและผล (SI; แปลง US ตามที่เลือก)','อ้างอิง ACI 318M-19','คำอธิบาย'],rows)
    rs=[]
    rs.append(group('1. สมบัติวัสดุและหน้าตัด',[
      row('Ec','4700√f′c (SI) หรือค่ากำหนด',f'4700√{n(m.fc)}' if not o.get('ec') else 'ค่าจากผู้ใช้',cv(s['Ec'],'stress'),'§19.2.2.1','คอนกรีตน้ำหนักปกติ'),
      row('β1','max(0.65, 0.85−0.05 max(f′c−28,0)/7)',f'f′c={n(m.fc)} MPa',n(s['beta1']),'Table 22.2.2.4.3','ตัวคูณความลึกบล็อกแรงอัด'),
      row('εy','fy/Es',f'{n(m.fy)}/{n(m.Es)}',n(m.fy/m.Es,7),'Table 21.2.2'),
      row('Ag','b h',f'{n(m.b)} × {n(m.h)}',cv(s['A'],'area'),'สมการเรขาคณิต'),
      row('Ig','bh³/12',f'{n(m.b)} × {n(m.h)}³/12',cv(s['I'],'inertia'),'สมการเรขาคณิต'),
      row('Ab / As','Ab=πdb²/4 หรือพื้นที่กำหนด; As=nb Ab',f'{m.bars} × {n(s["ab"])} mm²',cv(s['As'],'area'),'§10.6.1.1','ใช้พื้นที่เหล็กจริงจากโมเดล'),
      row('ρg','As/Ag',f'{n(s["As"])}/{n(s["A"])}',n(s['rho']*100)+'%','§10.6.1.1'),
      row('Ise','ΣAsi(di−h/2)²','ใช้ตำแหน่งเหล็กแต่ละชั้น',cv(s['Ise'],'inertia'),'§6.6.4.4.4(b)'),
      row('r','0.3h หรือ √(Ig/Ag)',m.r_method,cv(s['r'],'length'),'§6.2.5.2')]))
    jt=[]
    for nm,adj,count,over in [('A',m.upper,m.beam_count_top,m.psi_top_override),('B',m.lower,m.beam_count_bot,m.psi_bot_override)]:
        value=j['psi'+nm]
        expr='ค่าจากผู้ใช้' if over is not None else f'0.70×Ig×(1/{n(m.lc)}'+(f'+1/{n(adj)}' if adj>0 else '')+f') / ({count}×0.35×Ib/{n(m.beam_L)})'
        jt.append(row('ψ'+nm,'Σ(Ec·0.70Ig/L)col / Σ(Ec·0.35Ib/L)beam',expr,n(value),'Table 6.6.3.1.1(a); R6.2.5','ใช้ Ec เท่ากันและเสาต่อหน้าตัดเดียวกันเมื่อคำนวณ ψ'))
    jt+= [row('k NS','ψAψB x²/4+(ψA+ψB)(1−x/tan x)/2+2tan(x/2)/x−1=0; x=π/k','ค่ากำหนดเอง' if o.get('kns') else f'ψA={n(j["psiA"])}; ψB={n(j["psiB"])}',n(j['kns']),'R6.2.5'),
          row('k S','(ψAψB x²−36)sin x−6(ψA+ψB)x cos x=0; x=π/k','ค่ากำหนดเอง' if o.get('ks') else f'ψA={n(j["psiA"])}; ψB={n(j["psiB"])}',n(j['ks']),'R6.2.5')]
    rs.append(group('2. ความแข็งจุดต่อและ effective length',jt))
    rs.append(group('3. จำแนกโครงสร้าง',[
      row('Q ชุดแรงนี้','ΣPu Δo/(Vus lc)',f'{n(r["storyPu"])}×{n(m.drift)}/({n(m.V)}×{n(m.lc)})',n(r['Q'],6),'§6.6.4.4.1'),
      row('Q อ้างอิงสูงสุด','Q ≤ 0.05 ผ่านเกณฑ์ screen Non-sway',q_source(o),n(cl['Q'],6),'§6.6.4.3','ระบบที่ใช้จริง: '+('SWAY' if cl['sway'] else 'NON-SWAY')+('; ต้องยืนยันดริฟต์ใหม่' if not m.drift_current else ''))]))
    rs.append(group('4. แรงประลัยและโมเมนต์ปลาย',[
      row('Pu','γD PD+γL PL+γW PW',f'{n(d)}×{n(m.D.P)} + {n(l)}×{n(m.L.P)} + ({n(w)})×{n(m.W.P)}',cv(r['Pu'],'force'),'§5.3.1','ตัวคูณตามชุดแรงที่บันทึก'),
      row('Mtop,1 / Mbot,1','ΣγMi',f'Top: {n(d)}×{n(m.D.top)}+{n(l)}×{n(m.L.top)}+({n(w)})×{n(m.W.top)}; Bot: {n(d)}×{n(m.D.bot)}+{n(l)}×{n(m.L.bot)}+({n(w)})×{n(m.W.bot)}',cv(r['Mtop1'],'moment')+' / '+cv(r['Mbot1'],'moment'),'§5.3.1','เครื่องหมายเดียวกันตาม input = single curvature'),
      row('βdns','Pu,sustained/Pu',f'({n(d)}×{n(m.D.P)}+{n(l)}×{n(m.sustained_L)}×{n(m.L.P)})/{n(r["Pu"])}' if r['Pu']>0 else 'Pu ≤ 0: โปรแกรมกำหนด 0',n(r['beta_dns']),'§6.6.4.4.4')]))
    k=j['ks'] if cl['sway'] else j['kns']
    rs.append(group('5. ความชะลูดและแรงวิกฤต',[
      row('M1/M2 อันดับหนึ่ง','−Msmall/Mlarge (มีเครื่องหมาย)',f'Mtop={n(r["Mtop1"])}, Mbot={n(r["Mbot1"])} kN·m',n(r['ratio1']),'§6.2.5.1','ACI19: single เป็นลบ; double เป็นบวก'),
      row('klu/r','k lu/r',f'{n(k)}×{n(m.lu)}/{n(s["r"])}',n(r['lambda_']),'§6.2.5.1'),
      row('Limit','22 (Sway)' if cl['sway'] else 'min(40,34+12M1/M2)',f'M1/M2={n(r["ratio1"])}',n(r['limit']),'§6.2.5.1','ต้องตรวจความชะลูด' if r['slender'] else 'เข้าเกณฑ์ยกเว้นความชะลูดในขั้นนี้'),
      row('EI_ns','(0.4EcIg)/(1+β)' if m.ei_method=='a' else '(0.2EcIg+EsIse)/(1+β)' if m.ei_method=='b' else 'EcIg(Ieff/Ig)/(1+β)',f'Ec={n(s["Ec"])} MPa; Ig={n(s["I"])} mm⁴; Es={n(m.Es)} MPa; Ise={n(s["Ise"])} mm⁴; βdns={n(r["beta_dns"])}',cv(r['EI_ns'],'ei'),'§6.6.4.4.4'),
      row('Pc local','π² EI/(k_local lu)² /1000',f'π²×{n(r["EI_ns"])} / ({n(r["local_k"])}×{n(m.lu)})² /1000',cv(r['Pc_local'],'force'),'§6.6.4.4.2','k local = 1 ใน Sway ตามสมมติฐานโปรแกรม')]))
    rs.append(group('6. ขยายโมเมนต์ระดับชั้นและเฉพาะเสา',[
      row('ΣPc / δs','ΣPc=nPc หรือค่าภายนอก; δs=max(1,1/(1−ΣPu/(0.75ΣPc))) หรือ Q',f'ΣPc={n(r["sumPc"])} kN; ΣPu={n(r["storyPu"])} kN; δs(Q)={n(r["delta_s_Q"])}; δs(ΣPc)={n(r["delta_s_P"])}',n(r['delta_s']),'§6.6.4.6','Non-sway หรือ W=0 ใช้ δs=1; denominator ΣPc = '+n(r['den_s'])),
      row('Mtop / Mbot','Mg+δs Mw',f'Mg(top,bot)=({n(r["Gtop"])},{n(r["Gbot"])}); Mw=({n(r["Wtop"])},{n(r["Wbot"])})',cv(r['top'],'moment')+' / '+cv(r['bot'],'moment'),'§6.6.4.6.1'),
      row('λ local / limit','k_local lu/r; min(40,34+12 M1/M2)',f'k_local={n(r["local_k"])}; ratio={n(r["ratio"])}',n(r['local_lambda'])+' / '+n(r['local_limit']),'§6.6.4.5; §6.6.4.6.4','ชะลูดเฉพาะเสา' if r['local_slender'] else 'ยกเว้นความชะลูดเฉพาะเสา'),
      row('Cm','0.6−0.4(M1/M2) หรือ 1 ถ้ามีแรงขวาง/M2=0',f'M1/M2={n(r["ratio"])}',n(r['Cm']),'§6.6.4.5.3','มีแรงขวางต้องตรวจ envelope แยก; โปรแกรมใช้ Cm จากอัตราส่วนจริงแม้ Mmin ควบคุม ต้องทวนสอบกรณีนี้'),
      row('M2,min','max(Pu,0)(15+0.03h)/1000',f'{n(max(r["Pu"],0))}×(15+0.03×{n(m.h)})/1000',cv(r['Mmin'],'moment'),'§6.6.4.5.4'),
      row('0.75Pc และตัวส่วน','1−Pu/(0.75Pc)',f'0.75Pc={n(.75*r["Pc_local"])} kN; 1−{n(r["Pu"])}/{n(.75*r["Pc_local"])}',n(r['den_ns']),'§6.6.4.5.2','ตัวส่วนต้อง > 0'),
      row('δns','max(1,Cm/(1−Pu/(0.75Pc))) หรือ 1 เมื่อยกเว้น',f'{n(r["Cm"])}/{n(r["den_ns"])}',n(r['delta_ns']),'§6.6.4.5.2'),
      row('Mc','δns max(M2,M2,min)',f'{n(r["delta_ns"])}×max({n(r["M2"])},{n(r["Mmin"])})',cv(r['Mc'],'moment'),'§6.6.4.5.1')]))
    rs.append(group('7. กำลังหน้าตัดและการตรวจทุกเงื่อนไข',[
      row('Po','[0.85f′c(Ag−As)+fyAs]/1000',f'[0.85×{n(m.fc)}×({n(s["A"])}−{n(s["As"])})+{n(m.fy)}×{n(s["As"])}]/1000',cv(s['Po'],'force'),'§22.4.2.2'),
      row('φPn,max','0.80×0.65Po',f'0.8×0.65×{n(s["Po"])}',cv(s['pmax'],'force'),'Table 22.4.2.1'),
      row('c, a, εt, φ','a=min(h,β1 c); εs=0.003(c−di)/c; φ ตาม εt',f'c={n(pm.get("c"))} mm; a={n(pm.get("a"))} mm; εt={n(pm.get("et"),7)}',n(pm.get('phi')),'§22.2; Table 21.2.2','แก้สมดุล φPn=Pu; N/A ถ้าไม่มีรากที่ยอมรับได้'),
      row('φMn ณ Pu','force equilibrium และ moment equilibrium',f'Pn={n(pm.get("Pn"))} kN; Mn={n(pm.get("Mn"))} kN·m',cv(r['phiMn'],'moment'),'§22.2; Table 21.2.2','กำลังที่ใช้จากผล engine'),
      row('U','Mc/φMn ≤ 1',f'{n(r["Mc"])}/{n(r["phiMn"])}',n(r['utilization']),'กำลังออกแบบ','ตรวจแก้' if r['utilization'] is None or r['utilization']>1+1e-8 else 'ผ่านด้านกำลัง*'),
      row('R','Mc/max(|Mtop,1|,|Mbot,1|) ≤ 1.4 เมื่อใช้เกณฑ์',f'{n(r["Mc"])}/{n(max(abs(r["Mtop1"]),abs(r["Mbot1"])))}',n(r['ratio14']),'§6.2.5.3 (โปรแกรมอ้างอิง)','ผลเกณฑ์: '+('ผ่าน*' if r['check14'] else 'ไม่ผ่าน')+'; ไม่ใช่ตัวส่วน max(M2,Mmin)'),
      row('ผลชุดแรง','ตรวจทุกเงื่อนไขที่ engine รองรับ','; '.join(thai_note(x) for x in r['blocking']+r['notes']) or 'ไม่มีคำเตือนเพิ่มเติม',case_status(r),'ขอบเขตโปรแกรม')]))
    return rs
def assumptions(m,a,o):
    return [
      'หน่วย SI เป็นหน่วยคำนวณภายใน; US เป็นการแปลงค่าผล ไม่ใช่ engine มาตรฐาน US แยก',
      'ψ ใช้ stiffness เสา 0.70Ig / คาน 0.35Ig, วัสดุ Ec เท่ากันและเสาต่อหน้าตัดเดียวกัน; ค่ากำหนดเองต้องตรวจที่มา',
      'Q: '+q_source(o)+'; Q ของชุดแรงแนวดิ่งเป็น screening โดยใช้ drift ลม ไม่ใช่ drift ที่วิเคราะห์แยก',
      'โมเมนต์ต้านทานใช้ strain compatibility, εcu=0.003, Whitney block และหักคอนกรีตที่ตำแหน่งเหล็ก; ใช้ φ สำหรับเสาปลอก',
      'R ของโปรแกรมใช้ Mc / max(|Mtop,1|, |Mbot,1|); ตรวจเมื่อ Sway หรือ slender; ตัวอย่างของเพื่อนอาจใช้เกณฑ์หรือสมมติฐานต่างกัน',
      'เกณฑ์ระยะห่างและปลอกเป็นการคัดกรองเฉพาะรายการที่แสดง; ไม่ตรวจระยะปลอกตามแนวยาวหรือ crosstie',
      SCOPE]
