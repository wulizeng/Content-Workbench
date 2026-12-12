# -*- coding: utf-8 -*-
"""客户档案管理 PRD：Markdown → Word（python-docx 直出，沿用项目 PRD 版式规范）"""
import re
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

SRC = '客户档案管理PRD.md'
OUT = '客户档案管理PRD.docx'
INK = RGBColor(0x17, 0x20, 0x33)
PRIMARY = RGBColor(0x3d, 0x4e, 0xd6)
HEADER_FILL = 'EEF0FF'


def cjk(run, name='PingFang SC'):
    run.font.name = name
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts')
        rPr.append(rFonts)
    for a in ('w:ascii', 'w:hAnsi', 'w:eastAsia', 'w:cs'):
        rFonts.set(qn(a), name)


def add_runs(p, text, size=10.5, color=INK, base_bold=False, font='PingFang SC'):
    parts = re.split(r'(\*\*.+?\*\*)', text)
    for part in parts:
        if not part:
            continue
        bold = base_bold
        if part.startswith('**') and part.endswith('**'):
            part = part[2:-2]
            bold = True
        run = p.add_run(part)
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
        cjk(run, font)


def fill_cell(cell, text, size=9.5, bold=False, fill=None):
    p = cell.paragraphs[0]
    add_runs(p, text.replace('\\|', '|'), size=size, base_bold=bold, color=INK)
    for r in p.runs:
        r.font.size = Pt(size)
    if fill:
        tcPr = cell._tc.get_or_add_tcPr()
        shd = OxmlElement('w:shd')
        shd.set(qn('w:val'), 'clear')
        shd.set(qn('w:fill'), fill)
        tcPr.append(shd)


def add_page_number(doc):
    footer_p = doc.sections[0].footer.paragraphs[0]
    footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer_p.add_run()
    for el, attrs, text in (
        ('w:fldChar', {'w:fldCharType': 'begin'}, None),
        ('w:instrText', {'xml:space': 'preserve'}, ' PAGE '),
        ('w:fldChar', {'w:fldCharType': 'end'}, None),
    ):
        e = OxmlElement(el)
        for k, v in attrs.items():
            e.set(qn(k), v)
        if text:
            e.text = text
        run._element.append(e)
    run.font.size = Pt(9)
    cjk(run)


def heading(doc, text, level):
    sizes = {0: 18, 1: 16, 2: 13, 3: 11.5}
    p = doc.add_paragraph()
    if level == 0:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_runs(p, text, size=sizes[level], base_bold=True,
             color=PRIMARY if level <= 1 else INK)
    p.paragraph_format.space_before = Pt(14 if level else 6)
    p.paragraph_format.space_after = Pt(8 if level else 12)
    #  Outline 级别（供 Word 导航窗格）
    pPr = p._p.get_or_add_pPr()
    ol = OxmlElement('w:outlineLvl')
    ol.set(qn('w:val'), str(max(level - 1, 0)))
    pPr.append(ol)
    return p


def flush_table(doc, buf):
    rows = []
    for ln in buf:
        cells = [c.strip() for c in re.split(r'(?<!\\)\|', ln.strip())]
        cells = cells[1:-1] if cells and cells[0] == '' else cells
        if all(re.fullmatch(r':?-{3,}:?', c or '---') for c in cells):
            continue
        rows.append(cells)
    if not rows:
        return
    ncol = max(len(r) for r in rows)
    t = doc.add_table(rows=len(rows), cols=ncol)
    t.style = 'Table Grid'
    for i, r in enumerate(rows):
        for j in range(ncol):
            fill_cell(t.rows[i].cells[j], r[j] if j < len(r) else '',
                      bold=(i == 0), fill=HEADER_FILL if i == 0 else None)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def main():
    with open(SRC, encoding='utf-8') as f:
        lines = f.read().splitlines()

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    for m in ('top_margin', 'bottom_margin'):
        setattr(sec, m, Cm(2.2))
    for m in ('left_margin', 'right_margin'):
        setattr(sec, m, Cm(2.2))
    normal = doc.styles['Normal']
    normal.font.name = 'PingFang SC'
    normal.font.size = Pt(10.5)

    tbuf, in_code = [], False
    for raw in lines:
        ln = raw.rstrip()
        s = ln.strip()
        if s.startswith('```'):
            if tbuf:
                flush_table(doc, tbuf)
                tbuf = []
            in_code = not in_code
            continue
        if in_code:
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.left_indent = Cm(0.5)
            add_runs(p, raw.replace('**', ''), size=9, font='Menlo')
            for r in p.runs:
                r.font.color.rgb = RGBColor(0x33, 0x41, 0x55)
            continue
        if s.startswith('|'):
            tbuf.append(ln)
            continue
        if tbuf:
            flush_table(doc, tbuf)
            tbuf = []
        if not s or s == '---':
            continue
        m = re.match(r'^(#{1,4})\s+(.*)', s)
        if m:
            heading(doc, m.group(2), len(m.group(1)) - 1)
            continue
        if s.startswith('- '):
            p = doc.add_paragraph(style='List Bullet')
            add_runs(p, s[2:])
            continue
        p = doc.add_paragraph()
        add_runs(p, s)
    if tbuf:
        flush_table(doc, tbuf)
    if in_code:
        raise RuntimeError('code fence not closed in source md')

    add_page_number(doc)
    doc.save(OUT)

    # —— 重读校验：章节齐全、表格数量、无未配对加粗星号 ——
    chk = Document(OUT)
    h1 = [p.text for p in chk.paragraphs if p.text.startswith(('一、', '二、', '三、', '四、', '五、', '六、', '七、', '八、'))]
    assert len(h1) == 8, h1
    body = '\n'.join(p.text for p in chk.paragraphs)
    assert '**' not in body, 'residual markdown bold'
    print('sections:', len(h1), '| tables:', len(chk.tables), '| paragraphs:', len(chk.paragraphs))
    import os
    print('saved:', OUT, os.path.getsize(OUT), 'bytes')


if __name__ == '__main__':
    main()
