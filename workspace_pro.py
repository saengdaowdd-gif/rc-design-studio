"""V4 wide-scope educational design workspace; preserved V3 class workflow is separate."""
from dataclasses import replace,asdict
import hashlib
import pandas as pd
import streamlit as st
from core import *
from pro_model import *
from pro_reports import build_exports,plot_png
from validation import run_tests
from report_detail import summary_table, detail_checks, input_tables, combo_tables, calc_tables, result_status, thai_note, assumptions, REFS

UI_PRESETS={'G1':'Group 1 · A-NS','G2':'Group 2 · A-S','G3':'Group 3 · B-NS','G4':'Group 4 · B-S','NEW':'งานใหม่ · Custom column (no loads)','T1':'T1 · Wk1 non-sway geometry study','T2':'T2 · Wk1 sway geometry study','T3':'T3 · 18×18 in P–M study','T5':'T5 · Instability'}
def set_project(m,o):
    st.session_state['pro_m']=m;st.session_state['pro_o']=o
    st.session_state['pro_epoch']=st.session_state.get('pro_epoch',0)+1
def render_exports(m,a,o,u,key='pro'):
    st.markdown('### ส่งออกรายงานหลายรูปแบบ')
    st.caption('PDF สรุปจำกัด 2 หน้า A4; Word/HTML แบบละเอียดไม่จำกัดหน้า; Excel เป็น snapshot ไม่ใช่เครื่องคำนวณซ้ำ')
    c=st.columns(2)
    project=c[0].text_input('ชื่อโครงการ / Project',value=m.name,max_chars=70,key=key+'_project')
    author=c[1].text_input('ชื่อผู้จัดทำ / Author',max_chars=70,key=key+'_author')
    detail=st.radio('รายละเอียดรายการคำนวณใน Word และ HTML',['เฉพาะ combination ควบคุม','ทุก combination'],horizontal=True,key=key+'_details')
    st.caption('PDF สรุปสองหน้าแบบสองภาษา; Word/HTML แสดงสูตรและคำอธิบายไทยแบบละเอียด (ถ้าเลือกเฉพาะชุดแรงควบคุม จะส่งออกชุดแรงควบคุมเสมอ ไม่ใช่ชุดแรงที่เลือกอ่านในหน้าตัวอย่าง)')
    sig=hashlib.sha256((serialize(m,o)+u+project+author+detail).encode()).hexdigest()
    if st.button('สร้างชุดไฟล์จากผลปัจจุบัน',type='primary',key=key+'_create',width='stretch'):
        try:
            with st.spinner('กำลังสร้าง PDF, Word, Excel, HTML, CSV, JSON และรูปกราฟ…'):
                st.session_state[key+'_files']=(sig,build_exports(m,a,o,u,project,author,detail.startswith('ทุก')))
        except Exception as ex:st.error(f'Export failed: {ex}')
    saved=st.session_state.get(key+'_files')
    if saved and saved[0]==sig:
        st.success('สร้างไฟล์พร้อมดาวน์โหลดแล้ว · ข้อมูลตรงกับโมเดลที่บันทึกล่าสุด')
        items=list(saved[1].items())
        labels=['PDF สรุป 2 หน้า','Word รายงานละเอียด','HTML รายงานละเอียด','Excel ผลและข้อมูล','CSV ทุก combination','JSON เปิดงานต่อ','PNG รูปหน้าตัด + P–M']
        for i,(name,(data,mime)) in enumerate(items):
            st.download_button(labels[i],data,'RC_'+name,mime,key=key+'_export_'+str(i),width='stretch')
    elif saved:st.info('ข้อมูลเปลี่ยนแล้ว กดสร้างชุดไฟล์ใหม่เพื่อป้องกันการดาวน์โหลดผลเก่า')
    st.markdown('#### รายงานละเอียดจากโมเดลปัจจุบัน (ตัวอย่างก่อนส่งออก)')
    render_detailed(m,a,o,u,key+'_preview',all_steps=detail.startswith('ทุก'))

