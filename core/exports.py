from xml.sax.saxutils import escape
import openpyxl
from openpyxl.styles import Font
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4,landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate,Table,Paragraph,Spacer

def xlsx(out,title,sections):
    wb=openpyxl.Workbook(); wb.remove(wb.active)
    for name,rows in sections:
        ws=wb.create_sheet(name[:31])
        for i,row in enumerate(rows,1):
            for j,v in enumerate(row,1):
                c=ws.cell(i,j,v)
                if isinstance(v,str): c.data_type='s'  # never run text as a formula
                if i==1: c.font=Font(bold=True)
        for col in ws.columns: ws.column_dimensions[col[0].column_letter].width=18
    wb.save(out)

def pdf(out,title,sections):
    st=getSampleStyleSheet(); flow=[Paragraph(escape(title),st['Title'])]
    for name,rows in sections:
        flow.append(Paragraph(name,st['Heading2']))
        wide=len(rows[0])>15
        data=[[str(v).replace('Below threshold / Level not defined','Below 50%: undefined') for v in r] for r in rows]
        if wide:  # split question marks so they stay readable
            parts=[[r[:2]+r[i:i+11] for r in data] for i in range(2,len(data[0]),11)]
        else: parts=[data]
        for d in parts:
            t=Table(d,repeatRows=1)
            t.setStyle([('GRID',(0,0),(-1,-1),.4,colors.grey),('FONTSIZE',(0,0),(-1,-1),7),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#cfe8e6'))])
            flow+=[t,Spacer(1,8)]
    SimpleDocTemplate(out,pagesize=landscape(A4)).build(flow)
