"""Portable application export formats. All numerical reports are snapshots of the saved model."""
from io import BytesIO,StringIO
from datetime import date
import csv,html,base64
from math import pi
from core import interaction,pm_point
from pro_model import *
from reports import Page,L,R,WIDTH,PW,PH,NAVY,INK,TEAL,MUTED,RED,GREEN,AMBER
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.patches import Rectangle,Circle
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.utils import get_column_letter

LIMIT='Educational screening only; not construction approval. Rectangular tied column, uniaxial bending, normal-weight concrete. Verify combinations, first-order analysis, drift, ties/crossties/spacing, shear, biaxial and seismic detailing independently.'
def plot_png(m,a,u):
    s=a['section']; fig=Figure(figsize=(10,4.5),dpi=160,layout='constrained',facecolor='white')
    ax=fig.add_subplot(121); sec=fig.add_subplot(122)
    pts=interaction(m,s,500)
    ys=[out(p,'force',u) for p,_ in pts]; xs=[out(v,'moment',u) for _,v in pts]
    ax.plot(xs,ys,color='#087e85',lw=2.2,label='Design φP–φM')
    ax.plot([-x for x in xs],ys,color='#087e85',lw=2.2)
    nominal=[(-m.fy*s['As']/1000,0.)]
    for i in range(400):
        pt=pm_point(m,s,m.h*10**(-3+5*i/399))
        nominal.append((pt['Pn'],abs(pt['Mn'])))
    nominal.append((s['Po'],0.))
    nominal.sort()
    ax.plot([out(v,'moment',u) for _,v in nominal],[out(p,'force',u) for p,_ in nominal],color='#8a9aa1',ls='--',lw=1.2,label='Nominal P–M')
    ax.plot([-out(v,'moment',u) for _,v in nominal],[out(p,'force',u) for p,_ in nominal],color='#8a9aa1',ls='--',lw=1.2)
    # show actual demand, including cases that fail or lie outside curve.
    for i,r in enumerate(a['results']):
        if r['Mc'] is not None:
            x,y=out(r['Mc'],'moment',u),out(r['Pu'],'force',u)
            ax.scatter(x,y,s=25,color='#2c8057' if r['pass_'] else '#c04343',zorder=3)
            ax.annotate(str(i+1),(x,y),xytext=(4,4),textcoords='offset points',fontsize=7)
    ax.axhline(0,color='#9bacb5',lw=.6);ax.axvline(0,color='#9bacb5',lw=.6);ax.grid(alpha=.2)
    ax.set_xlabel(f'M ({unit("moment",u)})');ax.set_ylabel(f'P ({unit("force",u)})');ax.set_title('P–M interaction',loc='left',fontweight='bold',fontsize=12);ax.legend(fontsize=8)
    # symmetric section; demand points are magnitude on positive M branch
    sec.add_patch(Rectangle((0,0),m.b,m.h,facecolor='#e6edf0',edgecolor='#41596a',linewidth=1.4))
    sec.add_patch(Rectangle((m.cover,m.cover),m.b-2*m.cover,m.h-2*m.cover,fill=False,edgecolor='#7f909b',linestyle='--'))
    for x,y in section_points(m,s):sec.add_patch(Circle((x,m.h-y),m.db/2,facecolor='#153e49',edgecolor='white',linewidth=.35))
    lim=max(m.b,m.h)*.1;sec.set_xlim(-lim,m.b+lim);sec.set_ylim(-lim,m.h+lim);sec.set_aspect('equal');sec.axis('off')
    sec.set_title(f'{m.bars} bars · {n(out(m.b,"length",u),2)} × {n(out(m.h,"length",u),2)} {unit("length",u)}',fontweight='bold',fontsize=12)
    sec.text(m.b/2,-lim*.45,'Compression face at top for positive M',ha='center',fontsize=7)
    buf=BytesIO();FigureCanvasAgg(fig).print_png(buf);return buf.getvalue()
def csv_bytes(rows):
    if not rows:return b''
    b=StringIO();w=csv.DictWriter(b,fieldnames=list(rows[0]))
    w.writeheader()
    for row in rows:
        w.writerow({k:("'"+v if isinstance(v,str) and v[:1] in ('=','+','-','@','\t','\r') else v) for k,v in row.items()})
    return b.getvalue().encode('utf-8-sig')
def load_rows(m,u):
    return [{'Load':label,f'P ({unit("force",u)})':out(v.P,"force",u),f'Mtop ({unit("moment",u)})':out(v.top,"moment",u),f'Mbot ({unit("moment",u)})':out(v.bot,"moment",u)} for label,v in [('D',m.D),('L',m.L),('W +X',m.W)]]