def render_detailed(m,a,o,u,key='detail',all_steps=False):
    result=result_status(m,a)
    if not a['pass_']:st.error(result)
    elif status(m,a)!='SCREENED PASS':st.warning(result)
    else:st.success(result)
    def table(title,headers,rows):
        st.markdown('**'+title+'**')
        st.dataframe(pd.DataFrame(rows,columns=headers),hide_index=True,width='stretch')
    table('สรุปผลการออกแบบ',['รายการ','ค่า'],summary_table(m,a,o,u))
    table('การตรวจรายละเอียด',['รายการ','เกณฑ์','ค่าที่ได้','ผล','อ้างอิง'],detail_checks(m,a,u))
    with st.expander('ข้อมูลออกแบบ • วัสดุ • จุดต่อ • แรงและชุดแรง',expanded=True):
        for block in input_tables(m,a,o,u):table(*block)
    st.markdown('**P–M interaction diagram และหน้าตัด**')
    st.image(plot_png(m,a,u),width='stretch')
    st.caption('จุดหมายเลขบนกราฟเป็นชุดแรงตามลำดับตาราง; เขียว = ผ่านการคัดกรอง แดง = ต้องตรวจแก้; โมเมนต์ใช้ขนาดของ Mc ด้านบวก')
    for block in combo_tables(a,u):table(*block)
    st.markdown('**รายการคำนวณ • สมการ / แทนค่า / อ้างอิง / คำอธิบาย**')
    if all_steps:
        cases=a['results']
    else:
        names=[r['case'] for r in a['results']]
        choice=st.selectbox('เลือกชุดแรงเพื่อดูวิธีคำนวณ',names,index=names.index(governing(a)['case']),key=key+'_case')
        cases=[next(r for r in a['results'] if r['case']==choice)]
    for r in cases:
        st.markdown('### '+r['case'])
        for block in calc_tables(m,a,o,r,u):
            with st.expander(block[0],expanded=block[0].startswith(('3.','7.'))):table(*block)
        for reason in r['blocking']:st.error(thai_note(reason))
        for reason in r['notes']:st.warning(thai_note(reason))
    with st.expander('สมมติฐาน ข้อจำกัด และแหล่งอ้างอิง',expanded=True):
        for v in assumptions(m,a,o):st.markdown('- '+v)
        for title,url in REFS:st.markdown(f'- [{title}]({url})')

