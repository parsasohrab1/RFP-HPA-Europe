from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
root=Path(__file__).resolve().parents[1];styles=getSampleStyleSheet();story=[]
for line in (root/'HPA_IDEA_BRIEF.md').read_text(encoding='utf-8').splitlines():
 t=line.strip().replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')
 if not t:story.append(Spacer(1,2*mm));continue
 style=styles['Heading1'] if t.startswith('# ') else styles['Heading2'] if t.startswith('## ') else styles['BodyText'];story.append(Paragraph(t.lstrip('# ').replace('**',''),style));story.append(Spacer(1,2*mm))
out=root/'artifacts';out.mkdir(exist_ok=True);SimpleDocTemplate(str(out/'HPA_CareBridge_Idea_Brief_Draft.pdf'),pagesize=A4,rightMargin=18*mm,leftMargin=18*mm).build(story);print(out/'HPA_CareBridge_Idea_Brief_Draft.pdf')