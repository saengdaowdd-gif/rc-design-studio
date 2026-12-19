"""V4.1 presentation layer: compact bilingual two-page PDF, Thai detailed Word and HTML."""
from io import BytesIO
from pathlib import Path
from datetime import date
import re, html, base64
from PIL import Image,ImageDraw,ImageFont,features
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reports import Page,L,R,WIDTH,PW,PH,NAVY,INK,TEAL,MUTED,RED,GREEN,AMBER,LINE
from report_detail import *
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.section import WD_ORIENT

ASSETS=Path(__file__).with_name('assets')
THAI=re.compile(r'([\u0e00-\u0e7f]+)')
def _is_thai(s):return bool(THAI.search(s))
class ThaiPage(Page):
    """Thai labels/names are shaped with Pillow and embedded as high-res transparent text images.
    Numeric/math-only text is retained as ordinary searchable PDF text. Font files are bundled."""
    def text(self,x,y,s,size=9,bold=False,color=INK,align='left',maxw=None):
        s=str(s)
        if not _is_thai(s):return super().text(x,y,s,size,bold,color,align,maxw)
        scale=4
        def parts(text,sz):
            fs={}
            for t in ('th','latin'):
                name=('NotoSansThai-Bold.ttf' if bold else 'NotoSansThai-Regular.ttf') if t=='th' else ('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')
                fs[t]=ImageFont.truetype(str(ASSETS/name),max(1,round(sz*scale)),layout_engine=ImageFont.Layout.RAQM if features.check('raqm') else ImageFont.Layout.BASIC)
            runs=[(v,fs['th' if _is_thai(v) else 'latin']) for v in THAI.split(text) if v]
            return runs,sum(f.getlength(v) for v,f in runs)
        runs,w=parts(s,size)
        if maxw:
            while w/scale>maxw and size>6:
                size-=.25;runs,w=parts(s,size)
            if w/scale>maxw:
                while s and w/scale>maxw:
                    s=s[:-1];runs,w=parts(s+'…',size)
        # use common baseline for mixed runs. Generous vertical allowance for Thai tone marks.
        h=int(size*scale*2.35)+4; baseline=int(size*scale*1.35)
        img=Image.new('RGBA',(max(2,int(w)+4),h),(0,0,0,0));d=ImageDraw.Draw(img)
        xp=1
        for txt,font in runs:
            d.text((xp,baseline),txt,font=font,fill=color,anchor='ls');xp+=font.getlength(txt)
        ww=img.width/scale;hh=img.height/scale
        xx=x if align=='left' else x-ww/2 if align=='center' else x-ww
        self.c.drawImage(ImageReader(img),xx,PH-y-(h-baseline)/scale,width=ww,height=hh,mask='auto')
    def band(self,num,title,y):
        self.rect(L,y,WIDTH,21,'#EAF1F3',r=3)
        self.rect(L,y,4,21,TEAL)
        self.text(L+10,y+14,num+'  '+title,10,True,NAVY,maxw=WIDTH-20)
    def pagehead(self,page,subtitle,u):
        self.rect(0,0,PW,65,NAVY)
        self.text(L,28,'RC DESIGN STUDIO  /  V4.1',17,True,'#FFFFFF')
        self.text(L,49,subtitle,11,True,'#D0EBE9',maxw=WIDTH)
        self.line(L,PH-30,R,PH-30)
        self.text(L,PH-17,'ACI 318M-19 · '+u+' · EDUCATIONAL SCREENING',7.1,color=MUTED)
        self.text(R,PH-17,f'{page}/2',8,True,NAVY,align='right')