def pdf_summary(m,a,o,u,project,author,chart):
    b=BytesIO();c=canvas.Canvas(b,pagesize=A4,pageCompression=1)
    c.setTitle('RC Design Studio V4 | two-page summary')
    p=Page(c)
    english=lambda s:''.join(ch if ord(ch)<128 else '?' for ch in s)
    p.header('RC Design Studio V4','Design summary · ACI 318M-19 educational engine · '+u,1,2,'V4')
    p.text(L,98,english(project)[:65]+'  /  '+english(author)[:45],11,True,NAVY,maxw=WIDTH)
    p.text(L,114,str(date.today())+'  |  '+english(m.name),8,color=MUTED,maxw=WIDTH)
    st=status(m,a);p.rect(L,125,WIDTH,29,'#E3F4ED' if st=='SCREENED PASS' else '#FFF0D9',r=5);p.text(L+10,144,st,12,True,GREEN if st=='SCREENED PASS' else RED)
    sm=summary_rows(m,a,o,u)
    # All key values in paired two-column blocks, including material and Q.
    compact=sm[1:6]+sm[7:15]+sm[15:24]
    pairs=[]
    for i in range(0,len(compact),2):
        left=compact[i];right=compact[i+1] if i+1<len(compact) else ('','')
        pairs.append([*left,*right])
    y=p.table(165,['Parameter','Value','Parameter','Value'],pairs,[99,167,99,WIDTH-365],rowh=17,fontsize=7.5)
    p.heading(y+24,'01','Section and P–M interaction')
    c.drawImage(ImageReader(BytesIO(chart)),L,PH-(y+39)-221,width=WIDTH,height=221,preserveAspectRatio=True,anchor='c',mask='auto')
    p.paragraph(L,y+275,'Demand points numbered by load combination on page 2. Only the specified axis is analyzed; not a biaxial check.',size=8,lines=2)
    p.paragraph(L,PH-70,LIMIT,size=7.1,lines=3)
    c.showPage();p=Page(c);p.header('Checks and combinations','ACI 318M-19 educational engine · '+u,2,2,'V4')
    rows=[]
    for i,r in enumerate(a['results'],1):
        rows.append([f'{i} {r["case"]}',n(out(r['Pu'],'force',u),1),n(r['lambda_'],2),n(r['Q'],5),n(out(r['EI_ns'],'ei',u),1),n(out(r['Pc_local'],'force',u),1),n(r['delta_s'],3),n(r['delta_ns'],3)])
    p.heading(103,'02','Slenderness and magnification')
    y=p.table(115,['Combination',f'Pu {unit("force",u)}','klu/r','Q','EI*',f'Pc {unit("force",u)}','δs','δns'],rows,[124,62,55,57,66,62,53,WIDTH-479],rowh=23,fontsize=7.7)
    p.text(L,y+14,f'* EI in {unit("ei",u)}.',8,color=MUTED)
    p.heading(y+38,'03','Demand versus capacity')
    rows=[]
    for i,r in enumerate(a['results'],1):
        rows.append([f'{i} {r["case"]}',n(out(r['Mc'],'moment',u),2),n(out(r['phiMn'],'moment',u),2),n(r['utilization'],3),n(r['ratio14'],3),'PASS*' if r['pass_'] else 'REVISE'])
    y=p.table(y+50,['Combination',f'Mc {unit("moment",u)}',f'φMn {unit("moment",u)}','U','R','Check'],rows,[146,89,89,60,60,WIDTH-444],rowh=23,fontsize=8,colors=[GREEN if r['pass_'] else RED for r in a['results']])
    p.heading(y+25,'04','Key assumptions and flags')
    s=a['section'];flags=[f'Rebar arrangement: {"perimeter" if o.get("layout") else "two faces"}; steel ratio {n(s["rho"]*100)}%; tie check {"pass" if s["tie_pass"] else "fail"}.',
    f'Drift confirmed: {"yes" if m.drift_current else "NO"}; frame setting {o.get("frame","assignment")}; EI method {m.ei_method}; sumPc {"user supplied" if o.get("sum_pc") else "n × Pc of current column"}.']
    flags.append("Q reference: all selected combinations." if o.get("q_all") else "Q reference: assignment lateral combinations.")
    problems=sorted({q for r in a['results'] for q in r['blocking']+r['notes']})
    flags+=problems[:5]
    yy=y+42
    for flag in flags:
        p.paragraph(L,yy,flag,size=8,lines=2);yy+=23
        if yy>PH-95:break
    p.paragraph(L,PH-69,'* Screening only. See HTML/Word detail and JSON for all inputs and warnings. '+LIMIT,size=7.2,lines=3)
    c.showPage();c.save();return b.getvalue()
