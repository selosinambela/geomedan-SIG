"""Portable, embedded-font PDF output independent of Windows Qt font discovery."""
import html
import re
from pathlib import Path
import matplotlib
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image
from .config import OUT

def render_report(lines, summary):
    fonts=Path(matplotlib.get_data_path())/'fonts/ttf'
    pdfmetrics.registerFont(TTFont('DejaVu',str(fonts/'DejaVuSans.ttf')))
    pdfmetrics.registerFont(TTFont('DejaVuBold',str(fonts/'DejaVuSans-Bold.ttf')))
    pdfmetrics.registerFontFamily('DejaVu',normal='DejaVu',bold='DejaVuBold',italic='DejaVu',boldItalic='DejaVuBold')
    body=ParagraphStyle('body',fontName='DejaVu',fontSize=9,leading=14,spaceAfter=8,textColor=colors.HexColor('#163F37'))
    heading=ParagraphStyle('heading',parent=body,fontName='DejaVuBold',fontSize=13,leading=18,spaceBefore=15,spaceAfter=8,keepWithNext=True)
    title=ParagraphStyle('title',parent=heading,fontSize=24,leading=29,spaceBefore=0)
    cell=ParagraphStyle('cell',parent=body,fontSize=8,leading=12,spaceAfter=0)
    def text(value):
        value=html.escape(value.replace('`',''))
        return re.sub(r'\*\*(.*?)\*\*',r'<b>\1</b>',value)
    story=[]
    i=0
    while i<len(lines):
        line=lines[i]
        if line.startswith('|'):
            rows=[]
            while i<len(lines) and lines[i].startswith('|'):
                parts=[v.strip() for v in lines[i].strip('|').split('|')]
                if not all(re.fullmatch(r'[:\-]+',v) for v in parts):
                    rows.append([Paragraph(text(v),cell) for v in parts])
                i+=1
            n=len(rows[0])
            widths={2:[210,305],3:[150,100,265],4:[105,65,90,255]}.get(n,[515/n]*n)
            table=Table(rows,colWidths=widths,repeatRows=1,hAlign='LEFT')
            table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e9f2ec')),('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,-1),.4,colors.HexColor('#cedbd3')),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
            story.extend([table,Spacer(1,10)])
            continue
        if line.startswith('# '):story.append(Paragraph(text(line[2:]),title))
        elif line.startswith('## '):story.append(Paragraph(text(line[3:]),heading))
        elif line.startswith('- '):story.append(Paragraph('• '+text(line[2:]),body))
        elif line.strip():story.append(Paragraph(text(line),body))
        i+=1
    story.extend([PageBreak(),Paragraph('Grafik dan peta aktual',heading),Image(str(OUT/'charts/komposisi.png'),width=510,height=255),Spacer(1,16),Image(str(OUT/'charts/residual.png'),width=476,height=340)])
    story.extend([PageBreak(),Paragraph('Sebaran fasilitas terpetakan',heading),Image(str(OUT/'charts/sebaran.png'),width=490,height=570)])
    def footer(canvas, doc):
        canvas.setFont('DejaVu',8)
        canvas.setFillColor(colors.HexColor('#566D66'))
        canvas.drawString(40,23,'GeoMedan SIG 2.0 · '+summary['run_id'])
        canvas.drawRightString(A4[0]-40,23,str(doc.page))
    document=SimpleDocTemplate(str(OUT/'laporan.pdf'),pagesize=A4,rightMargin=40,leftMargin=40,topMargin=36,bottomMargin=40,title=summary['title'],author='Vaidon Shello Sinambela')
    document.build(story,onFirstPage=footer,onLaterPages=footer)