def compact_pdf(m,a,o,u,project,author,chart):
    buf=BytesIO();c=canvas.Canvas(buf,pagesize=A4,pageCompression=1)
    c.setTitle('RC Design Studio V4.1 — A4 design summary')
    p=ThaiPage(c);p.pagehead(1,'สรุปผลการออกแบบเสาชะลูด / DESIGN SUMMARY',u)
    s,j,cl=a['section'],a['joint'],a['classification'];r,bad,rmax=governing_and_flags(a)
    q=lambda v,k:fmt(v,k,u,3)
    p.text(L,82,'โครงการ: '+project,10,True,NAVY,maxw=WIDTH*.69)
    p.text(R,82,str(date.today()),8,color=MUTED,align='right')
    p.text(L,98,'ผู้จัดทำ: '+(author or '—')+'   |   ชิ้นส่วน: '+m.name,8.8,maxw=WIDTH)
    st=status(m,a);col=GREEN if st=='SCREENED PASS' else RED if st=='REVISE' else AMBER
    p.rect(L,110,WIDTH,27,'#E2F4EA' if st=='SCREENED PASS' else '#FFF1DE',r=5)
    p.text(L+9,127,result_status(m,a)+'  |  '+f'{m.bars} × Ø{q(m.db,"length")}',11,True,col,maxw=WIDTH-18)
    p.band('01','หน้าตัดที่รายงานและตัวแปรควบคุม',145)
    pairs=[
      ['Section',f'{n(out(m.b,"length",u))} × {q(m.h,"length")}','Rebar',f'{m.bars} × Ø{q(m.db,"length")}'],
      ['f′c / fy',q(m.fc,'stress')+' / '+q(m.fy,'stress'),'Cover / tie',q(m.cover,'length')+' / '+q(m.tie,'length')],
      ['lu / lc',q(m.lu,'length')+' / '+q(m.lc,'length'),'As / ρg',q(s['As'],'area')+' / '+n(s['rho']*100)+'%'],
      ['ψA / ψB',n(j['psiA'])+' / '+n(j['psiB']),'k NS / S',n(j['kns'])+' / '+n(j['ks'])],
      ['Q ref. max',n(cl['Q'],6),'Frame','SWAY' if cl['sway'] else 'NON-SWAY'],
      ['Control (U)',r['case'],'klu/r / limit',n(r['lambda_'])+' / '+n(r['limit'])],
      ['Pu / φPn,max',q(r['Pu'],'force')+' / '+q(s['pmax'],'force'),'Mc / φMn',q(r['Mc'],'moment')+' / '+q(r['phiMn'],'moment')],
      ['U / max R',n(r['utilization'])+' / '+n(rmax),'δs / δns',n(r['delta_s'])+' / '+n(r['delta_ns'])]]
    y=p.table(170,['Parameter','Value','Parameter','Value'],pairs,[82,WIDTH/2-82,82,WIDTH/2-82],rowh=16,fontsize=8)
    p.band('02','ตรวจรายละเอียดเหล็กและดริฟต์',y+8)
    tests=detail_checks(m,a,u)[:4]
    rows=[[x[0],x[1],x[2],x[3]] for x in tests]
    y=p.table(y+33,['รายการตรวจ','เกณฑ์','ค่าที่ได้','ผล'],rows,[WIDTH*.33,WIDTH*.24,WIDTH*.23,WIDTH*.2],rowh=16,fontsize=8,colors=[GREEN if x[3] in ('ผ่าน*','ข้อมูลยืนยัน') else AMBER if 'ตรวจ' in x[3] else RED for x in tests])
    p.band('03','แรงที่ใช้และ P–M interaction diagram',y+8)
    loads=input_tables(m,a,o,u)[3][2]
    lr=[list(x[:4]) for x in loads]
    y=p.table(y+33,['Load','P','Mtop','Mbot'],lr,[WIDTH*.25]*4,rowh=15,fontsize=8)
    # Preserve readable sectional and P–M drawings. Numeric labels map to page 2.
    ch=PH-74-y-8
    c.drawImage(ImageReader(BytesIO(chart)),L,PH-(y+8)-ch,width=WIDTH,height=ch,preserveAspectRatio=True,anchor='c',mask='auto')
    p.text(L,PH-48,'จุดหมายเลขตรงกับชุดแรงหน้า 2; สีเขียว = ผ่านการคัดกรอง สีแดง = ต้องตรวจแก้',8,color=MUTED,maxw=WIDTH)
    c.showPage()
    p=ThaiPage(c);p.pagehead(2,'ตารางผลทุกชุดแรงและรายการตรวจ / CHECKS',u)
    p.band('04','ความชะลูดและเสถียรภาพ',81)
    tables=combo_tables(a,u)
    # Combo ID, keep complete name with width; EI uses kN·m² rather than N·mm²
    rows=[]
    for rr in a['results']:
        ii=a['results'].index(rr)+1
        ei=n(rr['EI_ns']/1e9,2) if u=='SI' else n(out(rr['EI_ns'],'ei',u),2)
        rows.append([ii,rr['case'],n(out(rr['Pu'],'force',u),1),n(rr['Q'],5),n(rr['lambda_'],2)+'/'+n(rr['limit'],1),n(rr['beta_dns'],3),ei,n(out(rr['Pc_local'],'force',u),1),n(rr['Cm'],3)])
    widths=[19,110,65,56,65,50,58,66,WIDTH-489]
    y=p.table(106,['#','Combination','Pu','Q','klu/r / lim','βdns','EI','Pc','Cm'],rows,widths,rowh=18,fontsize=8)
    p.text(L,y+12,f'Pu, Pc: {unit("force",u)}; EI: {"kN·m²" if u=="SI" else "kip·ft²"}; Q ref. max: '+q_source(o),7.5,color=MUTED,maxw=WIDTH)
    p.band('05','กำลังหน้าตัดและอัตราส่วนตรวจสอบ',y+22)
    rows=[]
    for i,rr in enumerate(a['results'],1):
        rows.append([i,rr['case'],n(rr['delta_s'],3),n(rr['delta_ns'],3),n(out(rr['Mc'],'moment',u),2),n(out(rr['phiMn'],'moment',u),2),n(rr['utilization'],3),n(rr['ratio14'],3),case_status(rr)])
    widths=[19,110,44,47,83,83,49,49,WIDTH-484]
    y=p.table(y+47,['#','Combination','δs','δns','Mc','φMn','U','R','ผล'],rows,widths,rowh=18,fontsize=8,colors=[GREEN if x['pass_'] else RED for x in a['results']])
    p.text(L,y+12,f'Mc, φMn: {unit("moment",u)}; U ≤ 1; R ≤ 1.4 เมื่อเข้าเงื่อนไขที่ตรวจ',7.7,color=MUTED,maxw=WIDTH)
    p.band('06','รายการคำนวณชุดแรงควบคุม: '+r['case'],y+22)
    # compact substitutions in SI deliberately, corresponding to engine
    _,d,l,w=next(x for x in o['combos'] if x[0]==r['case'])
    calc=[
      ['Pu = ΣγPi',f'{n(d)}×{n(m.D.P)} + {n(l)}×{n(m.L.P)} + ({n(w)})×{n(m.W.P)} = {n(r["Pu"])} kN'],
      ['Q = ΣPu Δo / (Vus lc)',f'{n(r["storyPu"])}×{n(m.drift)}/({n(m.V)}×{n(m.lc)}) = {n(r["Q"],6)}'],
      ['λ = k lu/r',f'{n(j["ks"] if cl["sway"] else j["kns"])}×{n(m.lu)}/{n(s["r"])} = {n(r["lambda_"])}; limit {n(r["limit"])}'],
      ['EI (local) / βdns',f'{n(r["EI_ns"]/1e9)} kN·m²; βdns={n(r["beta_dns"])}; method {m.ei_method}'],
      ['Pc = π²EI/(k_local lu)²',f'k_local={n(r["local_k"])}; EI={n(r["EI_ns"]/1e9)} kN·m²; Pc={n(r["Pc_local"])} kN'],
      ['δs (story) / ΣPc',f'δs={n(r["delta_s"])}; ΣPc={n(r["sumPc"])} kN; Q-method={n(r["delta_s_Q"])}; P-method={n(r["delta_s_P"])}'],
      ['δns = Cm/(1−Pu/0.75Pc) ≥ 1',f'Cm={n(r["Cm"])}; denominator={n(r["den_ns"])}; δns={n(r["delta_ns"])}'],
      ['Mc = δns max(M2,Mmin)',f'{n(r["delta_ns"])}×max({n(r["M2"])},{n(r["Mmin"])}) = {n(r["Mc"])} kN·m'],
      ['φPn,max = 0.80 × 0.65Po',f'0.80×0.65×{n(s["Po"])} = {n(s["pmax"])} kN'],
      ['U = Mc/φMn',f'{n(r["Mc"])}/{n(r["phiMn"])} = {n(r["utilization"])}']]
    y=p.table(y+47,['สมการหลัก (SI)','แทนค่า / ผล'],calc,[WIDTH*.43,WIDTH*.57],rowh=16,fontsize=7.7)
    p.band('07','สถานะ ข้อควรระวัง และผู้ตรวจ',y+8)
    yy=y+42
    p.text(L,yy,'ผลรวม: '+result_status(m,a)+'   |   '+('ชุดแรงที่ต้องตรวจแก้: '+', '.join(bad) if bad else 'ทุกชุดแรงผ่านรายการคัดกรอง'),9,True,col,maxw=WIDTH);yy+=15
    # count full reasons and show first critical flags; detailed outputs include all.
    problems=list(dict.fromkeys(x for rr in a['results'] for x in rr['blocking']+rr['notes']))
    if problems:
        p.text(L,yy,'ประเด็น: '+thai_note(problems[0])+(f' (+{len(problems)-1} รายการในรายงานละเอียด)' if len(problems)>1 else ''),8,color=RED if bad else AMBER,maxw=WIDTH);yy+=14
    p.text(L,yy,'R ใช้ max(|Mtop,1|,|Mbot,1|); Q/ดริฟต์และสมมติฐานต้องยืนยัน; ไม่ใช่การรับรองแบบก่อสร้าง',7.6,color=MUTED,maxw=WIDTH);yy+=14
    p.text(L,yy,'อ้างอิง ACI 318M-19 §§6.2.5, 6.6.4, 21.2.2, 22.2, 22.4; ดูสมการ/ข้อจำกัดเต็มใน Word และ HTML',7.6,color=MUTED,maxw=WIDTH);yy+=17
    if yy<PH-49:
        p.text(L,yy,'ผู้คำนวณ ..........................................',8,color=INK)
        p.text(R,yy,'ผู้ตรวจสอบ ..........................................',8,color=INK,align='right')
    c.showPage();c.save()
    return buf.getvalue()