def html_report(m,a,o,u,project,author,chart,all_steps=False):
    esc=html.escape
    def cell(v):return esc(n(v) if isinstance(v,(int,float)) else ('' if v is None else str(v)))
    def table(headers,rows):return '<table><thead><tr>'+''.join('<th>'+cell(x)+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+cell(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table>'
    rr=result_rows(a,u);cols=list(rr[0]);basic=summary_rows(m,a,o,u)
    sr=[r for r in a['results']] if all_steps else [governing(a)]
    steps=''.join('<h3>'+esc(r['case'])+'</h3>'+table(['Step','Formula','Actual result'],trace_rows(m,a,o,r,u)) for r in sr)
    return ('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>RC Design Studio V4 report</title><style>body{font:15px Arial,sans-serif;color:#233e4b;max-width:1150px;margin:auto;padding:24px;background:#f4f7f8}main{background:white;padding:24px;border-radius:12px}h1,h2{color:#17384b}h1{font-size:27px}h2{border-bottom:2px solid #087e85;padding-bottom:6px}table{border-collapse:collapse;width:100%;font-size:12px;margin:12px 0}th{background:#19384b;color:white;text-align:left}td,th{padding:8px;border-bottom:1px solid #d5e0e5}tr:nth-child(even){background:#f1f6f7}.scroll{overflow:auto}img{width:100%;max-width:900px}.notice{padding:14px;background:#e7f1f4;border-left:4px solid #087e85}@media print{body{background:white;padding:0}main{padding:0}table{font-size:9px}tr{break-inside:avoid}.scroll{overflow:visible}h2{break-after:avoid}button{display:none}}</style><main><button onclick="print()">Print / Save PDF (detailed)</button><h1>RC Design Studio V4 — Design report</h1><p>'+esc(project)+' · '+esc(author)+' · '+str(date.today())+' · '+u+'</p><p class="notice">'+esc(status(m,a))+' — ACI 318M-19 educational engine · '+esc(LIMIT)+'</p><h2>Design summary</h2>'+table(['Parameter','Value'],basic)+'<h2>Loads</h2>'+table(list(load_rows(m,u)[0]),[list(x.values()) for x in load_rows(m,u)])+'<h2>Section and P–M</h2><img alt="Interaction diagram and section reinforcement" src="data:image/png;base64,'+base64.b64encode(chart).decode()+'"><h2>Load combinations</h2><div class="scroll">'+table(cols,[list(r.values()) for r in rr])+'</div><h2>Calculation method</h2>'+steps+'</main></html>').encode('utf-8')
def word_report(m,a,o,u,project,author,chart,all_steps=False):
    doc=Document();sec=doc.sections[0];sec.page_height=Cm(29.7);sec.page_width=Cm(21);sec.top_margin=sec.bottom_margin=Cm(1.6);sec.left_margin=sec.right_margin=Cm(1.6)
    st=doc.styles['Normal'];st.font.name='Arial';st.font.size=Pt(10);st.paragraph_format.space_after=Pt(4)
    for hd in ('Title','Heading 1','Heading 2'):
        doc.styles[hd].font.name='Arial';doc.styles[hd].font.color.rgb=RGBColor.from_string('19384B')
    for border in doc.styles['Title'].element.xpath("./w:pPr/w:pBdr/w:bottom"):border.set(qn('w:val'),'nil')
    sec.header.paragraphs[0].text='RC DESIGN STUDIO V4 — EDUCATIONAL SCREENING'
    doc.add_heading('RC column design report',0);doc.add_paragraph(f'{project} — {author} — {date.today()} — {u}')
    doc.add_paragraph(status(m,a)+' — '+LIMIT)
    def table(headers,rows):
        t=doc.add_table(rows=1,cols=len(headers));t.style='Table Grid'
        def fill(c,v,header=False):
            c.text=n(v) if isinstance(v,(int,float)) else ('' if v is None else str(v))
            for p in c.paragraphs:
                p.paragraph_format.space_after=Pt(3)
                for run in p.runs:
                    run.font.size=Pt(9)
                    if header:run.bold=True;run.font.color.rgb=RGBColor.from_string('FFFFFF')
            if header:
                sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'19384B');c._tc.get_or_add_tcPr().append(sh)
        for c,h in zip(t.rows[0].cells,headers):fill(c,h,True)
        rep=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(rep)
        for row in rows:
            tr=t.add_row();pr=tr._tr.get_or_add_trPr();pr.append(OxmlElement('w:cantSplit'))
            for c,v in zip(tr.cells,row):fill(c,v)
    doc.add_heading('Design summary',1);table(['Parameter','Value'],summary_rows(m,a,o,u))
    doc.add_heading('Section and P–M interaction',1);doc.add_picture(BytesIO(chart),width=Cm(17.4))
    doc.add_heading('Applied loads',1);ld=load_rows(m,u);table(list(ld[0]),[list(x.values()) for x in ld])
    doc.add_heading('Combination results',1)
    rt=[['Combination','Pu '+unit("force",u),'Mc '+unit("moment",u),'φMn '+unit("moment",u),'U','Check']]
    for r in a['results']:rt.append([r['case'],out(r['Pu'],'force',u),out(r['Mc'],'moment',u),out(r['phiMn'],'moment',u),r['utilization'],'PASS*' if r['pass_'] else 'REVISE'])
    table(rt[0],rt[1:])
    for r in (a['results'] if all_steps else [governing(a)]):
        doc.add_page_break()
        doc.add_heading('Calculation method: '+r['case'],1);table(['Step','Formula','Actual result'],trace_rows(m,a,o,r,u))
    buf=BytesIO();doc.save(buf);return buf.getvalue()
def excel_snapshot(m,a,o,u,project,author):
    wb=Workbook();wb.remove(wb.active)
    def tab(name,headers,rows):
        ws=wb.create_sheet(name);ws.append(headers)
        for row in rows:
            ws.append([("'"+x if isinstance(x,str) and x[:1] in ('=','+','-','@') else x) for x in row])
        for c in ws[1]:c.fill=PatternFill('solid',fgColor='19384B');c.font=Font(color='FFFFFF',bold=True,name='Arial',size=10);c.alignment=Alignment(wrap_text=True)
        ws.freeze_panes='B2';ws.auto_filter.ref=ws.dimensions
        for col in ws.columns:
            maxw=max(len(str(c.value or '')) for c in col)
            ws.column_dimensions[get_column_letter(col[0].column)].width=min(64,max(13,maxw+2))
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.font=Font(name='Arial',size=10);c.alignment=Alignment(vertical='center',wrap_text=False)
                if isinstance(c.value,float):c.number_format='#,##0.0000'
        return ws
    tab('Summary',['Parameter','Value'],[('Project',project),('Author',author),('Units',u),('Type','Saved output snapshot; change inputs in application'),*summary_rows(m,a,o,u),('Scope',LIMIT)])
    rr=result_rows(a,u);tab('Combinations',list(rr[0]),[list(r.values()) for r in rr])
    ld=load_rows(m,u);tab('Loads',list(ld[0]),[list(r.values()) for r in ld])
    tab('Input SI',['Field','Saved value (SI)'],[(k,json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list,tuple)) else v) for k,v in asdict(m).items()]+[(k,json.dumps(v,ensure_ascii=False)) for k,v in o.items()])
    tab('P-M',[f'M ({unit("moment",u)})',f'P ({unit("force",u)})'],[(out(mm,'moment',u),out(p,'force',u)) for p,mm in interaction(m,a['section'],500)])
    tab('Calculation',['Combination','Step','Formula','Actual result'],[(r['case'],*row) for r in a['results'] for row in trace_rows(m,a,o,r,u)])
    buf=BytesIO();wb.save(buf);return buf.getvalue()
def build_exports(m,a,o,u,project,author,all_steps=False):
    from report_presentation import compact_pdf,html_detail,word_detail
    chart=plot_png(m,a,u)
    rr=result_rows(a,u)
    return {
      'Summary_A4_2pages.pdf':(compact_pdf(m,a,o,u,project,author,chart),'application/pdf'),
      'Detailed_Report.docx':(word_detail(m,a,o,u,project,author,chart,all_steps),'application/vnd.openxmlformats-officedocument.wordprocessingml.document'),
      'Detailed_Report.html':(html_detail(m,a,o,u,project,author,chart,all_steps),'text/html'),
      'Results.xlsx':(excel_snapshot(m,a,o,u,project,author),'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),
      'Combinations.csv':(csv_bytes(rr),'text/csv'),
      'Project_SI.json':(serialize(m,o).encode(),'application/json'),
      'Section_PM.png':(chart,'image/png'),
    }
