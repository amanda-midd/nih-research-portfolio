"""Create the DSC 540 assertion-evidence presentation PDF from analysis CSVs."""

import csv
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.pdfgen import canvas
from reportlab.pdfbase.pdfmetrics import stringWidth

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "site" / "data"
OUT = ROOT / "site" / "assets" / "nih_portfolio_slides.pdf"
OUT.parent.mkdir(parents=True, exist_ok=True)

W, H = 960, 540
INK = HexColor("#102f3a")
TEAL = HexColor("#087e81")
BLUE = HexColor("#2563a6")
GOLD = HexColor("#d09529")
MUTED = HexColor("#4c6670")
PALE = HexColor("#edf5f3")
GRID = HexColor("#dbe7e7")
WHITE = HexColor("#ffffff")


def read(name):
    with (DATA / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


annual = read("annual.csv")


def text(c, x, y, s, size=18, color=INK, font="Helvetica", max_width=None, line_height=None):
    c.setFont(font, size)
    c.setFillColor(color)
    if max_width is None:
        c.drawString(x, y, s)
        return y
    line_height = line_height or size * 1.24
    words = s.split()
    line = ""
    for word in words:
        candidate = (line + " " + word).strip()
        if line and stringWidth(candidate, font, size) > max_width:
            c.drawString(x, y, line)
            y -= line_height
            line = word
        else:
            line = candidate
    if line:
        c.drawString(x, y, line)
    return y


def base(c, number, title, source="NIH RePORTER / ExPORTER project-year files. NIH-administered records."):
    c.setFillColor(WHITE); c.rect(0, 0, W, H, fill=1, stroke=0)
    c.setFillColor(TEAL); c.rect(0, H-10, W, 10, fill=1, stroke=0)
    text(c, 54, 473, title, 30, INK, "Helvetica-Bold", 850, 35)
    c.setStrokeColor(GRID); c.line(54, 57, 906, 57)
    text(c, 54, 36, source, 10, MUTED)
    text(c, 878, 36, f"{number} / 7", 10, MUTED)


def plot_line(c, rows, field, box, min_y, max_y, color, y_ticks, fmt):
    x0,y0,w,h = box
    c.setStrokeColor(GRID); c.setLineWidth(.8)
    for tick in y_ticks:
        yy = y0 + (tick-min_y)/(max_y-min_y)*h
        c.line(x0,yy,x0+w,yy)
        text(c,x0-47,yy-3,fmt(tick),10,MUTED)
    c.setStrokeColor(color); c.setLineWidth(3)
    points=[]
    for i,r in enumerate(rows):
        val=float(r[field]); xx=x0+i/(len(rows)-1)*w
        yy=y0+(val-min_y)/(max_y-min_y)*h
        points.append((xx,yy))
    p=c.beginPath();p.moveTo(*points[0])
    for pt in points[1:]:p.lineTo(*pt)
    c.drawPath(p,stroke=1)
    c.setFillColor(color)
    for xx,yy in (points[0],points[-1]):c.circle(xx,yy,4.5,fill=1,stroke=0)
    text(c,x0-12,y0-18,"2010",11,MUTED)
    text(c,x0+w-24,y0-18,"2025",11,MUTED)
    return points


c=canvas.Canvas(str(OUT),pagesize=(W,H))
c.setTitle("Inside the NIH research portfolio | DSC 540")
c.setAuthor("Amanda Middelthon")

# Cover
c.setFillColor(INK); c.rect(0,0,W,H,fill=1,stroke=0)
c.setFillColor(HexColor("#155b65")); c.circle(855,390,300,fill=1,stroke=0)
c.setFillColor(HexColor("#1c7a7d")); c.circle(895,90,215,fill=1,stroke=0)
text(c,56,460,"DSC 540  /  DATA COMMUNICATION",15,HexColor("#93d8d2"),"Helvetica-Bold")
text(c,56,365,"Inside the NIH",49,WHITE,"Helvetica-Bold")
text(c,56,304,"research portfolio",49,WHITE,"Helvetica-Bold")
text(c,56,218,"The wider funding picture, then a closer look at Biotechnology",21,WHITE,max_width=700,line_height=27)
text(c,56,67,"Amanda Middelthon  /  December 2026",15,HexColor("#d5eeec"))
c.showPage()

# Questions and data
base(c,2,"Why examine Biotechnology in NIH research?",
     "Sources: NIH RePORTER / ExPORTER, Barrett and Digaudio (2025), Azoulay et al. (2019), Cleary et al. (2018).")
text(c,54,365,"How prominent is Biotechnology in NIH research?",28,INK,"Helvetica-Bold",850,35)
text(c,54,311,"First, how did all NIH project records and award dollars change over time?",20,MUTED,max_width=840)
text(c,54,268,"Then, what kinds of research appear under the Biotechnology label?",20,MUTED,max_width=840)
c.setStrokeColor(GRID); c.setLineWidth(1.2); c.line(54,224,906,224)
text(c,54,179,"Data: NIH-administered project-year records, FY2010–FY2025",19,INK,"Helvetica-Bold",850)
text(c,54,137,"Key fields: fiscal year, award amount, spending category, and project terms.",17,MUTED,max_width=850)
text(c,54,104,"Cell and gene therapies are expanding. NIH-funded science can support later innovation.",16,MUTED,max_width=850,line_height=20)
c.showPage()

# Broad context
base(c,3,"Award dollars rose while project counts ended lower")
text(c,83,398,"Recorded award dollars",18,INK,"Helvetica-Bold")
plot_line(c,annual,"award_dollars",(100,174,340,190),30e9,50e9,TEAL,[30e9,40e9,50e9],lambda v:f"${v/1e9:.0f}B")
text(c,111,221,"$33.8B",17,TEAL,"Helvetica-Bold")
text(c,447,332,"$46.2B",17,TEAL,"Helvetica-Bold")
text(c,535,398,"Project-year records",18,INK,"Helvetica-Bold")
plot_line(c,annual,"records",(550,174,340,190),60000,85000,BLUE,[60000,70000,80000],lambda v:f"{v/1000:.0f}K")
text(c,561,340,"76,714",17,BLUE,"Helvetica-Bold")
text(c,809,261,"73,137",17,BLUE,"Helvetica-Bold")
text(c,54,94,"Award amounts have not been adjusted for inflation.",13,MUTED)
text(c,54,75,"Parent and subproject costs may overlap in the recorded award totals.",12,MUTED)
c.showPage()

# Biotechnology and Bioengineering: the sole comparison
base(c,4,"Biotechnology stayed steady as Bioengineering gained share")
plot_line(c,annual,"biotechnology_record_share_pct",(132,165,688,205),0,22,TEAL,[0,5,10,15,20],lambda v:f"{v:.0f}%")
plot_line(c,annual,"bioengineering_record_share_pct",(132,165,688,205),0,22,BLUE,[],lambda v:f"{v:.0f}%")
c.setStrokeColor(TEAL); c.setLineWidth(3); c.line(188,408,222,408)
text(c,231,403,"Biotechnology",15,INK)
c.setStrokeColor(BLUE); c.line(511,408,545,408)
text(c,554,403,"Bioengineering",15,INK)
text(c,132,117,"Biotechnology: 17.9% to 18.8%",17,TEAL,"Helvetica-Bold")
text(c,507,117,"Bioengineering: 10.9% to 15.6%",17,BLUE,"Helvetica-Bold")
text(c,54,81,"Share of all NIH-administered project-year records. Labels overlap, so the lines do not add together.",13,MUTED)
c.showPage()

# Biotechnology award trend
base(c,5,"Biotechnology awards rose from $6.3B to $8.8B")
plot_line(c,annual,"biotechnology_award_dollars",(130,168,700,200),5e9,9.5e9,TEAL,[5e9,6e9,7e9,8e9,9e9],lambda v:f"${v/1e9:.0f}B")
text(c,144,235,"$6.3B",19,TEAL,"Helvetica-Bold")
text(c,839,346,"$8.8B",19,TEAL,"Helvetica-Bold")
text(c,54,100,"Biotechnology-labeled records: 13,701 in FY2010 and 13,741 in FY2025.",15,INK)
text(c,54,75,"Award amounts have not been adjusted for inflation.",13,MUTED)
c.showPage()

# Inside Biotechnology
bio_terms=read("selected_terms_2025.csv")[:5]
base(c,6,"Genomics led these selected Biotechnology terms",
     "Source: NIH RePORTER / ExPORTER FY2025 Biotechnology-labeled records and preferred terms.")
text(c,350,395,"FY2025 project-year records with the term",16,MUTED)
for i,r in enumerate(bio_terms):
    y=355-i*58
    name=r["term"]
    count=int(r["records"])
    bar_width=430*count/3600
    text(c,65,y+7,name,16,INK,"Helvetica-Bold",270,20)
    c.setFillColor(PALE); c.rect(350,y,430,30,fill=1,stroke=0)
    c.setFillColor(GOLD if i == 0 else TEAL); c.rect(350,y,bar_width,30,fill=1,stroke=0)
    text(c,350+bar_width+12,y+8,f"{count:,}",14,INK,"Helvetica-Bold")
text(c,54,79,"Selected specific terms. One record can contain several terms.",15,MUTED)
c.showPage()

# Conclusion
base(c,7,"Biotechnology awards rose while record counts barely changed",
     "Source: NIH RePORTER / ExPORTER FY2010 and FY2025 project-year records.")
c.setFillColor(PALE); c.roundRect(54,184,395,200,14,fill=1,stroke=0)
text(c,78,306,"$8.8B",63,TEAL,"Helvetica-Bold")
text(c,80,263,"in FY2025 recorded awards",20,INK,"Helvetica-Bold")
text(c,80,226,"up from $6.3B in FY2010",15,MUTED)
c.setFillColor(PALE); c.roundRect(480,184,426,200,14,fill=1,stroke=0)
text(c,505,306,"13,741",63,BLUE,"Helvetica-Bold")
text(c,506,263,"FY2025 project-year records",20,INK,"Helvetica-Bold")
text(c,506,226,"compared with 13,701 in FY2010",15,MUTED)
text(c,54,127,"Biotechnology covered 18.8% of FY2025 records and many kinds of research.",18,INK,"Helvetica-Bold",840,22)
text(c,54,98,"Award amounts have not been adjusted for inflation.",14,MUTED)
c.showPage()
c.save()
print(OUT)