def render_workspace():
    if 'pro_m' not in st.session_state:set_project(*fixture('G3'))
    with st.sidebar:
        st.markdown('### V4 | General workspace')
        u=st.radio('ระบบหน่วยสำหรับกรอกและแสดงผล',['SI','US'],horizontal=True,key='pro_units')
        st.caption('SI: mm, kN, kN·m, MPa · US: in, kip, kip·ft, ksi. Core คำนวณ SI เสมอ')
        choice=st.selectbox('คลังโจทย์ / Presets',list(UI_PRESETS),format_func=UI_PRESETS.get,key='pro_preset',index=2)
        if st.button('โหลดโจทย์ที่เลือก',width='stretch'):
            set_project(*fixture(choice));st.rerun()
        m=st.session_state['pro_m'];o=st.session_state['pro_o']
        st.download_button('บันทึกโครงการ JSON',serialize(m,o), 'RC_Project_SI.json','application/json',width='stretch')
        file=st.file_uploader('เปิดโครงการ V4 JSON',type='json',key='pro_json')
        if file and st.button('นำเข้า JSON',width='stretch'):
            try:set_project(*deserialize(file.getvalue().decode('utf-8-sig')));st.rerun()
            except Exception as e:st.error(str(e))
        st.divider();st.caption('ACI 318M-19 · เสาสี่เหลี่ยมปลอกเดี่ยว ดัดแกนเดียว · โหมดการศึกษา')
    m=st.session_state['pro_m'];o=st.session_state['pro_o'];a=validate_options(m,o)
    ep=f'p{st.session_state["pro_epoch"]}_{u}_'
    st.markdown('## RC Design Studio V4.1 · General workspace')
    st.caption('งานทั่วไป · ข้อมูลและรายงานแบบ SI/US · ไม่ใช่ซอฟต์แวร์รับรองแบบก่อสร้าง')
    if m.name.startswith(('T1','T2','T3')):st.warning('โหลดตัวอย่างเรขาคณิต/วัสดุสำหรับทดลองใน SI engine เท่านั้น ไม่ใช่การแทนผลทดสอบ US Wk1 แบบเดียวกัน เปิดแท็บ Benchmark เพื่ออ่านผลทดสอบอ้างอิงที่แยกไว้')
    t=st.tabs(['ภาพรวม & P–M','ตั้งค่า / ข้อมูลเข้า','รายการคำนวณ','ค้นหาหน้าตัด','Sensitivity / Live','Benchmark / ACI','ส่งออกรายงาน','คู่มือ'])
    def val(label,value,kind='ratio',minval=None,step=None,key=None):
        v=float(out(value,kind,u) or 0)
        d={'label':label+(f' ({unit(kind,u)})' if unit(kind,u) else ''),'value':v,'format':'%.6f','key':ep+(key or label),'step':float(step or (1 if kind=='ratio' else (0.1 if u=='US' else 1)))}
        if minval is not None:d['min_value']=float(out(minval,kind,u))
        return inp(st.number_input(**d),kind,u)
    def intv(label,value,minv=0,maxv=2000,step=1):
        return int(st.number_input(label,min_value=minv,max_value=maxv,value=int(value),step=step,key=ep+label))
    def optnum(label,value,kind='ratio'):
        return val(label,value or 0,kind,0,key=label) or None
    with t[1]:
        st.info('แก้ข้อมูลแล้วกดบันทึก/คำนวณหนึ่งครั้ง ระบบเก็บค่า SI ภายใน; การสลับหน่วยแปลงจากข้อมูลที่บันทึกแล้ว ไม่แปลงค่าที่ยังไม่กดบันทึก')
        with st.form(ep+'form'):
            name=st.text_input('ชื่อชิ้นส่วน / Project label',value=m.name,max_chars=70,key=ep+'name')
            c=st.columns(3)
            with c[0]:
                frame=st.selectbox('ระบบโครง',['auto','non-sway','sway'],index=['auto','non-sway','sway'].index(o['frame']),key=ep+'frame')
                q_all=st.checkbox('Q max จากทุก combination ที่เลือก',value=o['q_all'],key=ep+'qall',help='เมื่อไม่เลือก ใช้ Q screening ชุดแรงด้านข้างแบบโจทย์ 4 กลุ่มเดิม')
            with c[1]:
                kns=optnum('k NS override (0 = Jackson–Moreland)',o['kns']);ks=optnum('k S override (0 = Jackson–Moreland)',o['ks'])
            with c[2]:
                rm=st.selectbox('รัศมีไจเรชัน r',['0.3h','sqrt(I/A)'],index=['0.3h','sqrt(I/A)'].index(m.r_method),key=ep+'r')
                sm=st.selectbox('วิธี δs',['SigmaPc','Q'],index=['SigmaPc','Q'].index(m.sway_method),key=ep+'sm')
            with st.expander('วัสดุ · หน้าตัด · การจัดเหล็ก',expanded=True):
                c=st.columns(3)
                with c[0]:
                    b=val('b',m.b,'length',100);h=val('h ในระนาบดัด',m.h,'length',100)
                    fc=val("f′c",m.fc,'stress',17);fy=val('fy',m.fy,'stress',200);Es=val('Es',m.Es,'stress',100000)
                    ec=optnum('Ec override (0 = 4700√f′c)',o['ec'],'stress')
                with c[1]:
                    cat={**BARS_SI,**BARS_US};bar=st.selectbox('คลังเหล็ก DB / US #',['Current/custom']+list(cat),key=ep+'bar')
                    db=val('Ø เหล็กยืน (ถ้า Current/custom)',m.db,'length',1);area=optnum('พื้นที่ต่อเส้น (0 = πd²/4)',m.area_override,'area')
                    if bar!='Current/custom':db,area=cat[bar]
                    cover=val('Cover ถึงปลอก',m.cover,'length',0);tie=val('Ø ปลอก',m.tie,'length',1);agg=val('มวลรวม',m.agg,'length',1)
                    layer=optnum('d₀ override (0 = อัตโนมัติ)',m.layer_offset,'length')
                with c[2]:
                    layout=st.selectbox('การจัดเหล็ก',['two faces','perimeter'],index=int(o['layout'] is not None),key=ep+'layout')
                    bars=intv('จำนวนเหล็กรวม (เหล็ก 2 ด้าน)',m.bars,4,76,2)
                    nx=intv('เหล็กตามหน้ากว้าง nx (รวมมุม)',o['layout'][0] if o['layout'] else min(20,max(2,m.bars//2)),2,20)
                    ny=intv('เหล็กตามด้านลึก ny (รวมมุม)',o['layout'][1] if o['layout'] else 3,2,20)
                    st.caption('Perimeter: 2nx + 2(ny−2); ไม่ซ้ำมุม. ปลอกเดี่ยวเท่านั้น')
                    em=st.selectbox('วิธี EI',['a','b','c'],index=['a','b','c'].index(m.ei_method),key=ep+'ei')
                    ir=val('Ieff / Ig (วิธี c)',m.Ieff_ratio,'ratio',.001,step=.05)
                    trans=st.checkbox('มีแรงกระทำตามขวางกลางเสา (ต้องตรวจ envelope แยก)',value=m.transverse_load,key=ep+'trans')
            with st.expander('ความยาว · คาน · จุดต่อ',expanded=True):
                c=st.columns(3)
                with c[0]:
                    lc=val('lc ศูนย์กลางจุดต่อ',m.lc,'length',1);lu=val('lu ช่วงไม่ค้ำยัน',m.lu,'length',1)
                    upper=val('เสาต่อด้านบน (0=ไม่มี)',m.upper,'length',0);lower=val('เสาต่อด้านล่าง (0=ไม่มี)',m.lower,'length',0)
                with c[1]:
                    bb=val('คาน b',m.beam_b,'length',1);bh=val('คาน h',m.beam_h,'length',1);bl=val('ช่วงคาน',m.beam_L,'length',1)
                    nt=intv('จำนวนคานบน',m.beam_count_top,0,20);nb=intv('จำนวนคานล่าง',m.beam_count_bot,0,20)
                with c[2]:
                    pa=val('ψA (-1=คำนวณ)',m.psi_top_override if m.psi_top_override is not None else -1,'ratio',-1,step=.1)
                    pb=val('ψB (-1=คำนวณ)',m.psi_bot_override if m.psi_bot_override is not None else -1,'ratio',-1,step=.1)
                    st.caption('กรณีคาน/เสาต่อไม่เหมือนกัน ให้ใช้ ψ จากการคำนวณภายนอก')
            with st.expander('น้ำหนักบรรทุกและชุดแรง',expanded=True):
                st.caption('แรงอัดเป็นบวก · D/L ระดับใช้งาน, W ระดับกำลังตามโจทย์ · แก้ factor ตามมาตรฐานโครงการเอง')
                loads={}
                for label,load in [('D',m.D),('L',m.L),('W',m.W)]:
                    c=st.columns(3)
                    with c[0]:pp=val(label+' P',load.P,'force')
                    with c[1]:tt=val(label+' Mtop',load.top,'moment')
                    with c[2]:bt=val(label+' Mbot',load.bot,'moment')
                    loads[label]=Load(pp,tt,bt)
                # Data editor supports arbitrary combination rows, explicit names and coefficients.
                cases=st.data_editor(pd.DataFrame(o['combos'],columns=['Combination','D','L','W']),num_rows='dynamic',hide_index=True,key=ep+'combos',width='stretch',column_config={'Combination':st.column_config.TextColumn(required=True),'D':st.column_config.NumberColumn(required=True,format='%.4f'),'L':st.column_config.NumberColumn(required=True,format='%.4f'),'W':st.column_config.NumberColumn(required=True,format='%.4f')})
                st.caption('1–6 ชุดแรงต่อรายงาน; ต้องรวมทุกชุดแรงที่เกี่ยวข้องเอง ไม่มีการสร้างชุด E/S/R อัตโนมัติ')
            with st.expander('ข้อมูลทั้งชั้น · sustained load · การยืนยัน drift',expanded=True):
                c=st.columns(3)
                with c[0]:
                    nn=intv('จำนวนเสาทั้งชั้น',m.n,1,2000);PD=val('ΣPD',m.PD,'force',0);PL=val('ΣPL',m.PL,'force',0)
                with c[1]:
                    PW=val('ΣPW สุทธิ',m.PW,'force');V=val('Vus',m.V,'force',.0001);dr=val('Δo',m.drift,'length',0)
                    sum_pc=optnum('ΣPc จากโมเดลจริง (0 = n × Pc)',o['sum_pc'],'force')
                with c[2]:
                    sl=val('สัดส่วน L คงค้าง',m.sustained_L,'ratio',0,step=.05);bds=val('βds',m.beta_ds,'ratio',0,step=.05)
                    verified=st.checkbox('ยืนยันแรงและ Δo มาจากผลวิเคราะห์ที่ใช้กับข้อมูลชุดนี้',value=False,key=ep+'verified')
            submit=st.form_submit_button('บันทึก / คำนวณ',type='primary',width='stretch')
        if submit:
            try:
                new=replace(m,name=name,b=b,h=h,fc=fc,fy=fy,Es=Es,db=db,bars=2*nx+2*(ny-2) if layout=='perimeter' else bars,area_override=area,cover=cover,tie=tie,agg=agg,layer_offset=layer,ei_method=em,Ieff_ratio=ir,r_method=rm,sway_method=sm,transverse_load=trans,lc=lc,lu=lu,upper=upper,lower=lower,beam_b=bb,beam_h=bh,beam_L=bl,beam_count_top=nt,beam_count_bot=nb,psi_top_override=None if pa<0 else pa,psi_bot_override=None if pb<0 else pb,D=loads['D'],L=loads['L'],W=loads['W'],n=nn,PD=PD,PL=PL,PW=PW,V=V,drift=dr,sustained_L=sl,beta_ds=bds,drift_current=verified)
                newo=dict(layout=[nx,ny] if layout=='perimeter' else None,ec=ec,kns=kns,ks=ks,sum_pc=sum_pc,frame=frame,q_all=q_all,combos=[(str(row[0]),float(row[1]),float(row[2]),float(row[3])) for row in cases.itertuples(index=False,name=None)])
                validate_options(new,newo);set_project(new,newo);st.rerun()
            except Exception as ex:st.error(f'ข้อมูลไม่ถูกต้อง: {ex} · ยังใช้โมเดลก่อนหน้า')
    with t[0]:
        statusword=status(m,a)
        if statusword=='SCREENED PASS':st.success(statusword+' · '+m.name)
        elif statusword=='REVISE':st.error(statusword+' · '+m.name)
        else:st.warning(statusword+' · '+m.name)
        s,j,cl=a['section'],a['joint'],a['classification'];r=governing(a)
        cs=st.columns(4)
        cs[0].metric('Q max',n(cl['Q'],6));cs[1].metric('Frame','SWAY' if cl['sway'] else 'NON-SWAY');cs[2].metric('k·lu/r',n(r['lambda_']));cs[3].metric('Utilization',n(r['utilization']))
        cs=st.columns(4);cs[0].metric('φPn,max',disp(s['pmax'],'force',u));cs[1].metric('Mc',disp(r['Mc'],'moment',u));cs[2].metric('φMn',disp(r['phiMn'],'moment',u));cs[3].metric('Governing combination',r['case'])
        st.image(plot_png(m,a,u),width='stretch')
        st.dataframe(pd.DataFrame(result_rows(a,u)),hide_index=True,width='stretch')
        warn=sorted({x for r in a['results'] for x in r['blocking']+r['notes']})
        if warn:st.warning('\n\n'.join(warn))
    with t[2]:
        render_detailed(m,a,o,u,ep+'method_detail')
    with t[3]:
        st.markdown('### ค้นหาหน้าตัดแบบพารามิเตอร์')
        st.caption('ค้นหา b/h รอบค่าปัจจุบัน รักษารูปแบบการจัดเหล็กเดิม; ราคาเป็นสมมติฐานต่อเมตร ไม่รวมค่าปลอก/ค่าแรง')
        sizes=st.multiselect('ขนาดเหล็กที่ทดลอง',list(BARS_SI)+list(BARS_US),default=['DB20','DB25','DB28'],key=ep+'optbar')
        scale=st.multiselect('สัดส่วน b และ h เทียบปัจจุบัน',[.8,.9,1.,1.1,1.2,1.3,1.5],default=[.9,1,1.1,1.2],key=ep+'optgeom')
        c=st.columns(2);cc=c[0].number_input('คอนกรีต (บาท/m³)',min_value=0.,value=2500.,key=ep+'cc');cs=c[1].number_input('เหล็ก (บาท/kg)',min_value=0.,value=30.,key=ep+'cs')
        if o['sum_pc']:st.warning('มี ΣPc externally supplied: หากแก้รูปหน้าตัด ต้องหา ΣPc ใหม่ ผลค้นหาเดิมไม่สามารถรับรองได้')
        if st.button('ค้นหาหน้าตัดที่ผ่านการคัดกรอง',key=ep+'search'):
            candidates=[]
            for sc in scale:
                for bar in sizes:
                    dd,ar={**BARS_SI,**BARS_US}[bar];mm=replace(m,b=round(m.b*sc),h=round(m.h*sc),db=dd,area_override=ar,layer_offset=None,drift_current=False,sway_method='SigmaPc')
                    try:
                        aa=validate_options(mm,o);ss=aa['section'];r=governing(aa)
                        candidates.append((mm,aa,cc*(ss['A']-ss['As'])/1e6+cs*ss['As']*7850/1e6,bar))
                    except ValueError:continue
            st.session_state[ep+'candidates']=(repr((sizes,scale,cc,cs)),sorted(candidates,key=lambda x:(not x[1]['pass_'],x[2])))
        stored=st.session_state.get(ep+'candidates');candidates=stored[1] if stored and stored[0]==repr((sizes,scale,cc,cs)) else []
        if candidates:
            st.dataframe(pd.DataFrame([{'b':out(mm.b,'length',u),'h':out(mm.h,'length',u),'Bar':bar,'U':governing(aa)['utilization'],'THB/m':cost,'Screen':aa['pass_']} for mm,aa,cost,bar in candidates]),hide_index=True,width='stretch')
            valid=[x for x in candidates if x[1]['pass_']]
            if valid:
                i=st.selectbox('เลือก candidate',range(len(valid)),format_func=lambda i:f'{disp(valid[i][0].b,"length",u)} × {disp(valid[i][0].h,"length",u)} | {valid[i][3]} | {valid[i][2]:,.0f} ฿/m',key=ep+'candidate')
                if st.button('ใช้ candidate เป็นข้อมูลปัจจุบัน',key=ep+'use'):
                    set_project(valid[i][0],o);st.rerun()
            else:st.warning('ไม่พบแบบที่ผ่าน screening')
    with t[4]:
        st.markdown('### Sensitivity · lu และ f′c')
        parameter=st.radio('ตัวแปรศึกษา',['lu','fc'],horizontal=True,key=ep+'sens')
        rows=[]
        for scale in [.8,.9,1,1.1,1.2]:
            vv=getattr(m,parameter)*scale;mm=replace(m,**{parameter:vv},drift_current=False,sway_method='SigmaPc')
            try:
                aa=validate_options(mm,o);r=governing(aa)
                rows.append({'Value':out(vv,'length' if parameter=='lu' else 'stress',u),'U':r['utilization'],'Mc':out(r['Mc'],'moment',u),'Pc':out(r['Pc_local'],'force',u)})
            except ValueError:continue
        if rows:st.line_chart(pd.DataFrame(rows),x='Value',y='U');st.dataframe(pd.DataFrame(rows),hide_index=True)
        st.caption('ปรับตัวแปรอย่างเดียวเพื่อศึกษาแนวโน้ม; ต้องวิเคราะห์ drift และแรงใหม่ก่อนใช้จริง')
        if st.button('บันทึกฐานปัจจุบันสำหรับ Live test',key='pro_live'):st.session_state['pro_baseline']=(m,o)
        if 'pro_baseline' in st.session_state:
            bm,bo=st.session_state['pro_baseline'];ba=validate_options(bm,bo)
            baseline=dict(summary_rows(bm,ba,bo,u));current=dict(summary_rows(m,a,o,u))
            st.dataframe(pd.DataFrame([{'Metric':k,'Baseline':v,'Current':current[k]} for k,v in baseline.items()]),hide_index=True,width='stretch')
    with t[5]:
        st.markdown('### T1–T5 · Benchmark แยกจาก General workspace')
        tests=run_tests();st.metric('Assertions passed',f'{sum(t["pass_"] for t in tests)}/{len(tests)}')
        st.dataframe(pd.DataFrame(tests).astype(str),hide_index=True,width='stretch');st.caption('T4 คำนวณมืออิสระให้ใช้แท็บ T1–T5 ในโหมดงานกลุ่มเดิม')
        st.markdown('### ACI 318-19 vs 318-11 · สมการเปรียบเทียบเพื่อการเรียน')
        st.info('เครื่องคำนวณหลักใช้ ACI 318M-19 เท่านั้น; ไม่รับรองการออกแบบครบข้อกำหนด ACI 318-11')
        rr=[]
        for r in a['results']:
            old=capacity(m,a['section'],r['Pu'],legacy=True)
            rr.append({'Case':r['case'],'M1/M2 2019':r['ratio1'],'M1/M2 2011 (opposite sign)':-r['ratio1'],'φMn 2019 '+unit('moment',u):out(r['phiMn'],'moment',u),'φMn legacy strain rule '+unit('moment',u):out(old['M'],'moment',u) if old else None})
        st.dataframe(pd.DataFrame(rr),hide_index=True,width='stretch')
        st.caption('เปรียบเทียบ sign convention และ strain transition เท่านั้น ใช้ Pu เดียวกัน ไม่ใช่ code check 318-11 ครบถ้วน')
    with t[6]:render_exports(m,a,o,u)
    with t[7]:
        st.markdown('### วิธีใช้งาน V4')
        from pathlib import Path
        st.download_button('ดาวน์โหลดคู่มือ V4 ภาษาไทย',Path(__file__).with_name('V4_GUIDE_TH.md').read_bytes(),'V4_GUIDE_TH.md','text/markdown',key='pro_guide')
        st.markdown('1. เลือกโจทย์/งานใหม่ใน Sidebar และกดโหลด\n2. เลือก SI หรือ US\n3. กรอกวัสดุ หน้าตัด เหล็กสองด้านหรือรอบหน้าตัด ความยาว จุดต่อ แรงและ combination\n4. ยืนยัน drift เมื่อมีผลวิเคราะห์จริง แล้วกดบันทึก/คำนวณ\n5. ดู P–M และรายการคำนวณ; ถ้าขยายหน้าตัดต้องตรวจ drift ใหม่\n6. ส่งออกรายงาน: PDF 2 หน้า หรือ Word/HTML รายละเอียด, Excel/CSV, JSON, PNG\n7. เก็บ JSON ก่อนปิดโปรแกรม')
        st.warning('ขอบเขต: ไม่รองรับหน้าตัดวงกลม/spiral, biaxial, shear, seismic, tie spacing/crosstie, frame FEA หรือการรับรองแบบจริง; US เป็นการแปลงหน่วยของสมการ SI ไม่ใช่ code US อิสระ')
