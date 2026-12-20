#!/usr/bin/env python3
"""Tiny Markdown -> Word converter (headings, tables, code blocks, bullets, numbered lists, images)."""
import re, sys, pathlib
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.table import WD_TABLE_ALIGNMENT

src = pathlib.Path(sys.argv[1]); dst = pathlib.Path(sys.argv[2])
doc = Document()
for s in doc.sections:
    s.left_margin = s.right_margin = Inches(0.8)

def runs(par, text):
    for i, part in enumerate(re.split(r"(`[^`]+`)", text)):
        if part.startswith("`") and part.endswith("`") and len(part) > 1:
            r = par.add_run(part[1:-1]); r.font.name = "Consolas"; r.font.size = Pt(9.5)
        else:
            par.add_run(part)

lines = src.read_text().splitlines()
i = 0
while i < len(lines):
    l = lines[i]
    if l.startswith("```"):
        i += 1; code = []
        while i < len(lines) and not lines[i].startswith("```"):
            code.append(lines[i]); i += 1
        p = doc.add_paragraph(); r = p.add_run("\n".join(code)); r.font.name = "Consolas"; r.font.size = Pt(9)
        p.paragraph_format.left_indent = Inches(0.2)
    elif l.startswith("|"):
        rows = []
        while i < len(lines) and lines[i].startswith("|"):
            if not re.match(r"^\|[\s\-|]+\|$", lines[i]):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
            i += 1
        i -= 1
        t = doc.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Light Grid Accent 1"
        for ri, row in enumerate(rows):
            for ci, cell in enumerate(row):
                c = t.cell(ri, ci); c.text = ""
                runs(c.paragraphs[0], cell)
                for r in c.paragraphs[0].runs:
                    r.font.size = Pt(9); r.bold = r.bold or ri == 0
        doc.add_paragraph()
    elif l.startswith("!["):
        m = re.match(r"^!\[(.*?)\]\((.*?)\)", l)
        img = (src.parent / m.group(2)).resolve()
        if img.exists():
            cap = doc.add_paragraph(); cap.add_run(m.group(1)).italic = True
            doc.add_picture(str(img), width=Inches(6.2))
        else:
            doc.add_paragraph(f"[missing screenshot: {m.group(2)}]")
    elif l.startswith("# "): doc.add_heading(l[2:], 0)
    elif l.startswith("## "): doc.add_heading(l[3:], 1)
    elif l.startswith("### "): doc.add_heading(l[4:], 2)
    elif re.match(r"^\s*- ", l): runs(doc.add_paragraph(style="List Bullet"), re.sub(r"^\s*- ", "", l))
    elif re.match(r"^\d+\. ", l): runs(doc.add_paragraph(style="List Number"), re.sub(r"^\d+\. ", "", l))
    elif l.strip(): runs(doc.add_paragraph(), l.strip())
    i += 1
doc.save(dst); print("wrote", dst)
