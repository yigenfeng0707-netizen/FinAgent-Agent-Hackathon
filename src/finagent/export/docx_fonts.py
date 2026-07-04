"""Word 文档字体工具。"""
from __future__ import annotations

from docx.shared import Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from docx.text.run import Run

FONT_LATIN = "Calibri"
FONT_EA = "Microsoft YaHei"


def apply_run_font(run: Run, *, size: int | None = None, bold: bool = False) -> None:
    run.font.name = FONT_LATIN
    if size:
        run.font.size = Pt(size)
    run.font.bold = bold
    r = run._element.get_or_add_rPr()
    rfonts = r.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        r.insert(0, rfonts)
    rfonts.set(qn("w:ascii"), FONT_LATIN)
    rfonts.set(qn("w:hAnsi"), FONT_LATIN)
    rfonts.set(qn("w:eastAsia"), FONT_EA)
    rfonts.set(qn("w:cs"), FONT_EA)


def style_paragraph_runs(paragraph: Paragraph) -> None:
    for run in paragraph.runs:
        apply_run_font(run)