def report_blocks(m,a,o,u,all_steps=False):
    blocks=[('สรุปผลการออกแบบ',['รายการ','ผล'],summary_table(m,a,o,u)),
            ('ตรวจรายละเอียดและเงื่อนไข',['รายการ','เกณฑ์','ค่าที่ได้','ผล','อ้างอิง'],detail_checks(m,a,u))]
    blocks+=input_tables(m,a,o,u)
    blocks+=combo_tables(a,u)
    return blocks
def html_detail(m,a,o,u,project,author,chart,all_steps=False):
    esc=lambda v:html.escape(str(v) if v is not None else 'N/A')
    def table(title,headers,rows):
        cells=''.join('<tr>'+''.join('<td>'+esc(v)+'</td>' for v in row)+'</tr>' for row in rows)
        return '<section><h2>'+esc(title)+'</h2><div class="tablewrap"><table><thead><tr>'+''.join('<th>'+esc(h)+'</th>' for h in headers)+'</tr></thead><tbody>'+cells+'</tbody></table></div></section>'
    blocks=report_blocks(m,a,o,u,all_steps)
    body=''.join(table(*x) for x in blocks[:2])
    body+='<section><h2>หน้าตัดและ P–M interaction diagram</h2><img alt="P–M และหน้าตัด" src="data:image/png;base64,'+base64.b64encode(chart).decode()+'"><p class="sub">จุดหมายเลขตรงกับตารางชุดแรง; สีแดงเป็นชุดแรงที่ต้องตรวจแก้ ไม่ใช่ข้อบ่งชี้กำลัง P–M อย่างเดียว</p></section>'
    body+=''.join(table(*x) for x in blocks[2:])
    for r in a['results'] if all_steps else [governing(a)]:
        body+='<h2 class="calc">รายการคำนวณ — '+esc(r['case'])+'</h2>'+''.join(table(*x) for x in calc_tables(m,a,o,r,u))
    body+='<section><h2>สมมติฐาน ข้อจำกัด และแหล่งอ้างอิง</h2><ul>'+''.join('<li>'+esc(v)+'</li>' for v in assumptions(m,a,o))+'</ul><ul>'+''.join('<li><a href="'+esc(url)+'">'+esc(title)+'</a></li>' for title,url in REFS)+'</ul><p>ผู้คำนวณ ............................................. ผู้ตรวจสอบ .............................................</p></section>'
    css='''body{font:15px/1.65 "Noto Sans Thai",Tahoma,Arial,sans-serif;background:#eef3f4;color:#203845;margin:0}main{max-width:1350px;margin:0 auto;padding:26px}header{background:#19384b;color:white;padding:24px 30px;border-radius:12px}header h1{font-size:26px;margin:0}header p{margin:4px 0;color:#cedfea}.notice{background:#e0f2ed;color:#174c45;padding:12px 18px;border-left:5px solid #168577;border-radius:6px;margin:18px 0}section{background:#fff;border:1px solid #d1dfe3;border-radius:10px;margin-bottom:15px;padding:16px 20px}h2{font-size:18px;margin:0 0 10px;color:#19384b;border-bottom:2px solid #087e85;padding-bottom:6px}.calc{background:#19384b;color:white;padding:12px;border-radius:6px}.tablewrap{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:13px}td,th{padding:8px 10px;border-bottom:1px solid #dae3e7;text-align:left;vertical-align:top}th{background:#e5eef1;color:#19384b}tr:nth-child(even){background:#f7fafb}img{max-width:950px;width:100%;height:auto}.sub{font-size:12px;color:#596f78}button{padding:10px 16px;background:#087e85;color:#fff;border:0;border-radius:6px;cursor:pointer;margin:10px 0}a{color:#087e85}@media print{body{background:white}main{padding:0}section{border:0;padding:8px 0}button{display:none}tr{break-inside:avoid}h2{break-after:avoid}.tablewrap{overflow:visible}table{font-size:9px}}'''
    return ('<!DOCTYPE html><html lang="th"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>RC Studio V4.1 รายงานละเอียด</title><style>'+css+'</style><main><header><h1>รายการคำนวณออกแบบเสาชะลูด</h1><p>RC Design Studio V4.1 • Moment Magnification • ACI 318M-19 ('+u+')</p><p>โครงการ: '+esc(project)+' | ผู้จัดทำ: '+esc(author or '—')+' | '+str(date.today())+'</p></header><button onclick="window.print()">พิมพ์รายงานละเอียด (ไม่จำกัดหน้า)</button><div class="notice"><strong>'+esc(result_status(m,a))+'</strong><br>'+esc(SCOPE)+'</div>'+body+'</main></html>').encode('utf-8')

def word_detail(m,a,o,u,project,author,chart,all_steps=False):
    doc=Document();sec=doc.sections[0];sec.orientation=WD_ORIENT.LANDSCAPE;sec.page_height=Cm(21);sec.page_width=Cm(29.7)
    sec.top_margin=sec.bottom_margin=Cm(1.45);sec.left_margin=sec.right_margin=Cm(1.6)
    for style in ['Normal','Title','Heading 1','Heading 2']:
        s=doc.styles[style];s.font.name='Arial';s.font.size=Pt(10 if style=='Normal' else 17 if style=='Title' else 12)
        s.font.color.rgb=RGBColor.from_string('19384B')
        rf=s.element.get_or_add_rPr().rFonts
        if rf is not None:rf.set(qn('w:cs'),'Tahoma');rf.set(qn('w:eastAsia'),'Tahoma')
        s.paragraph_format.space_after=Pt(4)
    sec.header.paragraphs[0].text='RC DESIGN STUDIO V4.1 — ACI 318M-19 — EDUCATIONAL SCREENING'
    doc.add_heading('รายการคำนวณออกแบบเสาชะลูด (Moment Magnification)',0)
    doc.add_paragraph(f'โครงการ: {project}    ผู้จัดทำ: {author or "—"}    วันที่: {date.today()}    หน่วย: {u}')
    doc.add_paragraph(result_status(m,a)+' — '+SCOPE)
    def table(title,headers,rows):
        doc.add_heading(title,1);t=doc.add_table(rows=1,cols=len(headers));t.style='Table Grid';t.autofit=False
        if len(headers)==5 and headers[0]=='รายการ': proportions=[.15,.23,.31,.13,.18]
        elif len(headers)==2:proportions=[.4,.6]
        elif len(headers)==11:proportions=[.035,.20,.085,.075,.075,.075,.075,.07,.095,.105,.11]
        elif len(headers)==10:proportions=[.035,.22,.075,.075,.105,.105,.105,.09,.08,.11]
        else:proportions=[1/len(headers)]*len(headers)
        tot=sum(proportions)
        for col,frac in zip(t.columns,proportions):col.width=Cm(26.5*frac/tot)
        def put(c,v,header=False):
            c.text=str(v) if v is not None else 'N/A'
            for p in c.paragraphs:
                p.paragraph_format.space_after=Pt(3);p.paragraph_format.space_before=Pt(2)
                for run in p.runs:
                    run.font.name='Arial';run.font.size=Pt(9 if len(headers)>6 else 10)
                    run._element.get_or_add_rPr().rFonts.set(qn('w:cs'),'Tahoma')
                    if header:run.bold=True;run.font.color.rgb=RGBColor.from_string('FFFFFF')
            if header:
                sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'19384B');c._tc.get_or_add_tcPr().append(sh)
        for i,(c,h) in enumerate(zip(t.rows[0].cells,headers)):
            c.width=Cm(26.5*proportions[i]/tot);put(c,h,True)
        t.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
        for row in rows:
            tr=t.add_row();tr._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
            for i,(c,v) in enumerate(zip(tr.cells,row)):
                c.width=Cm(26.5*proportions[i]/tot);put(c,v)
    blocks=report_blocks(m,a,o,u,all_steps)
    for block in blocks[:2]:table(*block)
    doc.add_page_break();doc.add_heading('หน้าตัดและ P–M interaction diagram',1);doc.add_picture(BytesIO(chart),width=Cm(24))
    doc.add_paragraph('หมายเลขบนกราฟตรงกับตารางชุดแรง; สีแดงหมายถึงต้องตรวจแก้ตามเงื่อนไขคัดกรอง')
    for block in blocks[2:]:table(*block)
    for r in a['results'] if all_steps else [governing(a)]:
        doc.add_page_break();doc.add_heading('รายการคำนวณชุดแรง: '+r['case'],1)
        for block in calc_tables(m,a,o,r,u):table(*block)
    doc.add_heading('สมมติฐาน ข้อจำกัด และแหล่งอ้างอิง',1)
    for v in assumptions(m,a,o):doc.add_paragraph(v,style='List Bullet')
    for title,url in REFS:doc.add_paragraph(title+' — '+url)
    doc.add_paragraph('ผู้คำนวณ .............................................    ผู้ตรวจสอบ .............................................')
    buf=BytesIO();doc.save(buf);return buf.getvalue()
